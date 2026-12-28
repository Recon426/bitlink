"""re-import what was exported and compare joint positions with the .blend : ma_check.py OUT glb|fbx names..."""
import bpy,sys,os,json,numpy as np
O=os.path.abspath(sys.argv[1]); kind=sys.argv[2]; bpy.ops.wm.open_mainfile(filepath=O+'/blend/Marcus_MartialArts.blend'); R=bpy.data.objects['RIG_Marcus']; s=bpy.context.scene; s.render.fps=30
B=['hand_l','hand_r','foot_l','foot_r','head','pelvis','index_03_l','ball_r','sash_a_05']; L=sys.argv[3:] or [a.name for a in bpy.data.actions if a.name.startswith('MA_')]
def pos(R,a,fr):
    R.animation_data_create(); R.animation_data.action=a; R.animation_data.action_slot=a.slots[0]; o=[]
    for f in fr: s.frame_set(int(f)); o.append([list(R.matrix_world@R.pose.bones[b].head) for b in B])
    return np.array(o)
frs={n:np.unique(np.linspace(1,bpy.data.actions[n].frame_end,6).round()) for n in L}; ref={n:pos(R,bpy.data.actions[n],frs[n]) for n in L}; ends={n:bpy.data.actions[n].frame_end for n in L}; bad=[]; w=0
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.render.fps=30
if kind=='glb':
    bpy.ops.import_scene.gltf(filepath=O+'/animations/Marcus_MartialArts.glb'); R=next(o for o in bpy.data.objects if o.type=='ARMATURE'); print('GLB bones',len(R.data.bones),'tris',sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in bpy.data.objects if o.type=='MESH' and o.find_armature()),'actions',len(bpy.data.actions))
for n in L:
    if kind=='fbx':
        old=set(bpy.data.objects); oa=set(bpy.data.actions); bpy.ops.import_scene.fbx(filepath=f'{O}/animations/fbx/{n}.fbx'); R=next(o for o in bpy.data.objects if o not in old and o.type=='ARMATURE'); a=next(x for x in bpy.data.actions if x not in oa)
    else: a=next(x for x in bpy.data.actions if x.name==n or x.name.startswith(n+'_'+R.name))
    if R.animation_data:
        for t in list(R.animation_data.nla_tracks): R.animation_data.nla_tracks.remove(t)
    off=a.frame_range[0]-1; p=pos(R,a,frs[n]+off); e=np.linalg.norm(p-ref[n],axis=2).max()*1000; w=max(w,e); 
    if e>3 or abs(a.frame_range[1]-off-ends[n])>1.01: bad.append((n,round(e,1),tuple(a.frame_range),ends[n]))
print('CHECK',kind,'clips',len(L),'worst joint error mm',round(w,2),'bad',bad)
