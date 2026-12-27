import bpy, math, numpy as np
from mathutils import Vector
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module='cycles')
def mesh(name,v,f,uv=None,smooth=True,mat=None):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(x) for x in v],[],[list(map(int,q)) for q in f]); me.update()
    if uv is not None:
        l=me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.asarray(uv,dtype='f').ravel())
    if smooth: me.shade_smooth()
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o
def clay(name='clay',c=(.5,.36,.27),r=.6):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; return m
def light(name,loc,tgt,e,size,col=(1,1,1)):
    l=bpy.data.lights.new(name,'AREA'); l.energy=e; l.size=size; l.color=col
    o=bpy.data.objects.new(name,l); o.location=loc; bpy.context.scene.collection.objects.link(o)
    o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def studio(bg=(.75,.75,.77),strength=.46):
    w=bpy.data.worlds.new('W'); bpy.context.scene.world=w; w.use_nodes=True
    n=w.node_tree.nodes['Background']; n.inputs[0].default_value=(*bg,1); n.inputs[1].default_value=strength
    light('Key',(-2.2,-3.2,3.2),(0,0,1.2),150,1.5,(1,.93,.82)); light('Fill',(3,-2.5,1.6),(0,0,1),30,2.5,(.78,.88,1))
    light('RimL',(2.2,2.8,2.6),(0,0,1.2),190,1.2,(.72,.84,1)); light('RimR',(-2.4,2.6,2.2),(0,0,1.2),120,1.2,(.80,.88,1))
def shot(path,loc,tgt,lens=85,res=(500,900),spp=24,ortho=None,transparent=False,pct=100):
    s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=spp; s.cycles.use_denoising=True; s.cycles.device='CPU'
    s.cycles.max_bounces=4; s.render.resolution_x,s.render.resolution_y=res; s.render.resolution_percentage=pct
    s.view_settings.view_transform='Standard'; s.render.film_transparent=transparent; s.render.use_persistent_data=True
    c=bpy.data.objects.get('Cam')
    if not c:
        c=bpy.data.objects.new('Cam',bpy.data.cameras.new('Cam')); s.collection.objects.link(c)
    c.location=loc; c.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    if ortho: c.data.type='ORTHO'; c.data.ortho_scale=ortho
    else: c.data.type='PERSP'; c.data.lens=lens
    s.camera=c; s.render.filepath=path; bpy.ops.render.render(write_still=True)
