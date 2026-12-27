"""People: shared skeleton, movement clips, posing and previews (Microsoft Rocketbox source, MIT)."""
import json,numpy as np,cv2,os,glob
from trees import RAW,OUT,shoot,basis
J=OUT+'/ppl/';SRC=RAW+'/rb/raw/'
SIDE=lambda s:[f'{s}_Clavicle',f'{s}_UpperArm',f'{s}_Forearm',f'{s}_Hand'];LEG=lambda s:[f'{s}_Thigh',f'{s}_Calf',f'{s}_Foot',f'{s}_Toe0'];FIN=lambda s:[f'{s}_Finger{i}{j}' for i in range(5) for j in('','1','2')]
BODY=['Bip01','Pelvis','Spine','Spine1','Spine2','Neck','Head']+SIDE('L')+SIDE('R')+LEG('L')+LEG('R')+FIN('L')+FIN('R')
FACE=['REye','LEye','MJaw','REyeBlinkTop','LEyeBlinkTop','LMouthCorner','RMouthCorner','LInnerEyebrow','RInnerEyebrow','LCheek','RCheek']
NB=BODY+FACE;ID={n:i for i,n in enumerate(NB)};sh=lambda n:'Bip01' if n in('Bip01','Bip02') else n.replace('Bip01_','').replace('Bip02_','')
qm=lambda a,b:np.stack([a[...,3]*b[...,0]+a[...,0]*b[...,3]+a[...,1]*b[...,2]-a[...,2]*b[...,1],a[...,3]*b[...,1]-a[...,0]*b[...,2]+a[...,1]*b[...,3]+a[...,2]*b[...,0],a[...,3]*b[...,2]+a[...,0]*b[...,1]-a[...,1]*b[...,0]+a[...,2]*b[...,3],a[...,3]*b[...,3]-a[...,0]*b[...,0]-a[...,1]*b[...,1]-a[...,2]*b[...,2]],-1)
def qmat(q):
    x,y,z,w=q;return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def tga(f,s=None):
    from PIL import Image
    a=np.asarray(Image.open(f).convert('RGBA')).astype(np.float32)/255;return a if s is None else cv2.resize(a,s,interpolation=cv2.INTER_AREA)
class Person:
    def __init__(s,name):
        d=json.load(open(J+name+'.json'));s.name=name;o=d['out'][0];s.pos=np.array(o['pos'],np.float32).reshape(-1,3)*.01;s.nrm=np.array(o['nrm'],np.float32).reshape(-1,3);s.uv=np.array(o['uv'],np.float32).reshape(-1,2);s.uv[:,1]=1-s.uv[:,1];s.mi=np.array(o['mi']);s.mats=o['mats']
        B={sh(b['n']):b for b in d['bones']};al=[sh(b['n']) for b in d['bones']];par={sh(b['n']):(al[b['p']] if b['p']>=0 else None) for b in d['bones']}
        def to(n):
            while n not in ID:n=par[n]
            return ID[n]
        rm=np.array([to(sh(n)) for n in o['bones']]);ji=rm[np.array(o['ji']).reshape(-1,4)];jw=np.array(o['jw'],np.float32).reshape(-1,4);W=np.zeros((len(ji),len(NB)),np.float32)
        for k in range(4):np.add.at(W,(np.arange(len(ji)),ji[:,k]),jw[:,k])
        s.ji=np.argsort(-W,1)[:,:4];s.jw=np.take_along_axis(W,s.ji,1);s.jw/=s.jw.sum(1,keepdims=True);s.ji[s.jw<=0]=0
        s.par=[ID[par[n]] if par[n] else -1 for n in NB];s.bind=np.stack([np.array(B[n]['w']).reshape(4,4).T for n in NB]);s.bind[:,:3,3]*=.01;s.q0=np.array([B[n]['q'] for n in NB]);s.t0=np.array([B[n]['t'] for n in NB])*.01;s.inv=np.linalg.inv(s.bind);s.hip=float(s.bind[1,1,3])
    def fk(s,q,hip):
        W=np.zeros((len(NB),4,4))
        for i,p in enumerate(s.par):
            M=np.eye(4);M[:3,:3]=qmat(q[i]/np.linalg.norm(q[i]));M[:3,3]=hip if i==0 else s.t0[i];W[i]=W[p]@M if p>=0 else M
        return W
    def skin(s,W):
        M=W@s.inv;K=(M[s.ji]*s.jw[...,None,None]).sum(1);return np.einsum('nij,nj->ni',K,np.c_[s.pos,np.ones(len(s.pos))])[:,:3].astype(np.float32),np.einsum('nij,nj->ni',K[:,:3,:3],s.nrm).astype(np.float32)
    def tex(s,size=1024):
        o=[]
        for m in s.mats:
            f=glob.glob(SRC+m+'_color.tga');o.append((tga(f[0],(size,size))*255).astype(np.float32) if f else None)
        return o
class Clip:
    def __init__(s,name):
        d=json.load(open(J+name+'.json'));nm=[sh(n) for n in d['names']];ix=[nm.index(n) for n in NB];s.q=np.array([[f['q'][i] for i in ix] for f in d['F']],np.float32);s.t=np.array([f['t'] for f in d['F']],np.float32)*.01;s.dur=d['dur'];s.fps=30 if 'walk' in name else 15
def view(p,W,az,el=0.1,c=(0,.9,0),half=1.,size=420,tex=None):
    P,N=p.skin(W);T=tex or p.tex();z=np.array([np.sin(az)*np.cos(el),np.sin(el),np.cos(az)*np.cos(el)]);R=np.stack(basis(z,np.array([0,1.,0])));L=[]
    for k in range(len(p.mats)):
        i=np.where(p.mi==k)[0]
        if T[k] is None:continue
        L.append((P[i],N[i],p.uv[i],np.arange(len(i)).reshape(-1,3),T[k]))
    o=shoot(L,R,np.array(c,float),half,size,2);n=(o[...,4:7]@R);sh=np.clip(n@np.array([.4,.6,.6]),0,1)*.75+.35;im=o[...,:3]*sh[...,None];im[o[...,3]==0]=170;return cv2.resize(im,(size,size),interpolation=cv2.INTER_AREA)
