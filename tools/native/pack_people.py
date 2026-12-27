#!/usr/bin/env python3
"""People for the camp and the jeep: 3 levels of detail with baked occlusion, texture layers, and trimmed movement clips.
Run after: node tools/people.mjs mesh|clip ...   Usage: pack_people.py [mesh] [tex] [moves] [ids...]"""
import sys,rt,mo
from people import *
from pack_trees import PUB
CAST=dict(driver='Wood_Male_01',guard='Police_Male_01',host='Male_Adult_15',imran='Male_Adult_17',nasreen='Female_Adult_06',zoya='Female_Child_02',peter='Male_Adult_05',anna='Female_Adult_09',arjun='Business_Male_06',ken='Male_Adult_10',maya='Female_Adult_08',banerjee='Male_Adult_14',kalu='Male_Adult_07',raju='Male_Adult_09',jagan='Male_Adult_02')
def layers(p):return [k for k,m in enumerate(p.mats) if 'pistol' not in m]
def mesh(id):
    p=Person(CAST[id]);L=layers(p);tri=np.arange(len(p.pos)).reshape(-1,3);tri=tri[np.isin(p.mi[tri[:,0]],L)]
    # weld the triangle soup
    key=np.c_[np.round(p.pos*20000),np.round(p.nrm*60),np.round(p.uv*16000),p.mi].astype(np.int64);_,fi,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.reshape(-1);I=inv[tri].astype(np.uint32);I=I[(I[:,0]!=I[:,1])&(I[:,1]!=I[:,2])&(I[:,0]!=I[:,2])]
    P,N,U,ji,jw,lay=[a[fi] for a in(p.pos,p.nrm,p.uv,p.ji,p.jw,p.mi)];N=N/np.linalg.norm(N,axis=1,keepdims=True)
    hair=np.array(['opacity' in p.mats[k] for k in p.mi[fi]]);sol=I[~hair[I[:,0]]];mid=rt.mesh(P,U,sol,np.zeros(len(sol)),[None]);sc=rt.scene([mid],[[1,0,0,0,0,1,0,0,0,0,1,0]]);ao=rt.sky(sc,P+N*.004,N,160,.5)
    G={};n0=len(I)
    for lod,(t,e) in enumerate(((n0,0),(2900,.012),(850,.04))):
        q=I if lod==0 else mo.simplify(P,N,U,I,t,e,opt=8,wn=.02,wu=.05)[0];i,a,n,u,j,w,l,o=mo.order(q,P,N,U,ji,jw,lay,ao)
        wi=np.round(w*255).astype(int);wi[:,0]+=255-wi.sum(1);G[f'l{lod}']=dict(pos=a.astype(np.float32),nrm=np.c_[np.round(n*127),np.round(np.clip(o,0,1)*127)].astype(np.int8),uv=np.round(np.clip(u,0,1)*65535).astype(np.uint16),ji=j.astype(np.uint8),jw=wi.astype(np.uint8),vis=np.c_[l,l*0,l*0,l*0].astype(np.int8)*1,idx=i.astype(np.uint16).reshape(-1));print(id,lod,len(q),'tris',len(a),'verts',end='; ')
    r=lambda a,k=5:np.round(a,k).tolist();m=dict(id=id,src=CAST[id],hip=p.hip,hair=[k for k in L if 'opacity' in p.mats[k]],inv=r(p.inv[:,:3].reshape(len(NB),12)),t0=r(p.t0),q0=r(p.q0),height=float(P[:,1].max()))
    print('bytes',mo.pack(f'{PUB}/p_{id}.bin',m,G))
def khaki(c):
    """the police blue becomes the khaki of an Indian forest guard; foreign badges are removed"""
    h=cv2.cvtColor(c[...,:3],cv2.COLOR_RGB2HSV);k=np.clip((h[...,0]-185)/15,0,1)*np.clip((250-h[...,0])/15,0,1)*np.clip((h[...,1]-.12)/.1,0,1);k=cv2.GaussianBlur(k.astype(np.float32),(0,0),1.5)[...,None];L=(c[...,:3]*[.3,.6,.1]).sum(2,keepdims=True);c=c.copy();c[...,:3]=c[...,:3]*(1-k)+np.clip(L*np.array([1.26,1.07,.74]),0,1)*k;return c
def badges(c):
    """cover the flag and the police crest on the sleeves with cloth from just below them (places in thousandths of the sheet)"""
    s=c.shape[0]/1000;c=c.copy()
    for x0,y0,x1,y1,dy in((97,486,194,562,78),(804,479,898,573,96)):
        X0,Y0,X1,Y1,D=[int(round(v*s)) for v in(x0,y0,x1,y1,dy)];a=c[Y0:Y1,X0:X1,:3];b=c[Y0+D:Y1+D,X0:X1,:3].copy();m=np.zeros(a.shape[:2],np.float32);e=max(2,int(7*s));m[e:-e,e:-e]=1;m=cv2.GaussianBlur(m,(0,0),e*.45)[...,None];rim=(m[...,0]<.05);b+=a[rim].mean(0)-b[rim].mean(0);c[Y0:Y1,X0:X1,:3]=np.clip(a*(1-m)+b*m,0,1)
    return c
def tex(id):
    import tex as X
    p=Person(CAST[id]);A,B=[],[]
    for k in layers(p):
        m=SRC+p.mats[k];a=tga(m+'_color.tga');op='opacity' in m
        if id=='guard' and ('body' in m or 'head' in m):
            if 'body' in m:a=badges(a)
            a=khaki(a)
        if not op:a[...,3]=1
        else:
            from trees import fill;al=(a[...,3]>.3).astype(np.float32);a[...,:3]=X.gam(fill(X.lin(a[...,:3]),al)).astype(np.float32)
        a=cv2.resize(a,(1024,1024),interpolation=cv2.INTER_AREA).astype(np.float32);A.append(a);f=m+'_normal.tga'
        if os.path.exists(f):n=tga(f,(512,512));n=badges(n) if id=='guard' and 'body' in m else n;sp=tga(m+'_specular.tga',(512,512))[...,:3].mean(2) if os.path.exists(m+'_specular.tga') else np.full((512,512),.12,np.float32)
        else:n=np.full((512,512,4),.5,np.float32);sp=np.full((512,512),.3,np.float32)
        B.append(X.nrm4(n,np.clip(sp*1.6,0,1)))
    X.save('p_'+id,A,'6x6',True,True);X.save('p_'+id+'_n',B,'5x5',False)
# name: (clip, first second, seconds, loop)
MV={}
for g in'mf':
    MV.update({f'sit_{g}':(g+'_sit_chair_idle_neutral_01',1,11,1),f'sitlook_{g}':(g+'_sit_chair_idle_look_around',0,8.6 if g=='m' else 7.1,0),f'sitwait_{g}':(g+'_sit_chair_idle_waiting_01',1.5,10,1),f'stand_{g}':(g+'_idle_neutral_01',1,9.5,1),f'stand2_{g}':(g+'_idle_neutral_03',1,12,1),f'look_{g}':(g+'_idle_look_around_01',0,4.5,0),f'talk_{g}':(g+'_gestic_talk_neutral_01',1,12,1),f'listen_{g}':(g+'_gestic_listen_neutral_01',1,10,1),f'walk_{g}':(g+'_walk_neutral_01',0,99,2),f'laugh_{g}':(g+'_gestic_laugh_loud',0,9,0),f'excited_{g}':(g+'_gestic_talk_excited_01',1,9,0),f'pic_{g}':(g+'_take_picture',0,8.4,0),f'no_{g}':(g+'_gestic_listen_deny_01',0,3,0),f'shrug_{g}':(g+'_gestic_shrug_01',0,1.8,0),f'clap_{g}':(g+'_claphands_01',0,6.9,0)})
MV.update(cheer_m=('m_cheer_01',2.4,8,0),cheer_f=('f_cheer_01',.6,8.5,0),fist_m=('m_cheer_03',0,4.2,0),fist_f=('f_cheer_03',0,3.2,0),wave_m=('m_wave_01',0,2.8,0),wave_f=('f_wave_01',.3,3.3,0),sad_m=('m_gestic_listen_sad_01',10,7,0),sad_f=('f_gestic_listen_sad_01',8,7,0),angry_m=('m_gestic_listen_angry_01',4,7,0),angry_f=('f_gestic_listen_angry_01',8.5,7,0),present_m=('m_gestic_presentation_left_01',1.4,8,0),invite_m=('m_invite_sit',0,4.3,0))
def moves():
    G={};I={};nb=len(BODY)
    for k,(c,s,L,lp) in MV.items():
        C=Clip(c);q=C.q[:,:nb];t=C.t.copy();f=C.fps;a=int(round(s*f));sp=0
        if lp==2:
            n=int(round(C.dur*f));q=q[:n];t=t[:n];sp=float((C.t[-1,2]-C.t[0,2])/((len(C.t)-1)/f));t[:,2]-=C.t[0,2]+np.arange(n)/f*sp
        else:
            n=min(int(L*f),len(q)-a);Q=q[a:a+n].copy();T=t[a:a+n].copy()
            if lp:
                F=int(.6*f)
                for i in range(n-F,n):
                    w=(i-(n-F)+1)/F;w=w*w*(3-2*w);z=q[a+i-n] if a+i-n>=0 else q[0];z=z*np.sign((z*Q[i]).sum(1,keepdims=True)+1e-9);Q[i]=Q[i]*(1-w)+z*w;T[i]=T[i]*(1-w)+t[max(a+i-n,0)]*w
            q,t=Q,T
        q=q/np.linalg.norm(q,axis=2,keepdims=True)
        for i in range(1,len(q)):q[i]*=np.sign((q[i]*q[i-1]).sum(1,keepdims=True)+1e-9)
        ref=.895 if k.endswith('m') else .9233;G[k]=dict(q=np.round(q*32767).astype(np.int16).reshape(-1),t=(t/ref).astype(np.float32).reshape(-1));I[k]=dict(n=len(q),fps=f,loop=int(bool(lp)),v=round(sp/ref,4));print(k,len(q),round(sp,2),end=' | ')
    p=Person('Wood_Male_01');print('\nmoves bytes',mo.pack(PUB+'/moves.bin',dict(names=NB,par=p.par,nb=nb,clips=I),G))
if __name__=='__main__':
    a=sys.argv[1:];ids=[x for x in a if x in CAST] or list(CAST);do=[x for x in a if x in('mesh','tex','moves')] or ['mesh','tex','moves']
    if 'moves' in do:moves()
    for i in ids:
        if 'mesh' in do:mesh(i)
        if 'tex' in do:tex(i)
