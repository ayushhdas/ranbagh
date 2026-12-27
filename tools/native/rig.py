"""A skeleton for animals that came without one: legs are traced through the mesh, skin weights come from heat diffusion over the surface,
and the movements are generated with the hooves pinned to the ground."""
import numpy as np
from scipy.spatial import cKDTree
import scipy.sparse as sp,scipy.sparse.linalg as sl
rx=lambda a:np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])   # + = nose down
ry=lambda a:np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])
rz=lambda a:np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
def arc(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);v=np.cross(a,b);c=a@b;K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+K+K@K/(1+c+1e-9)
BODY=['pelvis','spine','chest','neck1','neck2','head','earL','earR','tail1','tail2'];LEGS=['HL','HR','FL','FR'];SEG=['up','low','can','hoof']
NAMES=BODY+[f'{l}_{s}' for l in LEGS for s in SEG]
PAR=[-1,0,1,2,3,4,5,5,0,8]+sum([[0 if l[0]=='H' else 2]+[10+i*4+k for k in range(3)] for i,l in enumerate(LEGS)],[])
class Rig:
    def __init__(s,V,F,sp_):
        """V welded vertices, F faces, sp_ = joint heights and depths (z,y) read off the side view"""
        s.J=np.zeros((26,3));s.E=np.zeros((26,3));s.V=V;H=V[:,1].max()
        for i,n in enumerate(BODY):
            q=sp_[n];s.J[i]=(q[0] if len(q)==3 else 0,q[-1],q[-2])
        for i,c in((0,1),(1,2),(2,3),(3,4),(4,5),(8,9)):s.E[i]=s.J[c]
        q=sp_['nose'];s.E[5]=(0,q[1],q[0])
        for i in(6,7):s.E[i]=s.J[i]+np.array(sp_.get('ear',(.08,.05,-.02)))*[1 if i==6 else -1,1,1]
        s.E[9]=s.J[9]+(s.J[9]-s.J[8]);s.sole=np.zeros((4,3))
        for li,l in enumerate(LEGS):
            side=1 if l[1]=='L' else -1;S=sp_[l[0]];yk,yf=S['k'][1],S['f'][1];lo=V[(V[:,1]<yf*1.2+.02)&(V[:,0]*side>0)];zc=sp_['midz'];lo=lo[(lo[:,2]<zc) if l[0]=='H' else (lo[:,2]>=zc)]
            if l in sp_.get('lift',{}):c=np.array(sp_['lift'][l]['f'],float);J={k:np.array(v,float) for k,v in sp_['lift'][l].items()};k0=10+li*4
            else:
                lo=lo[lo[:,1]<lo[:,1].min()+yf];c=(lo.min(0)+lo.max(0))/2;s.sole[li]=(c[0],0,c[2]);tr=[];y=lo[:,1].min()+.01
                while y<yk*1.08:
                    q=V[(abs(V[:,1]-y)<yk*.06)&(np.hypot(V[:,0]-c[0],V[:,2]-c[2])<sp_.get('rad',.075)*H)]
                    if len(q)>2:c=.35*c+.65*np.array([(q[:,0].min()+q[:,0].max())/2,y,(q[:,2].min()+q[:,2].max())/2])
                    tr.append((y,c[0],c[2]));y+=yk*.05
                tr=np.array(tr);at=lambda y:np.array([np.interp(y,tr[:,0],tr[:,1]),y,np.interp(y,tr[:,0],tr[:,2])]);k=at(yk);f=at(yf);dz=k[2]-S['k'][0];x=k[0];J=dict(u=[x*S.get('xu',.9),S['u'][1],S['u'][0]+dz*.15],l=[x*S.get('xl',1.05),S['l'][1],S['l'][0]+dz*.55],k=k,f=f)
            k0=10+li*4;s.J[k0],s.J[k0+1],s.J[k0+2],s.J[k0+3]=J['u'],J['l'],J['k'],J['f'];s.E[k0],s.E[k0+1],s.E[k0+2]=J['l'],J['k'],J['f'];s.E[k0+3]=J['s'] if 's' in J else s.sole[li]+[0,.005,0]
            if 's' in J:s.sole[li]=J['s']
        s.rad=sp_['radb'];s.wt(V,F,sp_)
    def wt(s,V,F,sp_):
        n=len(V);d=np.zeros((n,26))
        for b in range(26):
            a,e=s.J[b],s.E[b];u=e-a;t=np.clip(((V-a)@u)/(u@u+1e-9),0,1);d[:,b]=np.linalg.norm(V-a-t[:,None]*u,axis=1)
        q=d/s.rad;leg=np.zeros(n,bool)  # thick parts reach further
        for l in sp_.get('lift',{}):  # a raised leg that touches the chin: tell them apart by distance along the skin
            ed=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);g=sp.csr_matrix((np.linalg.norm(V[ed[:,0]]-V[ed[:,1]],axis=1),(ed[:,0],ed[:,1])),(n,n));sd=np.linalg.norm(V-np.array(sp_['lift'][l]['s']),axis=1).argmin();gd=sp.csgraph.dijkstra(g,False,sd);leg=gd<sp_['lift'][l].get('len',[.82])[0];k0=10+LEGS.index(l)*4;o=np.ones(26,bool);o[k0:k0+4]=False;q[np.ix_(leg,o)]*=5;q[~leg,k0+2:k0+4]*=9;q[~leg,k0+1]*=2;s.leg=leg
        for li,l in enumerate(LEGS):q[(V[:,0]*(1 if l[1]=='L' else -1))<-.004,10+li*4:14+li*4]*=4
        nb=q.argmin(1);A=V[F];C0=nb;e=[A[:,2]-A[:,1],A[:,0]-A[:,2],A[:,1]-A[:,0]];ar=np.linalg.norm(np.cross(e[0],e[1]),axis=1)+1e-12;I,Jj,W=[],[],[]
        for k in range(3):
            c=-(e[(k+1)%3]*e[(k+2)%3]).sum(1)/ar/2;c=np.clip(c,1e-3,20);i,j=F[:,(k+1)%3],F[:,(k+2)%3];I+=[i,j];Jj+=[j,i];W+=[c,c]
        G=sp.csr_matrix((np.concatenate(W),(np.concatenate(I),np.concatenate(Jj))),(n,n));L=sp.diags(np.asarray(G.sum(1)).ravel())-G;m=np.bincount(F.ravel(),np.repeat(ar/6,3),n)+1e-9
        h=.55/np.maximum(d[np.arange(n),nb],.004)**2*m;P=sp.csr_matrix((h,(np.arange(n),nb)),(n,26));lu=sl.splu((L+sp.diags(h)).tocsc());w=np.clip(np.stack([lu.solve(P[:,b].toarray().ravel()) for b in range(26)],1),0,None)
        # loose pieces (eyes, horns, tusks) ride rigidly on whatever they sit on
        nc,lab=sp.csgraph.connected_components(G,False);sz=np.bincount(lab);mainv=np.where(sz[lab]>n*.25)[0];T=cKDTree(V[mainv])
        for c in range(nc):
            if sz[c]>n*.25:continue
            v=np.where(lab==c)[0];dd,ii=T.query(V[v]);w[v]=w[mainv[ii[dd.argmin()]]] if 'headz' not in sp_ or V[v][:,2].mean()<sp_['headz'] else np.eye(26)[5]
        if 'hard' in sp_:  # horns and face are bone, not skin
            for f in sp_['hard']:k=f(V)&~leg;w[k]=np.eye(26)[5]
        w/=w.sum(1,keepdims=True)+1e-12;o=np.argsort(-w,1)[:,:4];ww=np.take_along_axis(w,o,1);ww[ww<.02]=0;ww/=ww.sum(1,keepdims=True);s.ji,s.jw=o,ww
    # ---- posing
    def pose(s,P):
        """P: dy,dz,dx root shift; angles by bone name -> 3x3; feet: 4 x (target, cannon angle, hoof angle, splay)"""
        R=[None]*26;X=np.zeros((26,3));A=P['rot'];loc=lambda b:A.get(NAMES[b],np.eye(3))
        for b in range(10):
            p=PAR[b]
            if p<0:R[b]=loc(b);X[b]=s.J[b]+P.get('move',np.zeros(3))
            else:R[b]=R[p]@loc(b);X[b]=X[p]+R[p]@(s.J[b]-s.J[p])
        for li,l in enumerate(LEGS):
            k=10+li*4;p=PAR[k];hip=X[p]+R[p]@(s.J[k]-s.J[p]);tg,ca,ha=P['feet'][li];Rh=rx(ha);Rc=rx(ca)
            F=tg-Rh@(s.sole[li]-s.J[k+3]);K=F-Rc@(s.J[k+3]-s.J[k+2]);a,b=np.linalg.norm(s.J[k+1]-s.J[k]),np.linalg.norm(s.J[k+2]-s.J[k+1]);d=K-hip;n=np.linalg.norm(d)
            if n>(a+b)*.997:d*=(a+b)*.997/n;n=(a+b)*.997
            u=d/n;x=np.clip((n*n+a*a-b*b)/(2*n),-a,a);h=np.sqrt(max(a*a-x*x,0));bd=s.J[k+1]-s.J[k];bu=s.J[k+2]-s.J[k];pole=bd-bu*(bd@bu)/(bu@bu);pole=R[p]@pole;pole[0]*=.4;v=pole-u*(pole@u);v/=np.linalg.norm(v)+1e-9;E=hip+u*x+v*h
            X[k]=hip;R[k]=arc(bd,E-hip);X[k+1]=E;R[k+1]=arc(s.J[k+2]-s.J[k+1],hip+d-E);X[k+2]=hip+d;R[k+2]=Rc;X[k+3]=X[k+2]+Rc@(s.J[k+3]-s.J[k+2]);R[k+3]=Rh
        B=np.zeros((26,3,4))
        for b in range(26):B[b,:,:3]=R[b];B[b,:,3]=X[b]-R[b]@s.J[b]
        return B
def gait(r,G,kind,fps=20):
    """walk, trot and gallop from footfall phases; the ground passes under the feet at exactly the stated speed"""
    g=G[kind];n=max(int(round(g['T']*fps)),6);H=r.J[0][1];S=g['v']*g['T'];out=[];ph=g['ph']  # HL HR FL FR
    for f in range(n):
        t=f/n;w=2*np.pi*t;feet=[];br=g.get('bob',.012)*H
        for li in range(4):
            u=(t+ph[li])%1;du=g['duty'];A=S*du/2;hind=li<2;top=r.J[10+li*4];z0=top[2]+(G.get('hz0',-.02) if hind else G.get('fz0',0))*H;L=top[1]
            if u<du:z=A*(1-2*u/du);y=0;q=0.;late=np.clip((u/du-.72)/.28,0,1);ha=.75*late**2;y=.0
            else:
                q=(u-du)/(1-du);e=q*q*(3-2*q);e=.35*q+.65*e;z=-A+2*A*e;y=g['lift']*H*np.sin(np.pi*q**.8)**1.3;ha=.75*(1-q)**2*1+.55*np.sin(np.pi*q)-.12*q**3
            lean=-np.arctan2(z*.9,L*.8);fl=0 if u<du else np.sin(np.pi*min(q*1.12,1))**1.2*(g['fold'][0] if hind else g['fold'][1]);ca=lean+fl;x=r.sole[li][0]*G.get('narrow',.92)
            feet.append((np.array([x,y,z0+z]),ca,max(ha,ca*.0)+(lean*0)))
        c=np.cos;rot={'pelvis':rx(g.get('pit',0)*c(w+g.get('pp',0)))@rz(g.get('roll',.02)*np.sin(w))@ry(g.get('yaw',.03)*np.sin(w)),'spine':rx(g.get('flex',0)*c(w+g.get('fp',0)))@ry(-g.get('yaw',.03)*np.sin(w)),'chest':rx(-g.get('flex',0)*.6*c(w+g.get('fp',0)))@rz(-g.get('roll',.02)*np.sin(w)),
             'neck1':rx(g.get('nk',0)+g.get('nod',.05)*c(2*w*g.get('nf',1)+.6)),'neck2':rx(g.get('nk2',0)),'head':rx(g.get('hd',0)-g.get('nod',.05)*.8*c(2*w*g.get('nf',1)+.6)),'tail1':rx(g.get('tl',0)+.06*c(2*w))@rz(.10*np.sin(w)),'tail2':rx(g.get('tl',0)*.4)@rz(.14*np.sin(w-.7)),'earL':rz(-.1+g.get('ear',0))@rx(.08*c(2*w)),'earR':rz(.1-g.get('ear',0))@rx(.08*c(2*w))}
        out.append(r.pose(dict(move=np.array([0,g.get('dy',-.012)*H+br*c(2*w*g.get('bf',1)+g.get('bp',0)),0]),rot=rot,feet=feet)))
    return np.stack(out)
def still(r,G,kind,sec=6.,fps=12):
    """standing, feeding, listening: planted feet, everything else alive"""
    n=int(sec*fps);out=[];g=G.get(kind,{});rng=np.random.default_rng(len(kind)*7+3);H=r.J[0][1];ev=np.zeros((n,4));wrapd=lambda a,c:np.abs((a-c+n/2)%n-n/2)
    for e,cnt,wd in((0,5,3.),(1,5,3.),(2,4,7.),(3,2,10.)):
        for c in rng.uniform(0,n,cnt):ev[:,e]+=np.exp(-(wrapd(np.arange(n),c)/wd)**2)*rng.choice([-1,1] if e>1 else [1])
    for f in range(n):
        w=2*np.pi*f/n;s=np.sin;feet=[]
        for li in range(4):
            z0=r.J[10+li*4][2]+(G.get('hz0',-.02) if li<2 else G.get('fz0',0))*H+(g.get('sp',.05)*H*(1 if li in(0,3) else -1))*(1 if li<2 else (1 if li==3 else -1)*(1 if li!=0 else 1));st=g.get('stamp') and li==2;q=0
            if st:p=(f/n*3)%1;q=np.exp(-((p-.5)/.09)**2)
            feet.append((np.array([r.sole[li][0]*G.get('narrow',.92),q*.16*H,z0+q*.05*H]),-np.arctan2(z0-r.J[10+li*4][2],r.J[10+li*4][1])+q*1.1,q*.5))
        br=.004*H*s(w*3);nk,nk2,hd=g.get('neck',(0,0,0));mv=g.get('mv',.05);ch=g.get('chew',0)
        rot={'pelvis':rx(g.get('pel',0)),'spine':rx(.3*g.get('pel',0)),'chest':rx(g.get('che',0)),'neck1':rx(nk+.02*s(w*2)+ch*.05*s(w*5))@ry(mv*s(w)+.25*mv*ev[f,2]),'neck2':rx(nk2)@ry(mv*s(w)+.6*g.get('lk',.3)*ev[f,2]),'head':rx(hd+ch*.05*s(w*9))@ry(.5*mv*s(w*2+1)+g.get('lk',.3)*ev[f,2]),
             'earL':rz(-.55*ev[f,0]+g.get('ear',0))@ry(.3*s(w*2)),'earR':rz(.55*ev[f,1]-g.get('ear',0))@ry(-.3*s(w*3)),'tail1':rx(g.get('tl',0))@rz(.10*s(w*2)+.55*ev[f,3]),'tail2':rz(.15*s(w*2-.6)+.7*ev[f,3])}
        out.append(r.pose(dict(move=np.array([.006*H*s(w),g.get('dy',-.01)*H+br,g.get('dz',0)*H]),rot=rot,feet=feet)))
    return np.stack(out)
