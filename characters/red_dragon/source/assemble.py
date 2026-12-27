import sys; sys.path.insert(0,'src')
from posetest import *
import fx,os,json,math
OUT=os.path.abspath(sys.argv[1]); T='tex'
def main():
    O,ob,M,R=setup(); PS=rig.Poser(R); s=bpy.context.scene; s.name='Marcus_RedDragon'
    F=fx.build(O,PS,R)
    # occlusion slot for glTF
    g=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree'); g.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat'); g.nodes.new('NodeGroupInput')
    for m in M.values():
        sp=[n for n in m.node_tree.nodes if n.type=='SEPARATE_COLOR']
        if sp: n=m.node_tree.nodes.new('ShaderNodeGroup'); n.node_tree=g; n.location=(-250,-50); m.node_tree.links.new(sp[0].outputs[0],n.inputs[0])
    # alternate skin with the marking on the other arm
    alt=scene.material('Body_TattooRightArm','BodyTattooRight'); alt.use_fake_user=True
    # collections
    C={}
    for n in('RIG','CHARACTER_Body','CHARACTER_Costume','CHARACTER_Mask'): C[n]=bpy.data.collections.new(n); s.collection.children.link(C[n])
    def mv(o,c):
        for k in list(o.users_collection): k.objects.unlink(o)
        c.objects.link(o)
    mv(R,C['RIG'])
    for k,o in ob.items(): mv(o,C['CHARACTER_Body' if k in('Body','Hair','Beard','Brows','Eyes','Mouth') else 'CHARACTER_Mask' if k=='Mask' else 'CHARACTER_Costume'])
    for p in('hide_viewport','hide_render'): rig.make.drv(ob['Mask'],p,'a<0.5',['mask_on']); rig.make.drv(ob['Beard'],p,'a>0.5',['mask_on'])
    R['mask_on']=0
    # ---- actions
    ad=R.animation_data_create(); acts=[]
    def new(n): a=bpy.data.actions.new(n); a.use_fake_user=True; ad.action=a; acts.append(a); return a
    test=new('RigTest_AllPoses'); f=1
    for n,P in rig.POSES.items(): PS.apply(P,f); PS.apply(P,f+8); s.timeline_markers.new(n,frame=f); f+=24
    end=f
    for n,P in rig.POSES.items(): new('Pose_'+n); PS.apply(P,1); PS.apply(P,2)
    import copy
    idle=new('Idle_CombatStance'); B=rig.POSES['Combat_Stance']
    for i in range(0,49,6):
        t=2*math.pi*i/48; P=copy.deepcopy(B); b=math.sin(t); P['spine_02']=(6+1.2*b,0,-34); P['spine_03']=(8+2.0*b,0,-30+.8*b); P['leg_l']=(rig.v(.34,.52+.03*b,-.80),rig.v(.10,-.30-.02*b,-.95))+B['leg_l'][2:]; P['leg_r']=(rig.v(-.44,.10+.03*b,-.90),rig.v(-.18,-.52-.03*b,-.84))+B['leg_r'][2:]; P['arm_l']=(rig.v(.30,.42,-.72+.03*math.sin(t+.6)),)+B['arm_l'][1:]; P['wind']=(-.35+.12*math.sin(t),.55,.06*math.cos(t)); PS.apply(P,i+1)
    pun=new('Attack_StraightPunch_RootMotion'); W=copy.deepcopy(rig.POSES['Combat_Stance']); 
    for fr,P,rt in((1,B,0),(5,W,0),(11,rig.POSES['Straight_Punch'],-.42),(15,rig.POSES['Straight_Punch'],-.45),(26,B,-.45)): PS.apply(dict(P,root=(0,rt,0)),fr)
    spin=new('Attack_SpinningKick')
    for fr,n in((1,'Combat_Stance'),(8,'Defensive_Parry'),(16,'Spinning_Kick'),(20,'Spinning_Kick'),(32,'Combat_Stance')): PS.apply(rig.POSES[n],fr)
    # ---- verification
    rep=verify(O,ob,R,PS)
    for a in acts:
        t=ad.nla_tracks.new(); t.name=a.name; t.strips.new(a.name,1,a); t.mute=True
    ad.action=None; PS.apply({'ground':False}); [setattr(b,'rotation_quaternion',(1,0,0,0)) or setattr(b,'location',(0,0,0)) for b in R.pose.bones if b.rotation_mode=='QUATERNION']
    s.frame_set(1); s.frame_start=1; s.frame_end=end
    os.makedirs(OUT+'/export',exist_ok=True); os.makedirs(OUT+'/blend',exist_ok=True)
    export(ob,R,F,rep); 
    for c in('FX_RedLoong',): bpy.context.view_layer.layer_collection.children[c].exclude=False; bpy.data.collections[c].hide_render=True; bpy.data.collections[c].hide_viewport=True
    rnd.studio(); s.view_settings.view_transform='Standard'; s.render.engine='CYCLES'; ad.action=test; ob['Body'].select_set(False)
    for im in bpy.data.images:
        if im.filepath: im.filepath=os.path.join(OUT,'textures',os.path.basename(im.filepath)) 
    bpy.ops.outliner.orphans_purge(do_recursive=True) if False else None
    bpy.context.preferences.filepaths.save_version=0; bpy.ops.wm.save_as_mainfile(filepath=OUT+'/blend/Marcus_RedDragon.blend',compress=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True)
    json.dump(rep,open(OUT+'/export/validation.json','w'),indent=1); print(json.dumps(rep))
def verify(O,ob,R,PS):
    r={'triangles':{k:sum(len(q)-2 for q in p.f) for k,p in O.items() if k[0]!='_'}}; r['triangles_total_unmasked']=sum(v for k,v in r['triangles'].items() if k!='Mask'); W=[]
    for k,o in ob.items():
        n=[len(v.groups) for v in o.data.vertices]; w=[sum(g.weight for g in v.groups) for v in o.data.vertices]; W.append((k,max(n),round(min(w),3),round(max(w),3)))
    r['weights(max_influences,min_sum,max_sum)']=W; r['deform_bones']=sum(b.use_deform for b in R.data.bones)
    # IK / FK / foot roll functional test
    a=R.animation_data.action; R.animation_data.action=None; P=R.pose.bones
    for b in P: 
        if b.rotation_mode=='QUATERNION': b.rotation_quaternion=(1,0,0,0); b.location=(0,0,0)
    for q in('ik_arm_l','ik_leg_l'): R[q]=1.
    R.update_tag(); from mathutils import Vector as V
    def mvw(b,d): m=P[b].matrix.copy(); m.translation+=V(d); P[b].matrix=m; bpy.context.view_layer.update()
    mvw('CTRL_hand_ik_l',(-.08,-.12,.18)); mvw('CTRL_foot_ik_l',(.04,-.25,.30)); r['ik_hand_error_m']=round((P['hand_l'].matrix.translation-P['CTRL_hand_ik_l'].matrix.translation).length,5); r['ik_foot_error_m']=round((P['foot_l'].matrix.translation-P['MCH_foot_l'].matrix.translation).length,5)
    mvw('CTRL_foot_ik_l',(-.04,.25,-.30)); z0=P['foot_l'].matrix.translation.z; R['foot_roll_l']=35.; R.update_tag(); bpy.context.view_layer.update(); r['foot_roll_heel_lift_m']=round(P['foot_l'].matrix.translation.z-z0,4)
    for q in('ik_arm_l','ik_leg_l','foot_roll_l'): R[q]=0.
    for b in P:
        if b.rotation_mode=='QUATERNION': b.rotation_quaternion=(1,0,0,0); b.location=(0,0,0)
    R.update_tag(); bpy.context.view_layer.update(); R.animation_data.action=a; return r
def glb(nm):
    bpy.ops.export_scene.gltf(filepath=OUT+'/export/'+nm,use_selection=True,export_def_bones=True,export_animation_mode='ACTIONS',export_image_format='JPEG',export_image_quality=88,export_yup=True,export_morph=True,export_morph_normal=False,export_skins=True,export_anim_slide_to_zero=True,export_force_sampling=True)
def export(ob,R,F,rep):
    # JPEG copies keep the runtime GLB light
    ob['Mask'].hide_set(False)
    for k in('Mask','Beard'):
        for p in('hide_viewport','hide_render'): ob[k].driver_remove(p); setattr(ob[k],p,False)
    def sel(L):
        for o in bpy.data.objects: o.select_set(False)
        for o in L: o.select_set(True)
        bpy.context.view_layer.objects.active=L[0]
    for nm,drop in(('Marcus_RedDragon_Masked.glb','Beard'),('Marcus_RedDragon.glb','Mask')):
        sel([R]+[o for k,o in ob.items() if k!=drop]); glb(nm)
    sel([R]+list(ob.values()))
    bpy.ops.export_scene.fbx(filepath=OUT+'/export/Marcus_RedDragon.fbx',use_selection=True,object_types={'ARMATURE','MESH'},use_armature_deform_only=True,add_leaf_bones=False,primary_bone_axis='Y',secondary_bone_axis='X',bake_anim=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=True,bake_anim_simplify_factor=.5,mesh_smooth_type='FACE',use_tspace=False,path_mode='STRIP',use_mesh_modifiers=False)
    fxo=[F['rig'],F['dragon'][0]]; sel(fxo); 
    bpy.ops.export_scene.gltf(filepath=OUT+'/export/FX_RedLoong_Dragon.glb',use_selection=True,export_animation_mode='ACTIVE_ACTIONS',export_image_format='AUTO')
    sel([R]+F['fists']+F['tattoo']+F['trail_punch']+F['trail_kick']+F['trail_spin']); bpy.ops.export_scene.gltf(filepath=OUT+'/export/FX_RedLoong_ChiAndTrails.glb',use_selection=True,export_def_bones=True,export_animations=False,export_image_format='AUTO')
    for k,e in(('Mask','a<0.5'),('Beard','a>0.5')):
        for p in('hide_viewport','hide_render'): rig.make.drv(ob[k],p,e,['mask_on'])
if __name__=='__main__': main()
