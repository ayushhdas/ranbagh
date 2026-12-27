#!/usr/bin/env python3
"""Places worth driving to: ruined temples, shrine, watchtowers, bridge, village, poachers' hideout; also the motorbike, rifle and wire snare.
Same treatment as the camp: licensed models, simplified, light traced into every corner. sites.py [tex|geo|look]"""
import numpy as np,cv2,json,sys,os,rt,mo,camp as C
from camp import simp,fine,put,rot,gy,W,RAW,OUT,SUN,MPUB,ground,sunvis,shoot,basis,Z
from glb import read
CAMP_AT=dict(C.AT);Q=lambda l,k:(l,(k%2)*.5,(k//2)*.5,.5)
SITE_AT={'Temple_01':(0,0,0,1),'Temple_03':(1,0,0,1),'Temple_02':(2,0,0,1),'default':(3,0,0,1),'Temple':(4,0,0,1),'Wall':Q(5,0),'Stones':Q(5,1),'Wooden':Q(5,2),'Material.001':Q(5,3),'DefaultMaterial':(6,0,0,1),'blinn1':Q(7,0),'wire':Q(7,1)}
C.AT.update(SITE_AT);NL=8;SITE=W['site']
def wl(k,scale=1.,sel=None):return C.item(f'wl/{k}.glb',scale,sel)
only=lambda m:(lambda p:p['mat']==m)
def lod(parts,t0,t1):return parts and dict(a=simp(parts,t0),b=simp(parts,t1))
def tube(P,r,n=5,m='wire'):
    P=np.array(P,float);o=[];nn=[];uv=[];I=[]
    for i,p in enumerate(P):
        d=P[min(i+1,len(P)-1)]-P[max(i-1,0)];d/=np.linalg.norm(d);u=np.cross(d,[.31,.2,.9]);u/=np.linalg.norm(u);v=np.cross(d,u)
        for k in range(n):a=2*np.pi*k/n;w=u*np.cos(a)+v*np.sin(a);o.append(p+w*r);nn.append(w);uv.append((k/n,i*.13%1))
    for i in range(len(P)-1):
        for k in range(n):a,b=i*n+k,i*n+(k+1)%n;I+=[(a,b,a+n),(b,b+n,a+n)]
    return [(np.array(o,np.float32),np.array(nn,np.float32),np.array(uv,np.float32),np.array(I),m)]
def bridge():
    B=W['bridge'];d=np.array(B['d']);yaw=np.arctan2(d[0],d[1]);P,_=read(RAW+'/wl/bridge.glb',False);o=[];n=11;L=2.28*1.3
    for i in range(n):
        p=P[0 if i%3 else 22];q=p['pos']-[(p['pos'][:,0].min()+p['pos'][:,0].max())/2,0,(p['pos'][:,2].min()+p['pos'][:,2].max())/2];deck=3.73;x=q[:,0].copy();q=np.c_[x+np.sign(x)*1.16*np.minimum(np.abs(x)/.40,1),q[:,1]-deck,q[:,2]*1.3];s=(i-(n-1)/2)*L
        o+=[((q@rot(yaw).T+[B['x']+d[0]*s,B['y']+.03,B['z']+d[1]*s]).astype(np.float32),(p['nrm']@rot(yaw).T).astype(np.float32),p['uv'],p['idx'],'Wooden')]
    return fine(o,1.3),n*L/2
def build():
    G={};tx,_,tz=SITE['temple'][0],0,SITE['temple'][1];O=[];ph=lambda n:f'phm/{n}/{n}.gltf'
    T=lambda m,t:lod(wl('temples',.01,only(m)),*t);main,left,hall=T(1,(15000,6500)),T(0,(9500,4500)),T(2,(11000,5000));plat=wl('khmer',.0098)
    for l in'ab':
        g=[];g+=put(main[l],tx-5,tz+1,np.pi/2,sink=.35);g+=put(left[l],tx-7,tz-16,np.pi/2,sink=.45);g+=put(hall[l],tx+15,tz+1,np.pi/2,sink=.4);g+=put(fine(plat,1.6) if l=='a' else simp(plat,1200),tx+4,tz+25,np.pi*.5+.25,sink=.55);G['temple_'+l]=(fine(g,1.7) if l=='a' else g,'site')
    O+=[(tx-5,tz+1,6.),(tx-7,tz-16,5.6),(tx+15,tz+1,7.6),(tx+4,tz+25,5.6),(tx+2.6,tz+31,5.0),(tx+5.4,tz+19,5.0)]
    sx,sz=SITE['shrine'][:2];ru=wl('temple',3.6);G['shrine']=(put(fine(simp(ru,9000),1.),sx,sz,.4,sink=.12),'site');jar=simp(C.item(ph('brass_pot_02'),1.5),700);lan=simp(C.item(ph('Lantern_01'),1.25),1200);G['shrine2']=(put(jar,sx+1.2,sz-3.0,.4)+put(jar,sx+.6,sz-3.3,2.)+put(lan,sx-.9,sz-3.1,1.)+put(lan,sx+2.0,sz-2.8,.3),'camp');O+=[(sx,sz,2.7)]
    tw=wl('tower',.0105,only(1))
    for n in('tower','machan'):x,z=SITE[n][:2];G[n]=(put(fine(tw,1.2),x,z,.5 if n=='tower' else -1.9,sink=.2),'site');O+=[(x,z,2.0)]
    b,hl=bridge();G['bridge']=(b,'site')
    vx,vz=SITE['village'][:2];ho=C.item('cp/atap.glb',.68);v=put(fine(ho,1.),vx,vz,1.9,sink=.12)+put(fine([(p*np.array([1,.92,.9]),n,u,i,m) for p,n,u,i,m in ho],1.),vx-3,vz+15,.7,sink=.12)
    cr=simp(C.item(ph('wooden_crate_02')),900);bk=simp(C.item(ph('wooden_bucket_01')),900);ba=simp(C.item(ph('wicker_basket_01'),1.4),1500);v+=put(cr,vx+6,vz+5,.3)+put(cr,vx+6.8,vz+5.6,1.2)+put(bk,vx+5.4,vz+6.2,.2)+put(ba,vx+4.8,vz+8,.2)+put(ba,vx+5.3,vz+8.6,1.4)+put(simp(C.item(ph('wooden_picnic_table')),2500),vx+4.5,vz+11,.5);G['village']=(v,'camp');O+=[(vx,vz,4.6),(vx-3,vz+15,4.4),(vx+6.4,vz+5.3,1.),(vx+4.5,vz+11,1.4)]
    hx,hz=SITE['hideout'][:2];te=simp(C.item('cp/tentA.glb',.0125),4000);je=simp(C.item(ph('metal_jerrycan_green')),700);h=put(te,hx-3.5,hz-2,.9,sink=.03)+put(te,hx+1.5,hz-5,.1,sink=.03)+put(C.item('cp/fireA.glb',.23),hx+1.8,hz+1.2,.4,sink=.05)+put(cr,hx-2,hz+2.6,.3)+put(cr,hx-2.9,hz+2.9,1.1)+put(simp(C.item(ph('old_military_crate')),1500),hx-1,hz+3.9,.4)+put(je,hx+3.8,hz+2,.4)+put(je,hx+4.2,hz+1.7,1.2);G['hideout']=(h,'camp');O+=[(hx-3.5,hz-2,2.4),(hx+1.5,hz-5,2.4),(hx-2.2,hz+3,1.2)]
    d=np.array(W['bridge']['d']);nn=np.array([-d[1],d[0]])
    for s in np.arange(-hl,hl+.1,1.):
        for sd in(-1,1):O.append((W['bridge']['x']+d[0]*s+nn[0]*sd*1.98,W['bridge']['z']+d[1]*s+nn[1]*sd*1.98,.22))
    return G,O,hl
def movers():
    """not fixed to a place: the motorbike (two levels), the scoped rifle, a wire snare"""
    o={};mt=wl('motor',1.12);A=np.concatenate([p for p,*_ in mt]);R=rot(-np.pi/2);c=np.array([(A[:,0].min()+A[:,0].max())/2,0,(A[:,2].min()+A[:,2].max())/2]);mt=[((p-c)@R.T,n@R.T,u,i,m) for p,n,u,i,m in mt];o['motor']=simp(mt,32000);o['motor1']=simp(mt,1600)
    P,_=read(RAW+'/wl/rigby.glb',False);g=[(p['pos'],p['nrm'],p['uv'],p['idx'],'blinn1') for p in P if p['mat']==0];A=np.concatenate([p for p,*_ in g]);ax=np.ptp(A,axis=0);k=1.13/ax.max();c=(A.max(0)+A.min(0))/2;print('rifle axes',ax.round(3));o['rifle']=simp([((p-c)*k,n,u,i,m) for p,n,u,i,m in g],7000)
    t=np.linspace(0,2*np.pi,22);loop=[(.17*np.cos(a),.36+.20*np.sin(a),.02*np.sin(3*a)) for a in t];lead=[(-.17,.36,0),(-.24,.30,.03),(-.33,.16,.05),(-.40,.02,.06),(-.5,-.05,.06)];stake=[(-.44,-.2,.06),(-.42,.12,.05),(-.40,.40,.05)];o['snare']=tube(loop,.0045)+tube(lead,.0045)+[(p*[1,1,1],n,u,i,'Wooden') for p,n,u,i,m in tube(stake,.022,7)];return o
def merge(parts,at):
    C.AT.clear();C.AT.update(at);r=C.merge(parts);C.AT.update(CAMP_AT);C.AT.update(SITE_AT);return r
def tex():
    import tex as X
    A=np.zeros((NL,1024,1024,4),np.float32);A[...,3]=1;B=np.zeros((NL,512,512,4),np.float32);B[...]=(.5,.5,.85,0)
    for f in('temples','khmer','temple','bridge','tower','motor','rigby'):
        for m in read(RAW+f'/wl/{f}.glb')[1]:
            k=m['name']
            if k not in SITE_AT or m['col'] is None:continue
            l,u,v,s=SITE_AT[k];n=int(1024*s);c=cv2.resize(m['col'],(n,n),interpolation=cv2.INTER_AREA);c[...,3]=1;g=X.lin(c[...,:3]);L=(g*[.3,.6,.1]).sum(2,keepdims=True)
            if f in('temples','khmer'):g=g*1.3;L=L*1.3
            if f in('temples','khmer'):  # three hundred monsoons: paler red, lichen in the hollows
                nz=cv2.resize(cv2.GaussianBlur(np.random.default_rng(l+3).random((n//4,n//4)).astype(np.float32),(0,0),5),(n,n));nz=((nz-nz.min())/(np.ptp(nz)))[...,None];w=np.clip((nz-.45)*3,0,1)*.65;g=g*.62+L*np.array([.62,.46,.34])*.62;g=g*(1-w)+(L*np.array([.52,.56,.42])+.012)*w;g=g*(.55+.75*np.clip(L/L.mean(),0,1.6)**.35)
            if f=='bridge':g=g*np.array([1.06,.97,.86])*.85;hole=(c[...,:3].max(2)<.03);g[hole]=g[~hole].mean(0)
            if f=='tower':g=g*.8
            c[...,:3]=X.gam(np.clip(g,0,1));y,x=int(1024*v),int(1024*u);A[l,y:y+n,x:x+n]=c;e=n//2;q=X.fur(c,1.6) if m['nrm'] is None else m['nrm'][...,:3];q=cv2.resize(q.astype(np.float32),(e,e),interpolation=cv2.INTER_AREA);r=np.full((e,e),.92 if m['mr'] is None else 1.,np.float32);me=np.zeros((e,e),np.float32)
            if m['mr'] is not None:t=cv2.resize(m['mr'],(e,e),interpolation=cv2.INTER_AREA);r=t[...,1]*m['rf'];me=t[...,2]*m['mf']
            if f not in('motor','rigby'):r=np.maximum(r,.8);me*=0
            B[l,y//2:y//2+e,x//2:x//2+e]=np.dstack([q[...,0],q[...,1],np.clip(r,.08,1),me])
    l,u,v,s=SITE_AT['wire'];y,x=int(1024*v),int(1024*u);nz=cv2.resize(np.random.default_rng(3).random((64,64)).astype(np.float32),(512,512))[...,None];A[l,y:y+512,x:x+512,:3]=.26+.16*nz;B[l,y//2:y//2+256,x//2:x//2+256]=(.5,.5,.45,.8);np.save(OUT+'/site_tex.npy',(A*255).astype(np.uint8));X.save('site',list(A),'6x6',True,False);X.save('site_n',list(B),'6x6',False)
def enc(p,n,u,i,l,f,ao,sv):
    n=n/np.linalg.norm(n,axis=1,keepdims=True).clip(1e-6);i2,p,n,u,l,f,ao,sv=mo.order(i,p,n,u,l.astype(np.float32),f.astype(np.float32),ao.astype(np.float32),sv.astype(np.float32));return dict(pos=p.astype(np.float32),nrm=np.c_[np.round(n*127),np.round(np.clip(ao,0,1)*127)].astype(np.int8),uv=np.round(np.clip(u,0,1)*65535).astype(np.uint16),vis=np.c_[l,f,np.round(np.clip(sv,0,1)*127),l*0].astype(np.int8),idx=i2.astype(np.uint32 if len(p)>65535 else np.uint16).reshape(-1))
def geo(G,O,hl):
    E=[1,0,0,0,0,1,0,0,0,0,1,0];out={};info={};SHP={}
    for sp in('sal','mahua','mango','raintree','bamboo'):q=np.load(f'{OUT}/{sp}_col.npz');T=cv2.cvtColor(cv2.imread(f'{OUT}/{sp}_leaf.png',-1),cv2.COLOR_BGRA2RGBA);T=cv2.resize(T,(512,512),interpolation=cv2.INTER_AREA);SHP[sp]=rt.mesh(q['pos'],q['uv'],q['idx'],q['mat'],[T,None])
    for k,(parts,t) in G.items():
        p,n,u,i,l,f=merge(parts,CAMP_AT if t=='camp' else SITE_AT);n=n/np.linalg.norm(n,axis=1,keepdims=True).clip(1e-6);lo,hi=p.min(0),p.max(0);c=(lo+hi)/2;key=k.split('_')[0]
        if not k.endswith('_b'):mids=[rt.mesh(p,u,i,np.zeros(len(i)),[None])]
        gp,gi=ground(lo[0]-25,hi[0]+25,lo[2]-25,hi[2]+25,1.);mid=mids+[rt.mesh(gp-[0,.03,0],np.zeros((len(gp),2)),gi,np.zeros(len(gi)),[None])];M=[E,E]
        for sp in SHP:
            for a in W['trees'].get(sp,[]):
                if abs(a[0]-c[0])<(hi[0]-lo[0])/2+38 and abs(a[2]-c[2])<(hi[2]-lo[2])/2+38:co,s=np.cos(a[4]),np.sin(a[4]);z=a[3];mid.append(SHP[sp]);M.append([co*z,0,s*z,a[0],0,z,0,a[1],-s*z,0,co*z,a[2]])
        sc=rt.scene(mid,M);ao=rt.sky(sc,p+n*.02,n,96,16.);sv=sunvis(sc,p,n,16);out[k]=enc(p,n,u,i,l,f,ao,sv);info[k]=dict(tex=t,lo=lo.round(2).tolist(),hi=hi.round(2).tolist());print(k,t,len(i),'tris',len(p),'verts ao',ao.mean().round(2),'sun',sv.mean().round(2),lo.round(1),hi.round(1),flush=True)
        if not k.endswith('_a'):np.savez(f'{OUT}/site_{key}_col.npz',p0=p,u0=u,i0=i)
    for k,parts in movers().items():
        p,n,u,i,l,f=merge(parts,SITE_AT);n=n/np.linalg.norm(n,axis=1,keepdims=True).clip(1e-6);sc=rt.scene([rt.mesh(p,u,i,np.zeros(len(i)),[None])],[E]);ao=rt.sky(sc,p+n*.006,n,64,1.) if k!='snare' else np.ones(len(p));out[k]=enc(p,n,u,i,l,f,ao,np.ones(len(p)));print(k,len(i),'tris',p.min(0).round(2),p.max(0).round(2))
    print('bytes',mo.pack(MPUB+'/sites.bin',dict(parts=info,obst=[[round(float(v),2) for v in o] for o in O],bridge=hl),out))
def look(G):
    A={'site':np.load(OUT+'/site_tex.npy').astype(np.float32),'camp':np.load(OUT+'/camp_tex.npy').astype(np.float32)};r=[]
    for names,hs,cam in((('temple_a',),27,(1.1,.35)),(('temple_b',),27,(1.1,.35)),(('bridge',),19,(.3,.3)),(('shrine','shrine2'),6,(2.6,.25)),(('machan',),7,(.6,.3)),(('village',),16,(1.4,.45)),(('hideout',),8,(.7,.4)),(('motor',),1.4,(1.,.25))):
        if names==('motor',):L0=[('motor',movers()['motor'],'site')]
        else:L0=[(k,)+G[k] for k in names]
        L=[];a=np.concatenate([p for _,g,_ in L0 for p,*_ in g]);lo,hi=a.min(0),a.max(0);c=(lo+hi)/2
        for k,g,t in L0:
            for pt in g:p,n,u,i,l,f=merge([pt],CAMP_AT if t=='camp' else SITE_AT);L.append((p.astype(np.float32),n.astype(np.float32),u,i,A[t][l[0]]))
        if names!=('motor',):gp,gi=ground(c[0]-hs*1.6,c[0]+hs*1.6,c[2]-hs*1.6,c[2]+hs*1.6,.5);L.append((gp.astype(np.float32),np.tile([0,1.,0],(len(gp),1)).astype(np.float32),np.zeros((len(gp),2),np.float32),gi,np.full((4,4,4),(150,130,90,255),np.float32)))
        az,el=cam;z=np.array([np.sin(az)*np.cos(el),np.sin(el),np.cos(az)*np.cos(el)]);R=np.stack(basis(z,np.array([0,1.,0])));o=shoot(L,R,c,hs,560,2);n=o[...,4:7]@R;sh=np.clip(n@SUN,0,1)*.9+.4;im=o[...,:3]*sh[...,None];im[o[...,3]==0]=175;r.append(cv2.resize(im,(560,560),interpolation=cv2.INTER_AREA))
    cv2.imwrite('/home/user/scratch/sites.jpg',np.vstack([np.hstack(r[i:i+4]) for i in(0,4)])[...,::-1].clip(0,255),[1,86])
if __name__=='__main__':
    a=sys.argv[1:] or ['tex','geo','look']
    if 'tex' in a:tex()
    if 'geo' in a or 'look' in a:
        G,O,hl=build();print({k:sum(len(p[3]) for p in v[0]) for k,v in G.items()})
        if 'look' in a:look(G)
        if 'geo' in a:geo(G,O,hl)
