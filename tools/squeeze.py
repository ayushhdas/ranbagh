"""Pack one file for the upload: byte reordering that suits its data, then LZMA. Nothing is lost; src/unpack.worker.ts undoes it.
Layout: 'RBZ1', raw size u32, kind u8, 3 spare bytes, stride u32, 5 bytes of LZMA settings, LZMA stream."""
import lzma,struct,json
import numpy as np
def planes(b,s):
    a=np.frombuffer(b,np.uint8);m=len(a)//s;p=a[:m*s].reshape(m,s).T.copy();p[:,1:]-=p[:,:-1].copy();return p.tobytes()+a[m*s:].tobytes()
def grid(b,w):
    a=np.frombuffer(b,np.uint16).copy();p=np.zeros(-(-len(a)//w)*w,np.uint16);p[:len(a)]=a;g=p.reshape(-1,w);d=g.copy();d[:,1:]-=g[:,:-1];d[1:]-=g[:-1];d[1:,1:]+=g[:-1,:-1];d=d.ravel()[:len(a)];return (d&255).astype(np.uint8).tobytes()+(d>>8).astype(np.uint8).tobytes()
def lz(b,lc,lp,pb):
    n=1<<max(16,min(24,len(b).bit_length()));return bytes([(pb*5+lp)*9+lc])+struct.pack('<I',n)+lzma.compress(b,lzma.FORMAT_RAW,filters=[dict(id=lzma.FILTER_LZMA1,preset=9|lzma.PRESET_EXTREME,lc=lc,lp=lp,pb=pb,dict_size=n)])
def squeeze(b,name=''):
    best=None
    def go(kind,s,d,L):
        nonlocal best
        for q in L:
            z=lz(d,*q)
            if best is None or len(z)<len(best[2]): best=(kind,s,z)
    if name.endswith('.astx'): go(0,0,b,[(0,4,4)])
    else:
        go(0,0,b,[(3,0,2),(0,2,2),(0,4,4)])
        for s in (2,4,6,8,12,16): go(1,s,planes(b,s),[(3,0,0)])
        for w in ((2048,2049,1024,1025) if name.endswith('w/h.bin') else ()): 
            if len(b)%2==0: go(2,w,grid(b,w),[(3,0,0)])
    k,s,z=best;return b'RBZ1'+struct.pack('<IB3xI',len(b),k,s)+z,(k,s)
if __name__=='__main__':
    import sys,os,zlib
    for f in sys.argv[1:]: b=open(f,'rb').read();z,i=squeeze(b,f);print(f,round(len(b)/1e6,3),'gzip',round(len(zlib.compress(b,9))/1e6,3),'now',round(len(z)/1e6,3),i,flush=True)
