#!/usr/bin/env python3
"""Animals that came with a skeleton and movement: elephant, calf, leopard, rhino, bear, vulture. beast2.py [look|geo|tex] [names...]"""
import sys,numpy as np,cv2,skel
from beast import *
from beast_src import R
def bend(B,bind,par,b,Q):
    piv=B[b,:3,:3]@bind[b]+B[b,:3,3];T=np.eye(4);T[:3,:3]=Q;T[:3,3]=piv-Q@piv;q=[b]
    while q:
        i=q.pop();B[i]=T@B[i];q+=[j for j,p in enumerate(par) if p==i]
def pw(m,B):
    M=(B[m['ji']]*m['jw'][...,None,None]).sum(1);return np.einsum('nij,nj->ni',M[:,:3,:3],m['pos'])+M[:,:3,3]
def feet(m,a,h):
    """height and forward place of each of the four soles over the frames"""
    P=np.stack([pw(m,B) for B in a]);q=P.min(0);lo=np.where(q[:,1]<np.percentile(P[...,1].min(1),50)+.05*h)[0];M=P.mean(0)[lo];zm=(M[:,2].min()+M[:,2].max())/2;xm=np.median(P.mean(0)[:,0]);o=[]
    for f in(0,1):
        for r in(0,1):
            v=lo[((M[:,2]>zm)==bool(f))&((M[:,0]>xm)==bool(r))]
            if len(v):o.append((P[:,v,1].min(1),np.median(P[:,v,2],1)))
    return P,o
def ground(m,C,k,h):
    """feet on the ground, body over the origin; returns ground speed per frame"""
    a=C[k];P,o=feet(m,a,h);mn=P[...,1].min(1);a[:,:,1,3]-=np.percentile(mn,40);v=[]
    for y,z in o:dz=np.roll(z,-1)-z;k=(y<np.percentile(y,40)+.006*h)&(np.roll(y,-1)<np.percentile(y,40)+.006*h);v.append(-np.median(dz[k]))
    print('   soles',np.round(np.array(v),4));return np.median(v)
def find(n,*s):return [i for i,x in enumerate(n) if any(x.lower().startswith(q.lower()) for q in s)]
def idle(m,C,src,bind,par,frame,sec,fps,moves):
    """a held pose that breathes: moves = (bone, axis, amplitude, cycles, phase, constant)"""
    n=int(sec*fps);o=[];ax=dict(x=rx,y=ry,z=rz)
    for f in range(n):
        B=C[src][frame].copy();w=2*np.pi*f/n
        for b,a,am,cy,ph,c in moves:bend(B,bind,par,b,ax[a](c+am*np.sin(w*cy+ph)))
        o.append(B)
    return np.stack(o)
A={
 'elephant':dict(f=dict(walk='ele_cycle'),place={0:(1536,0,256,256),1:(1024,0,512,1024),2:(1536,512,256,512),3:(1536,256,128,128),4:(0,0,1024,1024)},W=2048,H=1024,cap=46,fps=24,h=2.95,face=2),
 'calf':dict(f=dict(walk='ele_calf2'),place={0:(0,0,1024,1024)},W=1024,H=1024,cap=28,fps=24,h=1.35,face=2),
 'leopard':dict(f=dict(walk='opi_walk',lie='opi_lie',att='opi_att'),place={1:(0,0,1024,1024),2:(1024,0,256,256),3:(1024,256,64,64)},skip=('whiskers',),W=1280,H=1024,cap=44,fps=24,h=.68,face=2),
 'rhino':dict(f=dict(walk='rhino_grem'),place={0:(0,0,1024,1024)},W=1024,H=1024,cap=36,fps=24,h=1.75,face=0),
 'bear':dict(f=dict(walk='bearA'),place={0:(0,0,1024,1024)},W=1024,H=1024,cap=44,fps=20,h=.85,face=2),
 'vulture':dict(f=dict(fly='eagle'),place={0:(0,0,1024,1024)},W=1024,H=1024,cap=40,fps=24,h=.9,face=2)}
def take(k):
    s=A[k];Cs={};m=None
    for c,fn in s['f'].items():
        f=skel.File(fn);G,bind,nm,par=f.bones(s['fps'])
        if m is None:P=f.mesh(s.get('skip',()));m,T,N=skel.merge(P,f,s['place'],s['W'],s['H']);m['jw']=np.nan_to_num(m['jw']);bad=m['jw'].sum(1)<.5;m['jw'][bad]=[1,0,0,0];names=nm;pp=par;bd=bind;ref=nm
        import re;key=lambda x:re.sub(r'_0?\d+$','',x);o=[[key(x) for x in nm].index(key(x)) for x in names] if nm!=names else range(len(nm));Cs[c]=np.nan_to_num(G[:,list(o)])
    return s,m,T,N,Cs,bd,names,pp
def pt_ele(c,m):
    g=c.mean(-1,keepdims=True);b=c*.62+g*np.array([1.02,.97,.90])*.30;return np.clip(b,0,1)
def pt_rhino(c,m):g=c.mean(-1,keepdims=True);return np.clip(g*np.array([1.12,1.03,.93])*1.25+.02,0,1)
def pt_calf(c,m):g=c.mean(-1,keepdims=True);return np.clip(((g-g.mean())*1.0+.075)*np.array([1.06,.97,.88]),0,1)
def pt_vult(c,m):
    """white-rumped vulture: dark all over, pale ruff, bare grey-pink head"""
    g=c.mean(-1,keepdims=True);P,N,hit=objmap(m,c.shape[0]);z=np.where(hit,P[...,2],0);hd=ss(m['hz'],m['hz']+.05,z)[...,None];y=ss(.35,.5,c[...,0]-c[...,2])[...,None];d=np.minimum(c,.34)*.72;d=d*(1-y)+np.array([.16,.14,.13])*(.5+g)*y;h=np.array([.44,.36,.33])*(.35+.75*g);return np.clip(d*(1-hd)+h*hd,0,1)
def prep(k):
    s,m,T,N,C,b,n,p=take(k);y=dict(elephant=np.pi,rhino=-np.pi/2).get(k,0);Rm=R(y);C0={q:v for q,v in C.items()};q=pw(m,list(C.values())[0][0])@Rm.T;H=np.ptp(q[:,1]) if k!='vulture' else np.ptp(q[:,0])*0+1
    sc=s['h']/np.ptp(q[:,1]);
    if k=='vulture':w=max(np.ptp((pw(m,B))[:,0]) for B in C['fly'][::8]);sc=2.3/w
    if k=='calf':
        a=C['walk'];q=np.stack([pw(m,B)[::20] for B in a]);e=[np.abs(q-np.roll(q,-L,0)).mean() for L in range(18,100)];L=18+int(np.argmin(e));print('   calf cycle',L,min(e));C['walk']=a[:L]
    b=(b@Rm.T)*sc;C=skel.place(C,m,Rm,sc);speed={}
    for c in C:
        a=C[c];q=np.stack([pw(m,B) for B in a[::max(len(a)//8,1)]]);mid=(q.min((0,1))+q.max((0,1)))/2
        if c in('walk','lie','fly'):a[:,:,0,3]-=mid[0];a[:,:,2,3]-=mid[2]+(.35*sc*0)
        if c=='fly':a[:,:,1,3]-=q[...,1].mean()
        elif c=='att':q=pw(m,a[0]);mid=(q.min(0)+q.max(0))/2;a[:,:,0,3]-=mid[0];a[:,:,2,3]-=mid[2];a[:,:,1,3]-=q[:,1].min()
        else:v=ground(m,C,c,s['h']);speed[c]=round(v*s['fps'],3) if c=='walk' else 0
    F=s['fps'];f=lambda *x:find(n,*x)
    def low(c):  # the frame with the most skin on the ground
        P,o=feet(m,C[c],s['h']);return int(np.argmin(np.max([y-np.percentile(y,20) for y,z in o],0)*1.+np.abs(np.max([np.abs(z-np.median(z)) for y,z in o],0))*.12))
    if k=='elephant':
        ears=[(i,1 if '.L' in n[i] else -1) for i in f('Uho1.L_','Uho1.R_')];tr=f('Hobot1_','Hobot2_','Hobot3_','Hobot4_','Hobot5_');tl=f('Hvost1_','Hvost2_','Hvost3_','Hvost4_');hd=f('Golova_')[0];fr=low('walk')
        em=lambda am,cy,c:[(i,'y',sg*am,cy,0,sg*c) for i,sg in ears];tm=[(t,'z',.05+.03*j,3,-j*.7,0) for j,t in enumerate(tl)]
        C['stand']=idle(m,C,'walk',b,p,fr,9.,F/2,em(.20,4,-.12)+tm+[(hd,'x',.03,2,0,0),(hd,'y',.04,1,0,0)]+[(t,'x',.04+.02*j,2,-j*.8,.0) for j,t in enumerate(tr)]+[(t,'z',.05+.02*j,1,-j*.6,0) for j,t in enumerate(tr)])
        C['graze']=idle(m,C,'walk',b,p,fr,7.,F/2,em(.16,3,-.10)+tm+[(hd,'x',.04,1,0,.05)]+[(t,'x',[.20,.24,.30,.36,.40][j],1,-.35*j,[.16,.12,.14,.22,.30][j]) for j,t in enumerate(tr)])
        C['alert']=idle(m,C,'walk',b,p,fr,4.,F/2,em(.10,2,-.75)+tm+[(hd,'x',.03,2,0,-.22)]+[(t,'x',.05,2,-.5*j,[-.35,-.30,-.25,-.35,-.40][j]) for j,t in enumerate(tr)])
    if k=='calf':
        fr=low('walk');tr=f('RuesselAnfang','RuesselMitte','RuesselEnde_06');tl=f('SchwanzAnfang','SchwanzEnde_015');hd=f('Kopf')[0];C['stand']=idle(m,C,'walk',b,p,fr,6.,F/2,[(t,'x',.16,2,-j,.05) for j,t in enumerate(tr)]+[(t,'z',.22,1,-j,0) for j,t in enumerate(tr)]+[(t,'z',.25,3,-j,0) for j,t in enumerate(tl)]+[(hd,'x',.05,2,0,0),(hd,'y',.09,1,0,0)])
    if k=='rhino':
        fr=low('walk');nk,hd=f('Bip01_Neck')[0],f('Bip01_Head_')[0];er=f('BN_Ear');tl=f('BN_Tail');E=[(e,'x',.22,5+j,j,0) for j,e in enumerate(er)]+[(t,'z',.2,4,-j,0) for j,t in enumerate(tl)]
        C['stand']=idle(m,C,'walk',b,p,fr,8.,F/2,E+[(nk,'y',.05,1,0,0),(hd,'x',.03,2,0,0)]);C['graze']=idle(m,C,'walk',b,p,fr,7.,F/2,E+[(nk,'x',.03,2,0,.20),(hd,'x',.05,3,0,.14),(nk,'y',.10,1,0,0)]);C['alert']=idle(m,C,'walk',b,p,fr,4.,F/2,E+[(nk,'x',.02,2,0,-.14),(hd,'x',.02,2,0,-.05)])
    if k=='leopard':
        fr=low('walk');nk=f('b_neck_bn_skn_01','b_neck_bn_skn_02','b_neck_bn_skn_03','b_neck_bn_skn_04');tl=f('b_tail');hd=f('b_head')[0]
        C['stand']=idle(m,C,'walk',b,p,fr,8.,F/2,[(q,'y',.06,1,0,0) for q in nk]+[(q,'x',.012,2,0,-.05) for q in nk]+[(hd,'y',.12,1,.4,0)]+[(t,'z',.02+.012*j,2,-.45*j,0) for j,t in enumerate(tl)])
        C['lie']=C['lie'];C['att']=C['att'][:int(len(C['att'])*.86)]
    if k=='calf':speed['walk']=.85
    if k=='vulture':
        w=[np.ptp(pw(m,B)[:,0]) for B in C['fly']];fr=int(np.argmax(w));q=np.stack([pw(m,B)[::10] for B in C['fly']]);e=[np.abs(q-np.roll(q,-L,0)).mean() for L in range(14,120)];L=14+int(np.argmin(e));print('   wing cycle',L,'span',max(w));C['glide']=C['fly'][[fr,fr]];C['fly']=C['fly'][:L]
    if k in('elephant',):T[:,:1536]=pt_ele(T[:,:1536],m)
    elif k=='calf':T=pt_calf(T,m)
    elif k=='rhino':T=pt_rhino(T,m)
    elif k=='vulture':q=pw(m,C['fly'][0]);h2=dict(m,pos=q.astype(np.float32),nrm=m['nrm'].astype(np.float32));h2['hz']=np.percentile(q[:,2],93);T=pt_vult(T,h2)
    ji,jw,C,bd,nm,pr=skel.reduce(m,C,b,n,p,s['cap']);m['ji'],m['jw']=ji,jw;return s,m,T.astype(np.float32),N,{c:v[:,:,:3] for c,v in C.items()},bd,nm,pr,speed
TR=dict(elephant=(13000,4200,1100),calf=(6500,2100,650),leopard=(8000,2600,700),rhino=(4846,2000,600),vulture=(2600,900,260))
if __name__=='__main__':
    a=sys.argv[1:];do=[x for x in a if x in('look','geo','tex')] or ['look','geo','tex']
    for k in [x for x in a if x in TR] or TR:
        s,m,T,N,C,bd,nm,pr,sp=prep(k);m['pos'],m['nrm']=m['pos'].astype(np.float32),m['nrm'].astype(np.float32);print(k,'joints',len(nm),'speed',sp,{c:len(v) for c,v in C.items()})
        if 'look' in do:sheet(k,m,T,m['ji'],m['jw'],C,'b_'+k,dict(elephant=2.3,calf=1.1,leopard=1.05,rhino=1.7,vulture=1.2)[k],sh=[('stand',0),('stand',.5),('graze',.0),('graze',.5),('alert',.2),('walk',0),('walk',.25),('walk',.5),('walk',.75),('lie',.2),('att',.3),('fly',0),('fly',.15),('fly',.3),('fly',.45),('fly',.6),('fly',.8),('glide',.1)])
        fp={c:s['fps'] if c in s['f'] else s['fps']//2 for c in C}
        if 'geo' in do:write(k,m,m['ji'],m['jw'],C,fp,sp,TR[k],nm,pr,bd)
        if 'tex' in do:textures(k,T,N if k in('elephant','rhino') else None)
