"""Fit both scorers from public partitions, project the five registered windows, and seal a full prospective panel."""
import argparse,csv,fcntl,hashlib,json,os,platform,shutil,subprocess,sys,tempfile,time
from pathlib import Path
from importlib.metadata import version
from fractions import Fraction
from collections import defaultdict
import joblib,numpy as np
from aggregate import FIELDS,evaluate as summarize
from score import H,K,coefficients,evaluate
from hgb import train,inventory
from replay import CONTRASTS,J,census,signed,gap
from subset import load_window, METADATA as SUBSET_METADATA
from windows import SOURCES,WINDOWS,sha,project
ROOT=Path(__file__).resolve().parents[1]

def require(ok,message):
    if not ok:raise ValueError(message)

def atom(path,data):
    tmp=path.with_name(path.name+'.new')
    with tmp.open('wb') as f:
        f.write(data);f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)

def save(path,value):atom(path,(json.dumps(value,indent=2,allow_nan=False)+'\n').encode())
def load(path):return json.loads(path.read_text())
def csvfile(path,rows,fields=None):
    import io
    out=io.StringIO(newline='');w=csv.DictWriter(out,fields or list(rows[0]));w.writeheader();w.writerows(rows);atom(path,out.getvalue().encode())
def code_id():
    return {str(p.relative_to(ROOT)):sha(p) for sub in ('code','metadata','logistic') for p in sorted((ROOT/sub).glob('*')) if p.is_file()}
def versions(lock):
    vals={p.split('==')[0]:p.split('==')[1] for p in lock.read_text().splitlines() if '==' in p and not p.startswith('#')}
    require(all(version(p)==v for p,v in vals.items()),'Install exact versions from '+str(lock))
    return vals
def check_files(root,items):
    for n,d in items.items():
        require(sha(root/n)==d,'Changed checkpoint member '+n)
def build_sources(files,out,subset=None):
    paths={};out.mkdir(exist_ok=True)
    for w,info in WINDOWS.items():
        p=out/(w+'.json')
        if subset is not None and info['family']=='twemcache':
            data=load_window(subset,w,info['fingerprint'])
            if not p.exists():atom(p,data)
        elif not p.exists():
            tmp=Path(tempfile.mkdtemp(dir=out))/p.name
            project(w,files[info['family']],tmp);os.replace(tmp,p);tmp.parent.rmdir()
        require(sha(p)==info['fingerprint'],'Window checksum '+w);paths[w]=p
    return paths

def fit_logistic(py,cache,out):
    root=out/'logistic';root.mkdir(exist_ok=True);ln=root/'public-cache'
    if not ln.is_symlink():ln.symlink_to(cache,target_is_directory=True)
    require(ln.resolve()==cache,'Cache binding changed')
    env=dict(os.environ);env.pop('PYTHONPATH',None)
    env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONNOUSERSITE='1')
    subprocess.run([py,'-c',"import sys;from importlib.metadata import version;from pathlib import Path;assert sys.version_info[:3]==(3,11,17);assert all(version(p)==v for p,v in [l.split('==') for l in Path(sys.argv[1]).read_text().splitlines()])",str(ROOT/'logistic/requirements.txt')],check=True,env=env)
    receipt=root/'accepted.json';fits=root/'refit/fits.json'
    if receipt.exists():
        check_files(root,load(receipt))
    else:
        subprocess.run([py,'-B',str(ROOT/'logistic/test_recipe.py')],check=True,env=env)
        subprocess.run([py,'-B',str(ROOT/'logistic/compare.py'),'refit',str(root)],check=True,env=env)
        accepted={n:sha(root/n) for n in ['refit/fits.json','refit/sampling.json','refit/release-objects.json']}
        coefficients(fits,accepted['refit/fits.json']);save(receipt,accepted)
    return coefficients(fits,sha(fits)),sha(fits)

def one_cell(folder,w,k,seq,coef,models,binding):
    dest=folder/w/str(k);dest.parent.mkdir(exist_ok=True)
    if dest.exists():
        rec=load(dest/'cell.json');require(rec['binding']==binding,'Cell dependencies changed')
        check_files(dest,rec['files']);return rec
    tmp=Path(tempfile.mkdtemp(prefix='pending-',dir=dest.parent));start=time.monotonic()
    t,by_h,ids=evaluate(seq,k,coef,models,with_state=True)
    require(np.all(np.diff(t)>0) and np.all((t>=40000)&(t<49984)) and ids.shape==(len(t),k),'State alignment')
    np.save(tmp/'t.npy',t);np.save(tmp/'ids.npy',ids);rows=[]
    for h,arrays in by_h.items():
        y=arrays['y'];ranks=arrays['l'];boost=arrays['g']
        require(y.shape==ids.shape,'Loss dimension')
        np.savez_compressed(tmp/f'H{h}.npz',**arrays)
        z=census(y,ranks,boost,h)
        for c,counts in zip(CONTRASTS,z,strict=True):
            vals=list(map(int,counts));g=gap(vals)
            rows.append(dict(window=w,family=WINDOWS[w]['family'],capacity=k,horizon=h,contrast=c,groups=len(t),pairs=len(t)*k*(k-1)//2,strict=sum(vals),**dict(zip(J,vals)),gap_fraction=str(g) if g is not None else None))
    rec=dict(window=w,capacity=k,physical=len(t),seconds=time.monotonic()-start,binding=binding,files={p.name:sha(p) for p in sorted(tmp.iterdir())},rows=rows)
    save(tmp/'cell.json',rec);os.rename(tmp,dest)
    return rec

def finish(out,cells,started):
    rows=[r for c in cells for r in c['rows']];csvfile(out/'exact.csv',rows)
    summary=[]
    for w,spec in WINDOWS.items():
        for c in CONTRASTS:
            rs=[r for r in rows if r['window']==w and r['contrast']==c]
            require(len(rs)==12,'Incomplete capacity/horizon grid')
            z=[sum(r[k] for r in rs) for k in J]
            summary.append(dict(zip(FIELDS,[w,spec['family'],c,sum(r['groups'] for r in rs if r['horizon']==4),*[sum(r[k] for r in rs) for k in ('groups','pairs','strict')],*signed(z)])))
    csvfile(out/'window-steps.csv',summary,FIELDS)
    laws,weights=summarize(out/'window-steps.csv',list(WINDOWS.values()));csvfile(out/'laws.csv',laws);save(out/'weights.json',weights)
    # Bind every per-cell seal as well as the summary files. The verifier rehashes the underlying arrays.
    maps={str(p.relative_to(out)):sha(p) for p in sorted((out/'cells').glob('*/*/cell.json'))}
    for n in ('exact.csv','window-steps.csv','laws.csv','weights.json','inputs.json','models.json','logistic/accepted.json'):maps[n]=sha(out/n)
    require(len(cells)==len(set((c['window'],c['capacity']) for c in cells))==20,'Incomplete production')
    save(out/'panel-seal.json',maps)
    print('PANEL_SEALED',len(cells),'cells',len(rows),'exact rows',len(laws),'laws',time.monotonic()-started,flush=True)

def main(a):
    require(not sys.flags.optimize and sys.version_info[:3]==(3,12,3),'Use supported CPython 3.12.3 without -O')
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    with (out/'run.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);started=time.monotonic()
        cache=a.cache.resolve();env=versions(ROOT/'requirements.txt')
        src={'metakv':a.metakv,'wiki2018':a.wiki}
        if a.twemcache_input is not None:src['twemcache']=a.twemcache_input
        for f,p in src.items():require(p.is_file() and sha(p)==SOURCES[f]['sha256'],'Missing or wrong '+f+' source; see metadata/sources.json')
        inv=inventory(cache);inputs=dict(code=code_id(),release_manifest=sha(cache/'checksums.sha256'),partitions=len(inv),sources={f:sha(p) for f,p in src.items()},packages=env,python=platform.python_version())
        if a.twemcache_subset is not None:inputs['sources']['twemcache_subset_manifest']=sha(SUBSET_METADATA)
        ip=out/'inputs.json'
        if ip.exists():require(load(ip)==inputs,'Input identity changed; use a fresh output directory')
        else:save(ip,inputs)
        windows=build_sources(src,out/'windows',a.twemcache_subset)
        if (out/'panel-seal.json').exists():
            check_files(out,load(out/'panel-seal.json'))
            for p in (out/'cells').glob('*/*/cell.json'):check_files(p.parent,load(p)['files'])
            print('Previously sealed panel verified');return
        coef,fit_hash=fit_logistic(str(a.logistic_python.absolute()),cache,out)
        models,choices=train(cache)
        model_ids={str(h):joblib.hash(model,hash_name='sha1') for h,model in models.items()}
        m=dict(logistic_sha256=fit_hash,hgb_fingerprints=model_ids,validation_selection=choices)
        mp=out/'models.json'
        if mp.exists():require(load(mp)==json.loads(json.dumps(m)),'Refitted model fingerprint or selection changed')
        else:save(mp,m)
        bind={'model':sha(mp),'inputs':sha(ip)}
        folder=out/'cells';folder.mkdir(exist_ok=True);cells=[]
        for w,p in windows.items():
            seq=np.unique(load(p),return_inverse=True)[1].astype(np.int32)
            require(len(seq)==50000,'Window size')
            for k in K:
                rec=one_cell(folder,w,k,seq,coef,models,dict(**bind,window=WINDOWS[w]['fingerprint'],capacity=k))
                cells.append(rec);secs=sum(c['seconds'] for c in cells);physical=sum(c['physical'] for c in cells)
                save(out/'progress.json',dict(cells=len(cells),expected_cells=20,last_window=w,last_capacity=k,physical=physical,completed_cell_seconds=secs,physical_per_second=physical/max(secs,.000001),elapsed_seconds=time.monotonic()-started))
                print('CELL_SEALED',w,k,len(cells),rec['physical'],round(rec['seconds'],3),flush=True)
        finish(out,cells,started)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('cache','metakv','wiki','logistic-python','out'):p.add_argument('--'+name,type=Path,required=True)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--twemcache-input',type=Path,help='Original sorted cluster26 sample100 object')
    group.add_argument('--twemcache-subset',type=Path,help='Directory containing the registered compressed key windows')
    main(p.parse_args())

