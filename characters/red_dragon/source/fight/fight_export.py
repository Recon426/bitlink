import bpy,os,sys
O='../fight'; os.makedirs(O+'/textures',exist_ok=True); w=sys.argv[1]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('out/fight.blend')); s=bpy.context.scene; s.frame_set(1)
def sel(L):
    for o in bpy.data.objects:
        try: o.select_set(o in L)
        except RuntimeError: pass
g=dict(export_format='GLB',export_image_format='JPEG',export_image_quality=86,use_selection=True,export_yup=True)
if w=='blend':
    s.render.filepath='//'; [i.pack() for i in bpy.data.images if i.source=='FILE' and not i.packed_file and i.filepath]; bpy.ops.wm.save_as_mainfile(filepath=O+'/StairwellFight.blend',compress=True,copy=True)
if w=='set':
    L=list(bpy.data.collections['STAIRWELL_P6'].objects); sel([o for o in L if o.type in('MESH','CURVE')]); s.timeline_markers.clear(); [o.animation_data_clear() for o in L]; bpy.ops.export_scene.gltf(filepath=O+'/Stairwell_P6.glb',export_animations=False,export_apply=True,**g)
if w=='chars':
    for o in bpy.data.objects:
        if o.type=='MESH' and o.name.startswith(('Marcus_','Rival_')): o.hide_viewport=False
        if o.type=='MESH' and o.name.startswith(('Marcus_','Rival_')) and o.animation_data:
            for p in('hide_viewport','hide_render'):
                try: o.keyframe_delete
                except: pass
            o.animation_data_clear(); o.hide_viewport=False; o.hide_set(False)
    sel([o for o in bpy.data.objects if o.name in('RIG_Marcus','RIG_Rival_A','RIG_Rival_B') or o.type=='MESH' and o.name.startswith(('Marcus_','Rival_')) and 'Mask' not in o.name])
    bpy.ops.export_scene.gltf(filepath=O+'/StairwellFight_Characters.glb',export_animation_mode='SCENE',export_anim_scene_split_object=False,export_def_bones=True,export_force_sampling=True,export_optimize_animation_size=True,export_morph_animation=False,**g)
print('OK',w)
