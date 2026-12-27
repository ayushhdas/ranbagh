"""Listens to every single voice line with a speech recogniser and compares it with its caption. python3 tools/sound/check.py"""
import re,json,subprocess,os,difflib,io,librosa,numpy as np
from faster_whisper import WhisperModel
import imageio_ffmpeg
H=os.path.dirname(os.path.abspath(__file__));V=json.loads(re.search(r'= (\{.*\});',open(H+'/../../src/voices.ts').read(),re.S)[1]);B=open(H+'/../../public/s/voice.snd','rb').read();M=WhisperModel('base.en',device='cpu',compute_type='int8',download_root='/var/tmp/snd/wh');n=lambda s:re.sub(r'[^a-z0-9]','',s.lower());low=0
for k,(o,l,s) in V.items():
    p=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-f','mp3','-i','-','-f','f32le','-ac','1','-ar','16000','-'],input=B[o:o+l],capture_output=True).stdout;a=np.frombuffer(p,np.float32);t=k.split('|')[1];g=' '.join(x.text.strip() for x in M.transcribe(np.pad(a,(4000,8000)),beam_size=5)[0]);r=difflib.SequenceMatcher(None,n(t),n(g)).ratio();i=np.where(np.abs(a)>.02)[0]
    if r<.86: low+=1;print(f'{r:.2f} {s:.1f}s [{k}] -> {g}')
    if len(a)/16000>1.2+len(t)*.095: print('long',s,k)
print(len(V),'lines checked,',low,'differ')
