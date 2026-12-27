"""renders from the saved .blend (python src/final.py OUTDIR job...)"""
import bpy,sys,math,os,numpy as np,addon_utils
D=os.path.abspath(sys.argv[1]); addon_utils.enable('cycles'); bpy.ops.wm.open_mainfile(filepath=D+'/blend/Marcus_RedDragon.blend'); s=bpy.context.scene; ob=bpy.data.objects; R=ob['RIG_Marcus']; os.makedirs(D+'/renders',exist_ok=True)
from mathutils import Vector
s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.use_denoising=True; s.cycles.transparent_max_bounces=24; s.render.threads_mode='FIXED'; s.render.threads=2
FXC=bpy.data.collections['FX_RedLoong']; me=bpy.data.meshes.new('floor'); me.from_pydata([(-30,-30,0),(30,-30,0),(30,30,0),(-30,30,0)],[],[(0,1,2,3)]); fl=bpy.data.objects.new('RenderFloor',me); s.collection.objects.link(fl); fl.is_shadow_catcher=True
def pose(n): 
    ad=R.animation_data; ad.action=bpy.data.actions[n]; ad.action_slot=ad.action.slots[0]; s.frame_set(1); bpy.context.view_layer.update()
def rest():
    R.animation_data.action=None
    for b in R.pose.bones:
        if b.rotation_mode=='QUATERNION': b.rotation_quaternion=(1,0,0,0); b.location=(0,0,0)
    bpy.context.view_layer.update()
def face(n):
    for o in ob:
        if o.type=='MESH' and o.data.shape_keys:
            for k in o.data.shape_keys.key_blocks: k.value=float(k.name==n)
def mask(v): R['mask_on']=v; R.update_tag(); s.frame_set(s.frame_current)
def shot(name,loc,tgt,lens,res,spp=28):
    c=s.camera
    if c is None: cd=bpy.data.cameras.new('Cam'); c=bpy.data.objects.new('Cam',cd); s.collection.objects.link(c); s.camera=c
    c.data.type='PERSP'; c.data.lens=lens; c.data.sensor_width=36; c.data.sensor_fit='VERTICAL'; c.data.sensor_height=36; c.data.clip_end=200; c.location=loc; c.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); s.render.resolution_x,s.render.resolution_y=res; s.render.resolution_percentage=int(os.environ.get('PCT','100')); s.cycles.samples=spp; s.render.filepath=f'{D}/renders/{name}.png'; s.render.image_settings.file_format='PNG'; bpy.ops.render.render(write_still=True)
def orbit(a,r=7.,z=1.15): a=math.radians(a); return(math.sin(a)*r,-math.cos(a)*r,z)
def dark():
    w=s.world.node_tree.nodes['Background']; w.inputs[0].default_value=(.012,.010,.014,1); w.inputs[1].default_value=1.
    for l in bpy.data.lights:
        if l.name in('Key','Fill'): l.energy*=.5
V=dict(front=0,three_quarter=35,side=90,rear=180,rear_three_quarter=215)
def job(j):
    if j in V: pose('Pose_Reference_APose'); face('Neutral'); shot(j,orbit(V[j]),(0,0,.90),120,(1100,1600))
    elif j=='masked': pose('Pose_Reference_APose'); face('Neutral'); mask(1); shot('masked_three_quarter',orbit(35),(0,0,.90),120,(1100,1600)); shot('masked_face',(.75,-1.75,1.70),(0,-.03,1.645),150,(1200,1200),32); mask(0)
    elif j=='face': rest(); face('Neutral'); shot('face_closeup',(.55,-1.85,1.70),(0,-.03,1.66),165,(1400,1400),36)
    elif j=='combat': pose('Pose_Combat_Stance'); face('EXPR_Focused'); shot('combat_pose',(2.1,-6.3,1.2),(0,0,.86),115,(1300,1500),28)
    elif j=='wire':
        pose('Pose_Reference_APose'); face('Neutral'); m=bpy.data.materials.new('wire'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=.8; w=nt.nodes.new('ShaderNodeWireframe'); w.use_pixel_size=True; w.inputs[0].default_value=1.0; x=nt.nodes.new('ShaderNodeMix'); x.data_type='RGBA'; x.inputs[6].default_value=(.55,.55,.57,1); x.inputs[7].default_value=(.03,.03,.04,1); nt.links.new(w.outputs[0],x.inputs[0]); nt.links.new(x.outputs[2],b.inputs['Base Color'])
        s.view_layers[0].material_override=m; shot('wireframe',orbit(35),(0,0,.90),120,(1100,1600)); shot('wireframe_head',(.55,-1.85,1.70),(0,-.03,1.66),165,(1200,1200)); s.view_layers[0].material_override=None
    elif j in('fx_punch','fx_kick'):
        dark(); FXC.hide_render=False; FXC.hide_viewport=False; k=j=='fx_punch'
        for o in FXC.objects:
            if 'Trail' in o.name: o.hide_render=not o.name.endswith('StraightPunch' if k else 'HighKick')
        if not k: ob['FX_RedLoong'].hide_render=True
        pose('Pose_Straight_Punch' if k else 'Pose_High_Kick'); s.frame_set(1); face('EXPR_Focused' if k else 'EXPR_Angry'); rig=ob['RIG_RedLoong']
        shot('red_loong_punch' if k else 'red_loong_high_kick',(-1.6,-8.5,1.5) if k else (4.2,-5.4,1.3),(0,0,1.32) if k else (0,-.1,1.05),82 if k else 105,(1600,1600) if k else (1300,1500),28)
    elif j.startswith('pose:'):
        n=j[5:]; pose('Pose_'+n); face(F.get(n,'Neutral')); c=np.array((R.matrix_world@R.pose.bones['spine_01'].head)); c[2]=max(c[2]-.05,.85); a=Q.get(n,30); o=orbit(a,8,.4); shot('_p_'+n,(c[0]+o[0],c[1]+o[1],c[2]+.35),tuple(c),125 if n in('High_Kick','Flying_Side_Kick','Spinning_Kick') else 150,(640,640),24)
F=dict(Straight_Punch='EXPR_Focused',Palm_Strike='EXPR_Focused',Elbow_Strike='EXPR_Angry',Flying_Side_Kick='EXPR_Shout',Spinning_Kick='EXPR_Shout',High_Kick='EXPR_Angry',Defensive_Parry='EXPR_Focused',Evasive_Slip='EXPR_Focused'); Q=dict(Horse_Stance=12,Straight_Punch=-42,Palm_Strike=-45,Flying_Side_Kick=62,Spinning_Kick=30,High_Kick=55,Elbow_Strike=-15,Evasive_Slip=8,Bow_Stance=50)
FXC.hide_render=True
for j in sorted(sys.argv[2:],key=lambda j:(j[:2]=='fx',j=='wire')): job(j); print('done',j,flush=True)
