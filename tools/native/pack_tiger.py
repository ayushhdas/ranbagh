#!/usr/bin/env python3
"""Grounds every tiger movement, measures its ground speed, bakes per-vertex occlusion, writes public/m/tiger.bin (mesh + 30 fps bone matrices)."""
import json,struct,sys,os,numpy as np,cv2,rt,mo
from trees import OUT,shoot,basis
from pack_trees import PUB
S=.0102;d=json.load(open(OUT+'/tiger.json'));m=d['m'];P=np.array(m['pos'],np.float32).reshape(-1,3);N=np.array(m['nrm'],np.float32).reshape(-1,3);U=np.array(m['uv'],np.float32).reshape(-1,2);I=np.array(m['idx']).reshape(-1,3);ji=np.array(m['ji']).reshape(-1,4);jw=np.array(m['jw']).reshape(-1,4);bind=np.array(m['bind']);names=m['names']
I,P,N,U,ji,jw=mo.order(I,P,N,U,ji.astype(np.float32),jw.astype(np.float32));ji=ji.astype(int)
def mats(f):return np.array(f,np.float64).reshape(-1,4,4).transpose(0,2,1)
def skin(B,n=False):
    M=(B[ji]*jw[...,None,None]).sum(1);p=np.einsum('nij,nj->ni',M,np.c_[P,np.ones(len(P))])[:,:3]
    if not n:return p
    q=np.einsum('nij,nj->ni',M[:,:3,:3],N);return p,q/np.linalg.norm(q,axis=1,keepdims=True)
C={k:np.stack([mats(f) for f in c['frames']]) for k,c in d['C'].items()}
def ip(n):return names.index(n)
feet=[ip(f'Bip01_{s}_{b}') for s in'LR' for b in('Finger0','Toe0')];paw=[np.where((ji==f)*(jw>.5))[0] for f in feet];print('paw verts',[len(p) for p in paw])
def shift(a,dy,dx=0,dz=0):a[:,:,1,3]+=dy[:,None];a[:,:,0,3]+=dx;a[:,:,2,3]+=dz
info={};hip=ip('Bip01_Pelvis')
hp=lambda B:B[hip,:3,:3]@bind[hip]+B[hip,:3,3]
for k in C:
    a=C[k];mn=np.array([skin(B)[:,1].min() for B in a])
    if k in('walk','run'):shift(a,np.full(len(a),-np.percentile(mn,45)))
    else:
        import scipy.ndimage as sn;shift(a,-sn.gaussian_filter1d(mn,2.,mode='nearest')-1.)
    h=np.array([hp(B) for B in a]);
    if k in('walk','run'):shift(a,np.zeros(len(a)),0,-(h[:,2]-0)[:,None] if False else -h[:,2].mean())
    if k in('walk','run'):
        v=[]
        for q in paw:
            z=np.array([skin(B)[q].mean(0) for B in a]);dt=1/30.;vz=np.gradient(np.r_[z[-1:,2],z[:,2],z[:1,2]])[1:-1]/dt;low=z[:,1]<np.percentile(z[:,1],45);v.append(-np.median(vz[low]))
        info[k]=float(np.mean(v)*S);print(k,'foot speeds m/s',np.round(np.array(v)*S,2))
    print(k,'hip',np.round(h[0]*S,2),np.round(h[-1]*S,2))
# rise: put its end over the walk origin; lying clip aligned to its first frame
r=C.pop('idle2');e=hp(r[-1]);shift(r,np.zeros(len(r)),-e[0],-e[2]);s0=hp(r[0]);q=C['rest'];h=hp(q[0]);shift(q,np.zeros(len(q)),s0[0]-h[0],s0[2]-h[2]);C['rise']=r
# standing: last frame of the rise with slow breathing, weight shift and tail sway
def rot(ax,a):
    c,s=np.cos(a),np.sin(a);x,y,z=ax;K=np.array([[0,-z,y],[z,0,-x],[-y,x,0]]);return np.eye(3)*c+np.outer(ax,ax)*(1-c)+K*s
par=m['parents'];kids={i:[j for j in range(len(par)) if (lambda j:any(i==x for x in chain(j)))(j)] for i in()}
def chain(j):
    o=[]
    while j>=0:o.append(j);j=par[j]
    return o
def bend(B,b,R):
    piv=B[b,:3,:3]@bind[b]+B[b,:3,3];T=np.eye(4);T[:3,:3]=R;T[:3,3]=piv-R@piv
    for j in range(len(par)):
        if b in chain(j):B[j]=T@B[j]
n=120;st=[]
for f in range(n):
    B=r[-1].copy();w=2*np.pi*f/n
    bend(B,ip('Bip01_Neck'),rot((0,1,0),.10*np.sin(w))@rot((1,0,0),.05*np.sin(w*2+1)+.06));bend(B,ip('Bip01_Head'),rot((0,1,0),.12*np.sin(w+.5)))
    for k,t in enumerate(('Bip01_Tail','Bip01_Tail1','Bip01_Tail2','Bip01_Tail3')):bend(B,ip(t),rot((0,0,1),(.05+.09*k)*np.sin(w*2-k*.8))@rot((1,0,0),-.05*k))
    st.append(B)
C['stand']=np.stack(st)
# occlusion from the standing pose
p,nn=skin(r[-1],True);mid=rt.mesh(p*S,U,I,np.zeros(len(I)),[None]);gy=np.array([[-3,0,-3],[3,0,-3],[3,0,3],[-3,0,3]],float);g=rt.mesh(gy,np.zeros((4,2)),np.array([[0,2,1],[0,3,2]]),np.zeros(2),[None]);E=[1,0,0,0,0,1,0,0,0,0,1,0];sc=rt.scene([mid,g],[E,E]);ao=rt.sky(sc,p*S+nn*.012,nn,128,1.2);print('ao',ao.min(),ao.mean())
G=dict(m=dict(pos=(P*S).astype(np.float32),nrm=np.c_[np.round(N*127),np.round(np.clip(ao,0,1)*127)].astype(np.int8),uv=np.round(np.clip(U,0,1)*65535).astype(np.uint16),ji=ji.astype(np.uint8),jw=np.round(jw*255).astype(np.uint8),idx=I.astype(np.uint16).reshape(-1)))
for k,a in C.items():
    a=a.copy();a[:,:,:3,3]*=S;G['c_'+k]=dict(b=a[:,:,:3].astype(np.float32).reshape(-1))
print('bytes',mo.pack(PUB+'/tiger.bin',dict(names=names,parents=par,bind=(bind*S).round(4).tolist(),fps=30,speed=info,clips={k:len(a) for k,a in C.items()}),G))
T=cv2.cvtColor(cv2.imread(OUT+'/tiger_map.png'),cv2.COLOR_BGR2RGBA);print('map',T.shape)
import trees
rows=[]
for az in(1.45,.7):
    row=[]
    for k,f in(('stand',0),('walk',0),('walk',9),('walk',18),('walk',27),('rest',40),('rise',50),('run',4)):
        p,nn=skin(C[k][f],True);n0=np.array([np.sin(az),.12,np.cos(az)]);R=np.stack(basis(n0,np.array([0,1.,0])));o=shoot([(p*S,nn,U,I,T)],R,np.array([0,.6,.4]),1.35,330,2);sh=np.clip((o[...,4:7]@R)@np.array([.3,.8,.5]),0,1)*.7+.4;im=o[...,:3]*sh[...,None];im[o[...,3]==0]=150;row.append(cv2.resize(im,(330,330),interpolation=cv2.INTER_AREA))
    rows.append(np.hstack(row))
v=np.vstack(rows);cv2.imwrite('/home/user/scratch/tg.jpg',np.vstack([v[:,:1320],v[:,1320:]])[...,::-1].clip(0,255))
