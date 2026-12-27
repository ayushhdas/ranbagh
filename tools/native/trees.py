#!/usr/bin/env python3
"""Turns multi-million-triangle photo-scanned trees and shrubs into game trees.
Leaves are grouped into clusters; representative clusters are photographed (rasterised) from the real scan into an atlas, and each cluster becomes a few
curved cards. Writes work/<name>.npz + PNG atlases; build_models.mjs simplifies the bark and packs the result."""
import json,os,sys,numpy as np,cv2
import rt
from scipy.cluster.vq import kmeans2
from scipy.spatial import cKDTree
RAW=os.environ.get('RAW','/var/tmp/r');OUT=RAW+'/work';os.makedirs(OUT,exist_ok=True)
def load_glb(k):
    """bamboo clump from a binary file: three leaf sheets side by side in one picture, stems, and thin branches that only appear in the leaf photographs"""
    from glb import read
    P,M=read(f'{RAW}/wl/{k}.glb');b=f'{RAW}/phm/{k}/';os.makedirs(b+'textures',exist_ok=True);w=lambda n,a:cv2.imwrite(b+'textures/'+n,(a[...,::-1]*255+.5).astype(np.uint8));leaf=[i for i,m in enumerate(M) if 'Leaf' in m['name']];A=np.hstack([M[i]['col'] for i in leaf]);L=dict(pos=[],nrm=[],uv=[],idx=[]);o=0;R=[]
    if not os.path.exists(b+f'textures/{k}_leaf_alpha.png'):w(f'{k}_leaf_diff_1k.jpg',A[...,:3]);cv2.imwrite(b+f'textures/{k}_leaf_alpha.png',(A[...,3]*255).astype(np.uint8))
    for p in P:
        if p['mat'] in leaf:
            u=p['uv'].copy();u[:,0]=(np.clip(u[:,0],.002,.998)+leaf.index(p['mat']))/len(leaf);[L[q].append(v) for q,v in(('pos',p['pos']),('nrm',p['nrm']),('uv',u),('idx',p['idx'].astype(np.int32)+o))];o+=len(u);continue
        m=M[p['mat']];t=p['uv'][p['idx']];t=np.clip(t-np.floor(t.min(1)+1e-4)[:,None],0,1).reshape(-1,2).astype(np.float32);i=p['idx'].reshape(-1);nm='twig' if 'Branch' in m['name'] else 'bark';w(f'{k}_{nm}_diff_1k.jpg',m['col'][...,:3]);w(f'{k}_{nm}_nor.jpg',m['nrm'][...,:3]);kk=np.c_[np.round(p['pos'][i]*2e4),np.round(t*4e3)].astype(np.int64);_,fi,iv=np.unique(kk,axis=0,return_index=True,return_inverse=True);R.append(dict(name=k if nm=='bark' else 'twig',pos=p['pos'][i][fi],nrm=p['nrm'][i][fi],uv=t[fi],idx=iv.reshape(-1,3).astype(np.int32),mat={},diff=b+f'textures/{k}_{nm}_diff_1k.jpg',nor=b+f'textures/{k}_{nm}_nor.jpg'))
    return [dict(name='leaf',mat={},diff=b+f'textures/{k}_leaf_diff_1k.jpg',nor=None,**{q:np.concatenate(v) for q,v in L.items()})]+R,b
def load(k,mesh=0):
    if os.path.exists(f'{RAW}/wl/{k}.glb'):return load_glb(k)
    b=f'{RAW}/phm/{k}/';g=json.load(open(b+k+'.gltf'));buf=np.memmap(b+g['buffers'][0]['uri'],np.uint8,'r');T={5126:np.float32,5125:np.uint32,5123:np.uint16,5121:np.uint8};N={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
    def acc(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];o=v.get('byteOffset',0)+a.get('byteOffset',0);n=N[a['type']];t=T[a['componentType']];st=v.get('byteStride');s=np.dtype(t).itemsize*n
        if st and st!=s:return np.lib.stride_tricks.as_strided(buf[o:o+st*a['count']].view(t) if False else np.frombuffer(buf,t,offset=o,count=1),(1,)) 
        r=np.frombuffer(buf,t,count=a['count']*n,offset=o);return r.reshape(-1,n) if n>1 else r
    P=[]
    for p in g['meshes'][mesh]['primitives']:
        m=g['materials'][p['material']];P.append(dict(name=m['name'],pos=acc(p['attributes']['POSITION']),nrm=acc(p['attributes']['NORMAL']),uv=acc(p['attributes']['TEXCOORD_0']),idx=acc(p['indices']).reshape(-1,3).astype(np.int32),mat=m))
    img=lambda i:b+g['images'][g['textures'][i]['source']]['uri']
    for p in P:
        d=p['mat']['pbrMetallicRoughness'].get('baseColorTexture');p['diff']=img(d['index']) if d else None;n=p['mat'].get('normalTexture');p['nor']=img(n['index']) if n else None
    return P,b
def rgba(diff,alpha=None):
    c=cv2.cvtColor(cv2.imread(diff),cv2.COLOR_BGR2RGB);a=np.full(c.shape[:2],255,np.uint8)
    if alpha and os.path.exists(alpha):
        a=cv2.imread(alpha,cv2.IMREAD_UNCHANGED);a=a if a.ndim==2 else a[...,0];a=(a/257).astype(np.uint8) if a.dtype==np.uint16 else a
        if a.shape!=c.shape[:2]:a=cv2.resize(a,(c.shape[1],c.shape[0]),interpolation=cv2.INTER_AREA)
    return np.dstack([c,a])
def fill(rgb,a):
    """push-pull: spread leaf colour into transparent texels so mips never bleed a halo"""
    c=rgb*a[...,None];w=a.astype(np.float32);P=[(c,w)]
    while min(P[-1][1].shape)>2:P.append((cv2.resize(P[-1][0],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA),cv2.resize(P[-1][1],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)))
    o=P[-1][0]/np.maximum(P[-1][1],1e-5)[...,None]
    for c,w in P[-2::-1]:
        o=cv2.resize(o,(c.shape[1],c.shape[0]),interpolation=cv2.INTER_LINEAR);k=np.minimum(w*4,1)[...,None];o=o*(1-k)+c/np.maximum(w,1e-5)[...,None]*k
    return o
def down(o,s,ao=(0.6,1.)):
    H,W=o.shape[0]//s,o.shape[1]//s;hit=o[...,3]>0;z=o[...,7];rgb=(o[...,:3]/255.)**2.2
    if hit.any():
        lo,hi=np.percentile(z[hit],[3,97]);k=np.clip((z-lo)/(hi-lo+1e-6),0,1);rgb*=(ao[0]+(ao[1]-ao[0])*k)[...,None]
    h=hit.astype(np.float32);q=lambda a:cv2.resize(a,(W,H),interpolation=cv2.INTER_AREA);A=q(h);c=q((rgb*h[...,None]).astype(np.float32))/np.maximum(A,1e-5)[...,None];n=q(o[...,4:7]*h[...,None]);n/=np.linalg.norm(n,axis=2,keepdims=True)+1e-6;return c,A,n
def basis(n,up):
    n=n/np.linalg.norm(n);r=np.cross(up,n);r/=np.linalg.norm(r)+1e-9;return r,np.cross(n,r),n
def shoot(parts,R,c,hs,N,ss,flip=False):
    """orthographic photograph of parts [(pos,nrm,uv,idx,tex)] looking along -n; R rows = right, up, toward viewer"""
    o=None
    for p,n,u,ix,t in parts:
        for a in range(0,len(ix),500000):
            uq,inv=np.unique(ix[a:a+500000],return_inverse=True);q=(p[uq]-c.astype(np.float32))@R.T.astype(np.float32);s=N*ss/2/hs;q=np.stack([q[:,0]*s+N*ss/2,N*ss/2-q[:,1]*s,q[:,2]],1).astype(np.float32);i=inv.reshape(-1,3).astype(np.int32)
            o=rt.raster(N*ss,N*ss,q,(n[uq]@R.T).astype(np.float32),u[uq],i,np.zeros(len(i),np.uint8),[t],into=o)
    rt._keep.clear();return o
def build(name,src,scale,K0,K1,mesh=0,cell=512,imp=512,bark0=2600,twig0=3200,tint=(1,1,1),reps=(10,6),seed=1):
    rng=np.random.default_rng(seed);Pr,b=load(src,mesh);leaf=[p for p in Pr if 'lea' in p['name']] or [Pr[0]];leaf=leaf[0];rest=[p for p in Pr if p is not leaf];key=os.path.basename(leaf['diff']).replace('_diff_1k.jpg','').replace(src,'').strip('_')
    A=[b+f'textures/{src}_{x}.png' for x in([key+'_alpha'] if key else [])+['leaves_alpha','Alpha','alpha']];A=[a for a in A if os.path.exists(a)][0];LT=rgba(leaf['diff'],A);LT[...,:3]=np.clip(LT[...,:3]*np.array(tint),0,255);print(name,'alpha',os.path.basename(A),'leaf tris',len(leaf['idx']),flush=True)
    pos=leaf['pos'].astype(np.float32);lab=rt.components(leaf['idx'],len(pos));u,inv,cnt=np.unique(lab,return_inverse=True,return_counts=True);cen=np.stack([np.bincount(inv,pos[:,i])/cnt for i in range(3)],1);tl=inv[leaf['idx'][:,0]];print('  leaves',len(u),flush=True)
    lo,hi=np.percentile(cen,[1,99],axis=0);crown=(lo+hi)/2;root=np.array([crown[0],lo[1]-.15*(hi[1]-lo[1]),crown[2]]);ext=(hi-lo)/2
    def clus(K):
        s=cen if len(cen)<30000 else cen[rng.choice(len(cen),30000,False)];c,_=kmeans2(s,K,minit='++',seed=seed,iter=12);d,l=cKDTree(c).query(cen);ks=[k for k in range(K) if (l==k).sum()>max(3,.12*len(cen)/K)];return c,l,ks
    C0,L0,k0=clus(K0);twigs=[];lc=cen[tl].astype(np.float32)
    for p in rest:
        t=rgba(p['diff'],A if 'twig' in p['name'] else None);cc=p['pos'][p['idx']].mean(1);LL=rt.components(p['idx'],len(p['pos']))[p['idx'][:,0]];ul,li,ln=np.unique(LL,return_inverse=True,return_counts=True);mn=np.full((len(ul),3),1e9);mx=-mn
        for i in range(3):np.minimum.at(mn[:,i],li,cc[:,i]);np.maximum.at(mx[:,i],li,cc[:,i])
        big='trunk' in p['name'] or p['name']==src;thin=(np.linalg.norm(mx-mn,axis=1)[li]<.42*np.max(ext))&(not big or 'twig' in p['name']);twigs.append((p,t,np.where(thin[:,None],cc,1e6)));print('  ',p['name'],'components',len(ul),'thin tris',int(thin.sum()),'of',len(cc))
    info={}
    for k in k0:
        q=cen[L0==k];c=q.mean(0);r=np.percentile(np.linalg.norm(q-c,axis=1),92)+.02*np.max(ext);g=c-root;g[1]*=.8;g/=np.linalg.norm(g);info[k]=(c,r,g)
    med=np.median([(L0==k).sum() for k in k0]);good=sorted(k0,key=lambda k:-(L0==k).sum())[:max(sum(reps),int(len(k0)*.6))];pick=rng.choice(good,sum(reps),replace=len(good)<sum(reps));G=int(np.ceil(np.sqrt(sum(reps))));atlC=np.zeros((G*cell,G*cell,3),np.float32);atlA=np.zeros((G*cell,G*cell),np.float32);PAD=1.2
    for i,k in enumerate(pick):
        c,r,g=info[k];side=i<reps[0];up=np.array([0,1,0.]) if abs(g[1])<.95 else np.array([1,0,0.])
        if side:
            pr=np.cross(g,up);pr/=np.linalg.norm(pr);a=rng.uniform(-.5,.5);n=np.cross(pr,g);n=n*np.cos(a)+pr*np.sin(a);R=np.stack([np.cross(g,n),g,n])
        else:R=np.stack(basis(g,up))
        ps=[(pos,leaf['nrm'],leaf['uv'],leaf['idx'][((lc-c)**2).sum(1)<(r*(1.12 if side else 1.05))**2],LT)]+[(p['pos'],p['nrm'],p['uv'],p['idx'][(((cc-c)**2).sum(1)<(r*1.0)**2)],t) for p,t,cc in twigs]
        o=shoot(ps,R,c,r*PAD,cell,3);col,al,_=down(o,3,(.45,1.05));al=np.clip(al*1.15,0,1);yy,xx=np.mgrid[0:cell,0:cell]/cell*2-1;edge=np.clip((1-np.maximum(abs(xx),abs(yy)))*20,0,1);x,y=(i%G)*cell,(i//G)*cell;atlC[y:y+cell,x:x+cell]=fill(col.astype(np.float32),al*edge);atlA[y:y+cell,x:x+cell]=al*edge
    srgb=lambda c:(np.clip(c,0,1)**(1/2.2)*255+.5).astype(np.uint8);cv2.imwrite(f'{OUT}/{name}_leaf.png',cv2.cvtColor(np.dstack([srgb(atlC),(atlA*255).astype(np.uint8)]),cv2.COLOR_RGBA2BGRA));print('  atlas done',flush=True)
    def cards(c,r,g,side_n,front,sub):
        V,N,UV,I=[],[],[],[]
        def quad(R,off,rep,dish,sz):
            m=sub+1;x0,y0=(rep%G)/G,(rep//G)/G;bs=len(V)
            for j in range(m):
                for i in range(m):
                    a,b2=i/sub*2-1,j/sub*2-1;p=c+off+(R[0]*a+R[1]*b2)*sz+R[2]*(dish*sz*(.5-(a*a+b2*b2)*.5));V.append(p);q=(p-crown)/ext;q[1]=q[1]*.8+.35;q/=np.linalg.norm(q)+1e-6;n=q*.75+R[2]*(.25 if R[2]@q>0 else -.25)+R[1]*.1;N.append(n/np.linalg.norm(n));UV.append(((x0+(a*.5+.5)/G),(y0+(.5-b2*.5)/G)))
            for j in range(sub):
                for i in range(sub):
                    k=bs+j*m+i;I.extend([(k,k+1,k+m),(k+1,k+m+1,k+m)])
        sz=r*PAD;up=np.array([0,1,0.]) if abs(g[1])<.95 else np.array([1,0,0.]);pr=np.cross(g,up);pr/=np.linalg.norm(pr);nn=np.cross(pr,g);a0=rng.uniform(0,np.pi)
        for s in range(side_n):
            a=a0+s*np.pi/side_n+rng.uniform(-.2,.2);n=nn*np.cos(a)+pr*np.sin(a);R=np.stack([np.cross(g,n),g,n]);quad(R,0,rng.integers(reps[0]),rng.uniform(.12,.3),sz)
        if front:
            R=np.stack(basis(g,up));t=rng.uniform(0,6.28);R=np.stack([R[0]*np.cos(t)+R[1]*np.sin(t),R[1]*np.cos(t)-R[0]*np.sin(t),R[2]]);quad(R,g*r*.25,reps[0]+rng.integers(reps[1]),.35,sz*.95)
        return np.array(V),np.array(N),np.array(UV),np.array(I)
    def lod(K,side_n,sub,c=None):
        C,L,ks=(C0,L0,k0) if c is None else c;Vs,Ns,Us,Is,o=[],[],[],[],0
        for k in ks:
            q=cen[L==k];cc=q.mean(0);r=np.percentile(np.linalg.norm(q-cc,axis=1),92)+.02*np.max(ext);g=cc-root;g[1]*=.8;g/=np.linalg.norm(g);v,n,uv,i=cards(cc,r,g,side_n,True,sub);Vs.append(v);Ns.append(n);Us.append(uv);Is.append(i+o);o+=len(v)
        return [np.concatenate(x) for x in(Vs,Ns,Us,Is)]
    l0=lod(K0,2,2);l1=lod(K1,2,1,clus(K1));print('  cards tris',len(l0[3]),len(l1[3]),flush=True)
    # impostor: 8 azimuths, full-resolution scan
    allp=np.concatenate([p['pos'][::7] for p in Pr]);y1=np.percentile(allp[:,1],99.95);y0=0.;rad=np.percentile(np.hypot(allp[:,0],allp[:,2]),99.95);hs=max((y1-y0)/2,rad)*1.03;cy=(y0+y1)/2;IC=np.zeros((2*imp,4*imp,3),np.float32);IA=np.zeros((2*imp,4*imp),np.float32);IN=np.zeros((2*imp,4*imp,3),np.float32)
    for v in range(8):
        a=v*np.pi/4;n=np.array([np.sin(a),0.06,np.cos(a)]);R=np.stack(basis(n,np.array([0,1.,0])));ps=[(p['pos'],p['nrm'],p['uv'],p['idx'],LT if p is leaf else t) for p,t in[(leaf,None)]+[(p,t) for p,t,_ in twigs]];o=shoot(ps,R,np.array([0,cy,0]),hs,imp,2);col,al,nn=down(o,2,(.5,1.05));al=np.clip(al*1.25,0,1);x,y=(v%4)*imp,(v//4)*imp;al[0]=al[-1]=0;al[:,0]=al[:,-1]=0;IC[y:y+imp,x:x+imp]=fill(col.astype(np.float32),al);IA[y:y+imp,x:x+imp]=al
        yy,xx=np.mgrid[0:imp,0:imp];px=((xx+.5)/imp*2-1)*hs;py=cy+(1-(yy+.5)/imp*2)*hs;W=px[...,None]*R[0]+(py-cy)[...,None]*R[1]+R[2]*(o[::2,::2,7:8].clip(-hs,hs)*(al[...,None]>.02));q=(W+np.array([0,cy,0])-crown)/ext;q[...,1]=q[...,1]*.8+.3;q/=np.linalg.norm(q,axis=2,keepdims=True)+1e-6;nw=nn@R;m=q*.65+nw*.35;m/=np.linalg.norm(m,axis=2,keepdims=True)+1e-6;IN[y:y+imp,x:x+imp]=fill((m@R.T).astype(np.float32),(al>.3).astype(np.float32))
    cv2.imwrite(f'{OUT}/{name}_imp.png',cv2.cvtColor(np.dstack([srgb(IC),(IA*255).astype(np.uint8)]),cv2.COLOR_RGBA2BGRA));cv2.imwrite(f'{OUT}/{name}_impn.png',cv2.cvtColor(((IN*.5+.5)*255).clip(0,255).astype(np.uint8),cv2.COLOR_RGB2BGR))
    d=dict(l0_pos=l0[0],l0_nrm=l0[1],l0_uv=l0[2],l0_idx=l0[3],l1_pos=l1[0],l1_nrm=l1[1],l1_uv=l1[2],l1_idx=l1[3],meta=json.dumps(dict(scale=scale,imp_hs=float(hs),imp_cy=float(cy),crown=crown.tolist(),ext=ext.tolist(),height=float(y1),bark=[dict(diff=p['diff'],nor=p['nor']) for p,_,_ in twigs],bark0=bark0,twig0=twig0)))
    for i,(p,_,_) in enumerate(twigs):
        ix=p['idx']
        if 'twig' in p['name']:continue
        d[f'b{i}_pos'],d[f'b{i}_nrm'],d[f'b{i}_uv'],d[f'b{i}_idx']=p['pos'],p['nrm'],p['uv'],ix
    np.savez(f'{OUT}/{name}.npz',**d);print('  done',name,flush=True)
SP=dict(bamboo=dict(src='bamboo2',scale=3.9,K0=150,K1=46,seed=8,tint=(1.0,.94,.80)),mahua=dict(src='island_tree_01',scale=2.5,K0=230,K1=62),mango=dict(src='island_tree_02',scale=3.0,K0=200,K1=56,seed=2),sal=dict(src='tree_small_02',scale=3.4,K0=170,K1=56,seed=3,tint=(1.14,1.0,.68)),raintree=dict(src='jacaranda_tree',scale=1.,K0=420,K1=110,seed=4),
 lantana=dict(src='searsia_lucida',mesh=0,scale=1.15,K0=60,K1=16,seed=5,imp=256),thorn=dict(src='searsia_burchellii',mesh=1,scale=1.0,K0=70,K1=18,seed=6,imp=256),fresh=dict(src='didelta_spinosa',mesh=1,scale=1.0,K0=50,K1=14,seed=7,imp=256))
if __name__=='__main__':
    for k in (sys.argv[1:] or SP):build(k,**SP[k])
