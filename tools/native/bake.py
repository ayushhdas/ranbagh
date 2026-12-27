#!/usr/bin/env python3
"""Ray-traces the lighting of the whole test valley: sun visibility with real penumbrae, height of the first occluder along each sun ray, sky visibility."""
import numpy as np,json,cv2,time,os,sys,rt
from trees import RAW,OUT
from world import PUB,SUN,S,H,N,STEP
t0=time.time();W=json.load(open(PUB+'/world.json'));w=np.load(OUT+'/world.npz');h=w['h'];mid=[];M=[]
def inst(m,x,y,z,s,a):
    c,n=np.cos(a),np.sin(a);mid.append(m);M.append([c*s,0,n*s,x,0,s,0,y,-n*s,0,c*s,z])
for sp in('sal','mahua','mango','raintree','bamboo','lantana','thorn'):
    q=np.load(f'{OUT}/{sp}_col.npz');T=cv2.cvtColor(cv2.imread(f'{OUT}/{sp}_leaf.png',-1),cv2.COLOR_BGRA2RGBA);T=cv2.resize(T,(1024,1024),interpolation=cv2.INTER_AREA);m=rt.mesh(q['pos'],q['uv'],q['idx'],q['mat'],[T,None])
    for a in (W['trees'].get(sp) or W['shrubs'][sp]):inst(m,*a)
for nm,L in(('rockA',[r[1:] for r in W['rocks'] if r[0]==0]),('rockB',[r[1:] for r in W['rocks'] if r[0]==1]),('log',[r[1:] for r in W['logs']])):
    q=np.load(f'{OUT}/{nm}_col.npz');m=rt.mesh(q['p0'],q['u0'],q['i0'],np.zeros(len(q['i0'])),[None])
    for a in L:inst(m,*a)
# the camp is already in world space
for k in('big','props','tent3'):q=np.load(f'{OUT}/camp_{k}_col.npz');inst(rt.mesh(q['p0'],q['u0'],q['i0'],np.zeros(len(q['i0'])),[None]),0,0,0,1,0)
for k in('temple','shrine','shrine2','tower','machan','bridge','village','hideout'):q=np.load(f'{OUT}/site_{k}_col.npz');inst(rt.mesh(q['p0'],q['u0'],q['i0'],np.zeros(len(q['i0'])),[None]),0,0,0,1,0)
# far trees as LOD-free casters only near the border; terrain itself
g=h[::4,::4]-.25;n=len(g);xs=np.linspace(-H,H,n);X,Z=np.meshgrid(xs,xs);P=np.stack([X,g,Z],2).reshape(-1,3);i=np.arange(n*n).reshape(n,n);I=np.concatenate([np.stack([i[:-1,:-1],i[1:,:-1],i[:-1,1:]],2).reshape(-1,3),np.stack([i[:-1,1:],i[1:,:-1],i[1:,1:]],2).reshape(-1,3)]);inst(rt.mesh(P,np.zeros((len(P),2)),I,np.zeros(len(I)),[None]),0,0,0,1,0)
sc=rt.scene(mid,M);print('scene',len(mid),round(time.time()-t0,1),flush=True)
R=int(sys.argv[1]) if len(sys.argv)>1 else 4096;SS=16;c=(np.arange(R)+.5)/R*S-H;gy=np.gradient(h,STEP);nx,nz=-gy[1],-gy[0]
sm=lambda a,x,z:cv2.remap(a.astype(np.float32),((x+H)/STEP).astype(np.float32),((z+H)/STEP).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
u=np.cross(SUN,[0,1,0]);u/=np.linalg.norm(u);v=np.cross(u,SUN);rng=np.random.default_rng(1);out=np.zeros((R,R,3),np.float32);DISC=np.radians(.55)
for r0 in range(0,R,128):
    x,z=np.meshgrid(c,c[r0:r0+128]);sh=x.shape;x=x.ravel();z=z.ravel();y=sm(h,x.reshape(sh),z.reshape(sh)).ravel()
    o=np.stack([x,y,z],1);vis=np.zeros(len(x),np.float32)
    for k in range(SS):
        a=(k+rng.random(len(x)))*2.39996;q=np.sqrt((k+rng.random(len(x)))/SS)*DISC;d=SUN+u*(q*np.cos(a))[:,None]+v*(q*np.sin(a))[:,None];j=(rng.random((len(x),2))-.5)*S/R;oo=o+np.stack([j[:,0],np.zeros(len(x)),j[:,1]],1);vis+=rt.trace(sc,oo+d*.35,d,90.)
    vis/=SS;T=90.;top=o+SUN*T;t=rt.trace(sc,top,np.tile(-SUN,(len(x),1)),T-.3,True);hh=np.maximum((T-t)*SUN[1],0)*(t<T-.31)
    out[r0:r0+128,:,0]=vis.reshape(sh);out[r0:r0+128,:,1]=(hh/32).reshape(sh)
    if r0%1024==0:print(r0,round(time.time()-t0,1),flush=True)
Q=2048;c2=(np.arange(Q)+.5)/Q*S-H;x,z=np.meshgrid(c2,c2);y=sm(h,x,z);nn=np.stack([sm(nx,x,z),np.ones((Q,Q)),sm(nz,x,z)],2);nn/=np.linalg.norm(nn,axis=2,keepdims=True);sk=rt.sky(sc,np.stack([x,y+.12,z],2).reshape(-1,3),nn.reshape(-1,3),40,45.).reshape(Q,Q);print('sky',round(time.time()-t0,1))
sk=cv2.GaussianBlur(sk,(0,0),1.);out[...,2]=cv2.resize(sk,(R,R),interpolation=cv2.INTER_LINEAR);np.save(OUT+'/light.npy',out)
cv2.imwrite(OUT+'/light.png',cv2.cvtColor((np.clip(out,0,1)*255+.5).astype(np.uint8),cv2.COLOR_RGB2BGR));p=(np.clip(out[...,0]*.8+out[...,2]*.25,0,1)*255).astype(np.uint8);cv2.imwrite('/home/user/scratch/light.jpg',cv2.resize(p,(1400,1400),interpolation=cv2.INTER_AREA));print('mean sun',out[...,0].mean(),'sky',out[...,2].mean(),'done',round(time.time()-t0,1))
