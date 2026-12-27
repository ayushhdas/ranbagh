#!/usr/bin/env python3
"""The safari camp: licensed models placed in world space, simplified, cut into fine pieces, lit with ray-traced sky visibility, merged into three draws.
camp.py [tex|geo|look]"""
import numpy as np,cv2,json,os,sys,rt,mo
from glb import read
from trees import RAW,OUT,shoot,basis
from world import PUB as WPUB,SUN,H,N,STEP
MPUB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../public/m');W=json.load(open(WPUB+'/world.json'));Z=np.load(OUT+'/world.npz');h=Z['h']
def gy(x,z):
    fx,fz=(x+H)/STEP,(z+H)/STEP;i,j=int(fx),int(fz);a,b=fx-i,fz-j;return float((h[j,i]*(1-a)+h[j,i+1]*a)*(1-b)+(h[j+1,i]*(1-a)+h[j+1,i+1]*a)*b)
# where each picture lives: (layer, u0, v0, size)
AT={'atap_house':(0,0,0,1),'Tent':(1,0,0,1),'Stick':(2,0,0,1),'Ropes':(3,0,0,1),'lambert1':(4,0,0,1)}
Q=lambda l,k:(l,(k%2)*.5,(k//2)*.5,.5)
AT.update({'wooden_picnic_table_bottom':Q(5,0),'wooden_picnic_table_table':Q(5,1),'wooden_crate_02':Q(5,2),'military_crate_m_01':Q(5,3),'Barrel_02':Q(6,0),'metal_jerrycan_green':Q(6,1),'metal_toolbox':Q(6,2),'old_tyre':Q(6,3),'wooden_bucket_01':Q(7,0),'brass_pot_02':Q(7,1),'folding_wooden_stool':Q(7,2),'wicker_basket_01':Q(7,3),'tea_set_01':Q(8,0),'Lantern_01_brass':Q(8,1),'Lantern_01_glass':Q(8,2),'standing_chalkboard_01_frame':Q(8,3),'lambert2SG':Q(9,0),'lambert3SG':Q(9,1),'lambert5SG':Q(9,2),'lambert6SG':Q(9,3),'standing_chalkboard_01_board':(10,0,.35,.65),'sign':(10,0,0,1),'Camera_01_body':(10,.65,.35,.35),'Camera_01_lens_body':(10,.65,.70,.30)})
FLAG={'Tent':1,'lambert1':1,'lambert3SG':2,'lambert5SG':2,'Lantern_01_glass':3}
src={}
def item(f,scale=1.,sel=None):
    k=(f,sel)
    if k not in src:
        P,M=read(RAW+'/'+f,False);o=[]
        for p in P:
            m=M[p['mat']]['name']
            if sel and not sel(p):continue
            if m not in AT:
                if m in('initialShadingGroup','lambert4SG','Camera_01_lens','Camera_01_strap'):continue  # two untextured scraps inside the fire
                raise SystemExit(f'{f}: material {m} has no place in the atlas')
            uv=p['uv'].copy();t=uv[p['idx']];
            if uv.min()<-.01 or uv.max()>1.01:  # bring tiled pieces home, triangle by triangle
                s=np.floor(t.min(1)+1e-4);t=np.clip(t-s[:,None],0,1);i=p['idx'].reshape(-1);p=dict(p,pos=p['pos'][i],nrm=p['nrm'][i],idx=np.arange(len(i)).reshape(-1,3));uv=t.reshape(-1,2)
            o.append((p['pos'],p['nrm'],np.clip(uv,0,1),p['idx'],m))
        src[k]=o
    return [(p*scale,n,u,i,m) for p,n,u,i,m in src[k]]
def simp(parts,tris):
    tot=sum(len(p[3]) for p in parts);o=[]
    for p,n,u,i,m in parts:
        t=max(int(tris*len(i)/tot),8)
        if t<len(i)*.97:
            kk=np.c_[np.round(p*1e5),np.round(n*50),np.round(u*8000)].astype(np.int64);_,fi,inv=np.unique(kk,axis=0,return_index=True,return_inverse=True);i=inv.reshape(-1)[i];p,n,u=p[fi],n[fi],u[fi];i=mo.simplify(p,n,u,i,t,.25,opt=8|32,wn=.08,wu=.15)[0]
        i,p,n,u=mo.compact(i,p,n,u);o.append((p,n,u,i,m))
    return o
def fine(parts,L):
    """split long triangles so the light per corner can follow the shape"""
    o=[]
    for p,n,u,i,m in parts:
        for _ in range(5):
            e=np.linalg.norm(p[i]-p[np.roll(i,-1,1)],axis=2);k=e.max(1);b=k>L
            if not b.any():break
            j=e[b].argmax(1);t=i[b];r=np.arange(len(t));a0,a1,a2=t[r,j],t[r,(j+1)%3],t[r,(j+2)%3];ed=np.sort(np.stack([a0,a1],1),1);uq,inv=np.unique(ed,axis=0,return_inverse=True);inv=inv.reshape(-1);mid=len(p)+inv;p=np.r_[p,(p[uq[:,0]]+p[uq[:,1]])/2];q=n[uq[:,0]]+n[uq[:,1]];n=np.r_[n,q/np.linalg.norm(q,axis=1,keepdims=True).clip(1e-6)];u=np.r_[u,(u[uq[:,0]]+u[uq[:,1]])/2]
            # neighbours sharing a split edge must split too, or cracks open
            key={tuple(x):len(p)-len(uq)+z for z,x in enumerate(uq)};keep=i[~b];new=[np.stack([a0,mid,a2],1),np.stack([mid,a1,a2],1)];K=[]
            es=np.sort(np.stack([keep,np.roll(keep,-1,1)],2),2)
            hit=np.zeros((len(keep),3),int)-1
            if len(keep):
                enc=lambda a:a[...,0].astype(np.int64)*10**7+a[...,1];ue=enc(uq);so=np.argsort(ue);pos=np.searchsorted(ue[so],enc(es)).clip(0,len(ue)-1);ok=ue[so][pos]==enc(es);hit=np.where(ok,len(p)-len(uq)+so[pos],-1)
            c=(hit>=0).sum(1);K.append(keep[c==0])
            for w in np.where(c>0)[0]:
                a,hh=keep[w],hit[w];poly=[]
                for z in range(3):
                    poly.append(a[z])
                    if hh[z]>=0:poly.append(hh[z])
                s=[z for z in range(len(poly)) if poly[z] in hh][0];poly=poly[s:]+poly[:s];K.append(np.array([[poly[0],poly[z],poly[z+1]] for z in range(1,len(poly)-1)]))
            i=np.concatenate(K+new)
        o.append((p.astype(np.float32),n.astype(np.float32),u.astype(np.float32),i,m))
    return o
def rot(y=0,x=0,z=0):
    c,s=np.cos(y),np.sin(y);A=np.array([[c,0,s],[0,1,0],[-s,0,c]]);c,s=np.cos(x),np.sin(x);B=np.array([[1,0,0],[0,c,-s],[0,s,c]]);c,s=np.cos(z),np.sin(z);C=np.array([[c,-s,0],[s,c,0],[0,0,1]]);return A@B@C
def put(parts,x,z,yaw=0,y=None,R=None,base=True,sink=.0,ctr=True):
    P=np.concatenate([p for p,*_ in parts]);R=rot(yaw) if R is None else R;q=P@R.T;lo,hi=q.min(0),q.max(0);o=np.array([-(lo[0]+hi[0])/2 if ctr else 0,-lo[1] if base else 0,-(lo[2]+hi[2])/2 if ctr else 0])+np.array([x,(gy(x,z) if y is None else y)-sink,z]);return [((p@R.T+o).astype(np.float32),(n@R.T).astype(np.float32),u,i,m) for p,n,u,i,m in parts]
def build():
    G=dict(big=[],props=[],tent3=[]);ph=lambda n:f'phm/{n}/{n}.gltf';add=lambda g,p:G[g].extend(p)
    lodge=fine(item('cp/atap.glb'),.7);add('big',put(lodge,124.6,133.4,-.55,sink=.12))
    tent=simp(item('cp/tentA.glb',.0125),6200)
    for g,x,z,a in(('big',155.0,126.2,-1.75),('big',157.2,133.6,-1.45),('tent3',153.6,140.4,-1.05)):add(g,put(tent,x,z,a,sink=.03))
    fx,fz=147.2,124.6;add('props',put(item('cp/fireA.glb',.23),fx,fz,.4,sink=.05))
    ch=simp(item('cp/chairA.glb',1.06),2300);
    for a,r in((.55,2.0),(1.35,2.05),(2.3,1.95),(-.35,2.1)):add('props',put(ch,fx+np.sin(a)*r,fz+np.cos(a)*r,a+np.pi))
    st=simp(item(ph('folding_wooden_stool')),1500);add('props',put(st,fx-1.75,fz+1.1,.6))
    tx,tz=133.4,129.4;ty=gy(tx,tz);add('props',put(simp(item(ph('wooden_picnic_table')),3800),tx,tz,1.15));top=ty+.755
    add('props',put(simp(item(ph('tea_set_01')),4200),tx+.1,tz-.05,1.3,y=top));add('props',put(simp(item(ph('brass_pot_02')),900),tx+.85,tz+.28,.4,y=top));lan=simp(item(ph('Lantern_01'),1.25),1700);add('props',put(lan,tx-.72,tz-.3,.3,y=top));add('props',put(simp(item(ph('wicker_basket_01')),2600),tx-.95,tz+.1,.9,y=top))
    add('props',put(lan,fx+1.4,fz-1.75,.8));add('props',put(lan,153.0,128.9,2.2));add('props',put(lan,155.0,135.6,1.2))
    add('props',put(item(ph('standing_chalkboard_01')),132.3,123.6,2.45))
    cr=simp(item(ph('wooden_crate_02')),1500);add('props',put(cr,130.4,136.3,.3));add('props',put(cr,130.9,137.4,1.7));add('props',put(simp(item(ph('old_military_crate')),2600),152.2,122.6,-.5))
    ba=simp(item(ph('Barrel_02')),1300);add('props',put(ba,127.9,126.3,0));add('props',put(ba,127.3,126.8,1.9))
    je=simp(item(ph('metal_jerrycan_green')),1100)
    for i,(x,z,a) in enumerate(((133.0,117.0,.2),(132.6,117.1,.05),(132.2,117.15,.3),(131.7,117.0,1.5))):add('props',put(je,x,z,a))
    add('props',put(simp(item(ph('metal_toolbox')),2000),133.8,116.7,2.6));ty=item(ph('old_tyre'),1.2);R=lambda a:rot(a,np.pi/2);yy=gy(130.6,117.0)
    for i,(dx,dz) in enumerate(((0,0),(.05,.03),(-.04,.06))):add('props',put(ty,130.6+dx,117.0+dz,R=R(i*1.1),y=yy+i*.185))
    add('props',put(ty,129.95,117.35,R=rot(.8,-.28)));add('props',put(simp(item(ph('wooden_bucket_01')),1500),128.6,127.4,.4));add('props',put(st,135.6,131.6,.2))
    # gate: two poles from the tents, a plank table top as the name board
    pole=max(item('cp/tentA.glb',.0125,None),key=lambda p:0 if p[4]!='Stick' else 1);lab=rt.components(pole[3],len(pole[0]));best=None
    for l in np.unique(lab):
        v=np.where(lab==l)[0]
        if len(v)>40 and (best is None or np.ptp(pole[0][v],axis=0).max()>best[0]):best=(np.ptp(pole[0][v],axis=0).max(),v,l)
    v=best[1];ii=pole[3][lab[pole[3][:,0]]==best[2]];ii,pp,nn,uu=mo.compact(ii,pole[0],pole[1],pole[2]);c=pp-pp.mean(0);ax=np.linalg.svd(c,full_matrices=False)[2];ax=np.stack([ax[1],ax[0],np.cross(ax[1],ax[0])]);k=3.7/best[0];q=c@ax.T*np.array([1.7,k,1.7]);post=[(q.astype(np.float32),(nn@ax.T).astype(np.float32),uu,ii,'Stick')]
    a=np.array(W['camp']['spur']);i=int(np.hypot(a[:,0]-122.5,a[:,1]-117).argmin());g0=a[i];d=a[i+1]-a[i-1];d/=np.linalg.norm(d);n=np.array([-d[1],d[0]]);yw=np.arctan2(-d[0],-d[1]) if d[0]<0 else np.arctan2(d[0],d[1]);G['gate']=dict(p=g0.tolist(),d=d.tolist())
    for s in(-1,1):add('props',put(post,*(g0+n*s*2.55),1.+s,sink=.35))
    cross=[(p@rot(0,0,np.pi/2).T*np.array([1.62,.8,.8]),nr@rot(0,0,np.pi/2).T,u,i,m) for p,nr,u,i,m in post];yaw=np.arctan2(d[0],d[1]);gz=gy(*g0);add('props',put(cross,*g0,yaw,y=gz+3.02))
    pl=[p for p in item(ph('wooden_picnic_table')) if 'table_table' in p[4]];pl=[(p@rot(0,0,np.pi/2).T,nr@rot(0,0,np.pi/2).T,u,i,m) for p,nr,u,i,m in pl];pl=[(p@rot(np.pi/2).T*np.array([1.05,.62,1.]),nr@rot(np.pi/2).T,u,i,m) for p,nr,u,i,m in pl];pl=simp(pl,1400);add('props',put(pl,*g0,yaw,y=gz+2.2))
    # painted letters on both faces
    for s in(1,-1):
        w,hh=2.5,.62;p=np.array([[-w/2,0,0],[w/2,0,0],[w/2,hh,0],[-w/2,hh,0]],np.float32);u=np.array([[0,.35],[1,.35],[1,.10],[0,.10]],np.float32)*np.array([1,1]);nr=np.tile([0,0,1.],(4,1)).astype(np.float32);b=yaw+(0 if s>0 else np.pi);o=np.array([np.sin(b),np.cos(b)])*.040;add('props',put([(p,nr,u,np.array([[0,1,2],[0,2,3]]),'sign')],*(g0+o),b,y=gz+2.28))
    return G
def tex():
    import tex as X
    from PIL import Image,ImageDraw,ImageFont
    A=np.zeros((11,1024,1024,4),np.float32);A[...,3]=1;B=np.zeros((11,512,512,4),np.float32);B[...]=(.5,.5,.8,0)
    def one(k,m):
        l,u,v,s=AT[k];n=int(round(1024*s));c=cv2.resize(m['col'],(n,n),interpolation=cv2.INTER_AREA)
        if k!='atap_house':c[...,3]=1
        if k in('Stick','Ropes','Tent','lambert6SG'):  # fill the white paper round the cut-outs with the nearest real colour
            bad=cv2.dilate((c[...,:3].min(2)>.97).astype(np.uint8),np.ones((5,5),np.uint8));_,lb=cv2.distanceTransformWithLabels(bad,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);g=np.where(bad==0);t=np.zeros(lb.max()+1,np.int64);t[lb[g]]=g[0]*n+g[1];c[...,:3]=c.reshape(-1,4)[t[lb],:3].reshape(n,n,3)
        if k=='atap_house':g=X.lin(c[...,:3]);L=(g*[.3,.6,.1]).sum(2,keepdims=True);c[...,:3]=X.gam(np.clip((g*.45+L*.55*np.array([1.18,1.,.70]))*2.3,0,1))
        if k=='Tent':g=X.lin(c[...,:3]);c[...,:3]=X.gam(np.clip(g*np.array([1.02,.93,.76])*.92,0,1))
        if k=='lambert1':g=X.lin(c[...,:3]);L=(g*[.3,.6,.1]).sum(2,keepdims=True);gr=np.clip((g[...,1:2]-g[...,0:1]*1.25)*30,0,1);c[...,:3]=X.gam(np.clip(g*(1-gr)+(L*np.array([1.25,1.1,.72])*1.1)*gr,0,1))
        y,x=int(1024*v),int(1024*u);A[l,y:y+n,x:x+n]=c;e=n//2;y//=2;x//=2
        q=X.fur(c,1.7 if k in('atap_house','Stick','lambert2SG') else .8) if m['nrm'] is None else m['nrm'][...,:3];q=cv2.resize(q.astype(np.float32),(e,e),interpolation=cv2.INTER_AREA);r=np.full((e,e),.9 if m['mr'] is None else 1.,np.float32);me=np.zeros((e,e),np.float32)
        if m['mr'] is not None:t=cv2.resize(m['mr'],(e,e),interpolation=cv2.INTER_AREA);r=t[...,1]*m['rf'];me=t[...,2]*m['mf']
        if k in('Tent','Stick','Ropes','lambert1','atap_house'):r=np.maximum(r,.75);me=me*0
        B[l,y:y+e,x:x+e]=np.dstack([q[...,0],q[...,1],np.clip(r,.08,1),me])
    for f in('cp/atap.glb','cp/tentA.glb','cp/fireA.glb','cp/chairA.glb')+tuple(f'phm/{n}/{n}.gltf' for n in('wooden_picnic_table','wooden_crate_02','old_military_crate','metal_jerrycan_green','Lantern_01','standing_chalkboard_01','Barrel_02','metal_toolbox','old_tyre','wooden_bucket_01','brass_pot_02','folding_wooden_stool','wicker_basket_01','tea_set_01','Camera_01')):
        for m in read(RAW+'/'+f)[1]:
            if m['name'] in AT and m['col'] is not None:one(m['name'],m)
    # hand-painted sign and chalkboard
    F=lambda s,b=True:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif'+('-Bold' if b else '')+'.ttf',s)
    im=Image.new('L',(1024,256),0);dr=ImageDraw.Draw(im);t='RANBAGH';f=F(150);w=dr.textlength(t,font=f);dr.text(((1024-w)/2,8),t,255,font=f);t='SAFARI  CAMP';f=F(54);w=dr.textlength(t,font=f);dr.text(((1024-w)/2,182),t,255,font=f);a=np.asarray(im).astype(np.float32)/255
    nz=cv2.resize(np.random.default_rng(4).random((64,256)).astype(np.float32),(1024,256),interpolation=cv2.INTER_CUBIC);a=np.clip(a*1.25-np.clip(nz-.62,0,1)*1.6,0,1);y0=int(1024*.10);A[10,:358]=(.92,.88,.78,0);A[10,y0:y0+256,:,3]=a;B[10,:179]=(.5,.5,.8,0)
    y,n=int(1024*.35),int(round(1024*.65));bd=Image.fromarray((A[10,y:y+n,:n,:3]*255).astype(np.uint8));dr=ImageDraw.Draw(bd);
    L=[('MORNING DRIVE',46,1),('Gate opens  6:30',38,0),('Back by  9:30',38,0),('',20,0),('SEEN YESTERDAY',40,1),('Tigress, near the',36,0),('waterhole  7:10',36,0),('',14,0),('Please sit down and',30,0),('speak softly',30,0)];yy=54
    for s,z,b in L:
        f=F(z,bool(b));w=dr.textlength(s,font=f);dr.text(((n-w)/2,yy),s,(214,212,200),font=f);yy+=int(z*1.36)
    q=np.asarray(bd).astype(np.float32)/255;nz=cv2.GaussianBlur(np.random.default_rng(5).random((n,n)).astype(np.float32),(0,0),1.1);nz=np.clip((nz-.42)*7,0.25,1)[...,None];A[10,y:y+n,:n,:3]=A[10,y:y+n,:n,:3]*(1-nz)+q*nz
    cv2.imwrite('/home/user/scratch/camptex.jpg',np.vstack([np.hstack([cv2.resize(A[i][...,:3],(330,330)) for i in range(a,a+4)]) if a+4<=11 else np.hstack([cv2.resize(A[i][...,:3],(330,330)) for i in range(a,11)]+[np.zeros((330,330,3),np.float32)]*(a+4-11)) for a in(0,4,8)])[...,::-1]*255);np.save(OUT+'/camp_tex.npy',(A*255).astype(np.uint8))
    X.save('camp',list(A),'6x6',True,True);X.save('camp_n',list(B),'5x5',False)
def merge(parts):
    o=[];b=0
    for p,n,u,i,m in parts:
        l,u0,v0,s=AT[m];e=.004*(1-s);uv=np.array([u0+e,v0+e])+np.clip(u,0,1)*(s-2*e);o.append((p,n,uv.astype(np.float32),i+b,np.full(len(p),l),np.full(len(p),FLAG.get(m,0))));b+=len(p)
    return [np.concatenate(z) for z in zip(*o)]
def handcam():
    """the guests' camera, centred, back face at z=0, lens towards +z"""
    c=simp(item('phm/Camera_01/Camera_01.gltf'),2600);P=np.concatenate([p for p,*_ in c]);o=np.array([0,(P[:,1].min()+P[:,1].max())/2,P[:,2].min()]);p,n,u,i,l,f=merge([((p-o).astype(np.float32),n,u,i,m) for p,n,u,i,m in c]);i,p,n,u,l,f=mo.order(i,p,n,u,l.astype(np.float32),f.astype(np.float32));n=n/np.linalg.norm(n,axis=1,keepdims=True);print('hand camera',len(i),'tris',np.ptp(p,axis=0).round(3))
    return dict(pos=p.astype(np.float32),nrm=np.c_[np.round(n*127),np.full(len(p),127)].astype(np.int8),uv=np.round(np.clip(u,0,1)*65535).astype(np.uint16),vis=np.c_[l,f,np.full(len(p),127),l*0].astype(np.int8),idx=i.astype(np.uint16).reshape(-1))
def ground(x0,x1,z0,z1,st=.5):
    xs=np.arange(x0,x1,st);zs=np.arange(z0,z1,st);X,Zz=np.meshgrid(xs,zs);y=cv2.remap(h,((X+H)/STEP).astype(np.float32),((Zz+H)/STEP).astype(np.float32),cv2.INTER_LINEAR);i=np.arange(X.size).reshape(X.shape);return np.stack([X,y,Zz],2).reshape(-1,3),np.concatenate([np.stack([i[:-1,:-1],i[1:,:-1],i[:-1,1:]],2).reshape(-1,3),np.stack([i[:-1,1:],i[1:,:-1],i[1:,1:]],2).reshape(-1,3)])
def sunvis(sc,p,n,SS=24):
    """share of the sun's disc seen from every corner; the disc is widened so sparse corners do not flicker between lit and dark"""
    u=np.cross(SUN,[0,1,0]);u/=np.linalg.norm(u);v=np.cross(u,SUN);rng=np.random.default_rng(2);o=np.zeros(len(p),np.float32);s=np.where((n@SUN)<0,-1.,1.)[:,None]
    for k in range(SS):
        a=(k+rng.random(len(p)))*2.39996;q=np.sqrt((k+.5)/SS)*np.radians(1.3);d=SUN+u*(q*np.cos(a))[:,None]+v*(q*np.sin(a))[:,None];o+=rt.trace(sc,p+n*s*.015+d*.03,d,90.)
    return o/SS
def geo(G):
    E=[1,0,0,0,0,1,0,0,0,0,1,0];mid=[];Mx=[];MM={k:merge(G[k]) for k in('big','props','tent3')}
    for k,m in MM.items():mid.append(rt.mesh(m[0],m[2],m[3],np.zeros(len(m[3])),[None]));Mx.append(E)
    gp,gi=ground(100,180,95,165);mid.append(rt.mesh(gp-[0,.02,0],np.zeros((len(gp),2)),gi,np.zeros(len(gi)),[None]));Mx.append(E)
    q=np.load(OUT+'/raintree_col.npz');T=cv2.cvtColor(cv2.imread(OUT+'/raintree_leaf.png',-1),cv2.COLOR_BGRA2RGBA);T=cv2.resize(T,(1024,1024),interpolation=cv2.INTER_AREA);t=min(W['trees']['raintree'],key=lambda a:abs(a[0]-142));c,s=np.cos(t[4]),np.sin(t[4]);k=t[3];mid.append(rt.mesh(q['pos'],q['uv'],q['idx'],q['mat'],[T,None]));Mx.append([c*k,0,s*k,t[0],0,k,0,t[1],-s*k,0,c*k,t[2]])
    sc=rt.scene(mid,Mx);O={};P2=[]
    for k,m in MM.items():
        p,n,u,i,l,f=m;n=n/np.linalg.norm(n,axis=1,keepdims=True).clip(1e-6);ao=rt.sky(sc,p+n*.012,n,144,14.);sv=sunvis(sc,p,n);key=(l*10+f).astype(np.float32);i2,p,n,u,l,f,ao,sv=mo.order(i,p,n,u,l.astype(np.float32),f.astype(np.float32),ao,sv);O[k]=dict(pos=p.astype(np.float32),nrm=np.c_[np.round(n*127),np.round(np.clip(ao,0,1)*127)].astype(np.int8),uv=np.round(np.clip(u,0,1)*65535).astype(np.uint16),vis=np.c_[l,f,np.round(np.clip(sv,0,1)*127),l*0].astype(np.int8),idx=i2.astype(np.uint32 if len(p)>65535 else np.uint16).reshape(-1));print(k,len(i2),'tris',len(p),'verts ao',ao.mean().round(2))
        P2.append(p);np.savez(f'{OUT}/camp_{k}_col.npz',p0=p,u0=u,i0=i2)
    O['cam']=handcam();a=np.concatenate(P2);print('bounds',a.min(0),a.max(0),'bytes',mo.pack(MPUB+'/camp.bin',dict(lo=a.min(0).tolist(),hi=a.max(0).tolist(),fire=[147.2,gy(147.2,124.6),124.6],gate=G['gate']),O))
def look(G,name='camplook',V=((.5,.35,(141,1.2,126),19),(-2.4,.3,(141,1.2,126),19),(.2,1.45,(141,0,127),19),(1.2,.25,(127,1.5,131),9))):
    A=np.load(OUT+'/camp_tex.npy').astype(np.float32);r=[]
    P=[(k,*merge([p])) for k in('big','props','tent3') for p in G[k]];gp,gi=ground(112,170,100,150,1.)
    for az,el,c,hs in V:
        z=np.array([np.sin(az)*np.cos(el),np.sin(el),np.cos(az)*np.cos(el)]);R=np.stack(basis(z,np.array([0,1.,0])));L=[(p.astype(np.float32),n.astype(np.float32),u,i,A[l[0]]) for _,p,n,u,i,l,f in P];gn=np.tile([0,1.,0],(len(gp),1)).astype(np.float32);td=Z['td'];gu=np.stack([(gp[:,0]+H)/(2*H),(gp[:,2]+H)/(2*H)],1).astype(np.float32);gt=np.dstack([np.where(td<1.6,190,120),np.where(td<1.6,160,120),np.where(td<1.6,120,70),np.full(td.shape,255)]).astype(np.float32);L.append((gp.astype(np.float32),gn,gu,gi,gt));o=shoot(L,R,np.array([c[0],W['camp']['y']+c[1],c[2]]),hs,760,2);n=o[...,4:7]@R;sh=np.clip(n@SUN,0,1)*.9+.4;im=o[...,:3]*sh[...,None];im[o[...,3]==0]=175;r.append(cv2.resize(im,(760,760),interpolation=cv2.INTER_AREA))
    cv2.imwrite(f'/home/user/scratch/{name}.jpg',np.vstack([np.hstack(r[i:i+2]) for i in range(0,len(r),2)])[...,::-1].clip(0,255),[1,88])
if __name__=='__main__':
    a=sys.argv[1:] or ['tex','geo','look']
    if 'tex' in a:tex()
    if 'geo' in a or 'look' in a:
        G=build();print({k:sum(len(p[3]) for p in v) for k,v in G.items() if k!='gate'},G['gate'])
        if 'look' in a:look(G)
        if 'geo' in a:geo(G)
