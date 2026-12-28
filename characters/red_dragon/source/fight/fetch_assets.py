import json,os,subprocess,sys
def get(u,o):
    os.makedirs(os.path.dirname(o),exist_ok=True)
    if not os.path.exists(o): subprocess.run(['curl','-sfL','-A','asset-fetch',u,'-o',o],check=True)
def api(n): get(f'https://api.polyhaven.com/files/{n}',f'dl/api/{n}.json'); return json.load(open(f'dl/api/{n}.json'))
for n in ['mounted_fluorescent_lights','korean_fire_extinguisher_01','fire_alarm','modular_pipes','security_camera_01','modular_electric_cables','power_box_01']:
    f=api(n)['gltf']; r='1k'; g=f[r]['gltf']; get(g['url'],f'dl/{n}/{n}.gltf')
    for k,v in g['include'].items():
        assert '..' not in k and k[0]!='/'; get(v['url'],f'dl/{n}/{k}')
for n in ['concrete_wall_001','concrete_wall_006','concrete_wall_004','brushed_concrete','concrete_floor_worn_001','concrete_floor_02','painted_concrete','worn_plaster_wall']:
    f=api(n)
    for m in('Diffuse','nor_gl','Rough'):
        if m in f: get(f[m]['2k' if '2k' in f[m] else '1k']['jpg']['url'],f'dl/tex/{n}_{m}.jpg')
print('ok')
