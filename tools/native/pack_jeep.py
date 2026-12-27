#!/usr/bin/env python3
"""Jeep: groups body, glass, wheelF, wheelR, steer; per-vertex occlusion and the soft contact shadow under the car."""
import json,numpy as np,cv2,rt,mo,os
from trees import OUT,shoot,RAW
from pack_trees import PUB
P=json.load(open(OUT+'/jeep.json'));A=lambda p:(np.array(p['pos'],np.float32).reshape(-1,3),np.array(p['nrm'],np.float32).reshape(-1,3),np.array(p['uv'],np.float32).reshape(-1,2),np.array(p['idx']).reshape(-1,3))
E=[1,0,0,0,0,1,0,0,0,0,1,0];pos=[];idx=[];o=0
for p in P:
    if 'glass' in p['name']:continue
    a=A(p);pos.append(a[0]);idx.append(a[3]+o);o+=len(a[0])
pos=np.concatenate(pos);idx=np.concatenate(idx);y0=pos[:,1].min();print('lowest',y0)
car=rt.mesh(pos,np.zeros((len(pos),2)),idx,np.zeros(len(idx)),[None]);gy=np.array([[-9,y0,-9],[9,y0,-9],[9,y0,9],[-9,y0,9]],float);gd=rt.mesh(gy,np.zeros((4,2)),np.array([[0,2,1],[0,3,2]]),np.zeros(2),[None]);sc=rt.scene([car,gd],[E,E]);so=rt.scene([car],[E])
G={};piv={}
def add(k,ps,c=(0,0,0)):
    q=[A(p) for p in ps];n=np.cumsum([0]+[len(a[0]) for a in q]);p=np.concatenate([a[0] for a in q]);nn=np.concatenate([a[1] for a in q]);u=np.concatenate([a[2] for a in q]);i=np.concatenate([a[3]+n[j] for j,a in enumerate(q)]);i,p,nn,u=mo.order(i,p,nn,u);nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-9;ao=rt.sky(sc,p+nn*.012,nn,96,2.5);u=u-np.floor(u) if (u.min()<-.01 or u.max()>1.01) else u
    G[k]=dict(pos=(p-np.array(c,np.float32)).astype(np.float32),nrm=np.c_[np.round(nn*127),np.round(np.clip(ao,0,1)*127)].astype(np.int8),uv=np.round(np.clip(u,0,1)*65535).astype(np.uint16),idx=i.astype(np.uint16).reshape(-1));piv[k]=[float(v) for v in c];print(k,len(i),'ao',ao.mean().round(2),'uv',u.min(0),u.max(0))
g=lambda f:[p for p in P if f(p['name'])]
add('body',g(lambda n:n.split('_')[0] in('body','poke') or n[:4] in('axle','susp')));add('glass',g(lambda n:'glass' in n));s=g(lambda n:'steering' in n);add('steer',s,s[0]['piv'])
for k,t in(('wheelF','tireFrontRight'),('wheelR','tireBackRight')):s=g(lambda n:t in n);add(k,s,s[0]['piv'])
W,H=96,160;x,z=np.meshgrid((np.arange(W)+.5)/W*4.8-2.4,(np.arange(H)+.5)/H*8-4);pt=np.stack([x.ravel(),np.full(x.size,y0+.01),z.ravel()],1);a=rt.sky(so,pt,np.tile([0,1.,0],(x.size,1)),400,6.).reshape(H,W);a=a/np.maximum(np.quantile(a,.98),.01);cv2.imwrite(PUB+'/jeep_ao.png',cv2.GaussianBlur((np.clip(a,0,1)*255).astype(np.uint8),(0,0),1.2));print('contact',a.min())
print('bytes',mo.pack(PUB+'/jeep.bin',dict(piv=piv,wheels=[p['piv'] for t in('FrontLeft','FrontRight','BackLeft','BackRight') for p in g(lambda n:'tire'+t in n)],bottom=float(y0)),G))
T={m:cv2.cvtColor(cv2.imread(f'{RAW}/jeep/{m}_BaseColor.png',-1),cv2.COLOR_BGRA2RGBA if cv2.imread(f'{RAW}/jeep/{m}_BaseColor.png',-1).shape[2]==4 else cv2.COLOR_BGR2RGBA) for m in('jeep','tires')};rows=[]
for az,el in((2.6,.25),(.7,.2),(1.57,.05),(3.1,1.2)):
    n0=np.array([np.sin(az),el,np.cos(az)]);n0/=np.linalg.norm(n0);r=np.cross([0,1,0],n0);r/=np.linalg.norm(r);R=np.stack([r,np.cross(n0,r),n0]);o=shoot([(*A(p),T[p['mat']]) for p in P if 'glass' not in p['name']],R,np.array([0,.85,0]),2.3,480,2);sh=np.clip((o[...,4:7]@R)@np.array([.3,.8,-.5]),0,1)*1.2+.6;im=o[...,:3]*sh[...,None];im[o[...,3]==0]=170;rows.append(cv2.resize(im,(480,480),interpolation=cv2.INTER_AREA))
cv2.imwrite('/home/user/scratch/jeep1.jpg',np.vstack([np.hstack(rows[:2]),np.hstack(rows[2:])])[...,::-1].clip(0,255).astype(np.uint8))
