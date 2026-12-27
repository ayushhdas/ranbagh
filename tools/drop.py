"""Make the upload folder and zip : run `npm run zip`. The site goes to .cache/site, the zip to /home/user/ranbagh-drop.zip; dist/ is not touched.
Textures, models and world data are packed without any loss (tools/squeeze.py); src/unpack.worker.ts unpacks them while loading."""
import os,shutil,sys,zipfile
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ProcessPoolExecutor
from squeeze import squeeze
os.chdir(os.path.dirname(os.path.abspath(__file__))+'/..')
SRC,OUT,SITE='public','.cache/drop','.cache/site'
def one(f):
    b=open(f'{SRC}/{f}','rb').read();o=f'{OUT}/{f}'
    if os.path.exists(o) and os.path.getmtime(o)>os.path.getmtime(f'{SRC}/{f}') and (not f.endswith(('.bin','.astx')) or open(o,'rb').read(4)==b'RBZ1'): return f,os.path.getsize(o)
    if f.endswith(('.bin','.astx')): b=squeeze(b,f'{SRC}/{f}')[0]
    os.makedirs(os.path.dirname(o),exist_ok=True);open(o,'wb').write(b);return f,len(b)
def files(d): return sorted(os.path.relpath(os.path.join(r,n),d) for r,_,N in os.walk(d) for n in N)
if __name__=='__main__':
    if sys.argv[1:]==['pack']:
        for f in (files(OUT) if os.path.isdir(OUT) else []):
            if not os.path.exists(f'{SRC}/{f}'): os.remove(f'{OUT}/{f}')
        with ProcessPoolExecutor(2) as p: L=list(p.map(one,files(SRC),chunksize=4))
        T={}
        for f,n in L: e=f.rsplit('.',1)[-1];T[e]=T.get(e,0)+n
        print({k:round(v/1e6,2) for k,v in T.items()},round(sum(T.values())/1e6,2),'MB')
    else:
        for f in files(OUT): assert os.path.exists(SITE+'/'+f),f;shutil.copyfile(f'{OUT}/{f}',SITE+'/'+f)
        L=files(SITE);z=os.environ.get('ZIP_OUT','/home/user/ranbagh-drop.zip')
        if os.path.exists(z): os.remove(z)
        with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as Z:
            for f in L: Z.write(SITE+'/'+f,f)
        print(len(L),'files, unpacked',round(sum(os.path.getsize(SITE+'/'+f) for f in L)/1e6,2),'MB, zip',round(os.path.getsize(z)/1e6,2),'MB')
