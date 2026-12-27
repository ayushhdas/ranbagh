"""Small audio tools for tools/sound/build.py."""
import numpy as np,scipy.signal as ss,soundfile as sf
R=44100
def load(n): d,r=sf.read(f'/var/tmp/snd/raw/{n}.wav'); assert r==R; return d.astype(np.float64)
def cut(x,a,b): return x[int(a*R):int(b*R)].copy()
def hp(x,f,o=2): return ss.sosfiltfilt(ss.butter(o,f,'hp',fs=R,output='sos'),x)
def lp(x,f,o=2): return ss.sosfiltfilt(ss.butter(o,min(f,R*.49),'lp',fs=R,output='sos'),x)
def bell(x,f,db,q=1.):
    A=10**(db/40);w=2*np.pi*f/R;a=np.sin(w)/(2*q);b=[1+a*A,-2*np.cos(w),1-a*A];c=[1+a/A,-2*np.cos(w),1-a/A];return ss.lfilter(np.array(b)/c[0],np.array(c)/c[0],x)
def fade(x,a=.005,b=.03):
    x=x.copy();n,m=int(a*R),int(b*R)
    if n:x[:n]*=np.sin(np.linspace(0,np.pi/2,n))**2
    if m:x[-m:]*=np.cos(np.linspace(0,np.pi/2,m))**2
    return x
def speed(x,k):
    """faster and higher for k>1, slower and lower for k<1"""
    n=int(len(x)/k);S=np.fft.rfft(x);m=n//2+1;T=np.zeros(m,complex);c=min(m,len(S));T[:c]=S[:c];return np.fft.irfft(T,n)*n/len(x)
def clean(x,noise=None,k=2.2,floor=.06,N=1024):
    """takes a steady background out: each frequency is turned down when it does not rise above its own noise level"""
    f,t,S=ss.stft(x,R,nperseg=N,noverlap=N*3//4);A=np.abs(S);B=np.abs(ss.stft(noise,R,nperseg=N,noverlap=N*3//4)[2]) if noise is not None else A
    n=np.median(B,1,keepdims=True)*1.2 if noise is not None else np.percentile(A,25,axis=1,keepdims=True)*1.3
    g=np.clip(1-(k*n/np.maximum(A,1e-9))**2,0,1);g=ss.convolve2d(g,np.outer([.25,.5,.25],np.ones(5)/5),mode='same',boundary='symm');g=floor+(1-floor)*g
    y=ss.istft(S*g,R,nperseg=N,noverlap=N*3//4)[1];return y[:len(x)] if len(y)>=len(x) else np.pad(y,(0,len(x)-len(y)))
def K(x):
    """level as heard: bass counts for little"""
    y=ss.sosfilt(ss.butter(2,140,'hp',fs=R,output='sos'),x);return y+.6*ss.sosfilt(ss.butter(1,1800,'hp',fs=R,output='sos'),y)
def loud(x):
    y=K(x)**2;w=int(.05*R);e=np.convolve(y,np.ones(w)/w,'same')[::w//4];e=np.sort(e)[-max(1,len(e)//2):];return float(np.sqrt(e.mean()))
def level(x,l=.12,pk=.89):
    x=x*l/max(loud(x),1e-9);p=np.abs(x).max();return x if p<=pk else soft(x,pk)
def soft(x,pk=.89):
    """rounds off peaks instead of clipping them"""
    a=np.abs(x);t=pk*.6;o=a>t;y=x.copy();y[o]=np.sign(x[o])*(t+(pk-t)*np.tanh((a[o]-t)/(pk-t)));return y
PAD=int(.06*R)
def loop(x,sec,xf=.35):
    """seamless loop of `sec` seconds; extra sound from the other end on both sides, so that a coder's delay cannot open the seam"""
    n,m=int(sec*R),int(xf*R);assert len(x)>=n+m,(len(x)/R,sec+xf);y=x[:n].copy();u=np.linspace(0,np.pi/2,m);y[:m]=x[:m]*np.sin(u)+x[n:n+m]*np.cos(u);return wrap(y)
def wrap(y): return np.concatenate([y[-PAD:],y,y[:PAD]])
def even(x,win=.6,amount=.8):
    """levels out slow swells, so a loop does not breathe"""
    w=int(win*R);e=np.sqrt(np.convolve(x*x,np.hanning(w)/np.hanning(w).sum(),'same')+1e-10);return x*(np.median(e)/e)**amount
def tame(x,f=2200,k=2.6):
    """rounds off lone ticks above f Hz and leaves everything else as it is"""
    y=hp(x,f);e=np.sqrt(np.median(y*y)/.455)+1e-9;t=k*e;a=np.abs(y);z=np.where(a>t,np.sign(y)*(t+.6*e*np.tanh((a-t)/(1.5*e))),y);return x-y+z
def clicks(x,k=14):
    """moments where the wave jumps far more than it usually does"""
    d=np.abs(np.diff(x,2));w=int(.02*R);m=np.array([d[i:i+w].max() for i in range(0,len(d)-w,w)]);return [(i+.5)*w/R for i in np.where(m>k/4*np.median(m))[0] if .1<i*w/R<len(x)/R-.1 and i*w/R>.6]
def patch(x,t,w=.03,back=.5):
    """covers a click at t seconds with the sound from a moment before"""
    x=x.copy();a,b=int((t-w)*R),int((t+w)*R);u=np.minimum(1,(1-np.abs(np.linspace(-1,1,b-a)))*3);x[a:b]=x[a:b]*(1-u)+x[a-int(back*R):b-int(back*R)]*u;return x
def scatter(grains,sec,every,rng,amp=(.5,1),rate=(.8,1.2)):
    """a loop made of many separate recordings laid at random over each other"""
    n=int(sec*R);y=np.zeros(n);t=0.
    while t<sec:
        g=speed(grains[rng.integers(len(grains))],rng.uniform(*rate))*rng.uniform(*amp);i=(int(t*R)+np.arange(len(g)))%n;np.add.at(y,i,g);t+=rng.exponential(every)
    return wrap(y)
def phase(x,f0,lo,hi,harm=(1,2,3,4),step=.05,lock=1):
    """follows an engine's firing rate from f0 Hz, using several harmonics together; returns its phase in turns, and the rate"""
    N=6144;H=256;w=np.hanning(N);p=np.pad(x,(N//2,N//2));T=np.arange(0,len(x),H);M=N*4;df=R/M;f=np.zeros(len(T));c=f0;G=np.arange(lo,hi,.25)
    Z=np.array([np.abs(np.fft.rfft(p[t:t+N]*w,M))[:int(hi*max(harm)/df)+4] for t in T]);Z=np.log(Z/np.median(Z,1,keepdims=True)+.3)
    E=sum(np.array([np.interp(G*h,np.arange(Z.shape[1])*df,z) for z in Z])/h**.5 for h in harm)
    # best path through the picture: it may only bend, not jump
    n=len(G);D=np.full((len(T),n),-1e9);B=np.zeros((len(T),n),int);D[0]=E[0]-.4*np.abs(G-f0);W=6
    for i in range(1,len(T)):
        C=np.stack([np.concatenate([np.full(max(0,k),-1e9),D[i-1][max(0,-k):n-max(0,k)],np.full(max(0,-k),-1e9)])-step*abs(k) for k in range(-W,W+1)]);b=C.argmax(0);D[i]=E[i]+C[b,np.arange(n)];B[i]=np.clip(np.arange(n)-(b-W),0,n-1)
    j=int(D[-1].argmax())
    for i in range(len(T)-1,-1,-1): f[i]=G[j];j=B[i][j]
    f=np.convolve(np.pad(f,(6,6),'edge'),np.hanning(15)[1:-1]/np.hanning(15).sum(),'valid');q=np.interp(np.arange(len(x)),T,f);rough=np.cumsum(q)/R
    z=ss.sosfiltfilt(ss.butter(2,5,'lp',fs=R,output='sos'),x*np.exp(-2j*np.pi*rough*lock));fix=np.unwrap(np.angle(z))/(2*np.pi)/lock
    return rough+np.convolve(np.pad(ss.medfilt(fix[::64],41),(20,20),'edge'),np.ones(41)/41,'valid').repeat(64)[:len(x)],q
def cycles(x,p,rate,lo,hi,per=4,ov=.10):
    """the recording cut into engine cycles of `per` firings, each bent to exactly the same length; only those between lo and hi firings per second"""
    n=int(round(per/rate*R));m=int(n*ov);g=np.arange(-m,n+m)/n*per;out=[];k=np.ceil(p[0])+1;P=np.maximum.accumulate(p)
    while k+per+1<P[-1]:
        t=np.interp(k+g,P,np.arange(len(P)));f=per/((t[-m-1]-t[m])/R)
        if lo<=f<=hi: out.append((f,np.interp(t,np.arange(len(x)),x)*1.0))
        k+=per
    return out,n,m
def rebuild(C,n,m,sec,rng,per=4):
    """a loop from single engine cycles in an order that never repeats soon, joined where they fit best"""
    C=[c for c in C];ref=C[0]
    for i,c in enumerate(C): # same cylinder first in every cycle
        a=[np.dot(np.roll(c[m:-m],int(k*n/per)),ref[m:-m]) for k in range(per)];k=int(np.argmax(a))
        if k: b=np.roll(c[m:-m],int(k*n/per));C[i]=np.concatenate([b[-m:],b,b[:m]])
    H=np.array([np.std(np.diff(c)) for c in C]);C=[c for c,h in zip(C,H) if h<np.median(H)*1.7] if len(C)>14 else C;e=np.median([loud(c) for c in C]);C=[c*(e/max(loud(c),1e-6))**.7 for c in C];N=max(4,round(sec*R/n));y=np.zeros(N*n);used=np.zeros(len(C));last=[];w=np.sin(np.linspace(0,np.pi/2,2*m))**2;prev=None
    for i in range(N):
        j=[k for k in range(len(C)) if k not in last] or list(range(len(C)));cost=[(np.mean((C[k][:2*m]-prev[-2*m:])**2) if prev is not None else 0)*(1+.35*used[k])*rng.uniform(.35,1.65) for k in j];k=j[int(np.argmin(cost))] if prev is not None else j[0]
        used[k]+=1;last=(last+[k])[-max(1,min(len(C)//3,5)):];c=C[k].copy();c[:2*m]*=w;c[-2*m:]*=w[::-1];ix=(np.arange(-m,n+m)+i*n)%len(y);np.add.at(y,ix,c);prev=C[k]
    return wrap(y),int((used>0).sum())
