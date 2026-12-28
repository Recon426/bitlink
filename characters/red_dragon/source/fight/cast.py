import bpy,sys,os,pickle,math,numpy as np
import rig,geo
BLEND='../blend/Marcus_MartialArts.blend'
PAL=dict(A=[(.36,.355,.335),(.050,.054,.062),(.036,.038,.045),(.03,.03,.034),(.5,.5,.5)],B=[(.30,.285,.265),(.060,.054,.052),(.17,.165,.155),(.035,.033,.032),(.030,.027,.026)])
ZN=['Skin','Shirt','Trousers','Shoes','Hair']
def paint(v,f):
    """hand-painted look : light upward planes, bright convex edges, dark creases"""
    n=geo.normals(v,f); M=geo.adj(len(v),f); L=lambda x:geo.smooth(x,M,1,1.); c=((v-L(v))*n).sum(1); c=geo.smooth(c[:,None],M,2)[:,0]; c=c/(np.percentile(np.abs(c),92)+1e-9); s2=geo.smooth(v,M,14,1.); c2=((v-s2)*n).sum(1); c2=c2/(np.percentile(np.abs(c2),92)+1e-9); k=.95+.30*np.clip(c,-1.2,1.6)+.22*np.clip(c2,-1.4,1.2)+.12*n[:,2]-.06*n[:,1]+.10*np.clip((v[:,2]-.9)/.8,-1,1); return np.clip(k,.30,1.9)
def mats(tag):
    o=[]
    for z,c in zip(ZN,PAL[tag]):
        m=bpy.data.materials.new(f'M_Rival{tag}_{z}'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; a=nt.nodes.new('ShaderNodeVertexColor'); a.layer_name='Paint'; x=nt.nodes.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs['Factor'].default_value=1; x.inputs[6].default_value=(*c,1); nt.links.new(a.outputs[0],x.inputs[7]); nt.links.new(x.outputs[2],b.inputs['Base Color']); b.inputs['Roughness'].default_value=dict(Skin=.5,Shirt=.62,Trousers=.75,Shoes=.45,Hair=.5)[z]; b.inputs['Specular IOR Level'].default_value=.35; o.append(m)
    return o
def clone_rig(R,name):
    N=R.copy(); N.data=R.data.copy(); N.name='RIG_'+name; N.data.name='RIG_'+name; N.animation_data_clear(); bpy.context.scene.collection.objects.link(N)
    for p in N.pose.bones:
        for c in list(p.constraints):
            for a in('target','pole_target'):
                if getattr(c,a,None) is R: setattr(c,a,N)
            if any(k in c.name.upper()+c.type for k in('IK','TRACK_TO','CHILD')) and c.type!='DAMPED_TRACK': p.constraints.remove(c)
    return N
def rival(R,tag,D):
    n='Rival_'+tag; N=clone_rig(R,n); d=D[tag]; me=bpy.data.meshes.new('SM_'+n); me.from_pydata([tuple(x) for x in d['v']],[],d['f']); me.update(); o=bpy.data.objects.new(n,me); bpy.context.scene.collection.objects.link(o)
    for m in mats(tag): me.materials.append(m)
    me.polygons.foreach_set('material_index',d['zone'].astype('i')); me.shade_smooth(); me.set_sharp_from_angle(angle=np.radians(38)); a=me.color_attributes.new('Paint','FLOAT_COLOR','POINT'); k=paint(d['v'],d['f']); a.data.foreach_set('color',np.c_[k,k,k,np.ones(len(k))].astype('f').ravel()); rig.bind(N,o,d['W']); o.name=n
    p=bpy.data.objects['Marcus_Pants'].copy(); p.data=p.data.copy(); p.name=n+'_Trousers'; p.data.name='SM_'+p.name; bpy.context.scene.collection.objects.link(p); p.parent=N; [setattr(m,'object',N) for m in p.modifiers if m.type=='ARMATURE']; p.data.materials.clear(); p.data.materials.append(me.materials[2]); v=np.empty(len(p.data.vertices)*3,'f'); p.data.vertices.foreach_get('co',v); v=v.reshape(-1,3).astype(float); a=p.data.color_attributes.new('Paint','FLOAT_COLOR','POINT'); k=paint(v,[list(q.vertices) for q in p.data.polygons]); a.data.foreach_set('color',np.c_[k,k,k,np.ones(len(k))].astype('f').ravel()); return N,o
def load():
    bpy.ops.wm.open_mainfile(filepath=BLEND); s=bpy.context.scene; R=bpy.data.objects['RIG_Marcus']; R.animation_data.action=None; D=pickle.load(open('out/mannequin.pkl','rb')); A,ao=rival(R,'A',D); B,bo=rival(R,'B',D); return R,A,B
if __name__=='__main__':
    import rnd,cv2; R,A,B=load(); s=bpy.context.scene; bpy.data.objects['Marcus_Mask'].hide_render=True; ims=[]
    acts=['MA_Idle_Bounce','MA_Punch_Cross_Rear','MA_Kick_Roundhouse_Rear']
    for q,x,a,f in((A,-1.1,'MA_Punch_Cross_Rear',13),(R,0,'MA_Idle_Bounce',10),(B,1.1,'MA_Kick_Front_Lead',19)):
        q.animation_data_create(); q.animation_data.action=bpy.data.actions[a]; q.animation_data.action_slot=bpy.data.actions[a].slots[0]; q.location.x=x; s.frame_set(f)
        for p in q.pose.bones: p.matrix_basis=p.matrix_basis.copy()
        q['_']=0; M={p.name:p.matrix_basis.copy() for p in q.pose.bones}; q.animation_data.action=None
        for p in q.pose.bones: p.matrix_basis=M[p.name]
    bpy.context.view_layer.update()
    for i,(l,t,o) in enumerate((((-2,-6,1.3),(0,-.1,.95),3.3),((3.5,-5,1.4),(0,-.1,.95),3.3),((-1.5,-5,1.6),(-1.1,-.3,1.5),.9),((1.8,-5,1.6),(1.1,0,1.45),.9))): rnd.shot('out/_k.png',l,t,ortho=o,res=(800,600),spp=8); ims.append(cv2.imread('out/_k.png'))
    cv2.imwrite('out/cast.png',np.vstack([np.hstack(ims[:2]),np.hstack(ims[2:])]))
