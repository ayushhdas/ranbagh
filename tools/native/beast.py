#!/usr/bin/env python3
"""Animals: skeleton, movements, repainting for the Indian species, levels of detail, occlusion. Writes public/m/a_<name>.bin and public/t/a_<name>*.
beast.py [look|geo|tex] [names...]"""
import numpy as np,cv2,sys,os,json,rt,mo
from beast_src import raw
from trees import RAW,OUT,shoot,basis,fill
from rig import *
HERE=os.path.dirname(os.path.abspath(__file__));PUB=HERE+'/../../public/m'
def noise(p,s,seed=0):
    """smooth 3-D value noise at points"""
    q=p*s+seed*13.7;i=np.floor(q).astype(np.int64);f=q-i;f=f*f*(3-2*f);h=lambda a:(np.sin((a[...,0]*127.1+a[...,1]*311.7+a[...,2]*74.7+seed*19.)%6283.18)*43758.5453)%1;o=0
    for a in(0,1):
        for b in(0,1):
            for c in(0,1):o=o+h(i+[a,b,c])*(f[...,0] if a else 1-f[...,0])*(f[...,1] if b else 1-f[...,1])*(f[...,2] if c else 1-f[...,2])
    return o
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def objmap(m,N):
    """position and normal of the surface under every texel"""
    u=m['uv'];ix=m['idx'].astype(np.int32);z0=np.zeros(len(ix),np.uint8);o=[]
    for ax in range(3):  # the rasteriser interpolates depth untouched, so each coordinate travels as a depth
        q=np.c_[u[:,0]*N,u[:,1]*N,m['pos'][:,ax]].astype(np.float32);a=rt.raster(N,N,q,m['nrm'],u,ix,z0,[WH]);o.append(a[...,7])
    return np.stack(o,-1),a[...,4:7],a[...,3]>0
def dilate(c,hit):return fill(c.astype(np.float32),hit.astype(np.float32))
# ------------------------------------------------------------------ repainting (linear-ish work in display space)
def p_chital(c,P,N,hit,r):
    y,z,x=P[...,1],P[...,2],np.abs(P[...,0]);g=c.mean(-1,keepdims=True);t=np.array([.62,.36,.175])*(.45+1.5*g/np.maximum(np.median(g[hit]),.05)*.42);body=ss(.50,.60,y)*ss(.42,.30,z)*(1-ss(.30,.44,z)*ss(.95,1.05,y));c=c*(1-.8*body[...,None])+t*.8*body[...,None]
    # belly, throat, inner legs pale; dark line along the back
    bl=ss(.575,.53,y)*ss(.45,.50,y)*ss(-.3,-.2,z)*ss(.22,.12,z);c=c+(np.array([.80,.74,.62])-c)*(bl*.8)[...,None]
    top=ss(.025,.012,x)*ss(.80,.84,y)*body;c=c*(1-.45*top[...,None])
    # white spots in loose rows along the flanks and rump
    zs=(z+.55)/.072;row=(y-.575-.05*np.sin(z*5))/.052;k=np.zeros(z.shape);
    for a in(-1,0,1):
        for b in(-1,0,1):
            i=np.floor(zs)+a;j=np.floor(row)+b;h=np.modf(np.abs(np.sin(i*12.99+j*78.23+np.sign(P[...,0])*37.7)*43758.5))[0];h2=np.modf(h*91.7)[0];cx=i+.5+.5*(j%2)+(h-.5)*.45;cy=j+.5+(h2-.5)*.35;d=np.hypot((zs-cx)*.072,(row-cy)*.052);k=np.maximum(k,ss(1.,.55,d/(.0135+.006*h)))
    fl=body*ss(.565,.60,y)*ss(.030,.045,x)*ss(.34,.24,z)*ss(-.50,-.46,z)*(1-ss(.84,.87,y)*.3);c=c+(np.array([.93,.88,.78])-c)*(k*fl*.92)[...,None];return c
def p_gaur(c,P,N,hit,r):
    y,z,x=P[...,1],P[...,2],np.abs(P[...,0]);g=c.mean(-1,keepdims=True);b=np.array([.105,.080,.066])*(.42+.9*g/np.median(g[hit]));b=b*(.8+.35*ss(.7,1.7,y)[...,None]);hd=r.head(P);c=b
    leg=np.zeros(y.shape);lg=r.onleg(P)
    for li in range(4):
        K=r.J[12+li*4];d=np.hypot(P[...,0]-K[0],P[...,2]-(K[2]+(r.J[13+li*4][2]-K[2])*np.clip((K[1]-y)/(K[1]-r.J[13+li*4][1]),0,1)));leg=np.maximum(leg,ss(.24,.17,d)*ss(K[1]+.10,K[1]+.02,y+.05*noise(P,9,3))*(lg if 'LR'[li%2]==r.ls and li>1 else (1-lg)*ss(1.05,.95,z)))
    hoof=ss(.13,.09,y-r.lift(P));wh=np.array([.74,.66,.50])*(.72+.5*g/np.median(g[hit])*.5);c=c*(1-leg[...,None])+wh*leg[...,None];c=c*(1-.8*(hoof*leg)[...,None]);fo=hd*ss(.95,1.1,z)*0
    hn=r.horn(P);tip=ss(.44,.56,x);ba=ss(.40,.26,x)[...,None];hc=(np.array([.50,.47,.36])*(1-ba)+np.array([.27,.235,.19])*ba)*(1-tip[...,None])+np.array([.07,.06,.055])*tip[...,None];hc=hc*(.75+.5*noise(P,30,5)[...,None]);return c*(1-hn[...,None])+hc*hn[...,None]
def p_boar(c,P,N,hit,r):
    y,z=P[...,1],P[...,2];g=c.mean(-1,keepdims=True)/np.median(c.mean(-1)[hit]);st=noise(P*[1.,1.,.16],85,2)*.6+noise(P*[1.,1.,.3],190,4)*.4;b=np.array([.205,.165,.128])*(.45+.55*np.clip(g,0,2.2))*(.55+.9*st[...,None]);gr=ss(.35,.9,noise(P,7,8));b=b*(1-.35*gr[...,None])+np.array([.36,.31,.25])*(.5+.8*st[...,None])*.35*gr[...,None];dk=ss(.34,.22,y)*ss(.75,.6,z);b=b*(1-.45*dk[...,None]);tk=r.tusk(P);return b*(1-tk[...,None])+np.array([.78,.72,.58])*tk[...,None]
def p_chinkara(c,P,N,hit,r):return c*np.array([1.02,.98,.92])
def p_macaque(c,P,N,hit,r):
    f=ss(.18,.26,c[...,0]-c[...,2]*1.02);g=c.mean(-1,keepdims=True);return c*(np.array([.92,.84,.70])*(1-f[...,None])+np.array([1.,.92,.90])*f[...,None])
def p_mugger(c,P,N,hit,r):
    g=c.mean(-1,keepdims=True)/np.median(c.mean(-1)[hit]);y=P[...,1];b=np.array([.27,.245,.165])*(.35+.75*np.clip(g,0,2.4));band=ss(.45,.62,noise(P*[.6,1,1],5,3));b=b*(1-.35*band[...,None]);be=ss(.16,.08,y)*ss(.2,-.3,N[...,1]);return b*(1-be[...,None])+np.array([.62,.56,.40])*(.6+.4*g)*be[...,None]
def p_nilgai(c,P,N,hit,r):
    """blue-grey bull: dark legs with white rings above the hooves, white throat bib, dark mane line"""
    k=1.60;P=P/k;y,z,x=P[...,1],P[...,2],np.abs(P[...,0]);g=c.mean(-1,keepdims=True)/np.median(c.mean(-1)[hit]);b=np.array([.300,.305,.315])*(.55+.45*np.clip(g,0,1.8))*(.86+.28*noise(P,22,4)[...,None]);fc=ss(.40,.52,z)*ss(.9,1.,y);b=b*(1-.30*fc[...,None]);lg=ss(.50,.36,y);b=b*(1-.62*lg[...,None])
    for a,w in((.075,.012),(.115,.010)):b=b+(np.array([.80,.78,.72])-b)*(ss(w,w*.5,np.abs(y-a))*.85)[...,None]
    hf=ss(.055,.04,y);b=b*(1-.8*hf[...,None]);bib=ss(.035,.02,x)*ss(.88,.91,y)*ss(1.0,.97,y)*ss(.30,.33,z);b=b+(np.array([.82,.80,.75])-b)*(bib*.8)[...,None];mn=ss(.020,.010,x)*ss(.84,.90,y)*ss(.42,.30,z)*ss(.0,.1,z);b=b*(1-.6*mn[...,None]);dark=(c.max(-1)<.14)&(z>.40);b=np.where(dark[...,None],c,b);hn=ss(1.175,1.19,y)*ss(.07,.055,x)*(z>.33);return b*(1-hn[...,None])+np.array([.06,.055,.05])*hn[...,None]
def p_hind(c,P,N,hit,r):return p_chital(c,P/.9,N,hit,r)*np.array([1.03,1.03,1.03])
def p_bear(c,P,N,hit,r):
    """sloth bear: long black coat, pale muzzle, cream V on the chest"""
    y,z,x=P[...,1],P[...,2],np.abs(P[...,0]);g=c.mean(-1,keepdims=True)/np.median(c.mean(-1)[hit]);st=noise(P*[1,.25,.5],70,2)*.6+noise(P*[1,.3,.6],150,3)*.4;b=np.array([.062,.054,.050])*(.35+.65*np.clip(g,0,2.2))*(.45+1.2*st[...,None]);mz=ss(.49,.54,z)*ss(.72,.66,y);b=b+(np.array([.40,.345,.27])*(.6+.4*g)-b)*(mz*.85)[...,None];ns=ss(.625,.632,z)*ss(.585,.60,y);b=b*(1-.92*ns[...,None]);v=ss(.030,.016,np.abs((y-.34)-x*1.1-.02))*ss(.17,.14,x)*ss(.3,.5,N[...,2])*ss(.20,.25,z);b=b+(np.array([.72,.63,.46])-b)*(v*.8)[...,None];cl=ss(.03,.02,y)*ss(.02,.04,z-np.where(z>.05,.36,-.35))*0;return b
# ------------------------------------------------------------------ joints (z,y) read from the side views, movement numbers in metres and seconds
QW=dict(ph=[0,.5,.75,.25],fold=(.35,.95));GA=dict(ph=[0,.12,.52,.40],fold=(.75,1.5))
SP=dict(
 chital=dict(src='chital',paint=p_chital,tris=(7000,2300,650),spec=dict(pelvis=(-.34,.80),spine=(-.12,.80),chest=(.12,.78),neck1=(.23,.79),neck2=(.33,.93),head=(.415,1.075),nose=(.62,1.0),earL=(.05,.36,1.165),earR=(-.05,.36,1.165),ear=(.10,.05,-.01),tail1=(-.46,.855),tail2=(-.54,.85),midz=-.1,H=dict(u=(-.36,.76),l=(-.255,.56),k=(-.44,.355),f=(-.39,.07)),F=dict(u=(.20,.69),l=(.14,.53),k=(.165,.29),f=(.165,.06)),radb=np.array([.13,.14,.14,.09,.07,.09,.03,.03,.03,.03]+[.11,.06,.03,.03]*2+[.09,.05,.03,.03]*2),hard=[lambda V:(V[:,1]>1.16)&(abs(V[:,0])<.16)&~((V[:,1]<1.24)&(abs(V[:,0])>.055)&(V[:,2]<.40)),lambda V:V[:,2]>.47]),
   G=dict(walk=dict(QW,T=1.05,v=1.0,duty=.64,lift=.11,nod=.045,bob=.008),run=dict(GA,T=.40,v=8.6,duty=.24,lift=.30,pit=.065,pp=.4,flex=.10,fp=.2,bob=.055,bf=.5,bp=.6,nk=.12,hd=-.1,tl=.9,nod=.06,nf=.5),graze=dict(neck=(1.42,.74,-.62),che=.17,chew=1,mv=.10,sp=.09,lk=.12),stand=dict(neck=(-.02,0,.03),mv=.10,lk=.55),alert=dict(neck=(-.26,-.12,.26),mv=.015,lk=.06,ear=.35,tl=1.2,stamp=1))),
 chinkara=dict(src='doe',paint=p_chinkara,tris=(6500,2100,600),spec=dict(pelvis=(-.34,.61),spine=(-.14,.61),chest=(.08,.58),neck1=(.17,.585),neck2=(.27,.67),head=(.345,.735),nose=(.46,.56),earL=(.045,.33,.755),earR=(-.045,.33,.755),ear=(.09,.05,-.01),tail1=(-.405,.635),tail2=(-.435,.54),midz=-.1,H=dict(u=(-.355,.57),l=(-.265,.42),k=(-.42,.27),f=(-.37,.06)),F=dict(u=(.12,.51),l=(.06,.40),k=(.065,.225),f=(.08,.05)),radb=np.array([.10,.11,.11,.07,.055,.07,.03,.03,.02,.02]+[.09,.05,.022,.022]*2+[.075,.045,.022,.022]*2),hard=[lambda V:(V[:,1]>.80)&(abs(V[:,0])<.12)&(V[:,2]>.27),lambda V:V[:,2]>.39]),
   G=dict(walk=dict(QW,T=.92,v=.92,duty=.62,lift=.12,bob=.008),run=dict(GA,T=.36,v=9.4,duty=.22,lift=.30,pit=.065,pp=.4,flex=.11,fp=.2,bob=.07,bf=.5,bp=.6,nk=.05,nod=.06,nf=.5),graze=dict(neck=(.95,.62,-.30),che=.10,chew=1,mv=.10,sp=.09,lk=.12),stand=dict(neck=(-.10,-.05,.08),mv=.10,lk=.5),alert=dict(neck=(-.35,-.2,.35),mv=.015,lk=.06,ear=.3,stamp=1))),
 boar=dict(src='boar',paint=p_boar,tris=(6000,2100,600),spec=dict(pelvis=(-.52,.64),spine=(-.20,.62),chest=(.18,.62),neck1=(.32,.68),neck2=(.44,.71),head=(.55,.73),nose=(.92,.42),earL=(.10,.60,.86),earR=(-.10,.60,.86),ear=(.09,.08,0),tail1=(-.69,.70),tail2=(-.755,.52),midz=-.2,H=dict(u=(-.56,.60),l=(-.49,.43),k=(-.635,.27),f=(-.62,.07)),F=dict(u=(.28,.54),l=(.22,.36),k=(.27,.20),f=(.285,.06)),radb=np.array([.17,.19,.19,.16,.15,.14,.035,.035,.02,.02]+[.14,.08,.045,.04]*2+[.12,.07,.045,.04]*2),hard=[lambda V:V[:,2]>.66],rad=.09),
   G=dict(walk=dict(QW,T=.80,v=1.05,duty=.62,lift=.10,nod=.05,bob=.010),run=dict(GA,T=.34,v=6.6,duty=.27,lift=.24,pit=.06,pp=.4,flex=.07,fp=.2,bob=.045,bf=.5,bp=.6,nod=.06,nf=.5,tl=-1.6),graze=dict(neck=(.30,.16,-.10),che=.10,chew=1.2,mv=.14,sp=.07,lk=.22,tl=.1),stand=dict(neck=(0,0,.05),mv=.07,lk=.35),alert=dict(neck=(-.12,-.06,.05),mv=.02,lk=.06,ear=.25,tl=-1.3))),
 gaur=dict(src='gaur',paint=p_gaur,tris=(7600,2400,650),spec=dict(pelvis=(-1.12,1.40),spine=(-.55,1.36),chest=(.25,1.32),neck1=(.66,1.30),neck2=(.90,1.17),head=(1.10,1.02),nose=(1.30,.42),earL=(.30,1.16,.98),earR=(-.30,1.16,.98),ear=(.24,-.03,-.02),tail1=(-1.42,1.60),tail2=(-1.52,1.05),midz=-.3,H=dict(u=(-1.12,1.25),l=(-.92,.90),k=(-1.30,.56),f=(-1.20,.16)),F=dict(u=(.52,1.12),l=(.38,.80),k=(.48,.45),f=(.52,.15)),radb=np.array([.42,.46,.46,.36,.32,.24,.05,.05,.05,.05]+[.32,.17,.10,.10]*2+[.28,.16,.10,.10]*2),hard=[lambda V:(V[:,2]>1.17)|((V[:,2]>1.08)&(V[:,1]<.66))|((abs(V[:,0])>.42)&(V[:,2]>.8)&(V[:,1]>.8))],rad=.10),
   G=dict(walk=dict(QW,T=1.5,v=1.0,duty=.66,lift=.085,nod=.03,bob=.008,nk=-.40,nk2=-.22,hd=.0),run=dict(ph=[0,.5,.55,.05],fold=(.55,1.0),T=.62,v=5.6,duty=.36,lift=.16,pit=.05,pp=.4,flex=.05,fp=.2,bob=.03,bf=1,bp=.6,nk=-.34,nk2=-.16,hd=-.05,nod=.05,tl=-.9),graze=dict(neck=(.04,.10,.05),chew=1,mv=.05,sp=.07,lk=.06),stand=dict(neck=(-.44,-.26,.02),mv=.05,lk=.25),alert=dict(neck=(-.56,-.34,-.02),mv=.015,lk=.05,ear=.12)),lift=True))
import copy
SP['hind']=copy.deepcopy(SP['chital']);SP['hind'].update(paint=p_hind,cut=True,scale=.90,tris=(6200,2100,600))
SP['nilgai']=copy.deepcopy(SP['chital']);SP['nilgai'].update(paint=p_nilgai,cut=True,scale=1.60,tris=(6200,2100,600));SP['nilgai']['G'].update(walk=dict(QW,T=1.25,v=1.15,duty=.64,lift=.10,nod=.045,bob=.008),run=dict(GA,T=.50,v=8.8,duty=.26,lift=.26,pit=.06,pp=.4,flex=.07,fp=.2,bob=.045,bf=.5,bp=.6,nk=.10,hd=-.08,tl=.3,nod=.05,nf=.5))
SP['bear']=dict(src='bear',paint=p_bear,tris=(8000,2600,700),spec=dict(pelvis=(-.42,.62),spine=(-.15,.60),chest=(.12,.60),neck1=(.26,.62),neck2=(.36,.65),head=(.42,.66),nose=(.64,.60),earL=(.10,.42,.79),earR=(-.10,.42,.79),ear=(.05,.05,0),tail1=(-.58,.64),tail2=(-.61,.60),midz=-.15,H=dict(u=(-.44,.52),l=(-.36,.33),k=(-.50,.13),f=(-.44,.055)),F=dict(u=(.20,.50),l=(.10,.32),k=(.14,.13),f=(.18,.055)),radb=np.array([.24,.25,.25,.20,.18,.18,.035,.035,.04,.04]+[.18,.12,.08,.06]*2+[.16,.11,.08,.06]*2),hard=[lambda V:(V[:,2]>.50)],rad=.13,xu=.8),
   G=dict(walk=dict(ph=[0,.5,.75,.25],fold=(.25,.45),T=1.25,v=.85,duty=.66,lift=.07,nod=.06,bob=.012,roll=.06,yaw=.07),run=dict(ph=[0,.14,.55,.42],fold=(.45,.8),T=.52,v=5.2,duty=.32,lift=.16,pit=.08,pp=.4,flex=.10,fp=.2,bob=.05,bf=.5,bp=.6,nod=.08,nf=.5),graze=dict(neck=(.42,.30,.10),che=.08,chew=1.3,mv=.22,sp=.03,lk=.25),stand=dict(neck=(0,0,.08),mv=.14,lk=.35),alert=dict(neck=(-.30,-.18,.10),mv=.05,lk=.10)))
WH=np.full((4,4,4),255,np.uint8)
def load(k):
    s=SP[k];P,M=raw(s['src']);o=0;pos,nrm,uv,idx=[],[],[],[]
    main=max(range(len(P)),key=lambda i:len(P[i]['idx']));T=M[P[main]['mat']]['col'][...,:3].copy();nm=M[P[main]['mat']]['nrm']
    for i,p in enumerate(P):
        u=p['uv']%1.000001 if p['uv'].min()<-.01 or p['uv'].max()>1.01 else p['uv']
        if i!=main:u=np.full_like(u,.004)  # eyes: one dark wet texel in the corner
        pos.append(p['pos']);nrm.append(p['nrm']);uv.append(u);idx.append(p['idx']+o);o+=len(p['pos'])
    if len(P)>1:n=max(T.shape[0]//64,4);T[:n,:n]=(.045,.028,.018)
    m=dict(pos=np.concatenate(pos),nrm=np.concatenate(nrm),uv=np.concatenate(uv).astype(np.float32),idx=np.concatenate(idx));m['pos'],m['nrm'],m['uv'],m['idx']=[np.ascontiguousarray(a) for a in(m['pos'],m['nrm'],m['uv'],m['idx'])];return m,T,nm
def rescale(s):
    c=s['scale'];q=dict(s['spec']);t=lambda v:tuple(np.array(v)*c);
    for n,v in q.items():
        if n in BODY+['nose','ear']:q[n]=t(v)
        elif n in 'HF':q[n]={a:t(b) for a,b in v.items()}
        elif n in('midz','radb'):q[n]=v*c
        elif n=='hard':q[n]=[(lambda f:lambda V:f(V/c))(f) for f in v]
    s=dict(s,spec=q);return s
def shape(k,m):
    """small changes of build: the African models become their Indian relatives"""
    p=m['pos'];x,y,z=p.T.copy()
    if SP[k].get('cut'):antlers(m,k=='nilgai')
    if k=='nilgai':p[:,1]+=.055*ss(-.25,.25,z)*ss(.45,.75,y);p[:,1]-=.03*ss(-.1,-.4,z)*ss(.6,.85,y)
    if 'scale' in SP[k]:m['pos']*=np.float32(SP[k]['scale']);SP[k]=rescale(SP[k])
    if k=='gaur':
        hn=(abs(x)>.13)&(z>1.02)&(y>.80)&(abs(x)+ (y-.9)*.0>.13);t=np.clip((abs(x)-.30)/.52,0,1)*hn;ear=(abs(x)>.24)&(z<1.06)
        t=np.where(ear,0,t);p[:,1]+=t**1.35*.40;p[:,0]*=1-.36*t;p[:,2]-=t*.10
        dl=(z>.70)&(abs(x)<.12)&(y<.78);p[:,1]=np.where(dl&(z<1.08),y+(.86-y)*.55*ss(1.10,.98,z)*ss(.70,.80,z),p[:,1]);hump=np.exp(-((z-.25)/.55)**2)*ss(1.3,1.8,y);p[:,1]+=hump*.10
    if k=='boar':
        head=ss(.60,.80,z);p[:,0]*=1-.22*head*ss(.2,.02,abs(abs(x)-0)*0);cr=ss(.055,.0,abs(x))*ss(.70,.80,y)*ss(-.45,-.1,z)*ss(.62,.5,z);p[:,1]+=cr*.055
        tk=(abs(x)>.095)&(z>.74)&(y<.60);bx=np.sign(x)*.085;f=np.where(tk,.42,1.);p[:,0]=np.where(tk,bx+(p[:,0]-bx)*f,p[:,0]);p[:,1]=np.where(tk,.47+(p[:,1]-.47)*f,p[:,1]);tl=z<-.72;p[:,2]=np.where(tl,-.72+(p[:,2]+.72)*.62,p[:,2])
    return m
def trim(m,keep):
    """drop triangles, close the hole with a small cone so that what is left of an antler ends in a point"""
    ix=m['idx'][keep];u,inv=np.unique(ix,return_inverse=True);
    for q in('pos','nrm','uv'):m[q]=np.ascontiguousarray(m[q][u])
    m['idx']=inv.reshape(-1,3).astype(np.int64);return m
def antlers(m,nil):
    """hinds have none; the nilgai bull keeps two short spikes"""
    p=m['pos'];x,y,z=p.T;V,F,inv=weld(p,m['idx']);e=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);up=V[:,1]>1.17;e=e[up[e].all(1)];from scipy.sparse import csr_matrix as cs,csgraph
    lab=csgraph.connected_components(cs((np.ones(len(e)),(e[:,0],e[:,1])),(len(V),)*2),False)[1];on=np.isin(lab,np.unique(lab[V[:,1]>1.30]))&up;ea=on&(np.abs(V[:,0])>.05)&(V[:,1]<1.27);print('   antler',on.sum(),'z range low part',V[ea][:,2].min().round(3) if ea.any() else '');t=on[inv]
    if nil:
        for s_ in(1,-1):
            k=t&(np.sign(x)==s_);b=p[k];ba=np.array([s_*.035,1.165,.385]);d=np.array([s_*.12,1.,.16]);d/=np.linalg.norm(d);h=((p[k]-ba)@d).clip(0,None);r=(p[k]-ba)-h[:,None]*d;q=np.linalg.norm(r,axis=1,keepdims=True)+1e-9;hh=.13*(1-np.exp(-h/.05));p[k]=ba+d*hh[:,None]+r/q*np.minimum(q,.0135*(1-hh/.135)[:,None]+.001)
        return m
    p[t]=np.stack([x[t]*.62+np.sign(x[t])*.012,1.163+(y[t]-1.163)*.02,.385+(z[t]-.385)*.30],1);return m
def weld(p,f):
    _,a,b=np.unique(np.round(p*2e4).astype(np.int64),axis=0,return_index=True,return_inverse=True);b=b.reshape(-1);F=b[f];ok=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2]);return p[a].astype(np.float64),F[ok],b
def rigged(k,m):
    s=SP[k];V,F,inv=weld(m['pos'],m['idx']);sp_=dict(s['spec'])
    if s.get('lift'):  # one foreleg is raised in the file: find its joints by hand
        sd=-1;x=.30;sp_['lift']={'FR':dict(u=[-.27,1.12,.60],l=[-.30,.74,.62],k=[-.31,.60,.98],f=[-.31,.26,1.0],s=[-.31,.05,1.02],len=[.72])}
    r=Rig(V,F,sp_);r.sel=inv;r.ji,r.jw=r.ji[inv],r.jw[inv]
    from scipy.spatial import cKDTree
    if s.get('lift'):t=cKDTree(V);r.ls='L' if sd>0 else 'R';r.onleg=lambda P:np.where(np.isfinite(P[...,0]),r.leg[t.query(np.nan_to_num(P,nan=0,posinf=0,neginf=0).reshape(-1,3).clip(-9,9))[1]].reshape(P.shape[:-1]),False).astype(float)
    J=r.J;r.head=lambda P:ss(1.,1.15,P[...,2]);r.lift=lambda P:r.onleg(P)*.07 if k=='gaur' else 0;r.horn=lambda P:ss(.17,.24,np.abs(P[...,0]))*ss(.80,.86,P[...,1])*ss(1.02,1.10,P[...,2]) if k=='gaur' else 0;r.tusk=lambda P:ss(.088,.098,np.abs(P[...,0]))*ss(.72,.76,P[...,2])*ss(.60,.54,P[...,1])
    return r
def clips(k,r):G=SP[k]['G'];return {**{q:gait(r,G,q) for q in('walk','run')},**{q:still(r,G,q,9. if q=='stand' else 7. if q=='graze' else 4.) for q in('stand','graze','alert')}}
FPS=dict(walk=20,run=20,stand=12,graze=12,alert=12)
def skin(B,p,ji,jw,n=None):
    M=(B[ji]*jw[...,None,None]).sum(1);q=np.einsum('nij,nj->ni',M[:,:,:3],p)+M[:,:,3]
    if n is None:return q
    u=np.einsum('nij,nj->ni',M[:,:,:3],n);return q,u/np.linalg.norm(u,axis=1,keepdims=True)
def sheet(k,m,T,ji,jw,C,name,hs,az=1.25,cols=6,sh=None):
    im=[];t4=np.dstack([T*255,np.full(T.shape[:2],255)]).astype(np.float32);sh=sh or [('stand',0),('stand',.5),('graze',.2),('alert',.17),('walk',0),('walk',.25),('walk',.5),('walk',.75),('run',0),('run',.25),('run',.5),('run',.75)]
    for q,u in sh:
        if q not in C:continue
        B=C[q][int(u*len(C[q]))];p,n=skin(B,m['pos'],ji,jw,m['nrm']);z=np.array([np.sin(az),.12,np.cos(az)]);R=np.stack(basis(z,np.array([0,1.,0])));g=np.array([[-3,0,-3],[3,0,-3],[3,0,3],[-3,0,3]],np.float32);o=shoot([(p.astype(np.float32),n.astype(np.float32),m['uv'],m['idx'],t4),(g,np.tile([0,1.,0],(4,1)).astype(np.float32),np.zeros((4,2),np.float32),np.array([[0,2,1],[0,3,2]]),np.full((4,4,4),130,np.float32))],R,np.array([0,hs*.82,0]),hs,330,2);nn=o[...,4:7]@R;l=np.clip(nn@np.array([.45,.75,.3]),0,1)*.85+.42;a=(o[...,:3]*l[...,None]).clip(0,255);a[o[...,3]==0]=165;a=cv2.resize(a,(330,330),interpolation=cv2.INTER_AREA).copy();cv2.putText(a,f'{k} {q} {u}',(5,14),0,.42,(0,0,0),1);im.append(a)
    while len(im)%cols:im.append(np.zeros((330,330,3)))
    cv2.imwrite(f'/home/user/scratch/{name}.jpg',np.vstack([np.hstack(im[i:i+cols]) for i in range(0,len(im),cols)])[...,::-1].astype(np.uint8),[1,88])
def paint(k,m,T,r,N=1024):
    c=cv2.resize(T,(N,N),interpolation=cv2.INTER_AREA if T.shape[0]>=N else cv2.INTER_CUBIC);P,Nn,hit=objmap(m,N);d=np.clip(SP[k]['paint'](c.astype(np.float64),P.astype(np.float64),Nn,hit,r),0,1);d=np.where(hit[...,None],d,c);w=dilate(d,hit) if hit.mean()<.97 else d;q=np.where(hit[...,None],d,w)
    e=max(N//64,4);q[:e,:e]=np.where((T[:4,:4].max()<.08),(.045,.028,.018),q[:e,:e]);return np.clip(q,0,1).astype(np.float32)
def write(k,m,ji,jw,C,fps,speed,tris,names,par,bind,extra={}):
    """levels of detail, occlusion in the standing pose, bone matrices"""
    I,P,N,U,a,b=mo.order(m['idx'],m['pos'].astype(np.float32),m['nrm'].astype(np.float32),m['uv'],ji.astype(np.float32),jw.astype(np.float32));q,nn=skin((C.get('stand') if 'stand' in C else list(C.values())[0])[0],P,a.astype(int),b,N);mid=rt.mesh(q,U,I,np.zeros(len(I)),[None]);g=np.array([[-6,-.01,-6],[6,-.01,-6],[6,-.01,6],[-6,-.01,6]],float);gm=rt.mesh(g,np.zeros((4,2)),np.array([[0,2,1],[0,3,2]]),np.zeros(2),[None]);E=[1,0,0,0,0,1,0,0,0,0,1,0];sz=np.ptp(q[:,1]);sc=rt.scene([mid,gm],[E,E]);ao=rt.sky(sc,(q+nn*.012*sz).astype(np.float32),nn.astype(np.float32),96,1.2*sz);G={}
    for l,t in enumerate(tris):
        i=I if len(I)<=t else mo.simplify(P,N,U,I,t,.4 if l else .1,opt=8 if l<2 else 8|32,wn=.12*sz/8,wu=.25*sz/8)[0]
        i,p,n,u,ja,wa,oo=mo.order(i,P,N,U,a,b,ao.astype(np.float32));wa=np.round(wa*255);wa[:,0]+=255-wa.sum(1);G[f'l{l}']=dict(pos=p.astype(np.float32),nrm=np.c_[np.round(n*127),np.round(np.clip(oo,0,1)*127)].astype(np.int8),uv=np.round(np.clip(u,0,1)*65535).astype(np.uint16),ji=ja.astype(np.uint8),jw=wa.clip(0,255).astype(np.uint8),idx=i.astype(np.uint16).reshape(-1));print('  l',l,len(i),'tris',len(p),'verts',end='')
    for c,A in C.items():G['c_'+c]=dict(b=A.astype(np.float32).reshape(-1))
    print('\n ',k,'bytes',mo.pack(f'{PUB}/a_{k}.bin',dict(names=names,parents=par,bind=np.round(bind,4).tolist(),fps={c:fps[c] for c in C},clips={c:len(A) for c,A in C.items()},speed=speed,lo=q.min(0).round(3).tolist(),hi=q.max(0).round(3).tolist(),**extra),G))
def textures(k,T,nm,N=1024):
    import tex as X
    X.save('a_'+k,[np.dstack([T,np.ones(T.shape[:2],np.float32)])],'6x6',True)
    if nm is None:
        g=X.fur(np.dstack([T,T[...,:1]]),1.2)[...,:3]
    else:g=cv2.resize(nm[...,:3],(N,N),interpolation=cv2.INTER_AREA)
    X.save('a_'+k+'_n',[X.nrm4(cv2.resize(g,(512,512),interpolation=cv2.INTER_AREA))],'6x6',False)
if __name__=='__main__':
    a=sys.argv[1:];do=[x for x in a if x in('look','geo','tex')] or ['look','geo','tex']
    for k in [x for x in a if x in SP] or SP:
        m,T,nm=load(k);m=shape(k,m);r=rigged(k,m);C=clips(k,r);T2=paint(k,m,T,r);print(k,'tris',len(m['idx']),'tex',T.shape,nm is not None and nm.shape,'joints ok')
        if 'look' in do:sheet(k,m,T2,r.ji,r.jw,C,'b_'+k,np.ptp(m['pos'],axis=0).max()*.56)
        if 'geo' in do:g=SP[k]['G'];write(k,m,r.ji,r.jw,C,FPS,dict(walk=g['walk']['v'],run=g['run']['v']),SP[k]['tris'],NAMES,PAR,r.J)
        if 'tex' in do and k!='hind':textures(k,T2,nm if nm is not None and nm is not False else None)  # hinds share the stag's skin
