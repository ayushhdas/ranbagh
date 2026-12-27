"""Where every animal comes from, which way it faces in its file, how big it really is."""
import numpy as np,os
from glb import read
from trees import RAW
WL=RAW+'/wl/'
def R(y=0,x=0,z=0):
    c,s=np.cos(y),np.sin(y);A=np.array([[c,0,s],[0,1,0],[-s,0,c]]);c,s=np.cos(x),np.sin(x);B=np.array([[1,0,0],[0,c,-s],[0,s,c]]);c,s=np.cos(z),np.sin(z);C=np.array([[c,-s,0],[s,c,0],[0,0,1]]);return A@B@C
# file, turn so it faces +z, height of the back or head in metres (measure, value)
SRC=dict(chital=dict(f='buck2',yaw=np.radians(60.),h=1.42),boar=dict(f='h_warthog',yaw=0,h=.98),gaur=dict(f='h_buffalo',yaw=0,h=1.85),doe=dict(f='gazelle',yaw=0,h=1.05),macaque=dict(f='macaque',yaw=0,h=.62),mugger=dict(f='gator',yaw=-np.pi/2,h=.46),bear=dict(f='bearA',yaw=0,x=np.pi/2,h=.86),peahen=dict(f='peahen',yaw=-np.pi/2,h=.8))
def raw(k,pics=True):
    s=SRC[k];P,M=read(WL+s['f']+'.glb',pics);r=R(s['yaw'],s.get('x',0));o=[]
    A=np.nan_to_num(np.concatenate([p['pos']@r.T for p in P]));lo,hi=A.min(0),A.max(0);sc=s['h']/(hi[1]-lo[1]) if 'sc' not in s else s['sc']
    c=np.array([(lo[0]+hi[0])/2,lo[1],(lo[2]+hi[2])/2])
    for p in P:o.append(dict(p,pos=((p['pos']@r.T-c)*sc).astype(np.float32),nrm=(p['nrm']@r.T).astype(np.float32)))
    return o,M
