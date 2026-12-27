import bpy,sys,numpy as np,json
p=sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True)
(bpy.ops.import_scene.gltf if p.endswith('glb') else bpy.ops.import_scene.fbx)(filepath=p); o=bpy.data.objects; a=[x for x in o if x.type=='ARMATURE'][0]; ms=[x for x in o if x.type=='MESH' and x.find_armature()]
def bb():
    d=bpy.context.evaluated_depsgraph_get(); P=np.vstack([np.array([x.matrix_world@v.co for v in x.evaluated_get(d).data.vertices]) for x in ms]); return P.min(0).round(3).tolist(),P.max(0).round(3).tolist()
r=dict(file=p.split('/')[-1],bones=len(a.data.bones),meshes=len(ms),tris=sum(len(q.vertices)-2 for x in ms for q in x.data.polygons),shape_keys=max(len(x.data.shape_keys.key_blocks)-1 for x in ms if x.data.shape_keys),actions=len(bpy.data.actions),images=len(bpy.data.images))
if not a.animation_data: a.animation_data_create()
for t in a.animation_data.nla_tracks: t.mute=True
for n in('Pose_High_Kick',):
    c=[x for x in bpy.data.actions if n in x.name and any(q.target_id_type=='OBJECT' for q in x.slots)]; 
    if c: 
        a.animation_data.action=c[0]; a.animation_data.action_slot=[q for q in c[0].slots if q.target_id_type=='OBJECT'][0]; bpy.context.scene.frame_set(1); bpy.context.view_layer.update(); r['high_kick_bounds']=bb()
print('RE',json.dumps(r))
