#!/usr/bin/env python3
"""Photographs the real scanned grass (Poly Haven grass_medium_01/02, dry colour maps) into an atlas of tall dry-season tufts."""
import json,numpy as np,cv2,rt
from trees import load,rgba,fill,RAW,OUT
rng=np.random.default_rng(11)
def variants(src,dry):
    g=json.load(open(f'{RAW}/phm/{src}/{src}.gltf'));o=[]
    for m in range(len(g['meshes'])):
        P,b=load(src,m);p=P[0];h=float(np.ptp(p['pos'][:,1]));o.append((g['nodes'][m]['name'],p,h))
    alpha=b+f'textures/{src}_Alpha.png';A=rgba(b+f'textures/{src}_dry_diff.png',alpha);B=rgba(b+f'textures/{src}_diff_1k.jpg',alpha);return o,A,B
g1,d1,w1=variants('grass_medium_01',1);g2,d2,w2=variants('grass_medium_02',1);d2=d2.copy();d2[...,:3]=np.clip(d2[...,:3]*np.array([1.04,.98,.70]),0,255)
for n,p,h in g1+g2:print(n,round(h,2),len(p['idx']))
tall1=[x for x in g1 if 'tall' in x[0]];mid1=[x for x in g1 if 'mid' in x[0] or 'large' in x[0]]
C=512;COL,ROW=4,2;atC=np.zeros((ROW*C,COL*C,3),np.float32);atA=np.zeros((ROW*C,COL*C),np.float32)
# cell: 1.1 m wide, 1.1 m tall
def cell(i,recipe):
    P,N,U,I,M=[],[],[],[],[];T=[d1,d2,w1,w2];off=0
    for var,tex,n,s0,s1,spread in recipe:
        for _ in range(n):
            nm,p,h=var[rng.integers(len(var))];s=rng.uniform(s0,s1);a=rng.uniform(0,6.28);c,sn=np.cos(a),np.sin(a);q=p['pos']*s;le=rng.normal(0,.1);x=q[:,0]*c-q[:,2]*sn+np.clip(rng.normal(0,spread*.85),-.36,.36);z=q[:,0]*sn+q[:,2]*c+rng.normal(0,.1);y=q[:,1]*rng.uniform(.95,1.25);x=x+le*y;y=y-.02
            P.append(np.stack([(x/1.1+.5)*C*4,(1-(y/1.1))*C*4-8,z*600],1));N.append(p['nrm']);U.append(p['uv']);I.append(p['idx']+off);M.append(np.full(len(p['idx']),tex));off+=len(q)
    o=rt.raster(C*4,C*4,np.concatenate(P),np.concatenate(N),np.concatenate(U),np.concatenate(I),np.concatenate(M),T,90)
    hit=(o[...,3]>0).astype(np.float32);rgb=(o[...,:3]/255)**2.2;z=o[...,7];k=np.clip((z+90)/180,0,1)*hit;yy=1-np.mgrid[0:C*4,0:C*4][0]/(C*4)*1.1;rgb*=(.6+.4*k)[...,None]
    q=lambda a:cv2.resize(a.astype(np.float32),(C,C),interpolation=cv2.INTER_AREA);A=q(hit);c=q(rgb*hit[...,None])/np.maximum(A,1e-5)[...,None];A=np.clip(A*1.35,0,1);xx=np.abs(np.mgrid[0:C,0:C][1]/C*2-1);A*=np.clip((1-xx)*9,0,1);A[0]=0
    x,y=(i%COL)*C,(i//COL)*C;atC[y:y+C,x:x+C]=fill(c,A);atA[y:y+C,x:x+C]=A
G=lambda a,b,n,s:(g2[2:],1,n,a,b,s)
cell(0,[G(1.6,2.5,16,.2),(tall1,0,14,1.8,2.7,.2)]);cell(1,[G(1.8,2.8,18,.22),(tall1,0,10,2.0,3.0,.2)]);cell(2,[G(1.4,2.2,20,.24)]);cell(3,[(tall1,0,26,1.6,2.8,.22),G(1.2,1.9,8,.2)])
cell(4,[G(.9,1.4,24,.26),(mid1,0,6,1.2,1.8,.25)]);cell(5,[(mid1,0,12,1.3,2.1,.24),G(.9,1.5,12,.24)]);cell(6,[(tall1,2,18,1.6,2.4,.2),(mid1,2,8,1.4,2.,.22),G(1.2,1.8,6,.2)]);cell(7,[(mid1,2,14,1.2,2.,.24),(tall1,0,8,1.3,2.,.2)])
rgb=(np.clip(atC,0,1)**(1/2.2)*255+.5).astype(np.uint8);cv2.imwrite(OUT+'/grass.png',cv2.cvtColor(np.dstack([rgb,(atA*255).astype(np.uint8)]),cv2.COLOR_RGBA2BGRA))
al=atA[...,None];bg=np.array([.35,.4,.42]);pv=(np.clip(atC,0,1)**(1/2.2)*al+bg*(1-al))*255;cv2.imwrite('/home/user/scratch/g.jpg',cv2.cvtColor(cv2.resize(pv.astype(np.uint8),(1600,800),interpolation=cv2.INTER_AREA),cv2.COLOR_RGB2BGR))
