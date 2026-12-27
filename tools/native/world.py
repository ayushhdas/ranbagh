#!/usr/bin/env python3
"""Designs the 1,024 m reserve: heights, river, tracks, waterhole, masks, and the placement of every tree, shrub and rock.
The middle 512 m is the valley of the first version, unchanged; everything around it is new."""
import numpy as np,cv2,json,os,re
from rim import rim
from scipy.interpolate import splprep,splev
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter,distance_transform_edt
RAW=os.environ.get('RAW','/var/tmp/r');OUT=RAW+'/work';PUB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../public/w');os.makedirs(PUB,exist_ok=True)
N=2049;S=1024.;H=S/2;STEP=S/(N-1);rng=np.random.default_rng(7)
SUN_EL,SUN_AZ=np.radians(25.),np.radians(-17.)# azimuth in the x/z plane, 0 = +x (east), negative = north
SUN=np.array([np.cos(SUN_EL)*np.cos(SUN_AZ),np.sin(SUN_EL),np.cos(SUN_EL)*np.sin(SUN_AZ)])
POOL=np.array([92.,-78.]);POOL_R=26.
def noise0(n,cells,seed,oct=5,g=.5):
    r=np.random.default_rng(seed);o=np.zeros((n,n),np.float32);a=1.;t=0
    for i in range(oct):
        c=int(cells*2**i)+3;q=r.standard_normal((c,c)).astype(np.float32);x=np.linspace(1,c-2.001,n,dtype=np.float32);mx,my=np.meshgrid(x,x);o+=a*cv2.remap(q,mx,my,cv2.INTER_CUBIC);t+=a*a;a*=g
    return o/np.sqrt(t)
def noise(n,cells,seed,oct=5,g=.5):
    """the old valley keeps its own pattern in the middle; the same roughness goes on outside"""
    o=noise0(n,cells*2,seed+1000,oct,g)
    if n!=N:return o
    a=noise0(1025,cells,seed,oct,g);x=np.abs(np.linspace(-H,H,n))[512:1537];w=np.clip((250-np.maximum(x[None],x[:,None]))/60,0,1).astype(np.float32);w=w*w*(3-2*w);o[512:1537,512:1537]=o[512:1537,512:1537]*(1-w)+a*w;return o
# ---- the river: centre line and half width, all at one level
RV=np.array([(-318,-640),(-306,-540),(-292,-440),(-268,-335),(-262,-240),(-286,-140),(-282,-30),(-264,60),(-276,150),(-304,240),(-296,330),(-262,420),(-250,520),(-262,640)],float)
RIVER_Y=-4.4;BRIDGE=(-283.0,-14.0);FORDS=[(-266.0,-328.0),(-290.0,196.0)]
# ---- the new tracks; each end meets another track
ROADS=dict(
 bridge=[(-196,44),(-214,30),(-236,6),(-258,-9),(-283,-14),(-308,-19),(-340,-34),(-372,-62)],
 temple=[(-372,-62),(-394,-104),(-398,-150),(-384,-196),(-362,-232),(-352,-272),(-336,-312),(-300,-330),(-266,-328),(-232,-326),(-196,-338),(-150,-326),(-108,-296),(-76,-256),(-66,-206),(-62,-150),(-54,-96),(-50,-40),(-46,0),(-40,34)],
 meadow=[(112,-34),(132,-62),(152,-100),(146,-150),(120,-200),(124,-256),(160,-304),(220,-338),(290,-344),(346,-312),(372,-256),(366,-200),(336,-152),(312,-104),(300,-50),(286,0),(256,38),(220,52),(190,50)],
 ridge=[(-76,-256),(-40,-290),(6,-306),(56,-292),(92,-252),(120,-200)],
 bamboo=[(-372,-62),(-404,-20),(-416,36),(-402,92),(-412,146),(-386,192),(-340,206),(-290,196),(-250,190),(-222,214)],
 banyan=[(-200,96),(-216,134),(-222,170),(-222,214),(-212,262),(-180,306),(-130,332),(-74,336),(-24,316),(10,280),(26,232),(20,180),(-2,142),(-14,112)],
 fields=[(166,92),(200,122),(236,160),(262,208),(270,262),(262,316),(226,358),(168,378),(110,364),(62,332),(26,232)],
 east=[(286,0),(330,24),(368,66),(384,124),(376,184),(338,226),(296,246),(270,262)])
SITE=dict(temple=(-404.0,-262.0),tower=(318.0,-236.0),machan=(322.0,306.0),village=(236.0,322.0),shrine=(-112.0,356.0),hideout=(-428.0,330.0))
OPEN=[(268,-232,150,1.),(330,318,88,1.),(-398,-262,40,1.),(180,352,46,.8),(-30,-206,34,.8),(396,60,52,.9),(-150,250,48,.85),(-430,330,17,1.),(60,-420,60,.8),(-112,352,20,1.),(-330,210,26,1.)]
BAMBOO=[(-398,60,78),(-420,150,66),(-352,150,46),(-236,240,40),(-170,372,54),(420,-60,46),(-440,-120,40),(60,250,34)]
def ROUTE():
    return [(float(a),float(b)) for a,b in re.findall(r'\{ x: (-?[\d.]+), z: (-?[\d.]+)',open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../src/tiger.ts')).read().split('this.route = [')[1].split('];')[0])]
def dense(P):
    P=np.array(P,float);k,_=splprep(P.T,s=0,k=3);q=np.stack(splev(np.linspace(0,1,4000),k),1);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];return np.stack([np.interp(np.linspace(0,d[-1],int(d[-1])),d,q[:,i]) for i in(0,1)],1)
CP=np.array([(-196,44),(-160,30),(-118,36),(-78,46),(-40,34),(0,8),(40,-14),(74,-30),(112,-34),(150,-22),(184,8),(190,50),(166,92),(122,112),(74,118),(30,104),(-14,112),(-58,136),(-108,140),(-160,130),(-200,96),(-208,66)],float)
tck,_=splprep([np.r_[CP[:,0],CP[0,0]],np.r_[CP[:,1],CP[0,1]]],s=0,per=True);t=np.linspace(0,1,6000);tr=np.stack(splev(t,tck),1);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(tr,axis=0),axis=1))];L=d[-1];M=int(L);tr=np.stack([np.interp(np.linspace(0,L,M,False),d,tr[:,i]) for i in(0,1)],1)
xs=np.linspace(-H,H,N);X,Z=np.meshgrid(xs.astype(np.float32),xs.astype(np.float32))
def nearest(P):
    """distance to and index of the closest of the points, for the whole map, a strip at a time"""
    k=cKDTree(P);D=np.empty((N,N),np.float32);I=np.empty((N,N),np.int32)
    for a in range(0,N,128):d,i=k.query(np.stack([X[a:a+128].ravel(),Z[a:a+128].ravel()],1));D[a:a+128]=d.reshape(-1,N);I[a:a+128]=i.reshape(-1,N)
    return D,I
# the safari camp: a yard beside the great rain tree, joined to the loop by a drive-through spur
YARD=(139.5,121.6,11.5,5.6);PARK=(139.0,120.0);i0,i1=[int(np.hypot(tr[:,0]-a,tr[:,1]-b).argmin()) for a,b in((166,94),(112,114.2))]
SPC=np.array([tr[i0-5],tr[i0],(156.5,109.8),(149.5,117.2),PARK,(129.5,119.6),(121,116.6),tr[i1],tr[i1+5]]);sk,_=splprep(SPC.T,s=0,k=3);sq=np.stack(splev(np.linspace(0,1,800),sk),1);sd=np.r_[0,np.cumsum(np.linalg.norm(np.diff(sq,axis=0),axis=1))];SPUR=np.stack([np.interp(np.linspace(0,sd[-1],int(sd[-1])),sd,sq[:,i]) for i in(0,1)],1)
# solid things in camp: x, z, radius
FOOT=[(124.6,133.4,4.6),(155.0,126.2,2.5),(157.2,133.6,2.5),(153.6,140.4,2.5)]
if __name__=='__main__':
    print('track length',round(L))
    far_=np.clip((np.maximum(abs(X),abs(Z))-215)/90,0,1);far_=far_*far_*(3-2*far_)
    h=noise(N,3,1,4)*(2.6+1.9*far_)+noise(N,22,2,4)*(.28+.12*far_)
    edge_=np.maximum(abs(X),abs(Z))+noise(N,5,71,3)*16;h+=np.clip((edge_-440)/70,0,3)**1.5*8;dp=np.hypot((X-POOL[0])/1.25,Z-POOL[1])+noise(N,14,5,3)*2.2
    h-=3.4*np.exp(-(np.hypot(X-POOL[0],Z-POOL[1])/70)**2);ka=np.exp(-(np.hypot(X-205,Z+20)/42)**2);kb=np.exp(-(np.hypot(X+470,Z+60)/52)**2)+np.exp(-(np.hypot(X-52,Z+452)/60)**2)+np.exp(-(np.hypot(X-448,Z-250)/46)**2);h+=ka*6*(1+.4*noise(N,30,9,3))+kb*13*(1+.35*noise(N,26,19,4))
    tx_,tz_=SITE['temple'];h+=5.5*np.exp(-(np.hypot(X-tx_,Z-tz_)/60)**2)*1.
    # river valley: broad fall towards the water, sand banks, uneven bed
    rv=dense(RV);rd,ri=nearest(rv);hw=(9.5+3.2*np.sin(np.arange(len(rv))*.021)+1.8*np.sin(np.arange(len(rv))*.057+1)).astype(np.float32);er=rd-hw[ri]+noise(N,46,81,3)*1.1;vb=np.clip(1-er/62,0,1);vb=vb*vb*(3-2*vb);h=h*(1-.82*vb)+(RIVER_Y+1.9)*.82*vb
    bk=np.clip(1-er/13,0,1);bk=bk*bk*(3-2*bk);h=np.where(er>0,h*(1-bk)+(RIVER_Y+.02+er*.05)*bk,RIVER_Y-1.45*(1-np.exp(er/3.2))+noise(N,60,83,2)*.05)
    road={k:dense(v) for k,v in ROADS.items()};ALL=[tr]+list(road.values())
    for k,p in road.items():  # ends snap onto the track they join
        for e in(0,-1):
            o=np.concatenate([q for m,q in zip(['loop']+list(road),ALL) if m!=k]);j=o[np.hypot(*(o-p[e]).T).argmin()];n_=min(len(p)//3,24);w=(1-np.arange(n_)/n_)[:,None]**2;ii=np.arange(n_) if e==0 else len(p)-1-np.arange(n_);p[ii]=p[ii]+w*(j-p[e])
    off=np.cumsum([0]+[len(q) for q in ALL]);TR=np.concatenate(ALL);td,ti=nearest(TR)
    ix=lambda p:tuple(np.round((p[:,::-1]+H)/STEP).astype(int).clip(0,N-1).T);k=np.ones(41)/41;TH=np.zeros(len(TR))
    def lay(hg):
        for i,q in enumerate(ALL):
            v=hg[ix(q)];v=np.convolve(np.r_[v[-20:],v,v[:20]] if i==0 else np.r_[np.full(20,v[0]),v,np.full(20,v[-1])],k,'valid');TH[off[i]:off[i+1]]=v
        for _ in range(3):  # meet the other track at its own height
            for i in range(1,len(ALL)):
                q=ALL[i];n_=min(len(q)//3,40)
                for e in(0,-1):
                    o=np.r_[np.arange(off[i]),np.arange(off[i+1],len(TR))];j=o[np.hypot(*(TR[o]-q[e]).T).argmin()];ii=off[i]+(np.arange(n_) if e==0 else len(q)-1-np.arange(n_));f=1-np.arange(n_)/n_;f=f*f*(3-2*f);TH[ii]+=f*(TH[j]-TH[ii[0]])
    WL=float(np.median(h[(dp<POOL_R*.8)]))-.2;bowl=np.clip(1-dp/POOL_R,-1,1);h=np.where(dp<POOL_R*1.9,h*(1-np.clip(1.9-dp/POOL_R,0,1)**2)+(WL+.05-bowl*1.5)*np.clip(1.9-dp/POOL_R,0,1)**2,h)
    h=rim(h,np.minimum(dp-POOL_R*.92,er),X,Z,POOL,POOL_R,WL)
    h=h.astype(np.float32);lay(gaussian_filter(h,12));ew=er[ix(TR)];fd=np.min([np.hypot(TR[:,0]-a,TR[:,1]-b) for a,b in FORDS],0);br=np.hypot(TR[:,0]-BRIDGE[0],TR[:,1]-BRIDGE[1])
    fk=np.clip((118-fd)/72,0,1);fk=fk*fk*(3-2*fk);TH=TH+(np.minimum(TH,RIVER_Y-.26+np.maximum(ew,0)*.085)-TH)*fk;print('steepest step along the tracks',max(round(float(np.abs(np.diff(TH[off[i]:off[i+1]])).max()),2) for i in range(len(ALL))),flush=True);DECK=RIVER_Y+2.55;bb=np.clip((62-br)/40,0,1);bb=bb*bb*(3-2*bb);TH=TH*(1-bb)+DECK*bb;wade=(br<15.5)[ti]&(td<6)&(er<4.5)
    th=TH.astype(np.float32);del vb,bk,bowl,rd,ri,edge_
    w=np.clip(1-(td-1.9)/(4.5+3*far_),0,1);w=w*w*(3-2*w)*np.where((br<26)[ti],np.clip((er-1.0)/3.2,0,1),1);h=h*(1-w)+(th[ti]+np.clip((td-1.2)*.05,0,.1))*w;h=h.astype(np.float32)
    # masks
    fn=noise(N,9,21,4);west=np.clip((-30+18*fn-X)/22,0,1)*np.clip((X+250)/20,0,1);ring=np.clip((np.maximum(abs(X),abs(Z))+14*fn-452)/24,0,1);south=np.clip((Z-168+16*fn)/20,0,1)*np.clip((235-Z)/30,0,1)*np.clip((230-abs(X))/20,0,1);gr=np.clip(1-np.hypot(X+5,Z+150)/62+.35*fn,0,1)*1.6
    ring0=np.clip((np.maximum(abs(X),abs(Z))+14*fn-205)/22,0,1);patch_=np.clip(.62+.75*noise(N,7,23,4)+.25*(X<-240),0,1)*ring0;forest=np.clip(np.maximum.reduce([west,ring,south,gr,patch_]),0,1)
    for a,b,r,k_ in OPEN:o=np.clip((r-np.hypot(X-a,Z-b)+fn*9)/16,0,1);forest*=1-o*k_
    bam=np.zeros((N,N),np.float32)
    for a,b,r in BAMBOO:bam=np.maximum(bam,np.clip((r-np.hypot(X-a,Z-b)+fn*10)/14,0,1))
    dw=np.minimum(dp-POOL_R*.92,er);forest*=np.clip((dp-POOL_R*1.35)/12,0,1)*np.clip((er-6)/10,0,1)
    rock=np.clip(np.maximum(ka*1.7,kb*1.45)-.45+.4*noise(N,40,31,3),0,1)*np.clip((td-3)/3,0,1)*np.clip((er-8)/6,0,1)
    mud=np.maximum(np.clip(1-(dp-POOL_R*.92)/11,0,1),np.clip(1-er/9,0,1))
    grass=(1-forest*.86)*np.clip((td-1.55)/1.5,0,1)*np.clip((dp-POOL_R*1.12)/12,0,1)*np.clip((er-3.5)/9,0,1)*(1-rock);field=np.clip((np.hypot(X-330,Z-318)*-1+74)/3,0,1);grass*=np.clip(.72+.5*noise(N,26,41,4),.12,1);mid=np.clip(1-abs(td)/.42,0,1)
    # placement by dart throwing
    def at(m,p):return m[ix(p)]
    def scatter(n,rad,dens,seed,avoid=()):
        g=np.random.default_rng(seed);P=[];cell={}
        for p in g.uniform(-H+2,H-2,(n,2)):
            i=tuple(np.round((p[::-1]+H)/STEP).astype(int));q=dens[i]
            if g.random()>q:continue
            c=(int(p[0]//rad),int(p[1]//rad))
            if any(np.hypot(*(o-p))<rad for a in(-1,0,1) for b in(-1,0,1) for o in cell.get((c[0]+a,c[1]+b),[])):continue
            if any(np.hypot(*(o-p))<rr for A,rr in avoid for o in A):continue
            cell.setdefault(c,[]).append(p);P.append(p)
        return np.array(P)
    RT=ROUTE();rp=np.concatenate([np.linspace(a,b,40) for a,b in zip(RT,RT[1:]+RT[:1])]);cat=np.clip((nearest(rp)[0]-2.6)/.8,0,1)
    SR=dict(temple=30,tower=8,machan=8,village=20,shrine=11,hideout=10);sites=np.ones((N,N),np.float32)
    for n_,(a,b) in SITE.items():sites*=np.clip((np.hypot(X-a,Z-b)-SR[n_])/2,0,1)
    sites*=np.clip((np.hypot(X-BRIDGE[0],Z-BRIDGE[1])-20)/3,0,1)*(1-field)
    hero=np.array([(142.,132.),(-22.,58.),(18.,-52.),(-128.,366.),(252.,-250.),(-96.,-232.),(214.,300.)]);clear=np.clip((td-3.6)/1.2,0,1)*cat*sites*np.clip((er-7)/3,0,1)
    gap=np.clip(.62+.62*noise(N,20,91,3),.0,1)*np.clip(.45+(td-4)/34,.45,1);T=scatter(104000,7.4,(1-.86*bam)*np.clip(forest*1.15-.1,0,1)*gap*clear*(1-np.clip(1-(np.hypot(X-142,Z-132))/14,0,1)),3,[(hero,13)]);lone=scatter(2000,24,(1-forest)*cat*sites*np.clip((er-9)/4,0,1)*np.clip((td-7)/3,0,1)*np.clip((dp-POOL_R*1.5)/6,0,1)*.6,4,[(hero,20)])
    trees=[]
    g=np.random.default_rng(5)
    for p in T:
        e=float(at(forest,p[None])[0]);u=g.random();sp='sal' if u<.62 else 'mahua' if u<.86 else 'mango';trees.append((sp,*p,g.uniform(.8,1.28) if sp=='sal' else g.uniform(.72,1.1),g.uniform(0,6.283)))
    for p in lone:sp=g.choice(['mahua','mango','mahua','sal']);trees.append((sp,*p,g.uniform(.8,1.05),g.uniform(0,6.283)))
    BB=scatter(30000,4.6,np.clip(bam,0,1)*clear*np.clip(.55+.5*noise(N,40,93,3),0,1),13)
    for p in BB:trees.append(('bamboo',*p,g.uniform(.72,1.15),g.uniform(0,6.283)))
    for i,p in enumerate(hero):trees.append(('raintree',*p,[1.05,.9,.82,1.12,.95,.9,.92][i],[.3,2.,4.,1.,2.7,5.1,3.3][i]))
    tp=np.array([(a[1],a[2]) for a in trees]);edge=np.exp(-((forest-.5)/.33)**2)
    sd=(forest*.42+edge*.7+.05)*np.clip((td-2.9)/1.,0,1)*np.clip((dp-POOL_R*1.3)/8,0,1);SB=scatter(25600,2.4,np.clip(sd,0,1)*.62*np.clip(cat+.0,0,1)*sites*np.clip((er-5)/4,0,1)*(1-.6*bam),6);kt=cKDTree(tp);SB=SB[kt.query(SB)[0]>1.1]
    shrubs=[(g.choice(['lantana','lantana','thorn']),*p,g.uniform(.55,1.15),g.uniform(0,6.283)) for p in SB]
    RK=[];rc=np.array([205.,-20.])
    for p in scatter(5200,3.6,np.clip(rock*1.15,0,1)*sites,8):RK.append((int(g.integers(2)),*p,g.uniform(.6,1.9),g.uniform(0,6.283)))
    for p in [(118,-52),(66,-60),(124,-98),(150,120),(60,-104),(-150,44),(-96,30),(30,90)]:
        if at(td,np.array([p]))[0]>3.4 and at(er,np.array([p]))[0]>1:RK.append((int(g.integers(2)),*map(float,p),g.uniform(.5,1.0),g.uniform(0,6.283)))
    for p in scatter(9000,5.,np.clip(1-abs(er-1.5)/3.2,0,1)*np.clip((td-5)/2,0,1)*.32*np.clip((br.min()+np.hypot(X-BRIDGE[0],Z-BRIDGE[1])-14)/4,0,1),12):RK.append((int(g.integers(2)),*p,g.uniform(.35,1.2),g.uniform(0,6.283)))
    LG=[(0,*p,g.uniform(.8,1.3),g.uniform(0,6.283)) for p in scatter(3600,17,np.clip(forest,0,1)*np.clip((td-4.5)/1,0,1)*cat*sites*.5,9) if kt.query(p)[0]>1.8][:190]
    BR=[(int(g.integers(3)),*p,g.uniform(.9,1.6),g.uniform(0,6.283)) for p in scatter(6400,5,np.clip(forest,0,1)*np.clip((td-1.4)/1,0,1)*sites*.5,10)][:1300]
    print('trees',len(trees),'shrubs',len(shrubs),'rocks',len(RK),'logs',len(LG),'branches',len(BR),'water level',round(WL,2),'h',h.min(),h.max())
    # ---- camp: carve the yard and the spur after everything has been placed, so the rest of the valley keeps its layout
    sdist,si=nearest(SPUR);yd=(np.hypot((X-YARD[0])/YARD[2],(Z-YARD[1])/YARD[3])-1)*YARD[3];hc=float(np.mean(h[(yd<2)]));near=np.clip(1-(np.hypot(X-141,Z-127)-17)/13,0,1);near=near*near*(3-2*near);h=h*(1-near)+(hc+(h-hc)*.22)*near
    sh=gaussian_filter(h,8)[ix(SPUR)];w=np.clip(1-(sdist-1.9)/3.5,0,1)*np.clip((td-1.2)/2.5,0,1);w=w*w*(3-2*w);h=h*(1-w)+sh[si]*w;h=h.astype(np.float32)
    yn=yd+noise(N,60,71,3)*.55;tdc=np.where(yn<0,1.13,1.13+yn);td=np.minimum(td,np.where(sdist<1.2,np.where(yd<1.5,np.maximum(sdist,1.13),sdist),np.minimum(sdist,tdc)));td=np.minimum(td,np.maximum(tdc,.0)).astype(np.float32)
    cut=np.clip((np.hypot(X-141,Z-128)-15)/9,0,1);grass*=np.clip((td-1.55)/1.5,0,1)*(.16+.84*cut)
    for a,b,r in FOOT:grass*=np.clip((np.hypot(X-a,Z-b)-r)/.8,0,1)
    for a,b,r in((147.2,124.6,2.9),(133.4,129.4,2.2)):grass*=np.clip((np.hypot(X-a,Z-b)-r)/.8,0,1)
    ok=lambda x,z,m:np.hypot(x-141,z-128)>19+m and at(sdist,np.array([[x,z]]))[0]>2.6+m
    shrubs=[a for a in shrubs if ok(a[1],a[2],0)];RK=[a for a in RK if ok(a[1],a[2],0)];LG=[a for a in LG if ok(a[1],a[2],0)];BR=[a for a in BR if ok(a[1],a[2],0)];trees=[a for a in trees if a[0]=='raintree' or ok(a[1],a[2],1)];print('camp height',round(hc,2),'after camp: trees',len(trees),'shrubs',len(shrubs),'rocks',len(RK))
    # outer hills (coarse, seen through mist)
    ON=201;OS=3000.;ox=np.linspace(-OS/2,OS/2,ON);OX,OZ=np.meshgrid(ox,ox);R=np.hypot(OX,OZ);q=noise(ON,5,51,5);oh=np.clip((R-470)/560,0,1.35)**1.25*np.maximum(62+46*q,14)+q*3;hb=cv2.remap(gaussian_filter(h,4),((OX+H)/STEP).astype(np.float32),((OZ+H)/STEP).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE);b=np.clip((np.maximum(abs(OX),abs(OZ))-H)/70,0,1);b=b*b*(3-2*b);oh=np.where(b>0,hb*(1-b)+(oh+3)*b,hb-1.5).astype(np.float32)
    far=[];g2=np.random.default_rng(77);iz=lambda v:int(round((v+OS/2)/(OS/(ON-1))))
    from scipy.interpolate import RegularGridInterpolator as RI
    fh=RI((ox,ox),oh);fn2=RI((ox,ox),noise(ON,16,61,3))
    P=g2.uniform(-1150,1150,(17000,2));P=P[(np.maximum(abs(P[:,0]),abs(P[:,1]))>H+3)&(np.hypot(P[:,0],P[:,1])<1150)];P=P[fn2(P[:,::-1])>-.75];cw=np.clip(1.3-np.hypot(P[:,0],P[:,1])/1150,.3,1);P=P[g2.random(len(P))<cw]
    for p in P:u=g2.random();far.append((0 if u<.55 else 1 if u<.8 else 2,p[0],float(fh(p[::-1])[0]),p[1],g2.uniform(.8,1.25),g2.uniform(0,6.283)))
    print('far trees',len(far),'outer h',oh.min(),oh.max())
    np.savez(OUT+'/world.npz',h=h,td=td,forest=forest,mud=mud,grass=grass,rock=rock,dp=dp,oh=oh,sun=SUN,WL=WL,er=er,bam=bam,field=field)
    def y(p):
        fx,fz=(p[0]+H)/STEP,(p[1]+H)/STEP;i,j=min(int(fx),N-2),min(int(fz),N-2);a,b=fx-i,fz-j;return float((h[j,i]*(1-a)+h[j,i+1]*a)*(1-b)+(h[j+1,i]*(1-a)+h[j+1,i+1]*a)*b)
    bi=int(np.hypot(road['bridge'][:,0]-BRIDGE[0],road['bridge'][:,1]-BRIDGE[1]).argmin());BD=road['bridge'][bi+6]-road['bridge'][bi-6];BD/=np.linalg.norm(BD)
    J=dict(size=S,n=N,sun=SUN.tolist(),water=dict(x=POOL[0],z=POOL[1],r=POOL_R,y=WL),river=dict(y=RIVER_Y,p=[[round(float(a),1),round(float(b),1),round(float(w_),1)] for (a,b),w_ in zip(rv[::6],hw[::6])]),bridge=dict(x=round(BRIDGE[0]-BD[0]*6,2),z=round(BRIDGE[1]-BD[1]*6,2),y=DECK,d=BD.tolist()),fords=[list(f) for f in FORDS],site={k:[a,b,round(y((a,b)),2)] for k,(a,b) in SITE.items()},roads={k:[[round(float(a),1),round(float(b),1)] for a,b in q[::2]] for k,q in road.items()},track=[[round(float(a),2),round(float(b),2)] for a,b in tr],
      trees={k:[[round(float(a[1]),2),round(y(a[1:3])-.06,2),round(float(a[2]),2),round(float(a[3]),2),round(float(a[4]),2)] for a in trees if a[0]==k] for k in('sal','mahua','mango','raintree','bamboo')},
      shrubs={k:[[round(float(a[1]),2),round(y(a[1:3])-.03,2),round(float(a[2]),2),round(float(a[3]),2),round(float(a[4]),2)] for a in shrubs if a[0]==k] for k in('lantana','thorn')},
      rocks=[[a[0],round(float(a[1]),2),round(y(a[1:3])-.18*a[3],2),round(float(a[2]),2),round(float(a[3]),2),round(float(a[4]),2)] for a in RK],logs=[[a[0],round(float(a[1]),2),round(y(a[1:3])+.05,2),round(float(a[2]),2),round(float(a[3]),2),round(float(a[4]),2)] for a in LG],
      sticks=[[a[0],round(float(a[1]),2),round(y(a[1:3])+.03,2),round(float(a[2]),2),round(float(a[3]),2),round(float(a[4]),2)] for a in BR],far=[[a[0]]+[round(float(v),2) for v in a[1:]] for a in far],outer=dict(n=ON,size=OS),camp=dict(y=hc,park=[PARK[0],PARK[1],-np.pi/2],spur=[[round(float(a),2),round(float(b),2)] for a,b in SPUR],obst=[list(f) for f in FOOT]))
    json.dump(J,open(PUB+'/world.json','w'),separators=(',',':'));np.round((h+20)*640).clip(0,65535).astype('<u2').tofile(PUB+'/h.bin')
    # what the game itself needs to know about a place, every 2 m: metres to the nearest track, cover, water edge
    dq=lambda a:cv2.resize(a.astype(np.float32),None,fx=1,fy=1)[::4,::4];np.stack([np.clip(dq(td)*8,0,255),np.clip(dq(np.maximum(forest,bam*.9))*255,0,255),np.clip(dq(dw)*4+64,0,255),np.clip(dq(field)*255,0,255)],-1).round().astype(np.uint8).tofile(PUB+'/rg.bin');oh.astype('<f4').tofile(PUB+'/oh.bin')
    c=lambda a:(np.clip(a,0,1)*255+.5).astype(np.uint8);cv2.imwrite(OUT+'/ctl.png',np.dstack([c(mud),c(forest),c(td/6)])[...,:3]);cv2.imwrite(OUT+'/ctl2.png',np.dstack([c(rock),c(grass),c(rock)]))
    v=np.dstack([c(.3+.1*h/5),c(.35+forest*.3),c(.3+grass*.5)]);v[td<1.6]=(90,130,170);v[(dp<POOL_R*.95)|(er<0)]=(160,120,40);v[field>.5]=(60,190,210)
    for sp,col in(('sal',(40,120,40)),('mahua',(30,160,120)),('mango',(20,90,20)),('raintree',(0,0,255)),('bamboo',(60,230,170))):
        for a in J['trees'][sp]:cv2.circle(v,(int((a[0]+H)/STEP),int((a[2]+H)/STEP)),4,col,-1)
    for a in J['rocks']:cv2.circle(v,(int((a[1]+H)/STEP),int((a[3]+H)/STEP)),4,(200,200,200),-1)
    [(cv2.circle(v,(int((a+H)*2),int((b+H)*2)),14,(0,0,220),-1),cv2.putText(v,n_,(int((a+H)*2)+20,int((b+H)*2)),0,1.4,(255,255,255),3)) for n_,(a,b) in SITE.items()];cv2.arrowedLine(v,(1024,1024),(int(1024+SUN[0]*150),int(1024+SUN[2]*150)),(0,255,255),4);cv2.imwrite('/home/user/scratch/map.jpg',v)
