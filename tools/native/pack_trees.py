#!/usr/bin/env python3
"""Simplifies scanned bark, bakes directional self-visibility per vertex, writes public/m/<name>.bin and bark atlases."""
import json,sys,os,numpy as np,cv2,rt,mo
from trees import RAW,OUT,SP,rgba
PUB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../public/m');os.makedirs(PUB,exist_ok=True)
SH={'lantana','thorn','fresh'}
def go(k):
    z=np.load(f'{OUT}/{k}.npz');m=json.loads(str(z['meta']));s=m['scale'];nb=len(m['bark']);bark={0:[],1:[]};shrub=k in SH
    ids=[i for i in range(nb) if f'b{i}_pos' in z];ids.sort(key=lambda i:0 if('trunk' in m['bark'][i]['diff'] or not('branch' in m['bark'][i]['diff'])) else 1)
    for slot,i in enumerate(ids):
        p,n,u,ix=z[f'b{i}_pos'],z[f'b{i}_nrm'],z[f'b{i}_uv'],z[f'b{i}_idx'];u=u.copy()
        if slot==0 and i==ids[0]:print(k,i,os.path.basename(m['bark'][i]['diff']),'uv',u.min(0),u.max(0),len(ix))
        u=u-np.floor(u) if (u.min()<-.01 or u.max()>1.01) else u
        br=slot>0 or shrub
        for lod in(0,1):
            q=ix
            if br:
                for e in(.004,.008,.012,.02,.03,.045,.06):
                    q2=mo.prune(p,ix,e*(2 if lod else 1));
                    if len(q2)<100:break
                    q=q2
                    if len(q)<(30000 if lod==0 else 9000):break
            t=(m['bark0'] if not br else m['twig0'])if lod==0 else (420 if not br else 380)
            if shrub:t=900 if lod==0 else 130
            if lod==1 and len(ix if not br else q)>t*4:q,_=mo.simplify(p,n,u,ix if not br else q,t*4,.2)
            q,e=(q,0.) if len(q)<=t else mo.simplify(p,n,u,q,t,.4 if lod else .15,wn=.05,wu=.1);print('   ',k,'lod',lod,'slot',slot,len(ix),'->',len(q),'err',round(e,4));u2=u.copy();u2[:,1]=np.clip(u2[:,1],.002,.998)*.5+.5*min(slot,1);i2,p2,n2,u3=mo.compact(q,p,n,u2);bark[lod].append((i2,p2,n2,u3))
    def merge(L):
        o=0;I,P,N,U=[],[],[],[]
        for i,p,n,u in L:I.append(i+o);P.append(p);N.append(n);U.append(u);o+=len(p)
        return np.concatenate(I),np.concatenate(P),np.concatenate(N),np.concatenate(U)
    leafT=cv2.cvtColor(cv2.imread(f'{OUT}/{k}_leaf.png',-1),cv2.COLOR_BGRA2RGBA);G={};B0=merge(bark[0]);nl=len(z['l0_pos'])
    pos=np.concatenate([z['l0_pos'],B0[1]])*s;uv=np.concatenate([z['l0_uv'],B0[3]]);idx=np.concatenate([z['l0_idx'],B0[0].astype(np.int64)+nl]);mat=np.r_[np.zeros(len(z['l0_idx'])),np.ones(len(B0[0]))];mid=rt.mesh(pos,uv,idx,mat,[leafT,None]);sc=rt.scene([mid],[[1,0,0,0,0,1,0,0,0,0,1,0]])
    np.savez(f'{OUT}/{k}_col.npz',pos=pos.astype(np.float32),uv=uv.astype(np.float32),idx=idx.astype(np.int32),mat=mat.astype(np.uint8));H=float(m['height']*s);R=0.
    for lod in(0,1):
        for g,(i,p,n,u) in dict(leaf=(z[f'l{lod}_idx'],z[f'l{lod}_pos'],z[f'l{lod}_nrm'],z[f'l{lod}_uv']),bark=merge(bark[lod])).items():
            i,p,n,u=mo.order(i,(p*s).astype(np.float32),n,u);n=n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-9);vis=rt.vissh(sc,p+n*.03,96,40.,.18 if g=='leaf' else .05);R=max(R,float(np.abs(p).max()))
            G[f'{g}{lod}']=dict(pos=p.astype(np.float32),nrm=np.c_[np.round(n*127),np.zeros(len(n))].astype(np.int8),uv=np.round(np.clip(u,0,1)*65535).astype(np.uint16),vis=np.round(np.clip(vis,-1,1)*127).astype(np.int8),idx=i.astype(np.uint16 if len(p)<65536 else np.uint32).reshape(-1));print('  ',g,lod,'tris',len(i),'verts',len(p),'mean vis',vis[:,0].mean().round(2))
    b=mo.pack(f'{PUB}/{k}.bin',dict(height=H,rad=R,impHs=m['imp_hs']*s,impCy=m['imp_cy']*s,shrub=shrub),G);print('  bytes',b)
    if not shrub:
        for c in('diff','nor'):
            im=[cv2.resize(cv2.imread(m['bark'][i][c]),(1024,1024)) for i in ids[:2]];im=im if len(im)>1 else im*2;cv2.imwrite(f'{OUT}/{k}_bark_{c}.png',np.vstack(im))
    else:cv2.imwrite(f'{OUT}/{k}_bark_diff.png',np.vstack([cv2.resize(cv2.imread(m['bark'][ids[0]]['diff']),(1024,1024))]*2))
if __name__=="__main__":
    for k in(sys.argv[1:] or SP):go(k)
