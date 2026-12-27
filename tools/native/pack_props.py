#!/usr/bin/env python3
"""Boulders, fallen logs and sticks: simplify, bake self-visibility, pack."""
import numpy as np,cv2,json,os,rt,mo
from trees import load,RAW,OUT
PUB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../public/m')
def one(name,src,meshes,t0,t1,recenter=False):
    G={};col=[]
    for j,mi in enumerate(meshes):
        P,b=load(src,mi);p=P[0];pos=p['pos'].astype(np.float32).copy();
        if recenter:c=(pos.min(0)+pos.max(0))/2;c[1]=pos[:,1].min();pos-=c
        ix=p['idx'];mid=None
        for lod,t in((0,t0),(1,t1)):
            q,e=mo.simplify(pos,p['nrm'],p['uv'],ix,t,.1 if lod==0 else .3,wn=.1,wu=.2);i,a,n,u=mo.order(q,pos,p['nrm'],p['uv'])
            if mid is None:mid=rt.mesh(a,u,i,np.zeros(len(i)),[None]);sc=rt.scene([mid],[[1,0,0,0,0,1,0,0,0,0,1,0]]);col.append((a,u,i))
            vis=rt.vissh(sc,a+n*.03,96,8.,.02);n=n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-9);G[f'v{j}l{lod}']=dict(pos=a,nrm=np.c_[np.round(n*127),np.zeros(len(n))].astype(np.int8),uv=np.round(np.mod(u,1.00001)*65535).astype(np.uint16),vis=np.round(np.clip(vis,-1,1)*127).astype(np.int8),idx=i.astype(np.uint16).reshape(-1));print(name,j,lod,len(ix),'->',len(i),'err',round(e,4),'size',np.ptp(a,axis=0).round(2))
    np.savez(f'{OUT}/{name}_col.npz',**{f'{k}{j}':v for j,c in enumerate(col) for k,v in zip('pui',c)});mo.pack(f'{PUB}/{name}.bin',{},G)
    for c in('diff','nor_gl'):
        f=[x for x in os.listdir(f'{RAW}/phm/{src}/textures') if c in x and '1k' in x][0];cv2.imwrite(f"{OUT}/{name}_{c[:4].strip('_')}.png",cv2.imread(f'{RAW}/phm/{src}/textures/{f}'))
one('rockA','namaqualand_boulder_02',[0],2600,420);one('rockB','namaqualand_boulder_04',[0],2200,360);one('log','dead_tree_trunk_02',[0],1800,300);one('stick','dry_branches_medium_01',[0,1,2],320,90,True)
