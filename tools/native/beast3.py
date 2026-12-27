#!/usr/bin/env python3
"""Peafowl, macaque and mugger: scans and still models with a small skeleton of their own. beast3.py [look|geo|tex] [names...]"""
import sys
from beast import *
import beast
def mats(J,par,rots,mv=(0,0,0)):
    R=[];X=[];B=np.zeros((len(J),3,4))
    for b,p in enumerate(par):
        r=rots.get(b,np.eye(3))
        if p<0:R.append(r);X.append(J[b]+mv)
        else:R.append(R[p]@r);X.append(X[p]+R[p]@(J[b]-J[p]))
        B[b,:,:3]=R[b];B[b,:,3]=X[b]-R[b]@J[b]
    return B
def flat(k,main=True):
    P,M=raw(k);o=0;m=dict(pos=[],nrm=[],uv=[],idx=[],part=[]);T=[]
    for i,p in enumerate(P):
        for q in('pos','nrm','uv'):m[q].append(p[q])
        m['idx'].append(p['idx']+o);o+=len(p['pos']);m['part'].append(np.full(len(p['pos']),i))
    m={q:np.ascontiguousarray(np.concatenate(v)) for q,v in m.items()};return m,[x['col'] for x in M],[x['nrm'] for x in M]
def cut(m,keep):
    ix=m['idx'][keep[m['idx']].all(1)];u,inv=np.unique(ix,return_inverse=True);
    for q in('pos','nrm','uv','part'):m[q]=np.ascontiguousarray(m[q][u])
    m['idx']=np.ascontiguousarray(inv.reshape(-1,3).astype(np.int64));return m
def tube(a,b,r0,r1,n=7):
    a,b=np.array(a,float),np.array(b,float);d=(b-a)/np.linalg.norm(b-a);u=np.cross(d,[.3,.2,1]);u/=np.linalg.norm(u);v=np.cross(d,u);t=np.arange(n)*2*np.pi/n;c=np.cos(t)[:,None]*u+np.sin(t)[:,None]*v;p=np.concatenate([a+c*r0,b+c*r1]);i=np.arange(n);j=(i+1)%n;return p,np.concatenate([c,c]),np.concatenate([np.c_[i,j,i+n],np.c_[j,j+n,i+n]])
def fowl(k):
    m,Ts,Ns=flat('peahen');body=int(np.argmax(np.bincount(m['part'])));m=cut(m,m['part']==body) ;T=Ts[body if len(Ts)>body else 0][...,:3].copy();nm=Ns[body if len(Ns)>body else 0];p=m['pos'];x,y,z=p.T;keep=(y>.485+.25*(z-.03).clip(0,.04)-.0)|((z<-.10)&(y>.13));m=cut(m,keep);
    V,F,inv=weld(m['pos'],m['idx']);from scipy.sparse import csr_matrix as cs,csgraph
    e=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);lab=csgraph.connected_components(cs((np.ones(len(e)),(e[:,0],e[:,1])),(len(V),)*2),False)[1];big=np.bincount(lab).argmax();m=cut(m,(lab==big)[inv]);p=m['pos'];x,y,z=p.T.copy();cx=np.median(x[(y>.55)&(y<.66)]);p[:,0]-=cx;x=x-cx
    cock=k=='peacock';G0=.285;sc=1.42 if cock else 1.22
    a=np.array([-.105,.60]);b=np.array([-.205,.16]);d=(b-a)/np.linalg.norm(b-a);L=np.linalg.norm(b-a);s=((z-a[0])*d[0]+(y-a[1])*d[1])/L;off=(z-a[0])*-d[1]+(y-a[1])*d[0]  # along the tail, across it
    w=ss(.0,.16,s)*(z<-.06);t=s.clip(0,1.02);e2=np.array([-1.12,.262]) if cock else np.array([-.50,.40]);a2=np.array([-.12,.60]);cv=lambda t:a2[None]*(1-t[:,None])+e2[None]*t[:,None]+np.array([0,.055 if cock else .02])[None]*np.sin(np.pi*t)[:,None]
    c=cv(t);dd=(e2-a2)/np.linalg.norm(e2-a2);nz,ny=-dd[1]*-1,dd[0]*-1;th=(.55 if cock else .8);off=off if cock else off*(1-w)+w*.034*np.tanh(off/.05);x2=x if cock else x*(1-w)+w*.085*np.tanh(x/.085)*(1+.25*t);q=np.c_[x2*(1+(.75 if cock else .1)*t),c[:,1]+off*ny*th,c[:,0]+off*nz*th];p[:]=(p*(1-w[:,None])+q*w[:,None]).astype(np.float32)
    p[:,1]=np.maximum(p[:,1],G0+.012)
    # smooth normals again after bending
    V,F,inv=weld(p,m['idx']);fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);vn=np.zeros_like(V);[np.add.at(vn,F[:,i],fn) for i in range(3)];m['nrm']=(vn/(np.linalg.norm(vn,axis=1,keepdims=True)+1e-12))[inv].astype(np.float32);m['t']=w*t
    N=1024;Tq=cv2.resize(T,(N,N),interpolation=cv2.INTER_AREA);P,Nn,hit=objmap(m,N);free=cv2.erode((~hit).astype(np.uint8),np.ones((25,25)));fy,fx=np.argwhere(free)[0] if free.any() else (4,4);leguv=((fx+.5)/N,(fy+.5)/N);X,Y,Z=np.abs(P[...,0]),P[...,1],P[...,2]
    g=Tq.mean(-1,keepdims=True)/np.median(Tq.mean(-1)[hit])
    if cock:
        nk=ss(.055,.095,Z+.35*(Y-.60))*ss(.50,.56,Y);blue=np.array([.022,.085,.215])*(.45+.7*np.clip(g,0,2))+np.array([0,.10,.05])*ss(.4,.7,noise(P,60,3))[...,None]*.5;back=np.array([.13,.21,.10])*(.4+.8*g);sc_=np.hypot((Z*55)%1-.5,(X*55+.5*(np.floor(Z*55)%2))%1-.5);back=back*(.55+.9*ss(.5,.25,sc_)[...,None])+np.array([.10,.06,.0])*ss(.35,.15,sc_)[...,None];wing=ss(.060,.085,X)*ss(.66,.60,Y)*ss(-.13,-.08,Z)*ss(.10,.05,Z);wc=np.array([.50,.42,.29])*(.45+.6*g)*(1-.6*ss(.45,.60,noise(P*[1,1,.4],85,5))[...,None]);under=ss(-.1,-.5,Nn[...,1])*(Z>-.2)
        tr=ss(-.13,-.22,Z);bar=noise(P*[1,1,.12],110,4);tc=np.array([.16,.235,.085])*(.45+1.05*bar[...,None])+np.array([.10,.065,.0])*ss(.5,.8,noise(P,18,2))[...,None];k_=np.zeros(Z.shape);rr=np.full(Z.shape,9.)
        for dz in(-1,0,1):
            for dx in(-1,0,1):
                iz=np.floor(-Z/.085)+dz;ix=np.floor(P[...,0]/.062+.5*(iz%2))+dx;h=np.modf(np.abs(np.sin(iz*12.99+ix*78.23)*43758.5))[0];cz=-(iz+.5+(h-.5)*.5)*.085;cxx=(ix+.5-.5*(iz%2)+(h-.5)*.3)*.062;rr=np.minimum(rr,np.hypot((Z-cz)*.72,P[...,0]-cxx))
        ey=tr*ss(-.33,-.45,Z);rg=lambda a,b:(ss(b,b-.002,rr)*ss(a-.002,a,rr) if a>0 else ss(b,b-.002,rr));
        for a,b,cc in((0,.0215,(.20,.27,.08)),(0,.0175,(.46,.30,.10)),(0,.0125,(.05,.36,.38)),(0,.0072,(.03,.045,.20))):kk=(rg(a,b)*ey)[...,None];tc=tc*(1-kk)+np.array(cc)*kk
        c=back*(1-wing[...,None])+wc*wing[...,None];c=c*(1-under[...,None])+np.array([.05,.09,.06])*under[...,None];c=c*(1-nk[...,None])+blue*nk[...,None];c=c*(1-tr[...,None])+tc*tr[...,None];fa=ss(.150,.158,Z)*ss(.715,.722,Y)*ss(.755,.748,Y);wh=np.array([.80,.80,.76]);c=c*(1-(fa*.0)[...,None]);q=Tq.min(-1);wf=ss(.42,.6,q)*(Z>.13);c=c*(1-wf[...,None])+wh*wf[...,None]
    else:c=Tq*1.12;be=ss(-.0,-.5,Nn[...,1])*ss(.62,.56,Y)*ss(-.12,-.06,Z);c=c*(1-.6*be[...,None])+np.array([.62,.57,.48])*.6*be[...,None]
    c=np.where(hit[...,None],c,dilate(np.where(hit[...,None],c,0).astype(np.float32),hit));c[max(fy-8,0):fy+9,max(fx-8,0):fx+9]=(.36,.30,.24)
    # legs: only the feet of the perched scan were visible, so these are new
    J=[(0,.56,-.03),(0,.625,.075),(0,.705,.145),(0,.60,-.12)];par=[-1,0,1,0];pw_=dict(pos=[p],nrm=[m['nrm']],idx=[m['idx']],uv=[m['uv']]);o=len(p);lj=[]
    for sd in(1,-1):
        hx=.036*sd;H,K,A=(hx,.505,.0),(hx,.41,-.03),(hx,G0+.012,.0);b0=len(J);J+=[H,K];par+=[0,b0]
        for a,b,r0,r1,bn in[(H,K,.020,.0085,b0),(K,A,.0072,.0062,b0+1)]+[(A,(hx+tx*.045,G0+.004,.0+tz*.055),.006,.0025,b0+1) for tx,tz in((-.45,1),(0,1.15),(.45,1),(0,-.6))]:
            q,n,i=tube(a,b,r0,r1);pw_['pos'].append(q.astype(np.float32));pw_['nrm'].append(n.astype(np.float32));pw_['idx'].append(i+o);pw_['uv'].append(np.tile(leguv,(len(q),1)).astype(np.float32));o+=len(q);lj.append(np.full(len(q),bn))
    n0=len(p);W=np.zeros((o,len(J)));z,y=p[:,2],p[:,1];nw=ss(.055,.115,z+.45*(y-.62))*ss(.56,.60,y);hw=ss(.125,.15,z)*ss(.68,.71,y);tw=m['t'].clip(0,.35)/.35;W[:n0,3]=tw;W[:n0,2]=hw;W[:n0,1]=nw*(1-hw);W[:n0,0]=(1-W[:n0].sum(1)).clip(0);W[np.arange(n0,o),np.concatenate(lj)]=1
    m={q:np.ascontiguousarray(np.concatenate(v)) for q,v in pw_.items()};m['pos']=((m['pos']-[0,G0,0])*sc).astype(np.float32);J=(np.array(J)-[0,G0,0])*sc;o=np.argsort(-W,1)[:,:4];ww=np.take_along_axis(W,o,1);ww/=ww.sum(1,keepdims=True)
    hip,kn=J[4],J[5];l1=np.linalg.norm(kn-hip);l2=kn[1]
    def leg(r,b,z,y,mv):  # two-bone reach in the side plane
        h=J[b]+mv;t=np.array([z-h[2],y-h[1]]);D=min(np.hypot(*t),(l1+l2)*.995);aa=np.arccos(np.clip((l1*l1+D*D-l2*l2)/(2*l1*D),-1,1));base=np.arctan2(t[0],-t[1]);a1=base-aa;kz,ky=h[2]+l1*np.sin(a1),h[1]-l1*np.cos(a1);a2=np.arctan2(z-kz,ky-y);b1=np.arctan2(kn[2]-hip[2],hip[1]-kn[1]);b2=np.arctan2(-kn[2],kn[1]);r[b]=rx(-(a1-b1));r[b+1]=rx(-((a2-b2)-(a1-b1)))
    C={}
    def make(n,fn):C[n[0]]=np.stack([fn(f/n[1]) for f in range(n[1])])
    def st(u,f=0):
        w=2*np.pi*u;s=np.sin;mv=np.array([0,.003*s(3*w),0]);r={1:ry(.35*np.sign(s(w*2))*min(abs(s(w*2))*3,1)*(1-f))@rx(-.05+f*1.0+f*.12*s(w*6)),2:rx(.0+f*.55+.12*max(s(w*5),0)),3:rx(-.24*f)@ry(.04*s(w))};r[0]=rx(.30*f);[leg(r,b,J[b+1][2]*0+.0,0,mv) for b in(4,6)];return mats(J,par,r,mv)
    make(('stand',72),st);make(('graze',72),lambda u:st(u,ss(0,.12,u)*ss(1,.88,u) if False else .5+.5*np.sin(2*np.pi*u*1-1.57)*0+.45))
    def wk(u,S,lift,duty,bob):
        w=2*np.pi*u;mv=np.array([.008*np.sin(w),bob*np.cos(2*w)-.01,0]);r={1:rx(.16*np.cos(2*w+.4)-.05),2:rx(-.14*np.cos(2*w+.4)),3:ry(.07*np.sin(w)),0:ry(.05*np.sin(w))@rz(.04*np.sin(w))}
        for b,ph in((4,0),(6,.5)):
            q=(u+ph)%1;A=S*duty/2;z=A*(1-2*q/duty) if q<duty else -A+2*A*(lambda e:e*e*(3-2*e))((q-duty)/(1-duty));y=0 if q<duty else lift*np.sin(np.pi*(q-duty)/(1-duty));leg(r,b,z,y,mv)
        return mats(J,par,r,mv)
    make(('walk',18),lambda u:wk(u,.42,.09,.6,.006));make(('run',9),lambda u:wk(u,.95,.12,.38,.02));C['alert']=np.stack([mats(J,par,(lambda r:(leg(r,4,0,0,np.zeros(3)),leg(r,6,0,0,np.zeros(3)),r)[-1])({1:rx(-.38),2:rx(.30)@ry(.3*np.sin(2*np.pi*u)),3:np.eye(3)})) for u in np.arange(36)/36])
    return m,c.astype(np.float32),nm,o,ww,C,dict(walk=round(.42/.9,3),run=round(.95/.45,3)),['body','neck','head','train','thighL','shankL','thighR','shankR'],par,J,(6500,1900,520),.95 if cock else .62
def macaque(k):
    m,T,N=flat('macaque');T,N=T[0][...,:3],N[0];p=m['pos'];x,y,z=p.T;J=np.array([(0,.12,-.05),(0,.30,.03),(0,.44,.12),(0,.02,-.12),(0,.02,-.22)]);par=[-1,0,1,0,3];W=np.zeros((len(p),5));hd=ss(.40,.47,y+.35*(z-.12));ch=ss(.20,.36,y)*(1-hd)*.8;arm=(z>.10)&(y<.36);ch=np.where(arm,ch*ss(.10,.36,y),ch);tl=ss(-.13,-.17,z)*ss(.08,.05,y);t2=ss(-.19,-.25,z)*tl;W[:,2]=hd;W[:,1]=ch;W[:,3]=tl-t2;W[:,4]=t2;W[:,0]=(1-W.sum(1)).clip(0);o=np.argsort(-W,1)[:,:4];ww=np.take_along_axis(W,o,1);ww/=ww.sum(1,keepdims=True);s=np.sin
    def f(u,n,up):
        w=2*np.pi*u;lk=np.clip(1.6*s(w)+.7*s(3*w+1),-1,1);return mats(J,par,{0:np.eye(3),1:rx(.012*s(4*w)+n*.12)@ry(.05*lk),2:ry(.62*lk*(1-n))@rx(n*.42+up+.05*s(5*w)+n*.08*s(8*w)),3:ry(.22*s(w)),4:ry(.35*s(w-.8))})
    C=dict(stand=np.stack([f(i/96,0,0) for i in range(96)]),graze=np.stack([f(i/72,1,0) for i in range(72)]),alert=np.stack([f(i/48,0,-.18) for i in range(48)]));c=cv2.resize(T,(1024,1024),interpolation=cv2.INTER_AREA);c=np.clip(p_macaque(c.astype(np.float64),None,None,np.ones(c.shape[:2],bool),None),0,1);return m,c.astype(np.float32),N,o,ww,C,{},['root','chest','head','tail1','tail2'],par,J,(7000,2200,600),.42
def mugger(k):
    m,T,N=flat('mugger');T,N=T[0][...,:3],N[0];p=m['pos'];s0=1.18;x,y,z=p.T.copy();p[:,1]=np.where(y>.24,y-.115,y*(.125/.24));p*=s0;x,y,z=p.T;zs=np.array([-1.05,-.70,-.36,-.05,.35,.72,.93])*s0;J=np.array([(0,.12*s0,q) for q in zs]);par=[1,2,3,-1,3,4,5]  # tail tip ... pelvis (root) ... chest, neck, head
    order=[3,2,1,0,4,5,6];J=J[order];par=[-1,0,1,2,0,4,5];pos=zs;W=np.zeros((len(p),7));
    for i in range(7):  # hat weights along the body
        lo=pos[i-1] if i else -9;hi=pos[i+1] if i<6 else 9;W[:,i]=np.where(z<pos[i],1 if i==0 else ((z-lo)/(pos[i]-lo)).clip(0,1),1 if i==6 else ((hi-z)/(hi-pos[i])).clip(0,1))
    W=W[:,order];W/=W.sum(1,keepdims=True);o=np.argsort(-W,1)[:,:4];ww=np.take_along_axis(W,o,1);ww/=ww.sum(1,keepdims=True);s=np.sin
    def f(u,a,br):w=2*np.pi*u;return mats(J,par,{0:ry(a*.5*s(w)),1:ry(a*s(w-.9)+.10*(1-a*3)),2:ry(a*1.4*s(w-1.8)+.12*(1-a*3)),3:ry(a*1.8*s(w-2.7)+.10*(1-a*3)),4:ry(-a*.7*s(w))@rx(br*s(w)),5:ry(-a*.4*s(w+.5)),6:rx(-.02)})
    C=dict(stand=np.stack([f(i/60,.0,.008) for i in range(60)]),walk=np.stack([f(i/30,.22,0) for i in range(30)]));m2=dict(m);P,Nn,hit=objmap(m,1024);c=cv2.resize(T,(1024,1024),interpolation=cv2.INTER_AREA);mo_=c.max(-1)>.45;d=np.clip(p_mugger(c.astype(np.float64),P/s0+[0,.1,0],Nn,hit,None),0,1);d=np.where((mo_&(P[...,2]>.8*s0))[...,None],c*.85,d);d=np.where(hit[...,None],d,dilate(np.where(hit[...,None],d,0),hit));return m,d.astype(np.float32),N,o,ww,C,dict(walk=1.2),['pelvis','tail1','tail2','tail3','chest','neck','head'],par,J,(7000,2400,700),1.65
ALL=dict(peacock=fowl,peahen=fowl,macaque=macaque,mugger=mugger)
if __name__=='__main__':
    a=sys.argv[1:];do=[x for x in a if x in('look','geo','tex')] or ['look','geo','tex']
    for k in [x for x in a if x in ALL] or ALL:
        m,T,nm,ji,jw,C,sp,names,par,J,tr,hs=ALL[k](k);print(k,len(m['idx']),'tris',T.shape,nm is not None and nm is not False and nm.shape)
        if 'look' in do:sheet(k,m,T,ji,jw,C,'b_'+k,hs,az=1.25 if k!='mugger' else 1.0)
        if 'geo' in do:write(k,m,ji,jw,C,{c:20 if c in('walk','run') else 12 for c in C},sp,tr,names,par,J)
        if 'tex' in do:textures(k,T,nm if nm is not None and nm is not False else None)
