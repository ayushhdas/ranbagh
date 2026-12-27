"""Small glTF reader: every primitive in world space with its material images."""
import json,struct,numpy as np,cv2,os
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32};NC=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16)
def trs(n):
    if 'matrix' in n:return np.array(n['matrix'],float).reshape(4,4).T
    x,y,z,w=n.get('rotation',[0,0,0,1]);s=n.get('scale',[1,1,1]);R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]);M=np.eye(4);M[:3,:3]=R*np.array(s);M[:3,3]=n.get('translation',[0,0,0]);return M
def read(f,pics=True):
    if f.endswith('.glb'):
        b=open(f,'rb').read();l=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+l]);o=20+l;bl=struct.unpack('<I',b[o:o+4])[0];bufs=[b[o+8:o+8+bl]]
    else:j=json.load(open(f));bufs=[open(os.path.join(os.path.dirname(f),x['uri']),'rb').read() for x in j['buffers']]
    def acc(i):
        a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];t=CT[a['componentType']];n=NC[a['type']];st=v.get('byteStride') or t().itemsize*n;o=v.get('byteOffset',0)+a.get('byteOffset',0);raw=np.frombuffer(bufs[v['buffer']],np.uint8,count=st*(a['count']-1)+t().itemsize*n,offset=o)
        q=np.lib.stride_tricks.as_strided(raw,(a['count'],t().itemsize*n),(st,1)).copy().view(t).reshape(a['count'],n)
        if a.get('normalized'):q=q.astype(np.float32)/np.iinfo(t).max
        return q
    def img(k):
        if k is None or not pics:return None
        m=j['images'][j['textures'][k['index']]['source']]
        if 'uri' in m:d=np.fromfile(os.path.join(os.path.dirname(f),m['uri']),np.uint8)
        else:v=j['bufferViews'][m['bufferView']];d=np.frombuffer(bufs[0],np.uint8,v['byteLength'],v.get('byteOffset',0))
        a=cv2.imdecode(d,-1)
        if a.dtype==np.uint16:a=(a/257).astype(np.uint8)
        return cv2.cvtColor(a,cv2.COLOR_GRAY2RGBA if a.ndim==2 else cv2.COLOR_BGRA2RGBA if a.shape[2]==4 else cv2.COLOR_BGR2RGBA).astype(np.float32)/255
    P=[]
    def walk(i,M):
        n=j['nodes'][i];M=M@trs(n)
        if 'mesh' in n:
            for p in j['meshes'][n['mesh']]['primitives']:
                A=p['attributes'];x=acc(A['POSITION']).astype(np.float64);N=acc(A['NORMAL']).astype(np.float64);K=np.linalg.inv(M[:3,:3]).T;N=N@K.T;N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9;ix=acc(p['indices']).reshape(-1,3).astype(np.int64) if 'indices' in p else np.arange(len(x)).reshape(-1,3)
                if np.linalg.det(M[:3,:3])<0:ix=ix[:,::-1]
                P.append(dict(name=n.get('name',''),mesh=j['meshes'][n['mesh']].get('name',''),pos=(x@M[:3,:3].T+M[:3,3]).astype(np.float32),nrm=N.astype(np.float32),uv=acc(A['TEXCOORD_0']).astype(np.float32) if 'TEXCOORD_0' in A else np.zeros((len(x),2),np.float32),idx=ix,mat=p.get('material',0)))
        for c in n.get('children',[]):walk(c,M)
    for r in j['scenes'][j.get('scene',0)]['nodes']:walk(r,np.eye(4))
    def mats():
        o=[]
        for m in j['materials']:p=m.get('pbrMetallicRoughness',{});o.append(dict(name=m.get('name'),col=img(p.get('baseColorTexture')),fac=p.get('baseColorFactor',[1,1,1,1]),nrm=img(m.get('normalTexture')),mr=img(p.get('metallicRoughnessTexture')),emi=img(m.get('emissiveTexture')),rf=p.get('roughnessFactor',1),mf=p.get('metallicFactor',1)))
        return o
    return P,mats()
