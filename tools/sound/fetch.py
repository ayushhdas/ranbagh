#!/usr/bin/env python3
"""Downloads the recordings listed in sources.json to /var/tmp/snd/raw (mono, 44.1 kHz). All are CC0 or CC BY.
pip install imageio-ffmpeg numpy scipy soundfile librosa; python3 tools/sound/fetch.py; python3 tools/sound/build.py; python3 tools/sound/voice.py"""
import json,os,subprocess,imageio_ffmpeg
H=os.path.dirname(os.path.abspath(__file__));D='/var/tmp/snd/raw';os.makedirs(D,exist_ok=True);bad=0
for n,s in json.load(open(H+'/sources.json')).items():
    o=f'{D}/{n}.wav'
    if os.path.exists(o): continue
    t=f'{D}/_{n}';r=subprocess.run(['curl','-sL','-A','Mozilla/5.0','--max-time','90','-w','%{http_code}','-o',t,s['get']],capture_output=True,text=True)
    if r.stdout!='200': print(n,'HTTP',r.stdout,s['get']);bad+=1;continue
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-y','-i',t,'-ac','1','-ar','44100',o],check=True);os.remove(t)
print('all there' if not bad else f'{bad} missing')
