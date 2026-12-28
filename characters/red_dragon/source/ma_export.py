"""ma_export.py OUTDIR glb | fbx K N   (armature-only FBX per clip, shard K of N)"""
import bpy,sys,os
O=os.path.abspath(sys.argv[1]); bpy.ops.wm.open_mainfile(filepath=O+'/blend/Marcus_MartialArts.blend'); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); R=bpy.data.objects['RIG_Marcus']; s=bpy.context.scene; vl=bpy.context.view_layer
for o in bpy.data.objects: o.hide_set(False) if o.name in vl.objects else None; o.select_set(False) if o.name in vl.objects else None
R.select_set(True); vl.objects.active=R; ad=R.animation_data
if sys.argv[2]=='glb':
    for o in bpy.data.objects:
        if o.type=='MESH' and o.find_armature() is R and o.name!='Marcus_Mask' and not o.name.startswith(('FX','Loong')) and o.name in vl.objects: o.hide_viewport=False; o.select_set(True)
    for a in list(bpy.data.actions):
        if not a.name.startswith('MA_'): bpy.data.actions.remove(a)
    bpy.ops.export_scene.gltf(filepath=O+'/animations/Marcus_MartialArts.glb',export_format='GLB',export_image_format='JPEG',export_image_quality=88,use_selection=True,export_animation_mode='ACTIONS',export_frame_range=False,export_def_bones=True,export_force_sampling=True,export_optimize_animation_size=True,export_morph_animation=False,export_yup=True)
else:
    k,n=int(sys.argv[3]),int(sys.argv[4]); L=sorted(a.name for a in bpy.data.actions if a.name.startswith('MA_'))
    for m in L[k::n]:
        a=bpy.data.actions[m]; ad.action=a; ad.action_slot=a.slots[0]; s.frame_start,s.frame_end=1,int(a.frame_end); bpy.ops.export_scene.fbx(filepath=f'{O}/animations/fbx/{m}.fbx',use_selection=True,object_types={'ARMATURE'},add_leaf_bones=False,use_armature_deform_only=True,bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=.5,axis_forward='-Z',axis_up='Y',apply_scale_options='FBX_SCALE_ALL')
