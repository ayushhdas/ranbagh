#!/usr/bin/env python3
"""Turns the real morning sky photograph into: a sky texture without the sun disc, blurred reflection maps, ambient coefficients, measured sun colour."""
import numpy as np,cv2,json,os
from trees import RAW,OUT
from world import SUN,SUN_EL
PUB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../public/w')
im=cv2.imread(RAW+'/phh/qwantani_morning_puresky.hdr',-1)[...,::-1].astype(np.float64);H,W=im.shape[:2]
el=np.pi/2-(np.arange(H)+.5)/H*np.pi;az=(np.arange(W)+.5)/W*2*np.pi;A,E=np.meshgrid(az,el);sa=.6*2*np.pi;se=np.radians(20.2);om=(np.pi/H)*(2*np.pi/W)*np.cos(E)
D=lambda a,e:np.stack([np.cos(e)*np.cos(a),np.sin(e),np.cos(e)*np.sin(a)],-1)
ca=D(A,E)@D(np.array(sa),np.array(se));ang=np.degrees(np.arccos(np.clip(ca,-1,1)));m=ang<2.6;ring=im[(ang>2.6)&(ang<3.4)].mean(0);es=((im-ring)*m[...,None]*om[...,None]).sum((0,1));print('sun irradiance',es,'ring',ring);im[m]=ring
g=np.clip(1-ang/7,0,1)[...,None];im=np.minimum(im,ring*1.02+0*g)
up=E>0;Esky=(im*np.clip(np.sin(E),0,1)[...,None]*om[...,None]).sum((0,1));print('sky irradiance',Esky,'ratio',es.sum()*np.sin(SUN_EL)/Esky.sum())
def e5(c):
    c=np.clip(c,0,65000).astype(np.float64);mx=c.max(-1);e=np.maximum(-16,np.floor(np.log2(np.maximum(mx,1e-9))))+1+15;d=2.**(e-15-9);k=np.floor(mx/d+.5)>=512;e=e+k;d=np.where(k,d*2,d);q=np.floor(c/d[...,None]+.5).astype(np.uint32);return (q[...,0]|(q[...,1]<<9)|(q[...,2]<<18)|(e.astype(np.uint32)<<27)).astype('<u4')
# sky dome: azimuth relative to the sun, elevation 0..90 stretched towards the horizon (v = sqrt(el/90))
w,h=1024,384;U,V=np.meshgrid((np.arange(w)+.5)/w,(np.arange(h)+.5)/h);e2=V**2*np.pi/2;a2=(U-.5)*2*np.pi+sa
rm=lambda e:np.where(e<SUN_EL,e*se/SUN_EL,se+(e-SUN_EL)*(np.pi/2-se)/(np.pi/2-SUN_EL)) # lift the photographed glow to the world's sun height
s=lambda I,a,e:cv2.remap(I.astype(np.float32),((a/(2*np.pi))%1*W-.5).astype(np.float32),((np.pi/2-rm(np.maximum(e,.004)))/np.pi*H-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
sky=s(im,a2,e2);sky=cv2.GaussianBlur(np.hstack([sky[:,-16:],sky,sky[:,:16]]),(0,0),.8)[:,16:-16];
# a thin cumulus layer so the dome is not a bare gradient; azimuth wraps, elevation fades out at zenith and horizon
rng=np.random.default_rng(7)
def wrapn(cw,ch):
    g=rng.random((ch,cw+2)).astype(np.float32);g[:,-2:]=g[:,:2]
    return cv2.resize(g,(w,h),interpolation=cv2.INTER_CUBIC)
d=sum(wrapn(16<<k,8<<k)*.55**k for k in range(5));d/=sum(.55**k for k in range(5))
rise=np.clip(e2/np.radians(4),0,1);fall=np.clip(1-(e2-np.radians(44))/np.radians(40),0,1);band=rise*fall
aa=np.clip((d-d[band>.5].mean())/.16,0,1)*band;aa=aa*aa*(3-2*aa);print('aa mean in band',float(aa[band>.5].mean()),'band px',int((band>.5).sum()))
t=ring/np.maximum(ring.mean(0),1e-6)
col=t*(2.15+.9*np.clip(np.cos(a2),0,1))[...,None]
sky=sky*(1-aa[...,None])+np.clip(col,0,3.)*aa[...,None]
cv2.imwrite('/home/user/scratch/sk2.jpg',np.clip(sky*255,0,255).astype(np.uint8))
e5(sky).tofile(PUB+'/sky.bin');print('horizon near sun',sky[4,w//2],'away',sky[4,0],'zenith',sky[-1].mean(0))
# reflections: sky + a treeline + sunlit dry ground, blurred for five roughness steps; azimuth again relative to the sun
rw,rh=128,64;U,V=np.meshgrid((np.arange(256)+.5)/256,(np.arange(128)+.5)/128);e3=np.pi/2-V*np.pi;a3=(U-.5)*2*np.pi+sa;base=s(im,a3,e3);rng=np.random.default_rng(3);tl=np.radians(7+4*np.convolve(np.r_[rng.standard_normal(256+16)],np.ones(9)/3,'valid')[:256]);t=np.clip((tl[None]-e3)/np.radians(1.4),0,1)[...,None];tree=np.array([.050,.050,.022])*(1+.9*np.cos(a3-sa+np.pi)[...,None]);gr=np.array([.30,.215,.115])*(es*np.sin(SUN_EL)*.45+Esky*.7)/np.pi;base=base*(1-t)+tree*t;gk=np.clip(-e3/np.radians(2),0,1)[...,None];base=base*(1-gk)+gr*gk
d=D((U-.5)*2*np.pi,e3).reshape(-1,3);bo=(np.cos(e3)*(np.pi/128)*(2*np.pi/256)).ravel();b=base.reshape(-1,3);L=[]
U,V=np.meshgrid((np.arange(rw)+.5)/rw,(np.arange(rh)+.5)/rh);q=D((U-.5)*2*np.pi,np.pi/2-V*np.pi).reshape(-1,3)
for r in(.08,.22,.4,.62,.9):
    al=r*r;Z=[]
    for i in range(0,len(q),512):c=np.clip(q[i:i+512]@d.T,0,1);hv2=(1+c)/2;k=al*al/((hv2*(al*al-1)+1)**2)*c*bo;Z.append((k@b)/k.sum(1,keepdims=True))
    L.append(np.concatenate(Z))
L=np.stack(L).reshape(5,rh,rw,3);e5(L).tofile(PUB+'/env.bin')
# ambient: irradiance/pi as second-order harmonics of sky only (ground bounce is done in the shader), directions in world space
ro=np.arctan2(SUN[2],SUN[0]);dw=D((np.arange(W)+.5)/W*2*np.pi-sa+ro,np.zeros(W))[None]*np.cos(E)[...,None];dw=np.stack([dw[...,0],np.sin(E),dw[...,2]],-1);I=np.where(up[...,None],im,0);x,y,z=dw[...,0],dw[...,1],dw[...,2]
Y=[.282095+0*x,.488603*y,.488603*z,.488603*x,1.092548*x*y,1.092548*y*z,.315392*(3*z*z-1),1.092548*x*z,.546274*(x*x-y*y)];K=[1]+[2/3]*3+[.25]*5
sh=[[float(v) for v in ((I*(b*om)[...,None]).sum((0,1))*k)] for b,k in zip(Y,K)]
J=json.load(open(PUB+'/world.json'));J['env']=dict(sun=[float(v) for v in es],sky=[float(v) for v in Esky],sh=sh,skyw=w,skyh=h,envw=rw,envh=rh,envl=5,sunAz=float(ro));json.dump(J,open(PUB+'/world.json','w'),separators=(',',':'));print(J['env']['sunAz'])
v=np.vstack([cv2.resize(sky[::-1],(1024,384)),cv2.resize(np.hstack(list(L[:4])),(1024,128))]);cv2.imwrite('/home/user/scratch/sk1.jpg',(np.clip(v*1.1/(1+v*.5),0,1)**(1/2.2)*255).astype(np.uint8)[...,::-1])
