"""Portable entry point. Run 'python reproduce.py --help' for the supported modes."""
import argparse,hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
COMP=ROOT/'examples/guarded-comparison'
COV=ROOT/'examples/guarded-coverage'
PRO=ROOT/'examples/prospective'
sys.path.insert(0,str(COMP))
from release import PIN,catalog,acquire,digest

def call(*args,env=None,cwd=None):
    subprocess.run([str(a) for a in args],check=True,env=env,cwd=cwd)
def checked_cache(cache,online):
    if not online and not (cache/'checksums.sha256').is_file():raise ValueError('Missing pinned v1.0 manifest. Run acquire first.')
    objects=catalog(cache)
    for name,h in objects.items():
        if not online and not (cache/name).is_file():raise ValueError('Missing cached v1.0 object: '+name)
        acquire(name,h,cache)
    return objects
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode',choices=['smoke','acquire','guarded','offline','example','refit','prospective'])
    ap.add_argument('--cache',type=Path,default=Path('public-cache'))
    ap.add_argument('--out',type=Path,default=Path('results'))
    ap.add_argument('--revision',default=PIN)
    ap.add_argument('--models',type=Path,help='authorized frozen calibration model JSON')
    ap.add_argument('--authorized-inputs',type=Path)
    a=ap.parse_args()
    if a.revision!=PIN:ap.error('unsupported release revision')
    if sys.flags.optimize:ap.error('Python assertions must be enabled')
    if a.mode in ['guarded','offline']:
        if not a.models or not a.models.is_file():ap.error('missing frozen model file; see README for its origin and required hash')
        if digest(a.models)!='ab145be49195f887e52b1f4e76a36d4b79e97af8882a532c6def85569f27b7ee':ap.error('frozen model checksum mismatch')
        os.environ['GUARDED_MODELS']=str(a.models.resolve())
    if a.mode=='smoke':
        call(sys.executable,'-I','-B',ROOT/'quickstart/exercise.py')
        call(sys.executable,'-I','-B',ROOT/'quickstart/notebook_runner.py',cwd=ROOT/'quickstart')
        return
    if a.mode=='prospective' and (not a.authorized_inputs or not (a.authorized_inputs/'index.json').is_file()):
        ap.error('Missing authorized loss/rank index and arrays. See examples/prospective/README.md.')
    if a.mode=='prospective':
        if digest(a.authorized_inputs/'index.json')!='fecb15061d8dbaa0fcf3b4ab5925246d431da4cdea4b37ec49ceb41074a77ee6':ap.error('wrong prospective input index')
        import scipy,numpy
        if (sys.version_info[:2],numpy.__version__,scipy.__version__)!=((3,12),'2.3.5','1.17.1'):ap.error('install the separate prospective requirements.lock using Python 3.12')
    else:
        from importlib.metadata import version
        for line in (COMP/'requirements.txt').read_text().splitlines():
            pkg,ver=line.split('==')
            if version(pkg)!=ver:ap.error('dependency version mismatch: '+pkg)
        if sys.version_info[:2]!=(3,11):ap.error('use the guarded Python 3.11 environment')
    cache=a.cache.resolve();out=a.out.resolve()
    if a.mode!='prospective':objects=checked_cache(cache,a.mode in ['guarded','acquire'])
    if a.mode=='acquire':
        print(len(objects),'candidate partitions verified');return
    if out.exists():ap.error('use a fresh output directory; previous results are preserved')
    out.mkdir(parents=True)
    if a.mode=='prospective':
        call(sys.executable,PRO/'replay.py',a.authorized_inputs.resolve(),out)
    else:
        os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
        (out/'public-cache').symlink_to(cache,target_is_directory=True)
        if a.mode in ['offline','guarded','example']:
            call(sys.executable,ROOT/'examples/release_example.py',cache,out,a.mode)
        if a.mode in ['offline','guarded','refit']:
            call(sys.executable,COMP/'test_recipe.py')
            call(sys.executable,COMP/'compare.py','refit' if a.mode=='refit' else 'replay',out)
        if a.mode in ['offline','guarded']:
            joint=out/'replay/joint-cells.csv';inputs=out/'exact-inputs.json';call(sys.executable,COV/'derive.py',joint,inputs)
            for name in ['test_exact','test_law','extension','certificates','checker']:
                dest=out/name;dest.mkdir()
                env=dict(os.environ,COVERAGE_INPUT=str(inputs),COVERAGE_OUTPUT=str(dest))
                extra=[inputs,out/'certificates/certificate-states.csv',out/'certificates/certificates.json',dest/'bisection.json'] if name=='checker' else []
                call(sys.executable,COV/(name+'.py'),*extra,env=env)
    # Final seal is created only after every child returns successfully.
    files={str(p.relative_to(out)):digest(p) for p in sorted(out.rglob('*')) if p.is_file() and not p.is_symlink()}
    (out/'reader-output.json').write_text(json.dumps(files,indent=2)+'\n')
if __name__=='__main__':main()
