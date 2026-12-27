"""Reads a skinned, animated glTF: one mesh in bind space, sampled bone matrices, all materials gathered into one atlas."""
import numpy as np,json,struct,cv2,glb
from trees import RAW
WL=RAW+'/wl/'
def quat(q):
    x,y,z,w=np.moveaxis(q,-1,0);return np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1).reshape(q.shape[:-1]+(3,3))
class File:
    def __init__(s,k):
        b=open(WL+k+'.glb','rb').read();l=struct.unpack('<I',b[12:16])[0];s.j=json.loads(b[20:20+l]);s.b=b[28+l:]
    def acc(s,i):
        a=s.j['accessors'][i];v=s.j['bufferViews'][a['bufferView']];t=glb.CT[a['componentType']];n=glb.NC[a['type']];st=v.get('byteStride') or t().itemsize*n;o=v.get('byteOffset',0)+a.get('byteOffset',0);raw=np.frombuffer(s.b,np.uint8,count=st*(a['count']-1)+t().itemsize*n,offset=o);q=np.lib.stride_tricks.as_strided(raw,(a['count'],t().itemsize*n),(st,1)).copy().view(t).reshape(a['count'],n)
        return q.astype(np.float32)/np.iinfo(t).max if a.get('normalized') else q
    def mesh(s,skip=()):
        J=s.j;o=[]
        for n in J['nodes']:
            if 'mesh' in n and 'skin' in n:
                for p in J['meshes'][n['mesh']]['primitives']:
                    if J['materials'][p['material']]['name'] in skip:continue
                    A=p['attributes'];w=s.acc(A['WEIGHTS_0']).astype(np.float64);o.append(dict(pos=s.acc(A['POSITION']).astype(np.float64),nrm=s.acc(A['NORMAL']).astype(np.float64),uv=s.acc(A['TEXCOORD_0']).astype(np.float64),ji=s.acc(A['JOINTS_0']).astype(int),jw=w/w.sum(1,keepdims=True),idx=s.acc(p['indices']).reshape(-1,3).astype(np.int64),mat=p['material'],skin=n['skin']))
        return o
    def bones(s,fps=30,anim=0,t0=None,t1=None):
        """frames x joints x 3x4, ready to skin; also joint positions in the bind pose, names, parents"""
        J=s.j;N=J['nodes'];sk=J['skins'][0];jt=sk['joints'];ib=s.acc(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1).astype(np.float64);A=J['animations'][anim] if anim is not None else dict(channels=[]);par={c:i for i,n in enumerate(N) for c in n.get('children',[])}
        S=[(c['target']['node'],c['target']['path'],s.acc(A['samplers'][c['sampler']]['input'])[:,0],s.acc(A['samplers'][c['sampler']]['output']),A['samplers'][c['sampler']].get('interpolation')) for c in A['channels'] if c['target']['path']!='weights'];end=max([x[2].max() for x in S]+[.01]);t0=t0 or 0;t1=min(t1 or end,end);n=max(int(round((t1-t0)*fps)),1);T=t0+(t1-t0)*np.arange(n)/n;L={}
        for i,x in enumerate(N):
            if 'matrix' in x:M=np.array(x['matrix'],float).reshape(4,4).T;L[i]=np.tile(M,(n,1,1));continue
            tr,ro,sc=np.tile(x.get('translation',[0,0,0]),(n,1)).astype(float),np.tile(x.get('rotation',[0,0,0,1]),(n,1)).astype(float),np.tile(x.get('scale',[1,1,1]),(n,1)).astype(float)
            for nd,pt,ti,v,ip in S:
                if nd!=i:continue
                if ip=='CUBICSPLINE':v=v.reshape(len(ti),3,-1)[:,1]
                v=v.astype(float)
                if pt=='rotation':
                    v=v.copy()
                    for q in range(1,len(v)):
                        if v[q]@v[q-1]<0:v[q]*=-1
                r=np.stack([np.interp(T,ti,v[:,c]) for c in range(v.shape[1])],1)
                if pt=='rotation':ro=r/np.linalg.norm(r,axis=1,keepdims=True)
                elif pt=='translation':tr=r
                else:sc=r
            M=np.zeros((n,4,4));M[:,3,3]=1;M[:,:3,:3]=quat(ro)*sc[:,None,:];M[:,:3,3]=tr;L[i]=M
        W={}
        def g(i):
            if i not in W:W[i]=g(par[i])@L[i] if i in par else L[i]
            return W[i]
        G=np.stack([g(i)@ib[k] for k,i in enumerate(jt)],1);bind=np.linalg.inv(ib)[:,:3,3];pj=[]
        for i in jt:
            q=par.get(i)
            while q is not None and q not in jt:q=par.get(q)
            pj.append(jt.index(q) if q is not None else -1)
        return G,bind,[N[i].get('name','?') for i in jt],pj
    def img(s,i):
        m=s.j['images'][s.j['textures'][i]['source']];v=s.j['bufferViews'][m['bufferView']];a=cv2.imdecode(np.frombuffer(s.b,np.uint8,v['byteLength'],v.get('byteOffset',0)),1)[...,::-1];return a.astype(np.float32)/255
    def tex(s,i):
        m=s.j['materials'][i];p=m['pbrMetallicRoughness'];f=np.array(p.get('baseColorFactor',[1,1,1,1])[:3],np.float32);f=np.where(f<=.0031308,f*12.92,1.055*f**(1/2.4)-.055).astype(np.float32);c=s.img(p['baseColorTexture']['index'])*f if 'baseColorTexture' in p else np.full((16,16,3),f,np.float32);return c,(s.img(m['normalTexture']['index']) if 'normalTexture' in m else None)
def merge(P,f,place,W,H):
    """place: material -> (x,y,w,h) in the atlas"""
    C=np.zeros((H,W,3),np.float32);N=np.full((H,W,3),(.5,.5,1),np.float32);o=0;m=dict(pos=[],nrm=[],uv=[],idx=[],ji=[],jw=[],mat=[])
    for i,(x,y,w,h) in place.items():
        c,n=f.tex(i);C[y:y+h,x:x+w]=cv2.resize(c,(w,h),interpolation=cv2.INTER_AREA if c.shape[0]>h else cv2.INTER_LINEAR)
        if n is not None:N[y:y+h,x:x+w]=cv2.resize(n,(w,h),interpolation=cv2.INTER_AREA)
    for p in P:
        x,y,w,h=place[p['mat']];u=p['uv'];u=u if u.min()>-.02 and u.max()<1.02 else u%1.000001;m['uv'].append(((np.clip(u,.5/w,1-.5/w)*[w,h]+[x,y])/[W,H]).astype(np.float32));m['idx'].append(p['idx']+o);o+=len(u);m['mat'].append(np.full(len(u),p['mat']))
        for q in('pos','nrm','ji','jw'):m[q].append(p[q])
    return {q:np.ascontiguousarray(np.concatenate(v)) for q,v in m.items()},C,N
def reduce(m,Cs,bind,names,par,cap):
    """fold the bones that hardly matter into their parents until cap remain"""
    n=len(names);par=list(par);w=np.zeros((len(m['pos']),n));np.add.at(w,(np.repeat(np.arange(len(w)),4),m['ji'].ravel()),m['jw'].ravel());live=[True]*n;sz=np.ptp(m['pos'],axis=0).max();A=np.concatenate(list(Cs.values()));A=A[::max(len(A)//40,1)];first=True
    def cost(b,p):
        k=w[:,b]>.01
        if not k.any():return 0
        x=m['pos'][k];D=A[:,b,:3]-A[:,p,:3];d=np.einsum('fij,nj->fni',D[:,:,:3],x[::max(len(x)//60,1)])+D[:,None,:,3];return float((np.linalg.norm(d,axis=2).max(0)*w[k,b][::max(len(x)//60,1)]).max()*np.sqrt(k.sum()))
    cs={b:cost(b,par[b]) if par[b]>=0 else 1e18 for b in range(n)}
    while sum(live)>cap or min(cs.values())<=1e-9:
        b=min(cs,key=cs.get);p=par[b];w[:,p]+=w[:,b];w[:,b]=0;live[b]=False;del cs[b]
        for c in range(n):
            if par[c]==b:par[c]=p;cs[c]=cost(c,p) if c in cs else 0
        if p in cs and par[p]>=0:cs[p]=cost(p,par[p])
        if len(cs)<=1:break
    # a root without weight stays only if several bones hang from it
    keep=[b for b in range(n) if live[b]];mp={b:i for i,b in enumerate(keep)};w=w[:,keep];o=np.argsort(-w,1)[:,:4];ww=np.take_along_axis(w,o,1);ww/=ww.sum(1,keepdims=True)
    return o,ww,{k:c[:,keep] for k,c in Cs.items()},bind[keep],[names[b] for b in keep],[mp.get(par[b],-1) for b in keep]
def place(Cs,m,Rm,sc,off=(0,0,0)):
    """turn, scale: matrices act on mesh positions already turned and scaled"""
    Q=np.eye(4);Q[:3,:3]=Rm*sc;Qi=np.linalg.inv(Q);m['pos']=(m['pos']@Rm.T*sc);m['nrm']=m['nrm']@Rm.T;return {k:(Q@c@Qi) for k,c in Cs.items()}
