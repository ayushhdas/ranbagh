#!/usr/bin/env python3
"""Downloads every source asset (CC0 / CC-BY only) into $RAW and records verified licences in tools/licenses.json."""
import json,os,urllib.request,concurrent.futures as cf
RAW=os.environ.get('RAW','/var/tmp/r');UA={'User-Agent':'ranbagh-pipeline'};HERE=os.path.dirname(os.path.abspath(__file__))
SK={'jeep/jeepb':'8dd9a0b3faa84aaa813431b44c716a6d','an/runTiger':'fc2c7fd74dd04e39935803b884c77258','an/leoWalk':'29808a5a0cde43c893b69f4ba261b642','an/leoIdle':'c32f881208ce4a78a417bddd9f24a162','an/leoIdle2':'b43c4976643942688d2ed35a9c9a9c1b','cp/atap':'f6dc892674be4265b0151f1534bee511','cp/tentA':'fa46028e8d3849399ba5271df07ed99c','cp/fireA':'b7967d9c16b64f2790b87e5ff8a80b52','cp/chairA':'46b592f41c1f441ca19faadd2b4bb90a'}
MODELS='island_tree_01 island_tree_02 tree_small_02 jacaranda_tree searsia_lucida searsia_burchellii didelta_spinosa grass_medium_01 grass_medium_02 wild_rooibos_bush dry_branches_medium_01 namaqualand_boulder_02 namaqualand_boulder_04 dead_tree_trunk_02 wooden_picnic_table wooden_crate_02 old_military_crate metal_jerrycan_green Lantern_01 standing_chalkboard_01 Barrel_02 metal_toolbox old_tyre wooden_bucket_01 brass_pot_02 folding_wooden_stool wicker_basket_01 tea_set_01 Camera_01'.split()
TEX={'dry_decay_leaves':'2k','forest_leaves_04':'2k','withered_grass':'2k','dirt_floor':'2k','brown_mud_dry':'2k','mud_cracked_dry_03':'2k','rock_boulder_dry':'2k'}
HDRI=['qwantani_morning_puresky','syferfontein_18d_clear_puresky','kloofendal_28d_misty_puresky','hilly_terrain_01_puresky']
def get(u,f):
    if os.path.exists(f) and os.path.getsize(f):return
    os.makedirs(os.path.dirname(f),exist_ok=True);d=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=280).read();open(f+'.p','wb').write(d);os.rename(f+'.p',f)
def js(u):return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60))
def info(k,t):
    a=js('https://api.polyhaven.com/info/'+k);return dict(key=k,name=a['name'],author=', '.join(a['authors']),source='https://polyhaven.com/a/'+k,license='CC0 1.0',type=t)
def sk(k):
    u=SK[k];m=js('https://api.sketchfab.com/v3/models/'+u);s=m['license']['slug'];assert s in('by','cc0'),(k,s);import gzip
    p=f'{RAW}/op.json.gz';get('https://huggingface.co/datasets/allenai/objaverse/resolve/main/object-paths.json.gz',p)
    get('https://huggingface.co/datasets/allenai/objaverse/resolve/main/'+json.load(gzip.open(p))[u],f'{RAW}/{k}.glb')
    return dict(key=k,name=m['name'],author=m['user']['displayName'],source=m['viewerUrl'],license='CC-BY 4.0' if s=='by' else 'CC0 1.0',type='model')
def pm(k):
    F=js('https://api.polyhaven.com/files/'+k);g=F['gltf']['1k']['gltf'];b=f'{RAW}/phm/{k}/';get(g['url'],b+k+'.gltf')
    for p,v in g['include'].items():get(v['url'],b+p)
    for n in F:
        if n.lower().endswith('alpha') or n in('dry_diff','translucency'):
            r=F[n].get('1k');get(r.get('png',r.get('jpg'))['url'],b+f'textures/{k}_{n}.png')
    return info(k,'model')
def pt(k):
    d=js('https://api.polyhaven.com/files/'+k)
    for n,o in(('Diffuse','diff'),('nor_gl','nor'),('Rough','rough'),('AO','ao'),('Displacement','disp')):
        if n in d:get(d[n][TEX[k]]['jpg']['url'],f'{RAW}/pht/{k}_{o}.jpg')
    return info(k,'texture')
def ph(k):
    d=js('https://api.polyhaven.com/files/'+k);get(d['hdri']['2k']['hdr']['url'],f'{RAW}/phh/{k}.hdr');return info(k,'hdri')
jobs=[(sk,k) for k in SK]+[(pm,k) for k in MODELS]+[(pt,k) for k in TEX]+[(ph,k) for k in HDRI]
def run(j):
    err=None
    for _ in range(3):
        try:return j[0](j[1])
        except Exception as e:err=e
    print('FAIL',j[1],repr(err)[:200])
if __name__=='__main__':
    with cf.ThreadPoolExecutor(5) as ex:lic=[x for x in ex.map(run,jobs) if x]
    lic.append(dict(key='rb/rocketbox',name='Rocketbox avatars and animations (12 people, 42 movements)',author='Microsoft',source='https://github.com/microsoft/Microsoft-Rocketbox',license='MIT, copyright (c) 2020 Microsoft; full text in licenses/microsoft-rocketbox-MIT.txt',type='model')) # files: tools/rocketbox/get.sh with cast.txt and clips.txt
    json.dump(lic,open(HERE+'/licenses.json','w'),indent=1,ensure_ascii=False);print(len(lic),'of',len(jobs))
