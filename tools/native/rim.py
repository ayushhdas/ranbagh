"""A low bank round the waterhole, so that dips in the ground beside it stay dry. Used by world.py; run alone to patch public/w/h.bin."""
import numpy as np
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def rim(h,dw,X,Z,pool,r,level):
    """h: heights, dw: metres to the water edge (negative in the water)"""
    near=np.hypot(X-pool[0],Z-pool[1])<r*2.4;f=level+.24*ss(.4,2.4,dw)-6*ss(5.5,14,dw);return np.where(near&(dw>.4)&(dw<14),np.maximum(h,f),h)
if __name__=='__main__':
    import json,cv2,sys
    W='/home/user/ranbagh/public/w';J=json.load(open(W+'/world.json'));n=J['n'];h=np.fromfile(W+'/h.bin','<u2').reshape(n,n)/640-20;g=np.fromfile(W+'/rg.bin',np.uint8);m=int(round((len(g)/4)**.5));dw=(g.reshape(m,m,4)[...,2].astype(np.float32)-64)/4
    ax=np.arange(n)*.5;q=np.meshgrid(ax/2,ax/2);dw=cv2.remap(dw,q[0].astype(np.float32),q[1].astype(np.float32),cv2.INTER_LINEAR);X,Z=np.meshgrid(ax-512,ax-512);P=J['water'];k=rim(h,dw,X,Z,(P['x'],P['z']),P['r'],P['y']);d=k-h
    print('raised',(d>.001).sum()*.25,'m2, most',d.max().round(3),'m; steepest before/after',[np.abs(np.diff(a[900:1000,1050:1300],axis=0)).max().round(3) for a in(h,k)])
    # the river sheet: ground lower than the water, dry on paper, under the drawn strip
    R=np.array(J['river']['p']);c=np.full(h.shape,1e9)
    for a in range(0,n,8): 
        pass
    s=(slice(None,None,4),)*2;D=np.min([np.hypot(X[s]-p[0],Z[s]-p[1])-(p[2]*1.35+2) for p in R],0);bad=(D<0)&(dw[s]>2.6)&(h[s]<J['river']['y']);print('river: flooded dry ground',bad.sum()*4,'m2');[print('  at',X[s][i],Z[s][i],round(h[s][i],2)) for i in list(zip(*np.nonzero(bad)))[::max(1,bad.sum()//6)]] if bad.any() else None
    if 'write' in sys.argv: np.round((k+20)*640).clip(0,65535).astype('<u2').tofile(W+'/h.bin');print('written')
