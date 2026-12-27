"""ctypes bridge to rt.cpp."""
import ctypes as C,numpy as np,os,subprocess
HERE=os.path.dirname(os.path.abspath(__file__));SO=os.environ.get('RAW','/var/tmp/r')+'/librt.so'
if not os.path.exists(SO) or os.path.getmtime(SO)<os.path.getmtime(HERE+'/rt.cpp'):subprocess.check_call(['g++','-O3','-march=native','-ffast-math','-fopenmp','-shared','-fPIC','-o',SO,HERE+'/rt.cpp'])
L=C.CDLL(SO);fp=C.POINTER(C.c_float);ip=C.POINTER(C.c_int32);up=C.POINTER(C.c_uint8);_keep=[]
def f(a):return a.ctypes.data_as(fp)
def F(a):return np.ascontiguousarray(a,np.float32)
def texs(T):
    n=len(T);P=(C.c_void_p*n)();W=(C.c_int*n)();H=(C.c_int*n)()
    for i,t in enumerate(T):
        if t is None:P[i]=None;W[i]=H[i]=1;continue
        t=np.ascontiguousarray(t,np.uint8);_keep.append(t);P[i]=t.ctypes.data;H[i],W[i]=t.shape[:2]
    return P,W,H
def raster(W,H,pos,nrm,uv,idx,mat,T,aref=110,into=None):
    pos,nrm,uv=F(pos),F(nrm),F(uv);idx=np.ascontiguousarray(idx,np.int32);mat=np.ascontiguousarray(mat,np.uint8);out=np.zeros((H,W,8),np.float32) if into is None else into;P,tw,th=texs(T)
    L.raster(W,H,f(pos),f(nrm),f(uv),idx.ctypes.data_as(ip),mat.ctypes.data_as(up),C.c_long(len(mat)),P,tw,th,aref,int(into is not None),f(out));return out
def components(idx,nv):
    idx=np.ascontiguousarray(idx,np.int32);o=np.zeros(nv,np.int32);L.components(idx.ctypes.data_as(ip),C.c_long(len(idx)),C.c_long(nv),o.ctypes.data_as(ip));return o
def mesh(pos,uv,idx,mat,T):
    pos,uv=F(pos),F(uv);idx=np.ascontiguousarray(idx,np.int32);mat=np.ascontiguousarray(mat,np.uint8);P,tw,th=texs(T);return L.mesh_new(f(pos),f(uv),C.c_long(len(pos)),idx.ctypes.data_as(ip),mat.ctypes.data_as(up),C.c_long(len(mat)),P,tw,th,len(T))
def scene(mid,mats):
    mid=np.ascontiguousarray(mid,np.int32);m=F(mats).reshape(-1,12);return L.scene_new(mid.ctypes.data_as(ip),f(m),len(mid))
def trace(s,o,d,tmax,first=False):
    o,d=F(o),F(d);n=len(o);t=F(np.full(n,tmax) if np.isscalar(tmax) else tmax);r=np.zeros(n,np.float32);L.trace(s,f(o),f(d),f(t),C.c_long(n),int(first),f(r));return r
def sky(s,o,n,k,tmax=60.):
    o,n=F(o),F(n);r=np.zeros(len(o),np.float32);L.sky(s,f(o),f(n),C.c_long(len(o)),k,C.c_float(tmax),f(r));return r
def vissh(s,o,k,tmax,bias):
    o=F(o);r=np.zeros((len(o),4),np.float32);L.vissh(s,f(o),f(o),C.c_long(len(o)),k,C.c_float(tmax),C.c_float(bias),f(r));return r
