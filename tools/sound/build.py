#!/usr/bin/env python3
"""Builds public/s/fx.snd and src/sounds.ts from the recordings listed in sources.json (fetch.py downloads them).
Every sound of the game is a recording: the engine is one diesel, cut into single cycles and put together again for each speed."""
import sys,os,json,subprocess
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from dsp import *
import imageio_ffmpeg
FF=imageio_ffmpeg.get_ffmpeg_exe();ROOT=os.path.abspath(os.path.dirname(os.path.abspath(__file__))+'/../..');TMP='/var/tmp/snd/fx';os.makedirs(TMP,exist_ok=True);rng=np.random.default_rng(11)
S={} # name -> (signal, is a loop, kbit/s)
def add(n,x,lp_=False,br=72): S[n]=(x,lp_,br)
def shot(n,x,l=.14,a=.004,b=.05,br=72): add(n,fade(level(x,l),a,b),False,br)
# ---- engine
def engine():
    x=hp(load('golf'),34);x=bell(bell(bell(x,62,-7,1.1),420,3,.7),2600,2.5,.6)
    raw=load('golf');a=raw[:int(7.05*R)];pa,_=phase(a,30,24,180);b0,b1=int(7.7*R),int(10.7*R);pb,_=phase(raw[b0:b1],30,26,36,lock=2);i1=int(1.05*R);pi,_=phase(raw[:i1],30,26,36,lock=2)
    def take(rate,lo,hi,t0,t1): u,v=int(t0*R),int(t1*R);return cycles(x[u:v],pa[u:v],rate,lo,hi)
    A,n,m=cycles(x[b0:b1],pb,30,20,40);B,_,_=cycles(x[:i1],pi,30,20,40);y,_=rebuild([c for _,c in A+B],n,m,3.2,rng);add('e900',level(tame(y,k=4.5),.12),True,64)
    for nm,rate,lo,hi,t0,t1,sec in [('e1500',50,36,76,1.0,2.15,2.8),('e2500',83,74,93,1.8,3.4,2.8),('e3400',112,92,142,3.0,4.0,2.4),('e4650',155,138,175,3.7,5.7,2.4),('c1500',50,33,76,6.35,7.05,2.6),('c2700',90,70,125,5.8,6.8,2.6)]:
        C,n,m=take(rate,lo,hi,t0,t1);y,k=rebuild([c for _,c in C],n,m,sec,rng);add(nm,level(tame(y),.12),True,64);print(nm,len(C),'cycles',k,'used')
engine()
# ---- ground
add('gravel',level(loop(even(hp(speed(cut(load('t_bike2'),1.2,17),.74),90)),5.),.12),True,80)
earth=even(lp(speed(cut(load('t_path'),7.5,15),.62),2600));low=even(lp(hp(cut(load('c_int80'),22,40),45),420))[:len(earth)];n=min(len(earth),len(low));add('earth',level(tame(loop(earth[:n]/loud(earth)*.10+low[:n]/np.std(low)*.09,5.),900,4.),.12),True,64)
add('stems',level(loop(even(hp(speed(cut(load('g_mis6'),9.5,16),.84),180),.4),5.),.12),True,80)
br=[fade(level(cut(load(a),s,e),.12),.08,.15) for a,s,e in [('g_mis1',.3,1.5),('g_mis2',.25,1.4),('g_mis3',.1,1.),('g_mis4',.4,1.9),('g_mis5',.4,2.2)]]
tw=load('g_twigs');e=np.convolve(np.abs(tw),np.ones(400)/400,'same');tk=[]
for i in np.argsort(-e):
    if all(abs(i-j)>.3*R for j in tk): tk.append(i)
    if len(tk)>=10: break
tw=[fade(level(tw[max(0,i-900):i+int(.12*R)],.12,.7),.002,.05) for i in tk];q=scatter(br,5.,.32,rng,(.5,1),(.7,1.05));u=scatter(tw,5.,.22,rng,(.2,.9),(.6,1.));add('brush',level(q/loud(q)*.1+u*.6,.12),True,80)
ms=load('m_steps');e=np.convolve(ms*ms,np.ones(4000)/4000,'same');pk,_=ss.find_peaks(e,distance=int(.25*R),height=np.median(e)*1.5);mg=[fade(level(ms[max(0,i-int(.12*R)):i+int(.2*R)],.12,.8),.03,.08) for i in pk]
bg=scatter([fade(cut(load('m_broth'),a,a+.8),.05,.1) for a in np.arange(.2,5.8,.7)],5.,.12,rng,(.5,1),(.55,.8));y=scatter(mg,5.,.055,rng,(.4,1),(.55,.85));add('mud',level(lp(y/loud(y)*.1+bg/loud(bg)*.05,6000),.12),True,72);print('mud',len(mg),'steps')
add('skid',level(loop(even(hp(cut(load('t_spin'),1.08,2.5),60),.3),1.05,.3),.12),True,72)
add('wade',level(loop(even(hp(cut(load('p_run'),1.,8.8),120)),4.5),.12),True,80)
g=load('k_drawer');e=np.convolve(np.abs(g),np.ones(900)/900,'same');rk=[]
for i in np.argsort(-e):
    if all(abs(i-j)>.5*R for j in rk): rk.append(i)
    if len(rk)>=14: break
rat=[fade(level(hp(g[max(0,i-1500):i+int(.22*R)],350),.12,.7),.004,.09) for i in rk if i>2000];add('rattle',level(scatter(rat,5.,.06,rng,(.1,.8),(.55,.95)),.12),True,72)
# ---- air
add('wind',level(loop(even(lp(hp(cut(load('w_wind'),18,34),40),1500),2.,.5),8.),.12),True,56)
add('leaf',level(tame(loop(even(hp(cut(load('w_tree'),60,75),220),1.5,.7),8.),2200,3.5),.12),True,72)
bed=clean(bell(bell(hp(cut(load('d_coucal'),240,256),260),5900,-24,1.),6900,-10,2.),k=1.15,floor=.30)
for t in clicks(bed): bed=patch(bed,t)
add('forest',level(loop(even(bed,2.,.4),12.,1.5),.12),True,72)
add('brook',level(loop(even(hp(cut(load('s_brook'),20,30),120)),5.),.12),True,72)
# ---- knocks
th=load('k_thumps');T=[cut(th,a,a+.5) for a in (0,1.70,3.46,5.28,7.1)];door=cut(load('k_door'),3.9,4.5);slam=cut(load('k_bodydoor'),.86,1.25);bang=cut(load('k_metalbang'),.02,1.1);pl=[cut(load(a),s,s+.6) for a,s in (('k_plate1',.40),('k_plate2',.88),('k_plate3',.07))]
def on(x): # starts exactly at the hit
    e=np.abs(x);i=int(np.argmax(e>e.max()*.12));return x[max(0,i-60):]
def mix(*L):
    n=max(len(x) for x,_ in L);y=np.zeros(n)
    for x,g in L: y[:len(x)]+=fade(x,0,min(.12,len(x)/R/3))*g/max(np.abs(x).max(),1e-6)
    return y
for i,(a,b,c) in enumerate([(T[0],rat[0],slam),(T[2],rat[3],door),(T[3],rat[5],slam),(T[4],rat[7],door)]): x=mix((lp(on(speed(a,.85)),1500),.7),(lp(on(c),2800),.6),(b,.22));shot(f'knock{i}',bell(x,75,-4)*np.exp(-np.arange(len(x))/R/.13),.15,.001,.08)
for i,(a,b) in enumerate([(pl[2],T[1]),(pl[0],T[4]),(pl[1],T[2])]): x=mix((lp(fade(on(a),0,.2),500),.9),(lp(fade(on(speed(b,.6)),0,.2),700),.6));shot(f'bump{i}',x*np.exp(-np.arange(len(x))/R/.16),.13,.001,.15,56)
shot('crash0',mix((on(cut(load('k_crash'),1.36,2.9)),.8),(on(speed(T[0],.7)),.6)),.2,.001,.5);shot('crash1',mix((on(bang),.7),(on(speed(T[2],.65)),.7),(rat[2],.3)),.2,.001,.3)
# ---- water
for i,(a,s,e) in enumerate([('p_bucket7',.12,1.35),('p_bucket8',.05,1.2),('p_splash1',0,.55),('p_paddle',0,1.3)]): shot(f'splash{i}',hp(cut(load(a),s,e),90),.13,.015,.35)
# ---- animals and birds
def call(n,src,s,e,lo,hi=None,noise=None,l=.14,k=2.2,fl=.03,r=1.,a=.02,b=.08,br=64):
    x=load(src);y=clean(cut(x,s,e),cut(x,*noise) if noise else None,k,fl);y=hp(y,lo,4)
    if hi: y=lp(y,hi,4)
    shot(n,speed(y,r) if r!=1 else y,l,a,b,br)
call('sambar0','a_sambar1',11.04,11.95,300,noise=(8,10.5));call('muntjac0','a_muntjac',3.0,3.75,500,noise=(5,8));call('muntjac1','a_muntjac',8.2,9.05,500,noise=(5,8));call('muntjac2','a_muntjac2',4.95,5.75,500,noise=(3.2,4.7))
for i,(s,e,n) in enumerate([(49.70,50.10,(48,49.4)),(83.10,83.48,(81.6,82.8)),(67.69,68.02,(66,67.2))]): call(f'chital{i}','a_chital3',s,e,780,3000,n,fl=.0,k=2.6,a=.03,b=.09)
for i,(s,e) in enumerate([(.2,1.62),(1.72,3.15)]): call(f'peacock{i}','a_pea4',s,e,420,noise=(3.6,5.0),b=.2)
for i,(s,e) in enumerate([(2.2,3.28),(3.3,4.4),(4.5,5.95)]): call(f'peacock{i+2}','a_pea5',s,e,420,noise=(1.5,2.1),b=.2)
shot('trumpet0',hp(cut(load('a_trumpet'),.13,1.4),150),.16,.01,.25)
for i,(s,e) in enumerate([(3.1,5.),(10.3,12.8)]): call(f'trumpet{i+1}','a_eleph2',s,e,70,noise=(12.9,13.8),b=.3,l=.16)
call('rumble','a_eleph3',3.,7.2,40,2500,b=.6,l=.15)
call('blow0','n_hsnort2',1.0,1.98,60,noise=(2.1,2.9),r=.74);call('blow1','n_hsnort',.38,.95,60,r=.72);call('blow2','n_hsnort',1.9,2.5,60,r=.78)
call('pig0','n_pigs',.28,1.65,120,noise=(0,.2));call('pig1','n_piggr',.22,1.1,120,noise=(1.1,1.4));call('pig2','n_pigsn',.33,.55,120)
for i,(s,e) in enumerate([(.15,1.75),(6.9,8.7)]): call(f'tiger{i}','a_tiger',s,e,60,b=.4,l=.16)
call('growl','a_tiger2',14.6,17.6,50,b=.6,l=.13,k=1.5,fl=.2)
call('leopard','a_leop2',.03,.44,150,r=.9)
B=[('koel','d_koel2',4.3,10.3,900,3400,(11.6,18)),('hawk0','d_hawk',4.05,5.5,1250,2700,(2.3,4.)),('hawk1','d_hawk',6.95,8.4,1250,2700,(5.5,6.9)),('barbet','d_barbet2',10.0,16.4,650,1250,(0,3)),('lapwing0','d_lapwing2',4.7,6.5,1100,7000,(0,.8)),('lapwing1','d_lapwing2',10.4,12.05,1100,7000,(0,.8)),('hornbill','d_hornb',.45,1.75,2300,7000,(0,.35)),('francolin','d_franc',13.6,18.6,900,4700,(6,8.2)),('junglefowl','d_jfowl',.06,3.05,350,7000,(3.1,3.8))]
for n,s,a,b,lo,hi,nz in B: call(n,s,a,b,lo,hi,nz,k=2.6,fl=.01,a=.06,b=.2,br=56)
# ---- things
near=mix((on(cut(load('r_rifle1'),.03,1.15)),1.),(on(lp(cut(load('r_win'),1.,2.6),900)),.8));far=clean(hp(cut(load('r_far'),1.30,3.4),70),cut(load('r_far'),.7,1.25),2.,.03);t=np.zeros(int(2.3*R));t[:len(near)]+=near;t[int(.16*R):int(.16*R)+len(far)]+=far/np.abs(far).max()*.28;shot('shot',t,.26,.0005,.5,80);shot('shotfar',mix((far,1.),(np.pad(cut(load('r_mid'),.52,1.45),(0,0)),.25)),.2,.004,.5)
shot('starter',hp(cut(load('rm_start'),.05,2.6),50),.12,.005,.7)
shot('horn',cut(load('h_old2'),.05,.60),.17,.008,.04);shot('shutter',cut(load('x_shutter'),.0,.36),.12,.001,.06)
add('winch',level(loop(even(hp(cut(load('x_winch'),9,13),120)),2.6),.10),True,56)
shot('walkie0',cut(load('x_walkie'),.62,1.35),.05,.01,.05);shot('walkie1',cut(load('x_walkie2'),.12,.34),.04,.005,.03)
shot('bowl',cut(load('x_bowl2'),.0,4.2),.10,.001,1.6,64)
x=hp(load('x_xsr'),40);add('bike',level(loop(x,6.,.4),.12),True,64)
# ---- write
os.makedirs(ROOT+'/public/s',exist_ok=True);out=b'';ix={};tot={}
for n,(x,lo,br) in S.items():
    assert np.isfinite(x).all() and np.abs(x).max()<=.9,(n,np.abs(x).max());w=f'{TMP}/{n}.wav';sf.write(w,x,R,subtype='PCM_16');m=f'{TMP}/{n}.mp3';subprocess.run([FF,'-v','error','-y','-i',w,'-c:a','libmp3lame','-b:a',f'{br}k','-ac','1','-map_metadata','-1','-write_xing','0','-id3v2_version','0',m],check=True);b=open(m,'rb').read();ix[n]=[len(out),len(b)]+([round((len(x)-2*PAD)/R,5)] if lo else []);out+=b;tot[n]=(round(len(x)/R,2),len(b)//1024)
open(ROOT+'/public/s/fx.snd','wb').write(out)
open(ROOT+'/src/sounds.ts','w').write('// generated by tools/sound/build.py: where each recording lies in public/s/fx.snd [start, bytes, seconds of loop]\nexport const FX: Record<string, [number, number, number?]> = '+json.dumps(ix,separators=(',',':'))+';\nexport const FX_BYTES = '+str(len(out))+';\n')
print(len(S),'sounds',len(out)//1024,'KB');print(tot)
