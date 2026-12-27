"""Portraits for the booking cards, rendered from the game's own people (Rocketbox, MIT) into public/t/face_<id>.webp"""
import sys;from people import *;from pack_people import CAST;from PIL import Image
ids=sys.argv[1:] or [i for i in CAST if i not in('driver','guard','host')]
for id in ids:
    p=Person(CAST[id]);fem=CAST[id].startswith('Female');c=Clip('f_idle_neutral_01' if fem else 'm_idle_neutral_01') if False else None
    W=p.bind if c is None else p.fk(c.q[0],c.t[0]);h=p.bind[ID['Head']][:3,3];T=p.tex(1024);P,N=p.skin(W);z=np.array([np.sin(.32),.05,np.cos(.32)]);z/=np.linalg.norm(z);R=np.stack(basis(z,np.array([0,1.,0])));L=[]
    for k in range(len(p.mats)):
        i=np.where(p.mi==k)[0]
        if T[k] is not None:L.append((P[i],N[i],p.uv[i],np.arange(len(i)).reshape(-1,3),T[k]))
    o=shoot(L,R,h+np.array([0,.045,.02]),.21,176,3);n=o[...,4:7]@R;l=np.clip(n@np.array([-.55,.45,.7]),0,1);sky=n[...,1]*.5+.5;im=(o[...,:3]/255)**2.2*(l[...,None]*np.array([1.9,1.6,1.25])+(.25+.45*sky[...,None])*np.array([.8,.92,1.05]))
    s=im.shape[0];yy=np.linspace(0,1,s)[:,None,None];bg=np.array([.10,.115,.06])*(1.25-yy*.7);im=np.where(o[...,3:4]==0,bg,im);im=im/(1+im*.35);im=cv2.resize(im.astype(np.float32),(176,176),interpolation=cv2.INTER_AREA).clip(0,1)**(1/2.2);Image.fromarray((im*255).astype(np.uint8)).save(f'../../public/t/face_{id}.webp',quality=86);print(id,h.round(2),flush=True)
