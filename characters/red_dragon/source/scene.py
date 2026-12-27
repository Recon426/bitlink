import sys; sys.path.insert(0,'src')
import bpy,numpy as np,pickle,rnd,geo,os
from make import SETS
MATS={'Body':None,'Vest':'Vest','Hood':'Vest','Zipper':'Vest','Pants':'Pants','Pockets':'Pants','Belt':'Gear','Gloves':'Gear','Wraps':'Gear','KneeGuards':'Gear','Boots':'Boots','Sash':'Sash','Mask':'Mask','Hair':'Hair','Beard':'Hair','Brows':'Hair','Eyes':'Eyes'}
def img(p,cs='sRGB'):
    i=bpy.data.images.load(os.path.abspath(p),check_existing=True); i.colorspace_settings.name=cs; return i
def material(name,tex=None,tdir='tex'):
    """glTF-friendly PBR: BaseColor, ORM (AO/rough/metal), Normal, optional Emissive"""
    tex=tex or name; m=bpy.data.materials.new('M_Marcus_'+name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value=.35; L=nt.links; P=lambda n:f'{tdir}/T_{tex}_{n}.png'
    def T(n,cs,y): t=nt.nodes.new('ShaderNodeTexImage'); t.image=img(P(n),cs); t.location=(-900,y); t.label=n; return t
    c=T('BaseColor','sRGB',400); L.new(c.outputs[0],b.inputs['Base Color'])
    if os.path.exists(P('ORM')):
        o=T('ORM','Non-Color',100); s=nt.nodes.new('ShaderNodeSeparateColor'); s.location=(-550,100); L.new(o.outputs[0],s.inputs[0]); L.new(s.outputs[1],b.inputs['Roughness']); L.new(s.outputs[2],b.inputs['Metallic'])
    else: b.inputs['Roughness'].default_value=.14
    if os.path.exists(P('Normal')): n=T('Normal','Non-Color',-250); k=nt.nodes.new('ShaderNodeNormalMap'); k.location=(-400,-250); L.new(n.outputs[0],k.inputs['Color']); L.new(k.outputs[0],b.inputs['Normal'])
    b.location=(0,200); nt.nodes['Material Output'].location=(320,200)
    if name in('Head','Body'):
        b.inputs['Subsurface Weight'].default_value=.06; b.inputs['Subsurface Radius'].default_value=(.008,.003,.0015); b.inputs['Subsurface Scale'].default_value=1.
    if name in('Sash','Hood'): m.use_backface_culling=False
    return m
def flat(name,c,r): m=bpy.data.materials.new('M_Marcus_'+name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; return m
def build(tdir='tex',body='Body'):
    O=pickle.load(open('out/parts.pkl','rb')); M={k:material(k,tdir=tdir) for k in('Head','Vest','Pants','Gear','Boots','Sash','Mask','Hair','Eyes')}; M['Body']=material('Body',body,tdir=tdir); M['Teeth']=flat('Teeth',(.62,.55,.45),.3); M['Tongue']=flat('Tongue',(.30,.06,.05),.45); ob={}
    for k,p in O.items():
        if k[0]=='_': continue
        me=bpy.data.meshes.new('SM_'+k); me.from_pydata([tuple(x) for x in p.v],[],p.f); l=me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.array([t for q in p.uv for t in q],'f').ravel()); me.update()
        o=bpy.data.objects.new('Marcus_'+k,me); bpy.context.scene.collection.objects.link(o); ob[k]=o
        ms=['Head','Body'] if k=='Body' else ['Teeth','Tongue'] if k=='Mouth' else [MATS[k]]
        for q in ms: me.materials.append(M[q])
        if k=='Body': me.polygons.foreach_set('material_index',[int(z) for z in p.zone])
        if k=='Mouth': me.polygons.foreach_set('material_index',[int(z==123) for z in p.zone])
        me.shade_smooth()
        if k in('Hair','Beard'):
            c=np.array([0,-.045,1.675 if k=='Hair' else 1.62]); n=geo.normals(p.v,p.f); r=p.v-c; r/=np.linalg.norm(r,axis=1,keepdims=True); w=.55; n=n*(1-w)+r*w; n/=np.linalg.norm(n,axis=1,keepdims=True); me.normals_split_custom_set_from_vertices([tuple(q) for q in n])
        if k in('Belt','KneeGuards','Boots','Pockets','Wraps','Gloves','Zipper'): me.set_sharp_from_angle(angle=np.radians(44))
        elif k in('Vest','Pants','Hood','Sash','Mask'): me.set_sharp_from_angle(angle=np.radians(50))
    return O,ob,M
def sheet(path,ob,hide=('Mask',),views='body',spp=20):
    import cv2
    for k,o in ob.items(): o.hide_render=k in hide
    r=[]
    V={'body':[((0,-6,.9),(0,0,.9),1.95,(620,960)),((-6,0,.9),(0,0,.9),1.95,(620,960)),((0,6,.9),(0,0,.9),1.95,(620,960)),((3.6,-4.8,1.1),(0,0,.9),1.95,(620,960))],
       'head':[((0,-3,1.655),(0,-.04,1.655),.36,(620,700)),((-3,-.04,1.655),(0,-.04,1.655),.36,(620,700)),((1.7,-2.4,1.72),(0,-.05,1.655),.36,(620,700))],
       'torso':[((0,-6,1.27),(0,0,1.27),.80,(800,800)),((0,6,1.27),(0,0,1.27),.80,(800,800))],
       'legs':[((0,-6,.42),(0,0,.42),.92,(700,820)),((4,-3.5,.7),(0,0,.42),.92,(700,820))],
       'arm':[((2.6,-3.5,1.6),(.38,-.05,1.25),.62,(700,700)),((2.6,3.2,1.6),(.38,-.05,1.25),.62,(700,700))]}[views]
    for i,(l,t,o,rs) in enumerate(V): rnd.shot(f'out/_{views}{i}.png',l,t,ortho=o,res=rs,spp=spp); r.append(cv2.imread(f'out/_{views}{i}.png'))
    cv2.imwrite(path,np.hstack(r))
def bake_ao(O,ob,N=1024,spp=24):
    s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=spp; s.cycles.device='CPU'; w=bpy.data.worlds.new('b'); s.world=w; w.light_settings.distance=.16; s.render.bake.margin=6
    for k in('Mask','Sash'): ob[k].hide_render=True
    for setn,mats,parts in(('head',['Head'],['Body']),('body',['Body'],['Body']),('upper',['Vest'],['Vest','Hood','Zipper']),('lower',['Pants'],['Pants','Pockets']),('gear',['Gear'],['Belt','Gloves','Wraps','KneeGuards']),('boots',['Boots'],['Boots']),('sash',['Sash'],['Sash'])):
        im=bpy.data.images.new('ao_'+setn,N,N); im.generated_color=(1,1,1,1); dummy=bpy.data.images.get('dummy') or bpy.data.images.new('dummy',8,8)
        for m in bpy.data.materials:
            if not m.node_tree: continue
            n=m.node_tree.nodes.get('BK') or m.node_tree.nodes.new('ShaderNodeTexImage'); n.name='BK'; n.image=im if m.name.split('.')[0]=='M_Marcus_'+mats[0] else dummy; m.node_tree.nodes.active=n
        for o in bpy.data.objects: o.select_set(False)
        for k in parts: ob[k].hide_render=False; ob[k].select_set(True); bpy.context.view_layer.objects.active=ob[k]
        bpy.ops.object.bake(type='AO',margin=6,use_clear=True)
        im.filepath_raw=os.path.abspath(f'out/ao_{setn}.png'); im.file_format='PNG'; im.save()
        if setn=='sash': ob['Sash'].hide_render=True
if __name__=='__main__':
    rnd.reset(); O,ob,M=build()
    if sys.argv[1]=='ao': bake_ao(O,ob)
    else:
        rnd.studio()
        for v in sys.argv[1:]: sheet(f'out/{v}.png',ob,views=v)
