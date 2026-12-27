#!/usr/bin/env python3
"""Builds full mip chains and compresses them to ASTC, the native texture format of phone GPUs. Writes public/t/<name>.astx; devices without ASTC decode the same files (tools/codec). Was: fallback for desktops without ASTC."""
import numpy as np,cv2,os,subprocess,struct,sys,glob,json
from trees import RAW,OUT
HERE=os.path.dirname(os.path.abspath(__file__));PUB=HERE+'/../../public/t';os.makedirs(PUB,exist_ok=True);ENC=glob.glob(RAW+'/astc-encoder-*/b/Source/astcenc-avx2')[0];TMP=RAW+'/tmp';os.makedirs(TMP,exist_ok=True)
lin=lambda c:np.power(np.clip(c,0,1),2.2,dtype=np.float32);gam=lambda c:np.power(np.clip(c,0,1),1/2.2,dtype=np.float32)
def mips(im,srgb,cut):
    """im float RGBA 0..1. cut: keep alpha-test coverage constant down the chain"""
    c=im.astype(np.float32).copy();c[...,:3]=lin(c[...,:3]) if srgb else c[...,:3];o=[];cov=(im[...,3]>.5).mean() if cut else 0
    while True:
        q=c.copy()
        if cut and len(o):
            lo,hi=.5,1.7
            for _ in range(14):
                m=(lo+hi)/2;lo,hi=(m,hi) if (np.clip(q[...,3]*m,0,1)>.5).mean()<cov else (lo,m)
            q[...,3]=np.clip(q[...,3]*(lo+hi)/2,0,1)
        q[...,:3]=gam(q[...,:3]) if srgb else q[...,:3];o.append((np.clip(q,0,1)*255+.5).astype(np.uint8))
        if min(c.shape[:2])<=4:break
        h,w=c.shape[:2]
        if cut:
            a=c[...,3:]+.004;p=cv2.resize(c[...,:3]*a,(w//2,h//2),interpolation=cv2.INTER_AREA);A=cv2.resize(a[...,0],(w//2,h//2),interpolation=cv2.INTER_AREA);c=np.dstack([p/A[...,None],np.clip(A-.004,0,1)])
        else:c=cv2.resize(c,(w//2,h//2),interpolation=cv2.INTER_AREA)
    return o
def enc(im,blk,srgb,q,extra=()):
    cv2.imwrite(TMP+'/i.png',cv2.cvtColor(im,cv2.COLOR_RGBA2BGRA));subprocess.check_call([ENC,'-cs' if srgb else '-cl',TMP+'/i.png',TMP+'/o.astc',blk,q,'-silent',*extra]);return open(TMP+'/o.astc','rb').read()[16:]
def save(name,layers,blk='6x6',srgb=True,cut=False,q='-medium',web=88,wsize=None):
    M=[mips(l,srgb,cut) for l in layers];n=len(M[0]);B=[]
    for m in range(n):B.append(b''.join(enc(L[m],blk,srgb,q) for L in M))
    h,w=layers[0].shape[:2];hd=json.dumps(dict(w=w,h=h,layers=len(layers),blk=blk,srgb=srgb,mips=[len(b)//len(layers) for b in B])).encode();hd+=b' '*(-(len(hd)+4)%16)
    open(f'{PUB}/{name}.astx','wb').write(struct.pack('<I',len(hd))+hd+b''.join(B))
    print(name,len(layers),f'{w}x{h}',blk,round(os.path.getsize(f'{PUB}/{name}.astx')/1e6,2),'MB',flush=True)
def rd(f,s=None):
    a=cv2.imread(f,-1);a=cv2.cvtColor(a,cv2.COLOR_GRAY2RGBA if a.ndim==2 else cv2.COLOR_BGRA2RGBA if a.shape[2]==4 else cv2.COLOR_BGR2RGBA).astype(np.float32)/255
    return a if s is None else cv2.resize(a,s,interpolation=cv2.INTER_AREA)
GROUND=['dirt_floor','dry_decay_leaves','withered_grass','brown_mud_dry','mud_cracked_dry_03','rock_boulder_dry']
def nrm4(n,extra_b=None,extra_a=None):
    o=np.zeros(n.shape[:2]+(4,),np.float32);o[...,0]=n[...,0];o[...,1]=n[...,1];o[...,2]=1 if extra_b is None else extra_b;o[...,3]=1 if extra_a is None else extra_a;return o
def ground():
    A,B=[],[]
    for g in GROUND:
        p=f'{RAW}/pht/{g}_';d=rd(p+'diff.jpg');hh=rd(p+'disp.jpg')[...,0];lo,hi=np.percentile(hh,[1,99]);d[...,3]=np.clip((hh-lo)/(hi-lo),0,1)*.996;A.append(d);s=(1024,1024);r=rd(p+'rough.jpg',s)[...,0];ao=rd(p+'ao.jpg',s)[...,0];B.append(nrm4(rd(p+'nor.jpg',s),r,ao));print(g,'mean',(d[...,:3].mean((0,1))).round(3))
    save('ground_a',A,'8x8',True);save('ground_n',B,'6x6',False)
KINDS=[a for a in sys.argv[1:] if a in('sal','mahua','mango','raintree','bamboo')]
def veg():
    for k in KINDS or('sal','mahua','mango','raintree','bamboo'):
        save(k+'_leaf',[rd(f'{OUT}/{k}_leaf.png')],'6x6',True,True);save(k+'_bark',[rd(f'{OUT}/{k}_bark_diff.png')],'8x8',True);save(k+'_barkn',[nrm4(rd(f'{OUT}/{k}_bark_nor.png',(512,1024)))],'6x6',False)
        save(k+'_imp',[rd(f'{OUT}/{k}_imp.png')],'6x6',True,True);save(k+'_impn',[nrm4(rd(f'{OUT}/{k}_impn.png',(1024,512)))],'6x6',False)
    for k in(() if KINDS else('lantana','thorn')):save(k+'_leaf',[rd(f'{OUT}/{k}_leaf.png',(1024,1024))],'6x6',True,True);save(k+'_bark',[rd(f'{OUT}/{k}_bark_diff.png',(256,512))],'8x8',True);save(k+'_imp',[rd(f'{OUT}/{k}_imp.png')],'6x6',True,True)
def grass():save('grass',[rd(OUT+'/grass.png')],'6x6',True,True)
def props():
    for k in('rockA','rockB','log','stick'):s=(512,512) if k=='stick' else None;save(k,[rd(f'{OUT}/{k}_diff.png',s)],'6x6',True);save(k+'_n',[nrm4(rd(f'{OUT}/{k}_nor.png',s))],'6x6',False)
def savebig(name,im,blk,web,size=None):
    """one large 8-bit linear layer, a level at a time, so a 4096 px map fits in little memory"""
    from PIL import Image
    if size:im=cv2.resize(im,(size,size),interpolation=cv2.INTER_AREA)
    h,w=im.shape[:2];B=[];
    while True:
        B.append(enc(im,blk,False,'-medium'))
        if max(im.shape[:2])==1:break
        im=cv2.resize(im,(max(1,im.shape[1]//2),max(1,im.shape[0]//2)),interpolation=cv2.INTER_AREA)
    hd=json.dumps(dict(w=w,h=h,layers=1,blk=blk,srgb=False,mips=[len(b) for b in B])).encode();hd+=b' '*(-(len(hd)+4)%16);open(f'{PUB}/{name}.astx','wb').write(struct.pack('<I',len(hd))+hd+b''.join(B));print(name,f'{w}x{h}',blk,round(os.path.getsize(f'{PUB}/{name}.astx')/1e6,2),'MB; webp',round(os.path.getsize(f'{PUB}/{name}_0.webp')/1e6,2),flush=True)
def light():
    savebig('light',cv2.cvtColor(cv2.imread(OUT+'/light.png'),cv2.COLOR_BGR2RGBA),'6x6',88);z=np.load(OUT+'/world.npz');q=lambda a:cv2.resize(np.clip(a,0,1).astype(np.float32),(2048,2048),interpolation=cv2.INTER_LINEAR);gr=z['grass'].astype(np.float32).copy();import re;R=[(float(a),float(b)) for a,b in re.findall(r'\{ x: (-?[\d.]+), z: (-?[\d.]+)',open(HERE+'/../../src/tiger.ts').read().split('this.route = [')[1].split('];')[0])];Z=np.zeros(gr.shape,np.uint8);px=lambda p:(int((p[0]+512)*2),int((p[1]+512)*2))
    for a,b in zip(R,R[1:]+R[:1]):cv2.line(Z,px(a),px(b),255,3)
    Z=cv2.GaussianBlur(Z,(0,0),1.6).astype(np.float32)/255;gr*=1-.80*np.clip(Z*1.6,0,1) # the tigress keeps her own path open
    save('ctl',[np.dstack([q(z['td']/6),q(z['forest']),q(.5+.5*z['mud']-.5*z['rock']*(z['mud']<.01)),q(gr)])],'5x5',False,web=92)
    gy=np.gradient(z['h'],.5);n=np.dstack([-gy[1],np.ones_like(gy[0]),-gy[0]]);n/=np.linalg.norm(n,axis=2,keepdims=True);n=cv2.resize(n.astype(np.float32),(2048,2048));save('tern',[np.dstack([n[...,0]*.5+.5,n[...,2]*.5+.5,n[...,1],np.ones((2048,2048),np.float32)])],'6x6',False,web=92)
def fur(im,k):
    g=cv2.cvtColor((im[...,:3]*255).astype(np.uint8),cv2.COLOR_RGB2GRAY).astype(np.float32)/255;l=np.log(g+.06);h=l-cv2.GaussianBlur(l,(0,0),2.2);gy,gx=np.gradient(h);n=np.dstack([-gx*k,gy*k,np.ones_like(g)]);n/=np.linalg.norm(n,axis=2,keepdims=True);return n*.5+.5
def tiger():
    from trees import fill;a=rd(OUT+'/tiger_map.png');al=(a[...,3]>.4).astype(np.float32);a[...,:3]=gam(fill(lin(a[...,:3]),cv2.erode(al,np.ones((3,3)))));save('tiger',[a],'5x5',True,True);save('tiger_n',[nrm4(fur(a,2.2))],'5x5',False)
def jeep():
    J=RAW+'/jeep/';a=rd(J+'jeep_BaseColor.png');c=lin(a[...,:3]);hsv=cv2.cvtColor(a[...,:3],cv2.COLOR_RGB2HSV);hue,sat=hsv[...,0],hsv[...,1];mr=rd(J+'jeep_MetallicRoughness.png');met=mr[...,2]
    L=(c*[.3,.6,.1]).sum(2,keepdims=True);paint=np.clip((hue-23)/9,0,1)*np.clip((62-hue)/10,0,1)*np.clip((sat-.28)/.2,0,1)*np.clip((.95-sat)/.1,0,1);paint=cv2.GaussianBlur(paint.astype(np.float32),(0,0),1.)[...,None];ol=np.array([.155,.170,.082])*(.5+L*9)
    glow=(rd(J+'jeep_Emissive.png')[...,:3].max(2)>.1)|((hue<40)&(sat>.85)&(hsv[...,2]>.75));blue=np.clip((hue-170)/20,0,1)*np.clip((290-hue)/20,0,1);c=c*(1-blue[...,None]*.85)+L*np.array([1.02,1.,.95])*blue[...,None]*.85;c=np.where(glow[...,None],c,c*1.7*(1-paint)+np.minimum(ol,.6)*paint);o=np.dstack([gam(c),np.ones(L.shape[:2],np.float32)]).astype(np.float32);save('jeep',[o],'5x5',True)
    n=rd(J+'jeep_Normal.png');save('jeep_n',[np.dstack([n[...,0],n[...,1],mr[...,1],met])],'5x5',False);z=lambda t:cv2.resize(t,(512,512),interpolation=cv2.INTER_AREA);t=rd(J+'tires_BaseColor.png');t[...,:3]=gam(lin(t[...,:3])*1.5);t[...,3]=1;save('tyre',[z(t)],'5x5',True);n=rd(J+'tires_Normal.png');mr=rd(J+'tires_MetallicRoughness.png');save('tyre_n',[z(np.dstack([n[...,0],n[...,1],mr[...,1],mr[...,2]]))],'5x5',False)
    g=rd(J+'jeepwindows_BaseColor.png');print('glass a',g[...,3].min(),g[...,3].mean(),g[...,3].max(),g[...,:3].mean((0,1)));save('glass',[cv2.resize(g,(256,256),interpolation=cv2.INTER_AREA)],'5x5',True)
if __name__=='__main__':
    for f in([a for a in sys.argv[1:] if a not in KINDS] or ['ground','veg','grass','props','light']):globals()[f]()
