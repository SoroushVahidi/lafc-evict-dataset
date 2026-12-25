"""Verify the immutable HF checksum list and independently hash the AWS v1.0 objects used."""
import hashlib,json,os,urllib.request,urllib.parse,time
from pathlib import Path
PIN='37173bc96de2a615455bf9713bb90d846156af29'
MANIFEST='d0270be00b9230400f17770f75d6f2d5fb1db6c17804f969803db7c59fbd2491'
AWS='https://lafc-evict-open-data.s3.us-west-2.amazonaws.com/v1.0/'
def digest(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(path,obj):
    tmp=path.with_name(path.name+'.tmp')
    tmp.write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n');tmp.replace(path)
def catalog(cache):
    cache.mkdir(exist_ok=True,parents=True)
    mf=cache/'checksums.sha256'
    if not mf.exists():
        with urllib.request.urlopen('https://huggingface.co/datasets/SoroushVahidi/lafc-evict/resolve/'+PIN+'/metadata/checksums.sha256',timeout=60) as resp:data=resp.read(2<<20)
        if hashlib.sha256(data).hexdigest()!=MANIFEST:raise ValueError('pinned manifest mismatch')
        tmp=mf.with_suffix('.tmp');tmp.write_bytes(data);tmp.replace(mf)
    if digest(mf)!=MANIFEST:raise ValueError('cached manifest mismatch')
    return {key.removeprefix('./'):h for h,key in (line.split(None,1) for line in mf.read_text().splitlines() if line.strip()) if key.startswith(('data/candidate_rows/','./data/candidate_rows/'))}
def acquire(key,h,cache):
    path=cache/key
    if path.exists():
        if digest(path)!=h:raise ValueError('corrupt cache '+key)
        return path
    path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix('.part')
    for trial in range(3):
        try:
            with urllib.request.urlopen(AWS+urllib.parse.quote(key,safe='/='),timeout=90) as response,tmp.open('wb') as f:
                while block:=response.read(1024*1024):f.write(block)
            if digest(tmp)!=h:raise ValueError('payload checksum mismatch '+key)
            tmp.replace(path);return path
        except OSError:
            if trial==2:raise
            time.sleep(2**trial)

