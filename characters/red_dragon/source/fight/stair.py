"""concrete switchback stairwell, landing P6.  x -> right, y -> back wall, z up ; landing x[-2.3,2.5] y[-1.9,1.9]"""
import bpy,math,random,numpy as np,os
from mathutils import Matrix,Vector
F=__import__('os').environ.get('FIGHT_ASSETS','fight')  # folder with dl/ (Poly Haven downloads) and tex/ (painted textures)
X0,X1,Y,H=-2.3,2.5,1.9,3.15; N=10; RISE,RUN=.17,.285
def mat(n,tex=None,col=(.5,.5,.5),rough=.85,nor=None,metal=0,nstr=.7):
    m=bpy.data.materials.new('M_Set_'+n); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Specular IOR Level'].default_value=.3
    if tex: t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f'{F}/tex/{tex}',check_existing=True); nt.links.new(t.outputs[0],b.inputs['Base Color'])
    if nor: t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f'{F}/tex/{nor}',check_existing=True); t.image.colorspace_settings.name='Non-Color'; q=nt.nodes.new('ShaderNodeNormalMap'); q.inputs[0].default_value=nstr; nt.links.new(t.outputs[0],q.inputs[1]); nt.links.new(q.outputs[0],b.inputs['Normal'])
    return m
class Set:
    def __init__(s):
        s.c=bpy.data.collections.new('STAIRWELL_P6'); bpy.context.scene.collection.children.link(s.c); s.r=random.Random(6)
        s.M=dict(wall=mat('Wall','T_Wall_BaseColor.jpg',rough=.88,nor='T_Wall_Normal.jpg'),dado=mat('Dado','T_Dado_BaseColor.jpg',rough=.7,nor='T_Dado_Normal.jpg'),floor=mat('Floor','T_Floor_BaseColor.jpg',rough=.62,nor='T_Dado_Normal.jpg',nstr=.4),line=mat('Line',col=(.012,.014,.014),rough=.6),rail=mat('Rail',col=(.42,.45,.45),rough=.35,metal=.8),sign=mat('Sign','T_Sign_BaseColor.jpg',rough=.45),nose=mat('Nosing',col=(.05,.055,.055),rough=.7))
    def mesh(s,n,v,f,m,scale=2.2,bev=.012,shift=(0,0)):
        me=bpy.data.meshes.new('SM_Set_'+n); me.from_pydata([tuple(x) for x in v],[],f); me.update(); o=bpy.data.objects.new('SET_'+n,me); s.c.objects.link(o); me.materials.append(s.M[m])
        import bmesh; b=bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b,faces=b.faces)
        if bev:
            bmesh.ops.bevel(b,geom=[e for e in b.edges if e.is_manifold and e.calc_face_angle(0)>.4],offset=bev,segments=1,affect='EDGES',profile=.5)
        u=b.loops.layers.uv.new('UVMap')
        for q in b.faces:
            a=max(range(3),key=lambda i:abs(q.normal[i])); i,j=((1,2),(0,2),(0,1))[a]
            for l in q.loops: l[u].uv=((l.vert.co[i]+shift[0])/scale,(l.vert.co[j]+shift[1])/scale)
        b.to_mesh(me); b.free(); return o
    def box(s,n,a,b,m,**k):
        x,y,z=zip(a,b); v=[(x[i],y[j],z[l]) for i in(0,1) for j in(0,1) for l in(0,1)]; return s.mesh(n,v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,**k)
    def prism(s,n,poly,y0,y1,m,**k): # polygon in x,z extruded over y
        c=len(poly); v=[(x,y0,z) for x,z in poly]+[(x,y1,z) for x,z in poly]; return s.mesh(n,v,[tuple(range(c)),tuple(range(c,2*c))[::-1]]+[(i,(i+1)%c,(i+1)%c+c,i+c) for i in range(c)],m,**k)
    def tube(s,n,pts,r=.021,m='rail',cyc=False):
        cu=bpy.data.curves.new('CU_'+n,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=2; cu.use_fill_caps=True; sp=cu.splines.new('POLY'); sp.points.add(len(pts)-1)
        for p,q in zip(sp.points,pts): p.co=(*q,1)
        sp.use_cyclic_u=cyc; o=bpy.data.objects.new('SET_'+n,cu); s.c.objects.link(o); cu.materials.append(s.M[m]); return o
    def prop(s,n,names=None,loc=(0,0,0),rot=(0,0,0),sc=1.,tag=''):
        old=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{F}/dl/{n}/{n}.gltf'); new=[o for o in bpy.data.objects if o not in old]; out=[]
        for o in new:
            for k in list(o.users_collection): k.objects.unlink(o)
            if o.type!='MESH' or names and not any(o.name.startswith(q) for q in names): bpy.data.objects.remove(o); continue
            s.c.objects.link(o); out.append(o); M=Matrix.LocRotScale(Vector(loc),__import__('mathutils').Euler(rot),Vector((sc,)*3)); o.matrix_world=M@(o.matrix_world if not names else Matrix.Rotation(math.pi/2,4,'X') if False else o.matrix_world.to_3x3().to_4x4()); o.name='SET_'+(tag or n)+'_'+o.name
            for m in o.data.materials:
                for t in m.node_tree.nodes if m and m.use_nodes else ():
                    if t.type=='TEX_IMAGE' and t.image and 'diff' in t.image.filepath+t.image.name:
                        b=os.path.splitext(os.path.basename(t.image.filepath) or t.image.name)[0]; p=f'{F}/dl/{n}/textures/{b}_painted.jpg'
                        if os.path.exists(p): t.image=bpy.data.images.load(p,check_existing=True)
        return out
def wall(s,n,axis,pos,a,b,z0,z1,face,dado0=None,line=True):
    """layered wall : upper concrete, dark shadow line, proud dado ; face = side the room is on (+1/-1)"""
    T=.22; f=face
    def bx(k,lo,hi,d0,d1,m,**q):
        p0,p1=sorted((pos-f*d0,pos+f*d1)); 
        return s.box(f'{n}_{k}',(p0,lo[0],lo[1]) if axis=='x' else (lo[0],p0,lo[1]),(p1,hi[0],hi[1]) if axis=='x' else (hi[0],p1,hi[1]),m,**q)
    zd=1.18
    if not line: return [bx('Upper',(a,z0),(b,z1),T,0,'wall')]
    return [bx('Upper',(a,zd+.05),(b,z1),T,0,'wall',shift=(s.r.random()*2,0)),bx('Line',(a,zd),(b,zd+.05),T,-.015,'line',bev=0),bx('Dado',(a,z0),(b,zd),T,.028,'dado',shift=(s.r.random()*2,0))]
def build(lights=True):
    s=Set(); L=X0-N*RUN; XE=L-1.5
    s.box('Floor',(X0,-Y-.3,-.25),(X1+.3,Y+.3,0),'floor',scale=2.6)
    G={}
    G['back']=wall(s,'WallBack','y',Y,X0,X1+.2,0,H,-1); G['front']=wall(s,'WallFront','y',-Y,X0,X1+.2,0,H,1); G['right']=wall(s,'WallRight','x',X1,-Y,Y,0,H,-1)
    # buttress in the back right corner, sloped like the ones in the reference
    G['right'].append(s.mesh('Buttress',[(X1,Y,0),(X1-.62,Y,0),(X1-.62,Y-.16,0),(X1,Y-.16,0),(X1,Y,H),(X1-.16,Y,H),(X1-.16,Y-.16,H),(X1,Y-.16,H)],[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],'dado'))
    # stair flights : up along the back wall, down along the front wall
    up=[(X0,-.25)]; dn=[]
    for i in range(N): up+=[(X0-i*RUN,(i+1)*RISE),(X0-(i+1)*RUN,(i+1)*RISE)] if i else [(X0,0),(X0,RISE),(X0-RUN,RISE)]
    up+=[(L,N*RISE-.32)]; s.prism('StairsUp',up,.06,Y,'floor',scale=2.6,bev=.008)
    dn=[(X0,0),(X0,-RISE)]
    for i in range(1,N): dn+=[(X0-i*RUN,-i*RISE),(X0-i*RUN,-(i+1)*RISE)]
    dn+=[(L,-N*RISE),(L,-N*RISE-.32),(X0,-.40)]; s.prism('StairsDown',dn,-Y,-.06,'floor',scale=2.6,bev=.008)
    for i in range(N):
        s.box(f'NoseUp{i}',(X0-i*RUN-.05,.10,(i+1)*RISE),(X0-i*RUN-.012,Y-.05,(i+1)*RISE+.004),'nose',bev=0); s.box(f'NoseDn{i}',(X0-i*RUN+.012,-Y+.05,-i*RISE),(X0-i*RUN+.05,-.10,-i*RISE+.004),'nose',bev=0)
    s.box('HalfUp',(XE,-Y,N*RISE-.25),(L,Y,N*RISE),'floor',scale=2.6); s.box('HalfDown',(XE,-Y,-N*RISE-.25),(L,Y,-N*RISE),'floor',scale=2.6)
    G['stair']=[s.box('StairWallBack',(XE,Y,-.3),(X0,Y+.22,5.2),'wall'),s.box('StairWallFront',(XE,-Y-.22,-2.2),(X0,-Y,5.2),'wall',shift=(1,.4)),s.box('StairWallEnd',(XE-.22,-Y,-2.2),(XE,Y,5.2),'wall',shift=(.3,1))]
    G['ceil']=[s.box('Ceiling',(X0,-Y-.3,H-.012),(X1+.3,Y+.3,H+.22),'wall',scale=2.6),s.box('Beam',(X0-.02,-Y,H-.30),(X0+.24,Y,H),'wall')]
    # soffit of the next flight, sloping over the stairs down
    G['ceil'].append(s.prism('Soffit',[(L,N*RISE-.02),(X0,H-.02),(X0,H+.22),(L,N*RISE+.22)],-Y,-.06,'wall')); G['ceil'].append(s.box('CeilStair',(XE,-Y,5.2),(X0,Y,5.4),'wall'))
    # rails
    zt=.95; up_=lambda i,o=0:(X0-i*RUN,.0,i*RISE+o); U=[(X0+.12,.07,zt)]+[(X0-i*RUN,.07,i*RISE+zt+.05) for i in(0,N)]
    s.tube('RailUp',U,.022); s.tube('RailUp2',[(a,b,c-.42) for a,b,c in U],.014); D=[(X0+.12,-.07,zt)]+[(X0-i*RUN,-.07,-i*RISE+zt+.05) for i in(0,N)]; s.tube('RailDn',D,.022); s.tube('RailDn2',[(a,b,c-.42) for a,b,c in D],.014)
    s.tube('RailEnd',[(X0+.12,.07,zt),(X0+.17,.07,zt-.03),(X0+.17,-.07,zt-.03),(X0+.12,-.07,zt)],.022); s.tube('Newel',[(X0+.12,.07,0),(X0+.12,.07,zt)],.02); s.tube('Newel2',[(X0+.12,-.07,0),(X0+.12,-.07,zt)],.02)
    for i in range(1,N,2):
        s.tube(f'PostU{i}',[(X0-(i+.5)*RUN,.07,(i+1)*RISE),(X0-(i+.5)*RUN,.07,(i+.5)*RISE+zt+.05)],.013); s.tube(f'PostD{i}',[(X0-(i+.5)*RUN,-.07,-(i+1)*RISE),(X0-(i+.5)*RUN,-.07,-(i+.5)*RISE+zt+.05)],.013)
    a=s.tube('WallRailUp',[(X0+.55,Y-.005,.95),(X0+.5,Y-.08,.95),(X0,Y-.08,.98),(L,Y-.08,N*RISE+1.0)],.021); b=s.tube('WallRailDn',[(X0+.55,-Y+.005,.95),(X0+.5,-Y+.08,.95),(X0,-Y+.08,.98),(L,-Y+.08,-N*RISE+1.0)],.021); G['back'].append(a); G['front'].append(b)
    # sign, lights, props
    r=.17; e=.004; o=s.mesh('SignP6',[(-r,0,-r),(r,0,-r),(r,0,r),(-r,0,r)],[(0,1,2,3)],'sign',bev=0); uv=o.data.uv_layers[0].data; co=[o.data.vertices[l.vertex_index].co for l in o.data.loops]
    for d,c in zip(uv,co): d.uv=((c.x+r)/(2*r),(c.z+r)/(2*r))
    o.rotation_euler=(0,math.radians(45),0); o.location=(.95,Y-.014,1.98); G['back'].append(o)
    if o.data.polygons[0].normal.y>0: o.data.flip_normals()
    G['back']+=s.prop('mounted_fluorescent_lights',['mounted_fluorescent_lights_a','mounted_fluorescent_lights_f'],(.55,Y-.0,2.52),(math.pi/2,0,0),1.55,'Tube')
    G['right']+=s.prop('korean_fire_extinguisher_01',None,(X1-.24,-1.45,0),(0,0,-math.pi/2),.85); G['right']+=s.prop('fire_alarm',None,(X1-.005,-.95,1.55),(0,0,-math.pi/2),1.5); G['back']+=s.prop('power_box_01',None,(-1.55,Y-.07,1.95),(0,0,0),.95)
    for k,x in enumerate((-.62,-.48)): G['back'].append(s.tube(f'Conduit{k}',[(x,Y-.03,1.2),(x,Y-.03,H-.06),(x+.03,Y-.05,H-.03),(x+.03,-Y if k else 0,H-.03)],.018 if k else .026,'line' if k else 'rail'))
    # patches of fallen plaster : dark, slightly recessed look
    s.G=G
    em=bpy.data.materials.new('M_Set_TubeGlow'); em.use_nodes=True; q=em.node_tree.nodes['Principled BSDF']; q.inputs['Emission Color'].default_value=(.72,1,.95,1); q.inputs['Emission Strength'].default_value=9; s.M['glow']=em
    G['back'].append(s.tube('TubeGlow',[(-.12,Y-.055,2.52),(1.22,Y-.055,2.52)],.018,'glow')); G['stair'].append(s.tube('TubeGlow2',[(XE+.05,-.9,3.55),(XE+.05,.9,3.55)],.022,'glow')); G['ceil'].append(s.tube('TubeGlow3',[(-4.2,1.2,5.1),(-3.0,1.2,5.1)],.03,'glow'))
    def area(n,loc,tgt,e,sx,sy,col): l=bpy.data.lights.new(n,'AREA'); l.shape='RECTANGLE'; l.size,l.size_y=sx,sy; l.energy=e; l.color=col; o=bpy.data.objects.new(n,l); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); s.c.objects.link(o); o.visible_camera=False; return o
    if lights:
        cy=(.70,1.,.94); area('L_Tube',(.55,Y-.12,2.46),(.4,-.3,.7),62,1.35,.10,cy); area('L_TubeWall',(.55,Y-.30,2.50),(.55,Y,2.2),7,1.3,.1,cy); area('L_Stair',(-4.4,.6,4.3),(-3.2,.4,0),120,1.6,1.,(.78,1,.98)); area('L_StairKick',(XE+.3,0,3.3),(X0,0,.8),45,.2,1.8,(.75,1,.97)); area('L_Fill',(.1,-.4,H-.06),(.1,-.4,0),26,3.4,2.4,(.80,.97,.95))
        w=bpy.context.scene.world or bpy.data.worlds.new('W'); bpy.context.scene.world=w; w.use_nodes=True; b=w.node_tree.nodes.get('Background'); b.inputs[0].default_value=(.45,.62,.60,1); b.inputs[1].default_value=.30
    return s
if __name__=='__main__':
    import sys; sys.path.insert(0,'src'); import cast,cv2,time; R,A,B=cast.load(); s=bpy.context.scene
    for n in('Key','Fill','RimL','RimR'):
        if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n])
    for o in list(bpy.data.objects):
        if o.name.startswith('Ground'): bpy.data.objects.remove(o)
    S=build(); bpy.data.objects['Marcus_Mask'].hide_render=True
    A.location=(1.2,.6,0); A.rotation_euler.z=-1.4; B.location=(-.9,.9,0); B.rotation_euler.z=1.2; R.location=(.3,.2,0); s.render.engine='CYCLES'; s.cycles.samples=16; s.cycles.use_denoising=True; s.cycles.max_bounces=2; s.cycles.diffuse_bounces=1; s.cycles.use_fast_gi=True; s.cycles.fast_gi_method='REPLACE'; s.cycles.ao_bounces_render=1; s.world.light_settings.distance=1.2; s.view_settings.view_transform='Standard'; s.render.use_persistent_data=True
    cam=bpy.data.objects.new('C',bpy.data.cameras.new('C')); s.collection.objects.link(cam); s.camera=cam; s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=960,540,100; ims=[]
    for l,t,mm,hide in(((.2,-3.9,1.2),(0,1,1.25),24,'front'),((2.2,-1.5,1.7),(-2.6,.6,1.3),20,''),((-1.9,-1.2,.35),(2.2,1.2,1.3),20,''),((.4,.2,3.0),(.4,.25,0),16,'ceil')):
        for k,g in S.G.items():
            for o in g: o.hide_render=k==hide
        cam.location=l; cam.rotation_euler=(Vector(t)-Vector(l)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=mm; cam.data.clip_start=.03; s.render.filepath=os.path.abspath('out/_st.png'); t0=time.time(); bpy.ops.render.render(write_still=True); print('T',round(time.time()-t0,1)); ims.append(cv2.imread('out/_st.png'))
    cv2.imwrite('out/set.png',np.vstack([np.hstack(ims[:2]),np.hstack(ims[2:])]))
