import bpy,numpy as np,pickle,math
from mathutils import Matrix,Vector,Quaternion
from geo import DEF,BI,FING
N_=lambda v:np.asarray(v,float)/np.linalg.norm(v)
def make(O):
    m=O['_meta']; J=m['joints']; j=lambda n:np.array(J['joint-'+n]); A=bpy.data.armatures.new('SKEL_Marcus'); R=bpy.data.objects.new('RIG_Marcus',A); bpy.context.scene.collection.objects.link(R); bpy.context.view_layer.objects.active=R; R.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); E=A.edit_bones
    def B(n,h,t,par=None,z=None,conn=False,deform=True):
        b=E.new(n); b.head=Vector(h); b.tail=Vector(t); b.parent=E[par] if par else None; b.use_connect=False; b.use_deform=deform
        if z is not None: b.align_roll(Vector(z))
        return b
    F=(0,-1,0)
    B('root',(0,0,0),(0,.18,0),None,(0,0,1)); pv=np.array([0,.005,.965]); sp=[np.array([0,-.002,1.05]),np.array([0,.004,1.17]),np.array([0,.012,1.30]),np.array([0,.000,1.475])]
    B('pelvis',pv,sp[0],'root',F); par='pelvis'
    for i in range(3): B(f'spine_0{i+1}',sp[i],sp[i+1],par,F); par=f'spine_0{i+1}'
    hd=j('head')*[0,1,1]+np.array([0,.012,-.022]); n0=np.array([0,.002,1.485]); nm=(n0+hd)/2; B('neck_01',n0,nm,'spine_03',F);B('neck_02',nm,hd,'neck_01',F);B('head',hd,hd+[0,0,.17],'neck_02',F); jw=np.array([0,-.052,1.632]); B('jaw',jw,np.array([0,-.150,1.572]),'head',(0,0,1))
    hinge={}
    for s,sg in(('l',1),('r',-1)):
        S=np.array([sg,1,1]); q=lambda n:j('l-'+n)*S; e=q('eye'); B('eye_'+s,e,e+[0,-.03,0],'head',(0,0,1))
        cl=q('clavicle'); sh,el,wr=q('shoulder'),q('elbow'),q('hand'); B('clavicle_'+s,cl,sh,'spine_03',(0,0,1))
        hx=N_(np.cross(el-sh,wr-el)); hinge['arm_'+s]=hx; zu=np.cross(hx,N_(el-sh)); zf=np.cross(hx,N_(wr-el)); L=wr-el
        B('upperarm_'+s,sh,el,'clavicle_'+s,zu); B('upperarm_twist_'+s,sh,sh+(el-sh)*.5,'clavicle_'+s,zu); B('lowerarm_'+s,el,wr,'upperarm_'+s,zf); B('lowerarm_twist_'+s,el+L*.5,wr,'lowerarm_'+s,zf)
        k2,k3,k5=q('finger-2-1'),q('finger-3-1'),q('finger-5-1'); back=N_(np.cross(k3-wr,k2-k5))*sg; back=back if back@np.array([sg*.7,0,.7])>0 else -back; hinge['back_'+s]=back
        B('hand_'+s,wr,k3,'lowerarm_'+s,back)
        for i,f in enumerate(FING):
            p=[q(f'finger-{i+1}-{k}') for k in(1,2,3,4)]; pr='hand_'+s; ax=N_(np.cross(back,N_(p[2]-p[0])))
            for k in range(3): B(f'{f}_{k+1:02d}_{s}',p[k],p[k+1],pr,back if i else N_(back+np.array([0,-.9,0]))); pr=f'{f}_{k+1:02d}_{s}'
        hp,kn,an=q('upper-leg'),q('knee'),q('ankle'); tz=q('toe-3-1'); hx=N_(np.cross(kn-hp,an-kn)); hx=hx if hx[0]<0 else -hx; hinge['leg_'+s]=hx
        B('thigh_'+s,hp,kn,'pelvis',np.cross(hx,N_(kn-hp))); B('thigh_twist_'+s,hp,hp+(kn-hp)*.5,'pelvis',np.cross(hx,N_(kn-hp))); B('calf_'+s,kn,an,'thigh_'+s,np.cross(hx,N_(an-kn))); B('calf_twist_'+s,kn+(an-kn)*.5,an,'calf_'+s,np.cross(hx,N_(an-kn)))
        kp=kn; B('knee_'+s,kp,kp+[0,-.06,0],'thigh_'+s,(0,0,1)); bl=np.array([tz[0],tz[1],.030]); hdg=N_((tz-an)*[1,1,0]); bl=an*[1,1,0]+hdg*.135+[0,0,.035]; tip=bl+hdg*.10
        B('foot_'+s,an,bl,'calf_'+s,(0,0,1)); B('ball_'+s,bl,tip,'foot_'+s,(0,0,1))
        # ---- controls
        B('CTRL_hand_ik_'+s,wr,wr+(k3-wr),'root',back,deform=False); po=el+N_(np.cross(hinge['arm_'+s],N_(wr-sh)))*-.40; mid=(sh+wr)/2; po=el+N_(el-mid)*.40; B('CTRL_elbow_pole_'+s,po,po+[0,.05,0],'root',deform=False)
        B('CTRL_foot_ik_'+s,an,an+hdg*.16,'root',(0,0,1),deform=False); hl=an*[1,1,0]-hdg*.085; tp=an*[1,1,0]+hdg*.235; B('MCH_heel_'+s,hl,hl+hdg*.05,'CTRL_foot_ik_'+s,(0,0,1),deform=False); B('MCH_toe_'+s,tp,tp+hdg*.05,'MCH_heel_'+s,(0,0,1),deform=False); B('MCH_ballroll_'+s,bl,bl+hdg*.05,'MCH_toe_'+s,(0,0,1),deform=False)
        B('MCH_foot_'+s,an,bl,'MCH_ballroll_'+s,(0,0,1),deform=False); B('MCH_ball_'+s,bl,tip,'MCH_toe_'+s,(0,0,1),deform=False); kpole=kn+np.array([0,-.45,0]); B('CTRL_knee_pole_'+s,kpole,kpole+[0,-.05,0],'root',deform=False)
    B('CTRL_eyes',(0,-.60,j('l-eye')[2]),(0,-.65,j('l-eye')[2]),'head',(0,0,1),deform=False)
    for c,P in m['SASHP'].items():
        pr='pelvis'
        for k in range(5): B(f'sash_{c}_{k+1:02d}',P[k],P[k+1],pr,(0,1,.01)); pr=f'sash_{c}_{k+1:02d}'
    bpy.ops.object.mode_set(mode='POSE'); P=R.pose.bones
    for b in P: b.rotation_mode='QUATERNION'
    # ---- custom properties
    for k,v,lo,hi,d in(('ik_arm_l',0.,0,1,'0 = FK, 1 = IK'),('ik_arm_r',0.,0,1,'0 = FK, 1 = IK'),('ik_leg_l',0.,0,1,'0 = FK, 1 = IK'),('ik_leg_r',0.,0,1,'0 = FK, 1 = IK'),('foot_roll_l',0.,-45,90,'heel < 0 < ball > toe (deg)'),('foot_roll_r',0.,-45,90,'heel < 0 < ball > toe (deg)'),('eye_track',0.,0,1,'eyes follow CTRL_eyes'),('chi_power',1.,0,5,'Red Loong emissive intensity')):
        R[k]=v; R.id_properties_ui(k).update(min=lo,max=hi,soft_min=lo,soft_max=hi,description=d)
    R['mask_on']=0; R.id_properties_ui('mask_on').update(min=0,max=1,description='1 = masked configuration')
    def drv(o,path,expr,props,idx=-1):
        d=(o.driver_add(path,idx) if idx>=0 else o.driver_add(path)).driver; d.type='SCRIPTED'
        for i,p in enumerate(props): v=d.variables.new(); v.name='abc'[i]; v.targets[0].id=R; v.targets[0].data_path=f'["{p}"]'
        d.expression=expr
    make.drv=drv
    def con(b,t,**k):
        c=P[b].constraints.new(t)
        for a,v in k.items(): setattr(c,a,v)
        return c
    for s in 'lr':
        c=con('lowerarm_'+s,'IK',target=R,subtarget='CTRL_hand_ik_'+s,pole_target=R,pole_subtarget='CTRL_elbow_pole_'+s,chain_count=2,use_stretch=False); drv(c,'influence','a',['ik_arm_'+s]); c=con('hand_'+s,'COPY_ROTATION',target=R,subtarget='CTRL_hand_ik_'+s); drv(c,'influence','a',['ik_arm_'+s])
        c=con('calf_'+s,'IK',target=R,subtarget='MCH_foot_'+s,pole_target=R,pole_subtarget='CTRL_knee_pole_'+s,chain_count=2,use_stretch=False); drv(c,'influence','a',['ik_leg_'+s]); c=con('foot_'+s,'COPY_ROTATION',target=R,subtarget='MCH_foot_'+s); drv(c,'influence','a',['ik_leg_'+s]); c=con('ball_'+s,'COPY_ROTATION',target=R,subtarget='MCH_ball_'+s); drv(c,'influence','a',['ik_leg_'+s])
        for b,e in(('MCH_heel_','max(-a,0)'),('MCH_ballroll_','-min(max(a,0),50)'),('MCH_toe_','-max(a-50,0)')): P[b+s].rotation_mode='XYZ'; drv(P[b+s],'rotation_euler',f'radians({e})',['foot_roll_'+s],0)
        for a,b,t in(('upperarm_twist_','upperarm_','lowerarm_'),('thigh_twist_','thigh_','calf_')): con(a+s,'DAMPED_TRACK',target=R,subtarget=t+s,track_axis='TRACK_Y')
        con('lowerarm_twist_'+s,'COPY_ROTATION',target=R,subtarget='hand_'+s,use_x=False,use_z=False,owner_space='LOCAL',target_space='LOCAL',influence=.6,euler_order='YXZ'); con('calf_twist_'+s,'COPY_ROTATION',target=R,subtarget='foot_'+s,use_x=False,use_z=False,owner_space='LOCAL',target_space='LOCAL',influence=.5,euler_order='YXZ')
        con('eye_'+s,'DAMPED_TRACK',target=R,subtarget='CTRL_eyes',track_axis='TRACK_Y'); drv(P['eye_'+s].constraints[0],'influence','a',['eye_track'])
        c=con('knee_'+s,'TRANSFORM',target=R,subtarget='calf_'+s,owner_space='LOCAL',target_space='LOCAL',map_from='ROTATION',map_to='ROTATION',use_motion_extrapolate=True); c.from_max_x_rot=math.pi/2; c.map_to_x_from='X'; c.to_max_x_rot=math.pi/4
    bpy.ops.object.mode_set(mode='OBJECT'); 
    fix_poles(R); knee_sign(R)
    C={n:A.collections.new(n) for n in('Deform','Fingers','Sash','Face','IK Controls','Mechanism')}
    for b in A.bones: k='Mechanism' if b.name.startswith('MCH') else 'IK Controls' if b.name.startswith('CTRL') else 'Sash' if b.name.startswith('sash') else 'Face' if b.name in('jaw','eye_l','eye_r') else 'Fingers' if b.name[:-5] in FING else 'Deform'; C[k].assign(b)
    C['Mechanism'].is_visible=False; shapes(R); A.display_type='STICK'; R.show_in_front=True; return R
def fix_poles(R):
    """choose the pole angle that leaves the rest pose untouched"""
    for b,p in(('lowerarm_','ik_arm_'),('calf_','ik_leg_')):
        for s in 'lr':
            R[p+s]=1.; R.update_tag(); c=[k for k in R.pose.bones[b+s].constraints if k.type=='IK'][0]; best=(9,0)
            for a in list(range(-180,180,10)):
                c.pole_angle=math.radians(a); bpy.context.view_layer.update(); up=R.pose.bones[b+s].parent; e=(up.matrix.to_quaternion().rotation_difference(R.data.bones[up.name].matrix_local.to_quaternion())).angle; e=min(e,2*math.pi-e); best=min(best,(e,a))
            for a in np.arange(best[1]-10,best[1]+10.1,1.): c.pole_angle=math.radians(a); bpy.context.view_layer.update(); up=R.pose.bones[b+s].parent; e=(up.matrix.to_quaternion().rotation_difference(R.data.bones[up.name].matrix_local.to_quaternion())).angle; e=min(e,2*math.pi-e); best=min(best,(e,a))
            c.pole_angle=math.radians(best[1]); R[p+s]=0.; R.update_tag(); print('pole',b+s,best)
def knee_sign(R):
    for s in 'lr':
        pb=R.pose.bones; ax=R.data.bones['calf_'+s].matrix_local.to_3x3()@Vector((1,0,0)); kx=R.data.bones['knee_'+s].matrix_local.to_3x3()@Vector((1,0,0))
        if ax.dot(kx)<0: pb['knee_'+s].constraints[0].to_max_x_rot*=-1
def shapes(R):
    def w(n,v,e): me=bpy.data.meshes.new(n); me.from_pydata(v,e,[]); o=bpy.data.objects.new(n,me); col.objects.link(o); return o
    col=bpy.data.collections.new('WGT_Widgets'); bpy.context.scene.collection.children.link(col); col.hide_render=True; col.hide_viewport=True
    a=np.linspace(0,2*np.pi,25)[:-1]; ring=[(i,(i+1)%24) for i in range(24)]; cir=w('WGT_ring',[(np.cos(t),.5,np.sin(t)) for t in a],ring); flat=w('WGT_root',[(np.cos(t),np.sin(t),0) for t in a],ring); cu=[(x,y,z) for x in(-1,1) for y in(-.2,1.8) for z in(-1,1)]; box=w('WGT_box',cu,[(i,j) for i in range(8) for j in range(i) if sum(abs(p-q)>.01 for p,q in zip(cu[i],cu[j]))==1]); dia=w('WGT_diamond',[(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)],[(i,j) for i in range(6) for j in range(i) if i//2!=j//2])
    def st(b,o,s,c): p=R.pose.bones[b]; p.custom_shape=o; p.use_custom_shape_bone_size=False; p.custom_shape_scale_xyz=(s,)*3; p.color.palette=c
    st('root',flat,.45,'THEME09')
    for b,s in(('pelvis',.24),('spine_01',.20),('spine_02',.21),('spine_03',.23),('neck_01',.10),('neck_02',.10),('head',.15)): st(b,cir,s,'THEME09')
    for s,c in(('l','THEME04'),('r','THEME01')):
        for b,z in(('clavicle_',.09),('upperarm_',.095),('lowerarm_',.08),('hand_',.07),('thigh_',.13),('calf_',.10),('foot_',.08),('ball_',.07)): st(b+s,cir,z,c)
        st('CTRL_hand_ik_'+s,box,.055,c); st('CTRL_foot_ik_'+s,box,.075,c); st('CTRL_elbow_pole_'+s,dia,.03,c); st('CTRL_knee_pole_'+s,dia,.03,c)
    st('CTRL_eyes',dia,.03,'THEME03')
def limit(W,n=4):
    W=W.copy(); k=np.argsort(W,1)[:,:-n]; np.put_along_axis(W,k,0,1); W[W<.01]=0; return W/W.sum(1,keepdims=True)
def bind(R,o,W):
    W=limit(W)
    for i in np.flatnonzero(W.sum(0)>0):
        g=o.vertex_groups.new(name=DEF[i]); w=W[:,i]; r=np.round(w*255).astype(int)
        for v in np.unique(r):
            if v: g.add([int(x) for x in np.flatnonzero(r==v)],v/255.,'REPLACE')
    o.parent=R; m=o.modifiers.new('Armature','ARMATURE'); m.object=R
# ------------------------------------------------------------------ posing (FK, armature space directions)
class Poser:
    def __init__(s,R):
        s.R=R; s.rest={b.name:np.array(b.matrix_local) for b in R.data.bones}; s.par={b.name:b.parent.name if b.parent else None for b in R.data.bones}; s.order=[b.name for b in R.data.bones if not b.name.startswith(('CTRL','MCH'))]
    def solve(s,P):
        """P: dict of specs -> basis quaternions/locations. Limbs are given as world directions (x=char left, y=back, z=up)."""
        M={};Q={};L={}
        fr=lambda y,zh:s._f(y,zh)
        for b in s.order:
            p=s.par[b]; base=M[p]@np.linalg.inv(s.rest[p])@s.rest[b] if p else s.rest[b].copy(); D=base.copy(); k=b[:-2]; sd=b[-2:]
            if b=='root': D[:3,3]+=np.array(P.get('root',(0,0,0)),float)
            if b=='pelvis': 
                D[:3,3]+=np.array(P.get('loc',(0,0,0)),float)
            if b in P and isinstance(P[b],(tuple,list)): D[:3,:3]=s.eul(P[b])@s.rest[b][:3,:3]
            if b in LEAN and 'lean' in P: k_=LEAN[b]; D[:3,:3]=s.eul((P['lean'][0]*k_,P['lean'][1]*k_,0))@D[:3,:3]
            for limb,up,lo,en in(('arm','upperarm','lowerarm','hand'),('leg','thigh','calf','foot')):
                if limb+sd in P and k in(up,lo,en):
                    u,l,e,z=P[limb+sd][:4]; u=N_(u);l=N_(l); h=np.cross(u,l); hint=P[limb+sd][4] if len(P[limb+sd])>4 else None
                    if limb=='leg': h=-h
                    if hint is not None: h=np.array(hint,float)
                    h=N_(h); rx=s.rest[up+sd][:3,0]; hs=1.
                    if k in(up,lo): y=u if k==up else l; X=h*s.sx(up+sd,limb,sd); Zz=np.cross(X,y); D[:3,:3]=fr(y,Zz)
                    else:
                        e=N_(e)
                        if limb=='leg' and -.30<e[2]<-.16: q_=s.rest[en+sd][2,1]; hz=N_(e*[1,1,0]); e=hz*math.sqrt(1-q_*q_)+np.array([0,0,q_]); z=(0,0,1.) # planted foot: sole exactly flat
                        D[:3,:3]=fr(e,N_(z))
            if k=='ball' and P.get('toe_bend') and M[p][2,1]<-.36: D[:3,:3]=s._f(N_(M[p][:3,1]*[1,1,0]),(0,0,1.)) # toes stay on the floor when the heel lifts
            if k in FCH: D[:3,:3]=base[:3,:3]@s.curl(k,P.get('fist'+sd,.25),sd)
            if b.startswith('sash') and 'wind' in P:
                i=int(b[-1]); w=np.array(P['wind'],float); t=min(i/4.,1.); rd=base[:3,1]; tgt=N_(rd*(1-.75*t)+(w+np.array([0,0,-.55]))*(.35+.65*t)+.18*np.array([np.sin(i*1.9+ord(b[5])),np.cos(i*2.3+ord(b[5])),0])*t); D[:3,:3]=s._f(tgt,base[:3,2])
            M[b]=D; T=np.linalg.inv(base)@D; Q[b]=Matrix(T[:3,:3].tolist()).to_quaternion(); L[b]=T[:3,3]
        s.M=M; return Q,L
    def sx(s,b,limb,sd): # is rest local X parallel to the flexion axis used in solve()?
        o='lowerarm' if limb=='arm' else 'calf'; u=s.rest[b][:3,1]; l=s.rest[o+sd][:3,1]; h=np.cross(u,l)*(1 if limb=='arm' else -1); return 1. if s.rest[b][:3,0]@h>0 else -1.
    def _f(s,y,z): y=N_(y); z=np.asarray(z,float); z=N_(z-(z@y)*y); return np.stack([np.cross(y,z),y,z],1)
    def eul(s,e): a,b,c=np.radians(e); X=Matrix.Rotation(a,3,'X');Y=Matrix.Rotation(b,3,'Y');Z=Matrix.Rotation(c,3,'Z'); return np.array(Z@Y@X)
    def curl(s,k,f,sd):
        n,i=k[:-3],int(k[-1])-1; 
        if n=='thumb': e=s.thumb(sd)[i]*np.clip((f-.25)/.75,0,1); return s.eul(np.degrees(e))
        a=(80,97,58)[i]*f; M_=np.array(Matrix.Rotation(math.radians(-a),3,'X'))
        return M_
    def thumb(s,sd):
        """solve once: thumb wraps over the curled index/middle fingers"""
        if not hasattr(s,'_th'): s._th={}
        if sd in s._th: return s._th[sd]
        from scipy.optimize import minimize
        T={'hand'+sd:s.rest['hand'+sd]}; Rb=s.rest; ln=lambda b:np.linalg.norm(np.array(s.R.data.bones[b].tail_local-s.R.data.bones[b].head_local))
        def chain(n,qs):
            M=Rb['hand'+sd]; o=[]
            for i in range(3): b=f'{n}_{i+1:02d}{sd}'; p=s.par[b]; M=M@np.linalg.inv(Rb[p])@Rb[b]; X=np.eye(4);X[:3,:3]=qs[i]; M=M@X; o.append(M[:3,3].copy())
            o.append(M[:3,3]+M[:3,1]*ln(b)); return np.array(o)
        cu=lambda n:chain(n,[s.curl(f'{n}_{i+1:02d}',1.,sd) for i in range(3)]); I_,Mi=cu('index'),cu('middle'); palm=-Rb['hand'+sd][:3,2]; hy=Rb['hand'+sd][:3,1]
        # phalanx 2 of a closed fist faces the palm side: rest the thumb pad on it
        tgt=(Mi[1]+Mi[2])/2+palm*.017; kn=(I_[1]+I_[2])/2+palm*.016
        def cost(x):
            e=x.reshape(3,3); c=chain('thumb',[s.eul(np.degrees(q)) for q in e]); return 4e3*((c[3]-tgt)**2).sum()+2.5e3*(((c[2]+c[3])/2-kn)**2).sum()*.6+.05*(e[0]**2).sum()+.12*(e[1:,0]**2).sum()+1.5*(e[1:,1:]**2).sum()
        r=minimize(cost,np.zeros(9),method='Powell',options=dict(maxiter=40)); s._th[sd]=r.x.reshape(3,3); print('thumb',sd,round(r.fun,3),np.degrees(r.x).round()); return s._th[sd]
    def soles(s):
        """sole vertices of the real boot mesh, per side"""
        if not hasattr(s,'_so'):
            import bpy as B; m=next(o for o in B.data.objects if o.type=='MESH' and o.name.endswith('Boots')).data; v=np.empty(len(m.vertices)*3,'f'); m.vertices.foreach_get('co',v); v=v.reshape(-1,3); v=v[v[:,2]<.022]; s._so={}
            for d,sg in(('_l',1),('_r',-1)): q=v[v[:,0]*sg>0]; r=s.rest['ball'+d]; k=(q-r[:3,3])@r[:3,1]>0; s._so[d]=(np.c_[q[~k],np.ones((~k).sum())],np.c_[q[k],np.ones(k.sum())])
        return s._so
    def low(s,d): return min(((s.M[b+d]@np.linalg.inv(s.rest[b+d])@q.T)[2]).min() for b,q in zip(('foot','ball'),s.soles()[d]))
    def grounded(s,P):
        """put the pose on the floor; with two standing feet the higher one sets the pelvis and the other leg bends to its own contact"""
        if not P.get('ground',True): return P
        P=dict(P); up={d:'leg'+d in P and N_(P['leg'+d][2])[2]>-.16 for d in('_l','_r')}; both='air' not in P and not any(up.values()); P['toe_bend']=both; s.solve(P); lo={d:s.low(d) for d in('_l','_r')}
        dz=-(max(lo.values()) if both else min(lo.values()))+P.get('air',0); l=np.array(P.get('loc',(0,0,0)),float); l[2]+=dz; P['loc']=l
        if both:
            d='_l' if lo['_l']<lo['_r'] else '_r'; o=lo[d]+dz
            if o<-1e-4 and 'leg'+d in P:
                s.solve(P); h,k,a=[s.M[b+d][:3,3].copy() for b in('thigh','calf','foot')]; A,B_=np.linalg.norm(k-h),np.linalg.norm(a-k); t=a+[0,0,-o]; v_=t-h; D=min(np.linalg.norm(v_),A+B_-1e-4); n=v_/np.linalg.norm(v_); x=(A*A-B_*B_+D*D)/(2*D); e=k-h; e=N_(e-(e@n)*n); kn=h+n*x+e*math.sqrt(max(A*A-x*x,0)); g=P['leg'+d]; P['leg'+d]=(kn-h,h+n*D-kn)+tuple(g[2:])
        return P
    def apply(s,P,frame=None):
        P=s.grounded(P); Q,L=s.solve(P)
        for b in s.order:
            pb=s.R.pose.bones[b]; pb.rotation_quaternion=Q[b]; pb.location=Vector(L[b])
            if frame is not None: pb.keyframe_insert('rotation_quaternion',frame=frame,group=b); b in('root','pelvis') and pb.keyframe_insert('location',frame=frame,group=b)
        bpy.context.view_layer.update(); return P
LEAN=dict(pelvis=.35,spine_01=.6,spine_02=.85,spine_03=1.,neck_01=.7,neck_02=.45,head=.2)
FCH=[f'{f}_{k:02d}' for f in FING for k in(1,2,3)]
F,Bk,U,Dn=np.array([0,-1.,0]),np.array([0,1.,0]),np.array([0,0,1.]),np.array([0,0,-1.]); Lf=np.array([1.,0,0]); Rt=-Lf
def v(x,f,z): return np.array([x,-f,z],float) # x left, f forward, z up
# leg = (thigh dir, calf dir, foot dir, foot up [,hinge]) ; arm = (upper dir, fore dir, hand dir, back-of-hand normal)
POSES={
 'Reference_APose':{'arm_l':(v(.37,0,-.93),v(.30,.10,-.95),v(.22,.12,-.97),v(.95,.10,.22)),'arm_r':(v(-.37,0,-.93),v(-.30,.10,-.95),v(-.22,.12,-.97),v(-.95,.10,.22)),'fist_l':.30,'fist_r':.30,'ground':False},
 'Combat_Stance':{'lean':(9,0),'pelvis':(4,0,-44),'spine_01':(8,0,-46),'spine_02':(12,0,-42),'spine_03':(14,0,-36),'neck_01':(10,0,-16),'neck_02':(8,0,-8),'head':(3,0,-3),'arm_l':(v(.30,.42,-.72),v(-.18,.62,.62),v(-.10,.60,.70),v(.55,.55,-.45)),'arm_r':(v(-.38,-.02,-.86),v(.34,.62,.55),v(.25,.62,.66),v(-.70,.45,-.25)),'leg_l':(v(.36,.76,-.54),v(.08,-.36,-.93),v(.18,.96,-.20),v(0,.18,1)),'leg_r':(v(-.66,.22,-.72),v(-.26,-.56,-.79),v(-.78,.56,-.26),v(-.2,.22,1)),'fist_l':1.,'fist_r':1.,'wind':(-.35,.55,0)},
 'Horse_Stance':{'arm_l':(v(.45,-.45,-.72),v(-.10,.95,.05),v(0,1,.03),v(.25,.0,-.97)),'arm_r':(v(-.45,-.45,-.72),v(.10,.95,.05),v(0,1,.03),v(-.25,.0,-.97)),'leg_l':(v(.86,.42,-.34),v(.02,-.10,-1),v(.40,.90,-.22),v(0,.2,1)),'leg_r':(v(-.86,.42,-.34),v(-.02,-.10,-1),v(-.40,.90,-.22),v(0,.2,1)),'spine_01':(3,0,0),'fist_l':1.,'fist_r':1.},
 'Bow_Stance':{'pelvis':(4,0,0),'spine_03':(5,0,-6),'arm_l':(v(.10,.96,-.06),v(-.04,1,.05),v(0,1,.04),v(.15,0,1)),'arm_r':(v(-.45,-.50,-.72),v(.10,.95,-.02),v(0,1,0),v(-.2,0,-.97)),'leg_l':(v(.16,.88,-.42),v(.04,-.06,-1),v(.10,.97,-.22),v(0,.2,1)),'leg_r':(v(-.30,-.52,-.80),v(-.14,-.60,-.78),v(-.55,.78,-.22),v(-.1,.2,1),(-.80,.55,0)),'fist_l':1.,'fist_r':1.,'wind':(-.2,.7,0)},
 'Deep_Crouch':{'pelvis':(24,0,-6),'spine_01':(30,0,-6),'spine_02':(34,0,-6),'spine_03':(36,0,-8),'neck_01':(20,0,-4),'neck_02':(8,0,0),'head':(0,0,0),'arm_l':(v(.45,.62,-.55),v(-.12,.80,.45),v(-.05,.80,.55),v(.5,.4,-.5)),'arm_r':(v(-.50,.28,-.80),v(.10,.92,.20),v(.1,.92,.3),v(-.6,.3,-.4)),'leg_l':(v(.45,.84,-.10),v(.06,-.42,-.92),v(.35,.92,-.20),v(0,.2,1)),'leg_r':(v(-.52,.62,-.46),v(-.10,-.80,-.62),v(-.30,.62,-.70),v(-.1,.72,.62)),'fist_l':.55,'fist_r':1.},
 'Straight_Punch':{'lean':(15,0),'pelvis':(4,0,40),'spine_01':(5,0,50),'spine_02':(6,0,62),'spine_03':(6,0,72),'neck_01':(6,0,38),'neck_02':(8,0,16),'head':(5,0,3),'clavicle_r':(0,-6,96),'arm_r':(v(-.02,.98,-.08),v(.17,.98,.04),v(.14,.99,.01),v(-.05,.02,1)),'arm_l':(v(.42,-.62,-.66),v(-.30,.80,.10),v(-.25,.9,.1),v(.75,.2,-.6)),'leg_l':(v(.20,.88,-.44),v(.04,-.14,-.99),v(.12,.96,-.22),v(0,.2,1)),'leg_r':(v(-.28,-.36,-.88),v(-.10,-.66,-.74),v(-.12,.72,-.68),v(0,.7,.7)),'fist_l':1.,'fist_r':1.,'wind':(-.1,.9,.25),'face':'EXPR_Focused'},
 'Palm_Strike':{'lean':(13,0),'pelvis':(4,0,36),'spine_01':(5,0,44),'spine_02':(6,0,54),'spine_03':(8,0,62),'neck_01':(6,0,32),'neck_02':(6,0,16),'head':(2,0,4),'clavicle_r':(0,0,88),'arm_r':(v(.06,.96,-.02),v(.03,.98,.10),v(.05,.30,.95),v(0,-.95,.30)),'arm_l':(v(.50,-.30,-.78),v(-.30,.86,.10),v(-.2,.7,.68),v(.2,-.6,.7)),'leg_l':(v(.26,.78,-.55),v(.04,-.16,-.98),v(.14,.96,-.22),v(0,.2,1)),'leg_r':(v(-.30,-.44,-.84),v(-.12,-.60,-.79),v(-.20,.76,-.60),v(0,.62,.78)),'fist_l':.12,'fist_r':.08,'wind':(-.1,.9,.2),'face':'EXPR_Focused'},
 'Elbow_Strike':{'lean':(14,0),'pelvis':(4,0,44),'spine_01':(4,0,56),'spine_02':(5,0,70),'spine_03':(6,0,82),'neck_01':(6,0,42),'neck_02':(7,0,18),'head':(4,0,4),'clavicle_r':(0,-8,104),'arm_r':(v(.06,.98,.16),v(.42,-.88,.10),v(.42,-.88,.1),v(-.1,.12,.98)),'arm_l':(v(.55,-.45,-.68),v(-.42,.72,.42),v(-.4,.7,.5),v(.5,.4,-.4)),'leg_l':(v(.24,.84,-.50),v(.06,-.20,-.98),v(.30,.92,-.22),v(0,.2,1)),'leg_r':(v(-.26,-.24,-.93),v(-.06,-.70,-.70),v(0,.62,-.78),v(0,.8,.6)),'fist_l':1.,'fist_r':1.,'wind':(.3,.8,.1),'face':'EXPR_Angry'},
 'Flying_Side_Kick':{'pelvis':(0,48,-70),'spine_01':(0,40,-66),'spine_02':(0,28,-60),'spine_03':(4,14,-54),'neck_01':(2,4,-26),'neck_02':(0,0,-14),'head':(0,-4,-6),'leg_l':(v(.12,.98,.14),v(.06,.99,.08),v(-.42,.62,.60),v(.10,.90,-.10),(0,.12,-1)),'leg_r':(v(-.72,.40,-.30),v(.62,-.02,-.62),v(-.30,.25,-.80),v(-.75,.0,.55)),'arm_l':(v(.50,.42,-.60),v(.05,.70,.55),v(0,.7,.6),v(.6,.4,-.4)),'arm_r':(v(-.75,-.50,.10),v(-.40,-.35,-.80),v(-.4,-.3,-.85),v(-.8,-.4,.3)),'fist_l':1.,'fist_r':1.,'air':.62,'wind':(-.15,1.6,.75),'face':'EXPR_Shout'},
 'Spinning_Kick':{'pelvis':(0,-34,64),'spine_01':(0,-22,54),'spine_02':(0,-12,42),'spine_03':(4,-4,28),'neck_01':(2,0,4),'head':(0,0,-6),'leg_r':(v(-.72,.62,.34),v(-.66,.72,.28),v(-.28,.55,.78),v(.70,-.40,.55),(.30,.10,-.95)),'leg_l':(v(.02,.12,-.99),v(.02,-.16,-.99),v(.55,.80,-.24),v(0,.2,1)),'arm_l':(v(.72,-.35,-.35),v(.30,.70,.35),v(.2,.7,.5),v(.6,-.2,.6)),'arm_r':(v(-.35,-.60,-.65),v(-.40,.10,-.90),v(-.4,.1,-.9),v(-.8,-.3,.2)),'fist_l':1.,'fist_r':1.,'wind':(.9,.6,.55),'face':'EXPR_Shout'},
 'High_Kick':{'pelvis':(-20,14,28),'spine_01':(-12,10,28),'spine_02':(-6,6,26),'spine_03':(2,2,24),'neck_01':(6,0,8),'head':(8,0,2),'leg_r':(v(-.10,.66,.75),v(-.02,.55,.84),v(.05,-.10,.99),v(0,-.95,-.1),(-1,0,.0)),'leg_l':(v(.05,.14,-.99),v(.03,-.20,-.98),v(.42,.87,-.24),v(0,.2,1)),'arm_l':(v(.55,.35,-.70),v(-.05,.78,.55),v(0,.7,.65),v(.6,.3,-.5)),'arm_r':(v(-.62,-.50,-.52),v(-.30,.25,-.90),v(-.3,.3,-.9),v(-.85,-.2,.2)),'fist_l':1.,'fist_r':1.,'wind':(.1,1.,.4),'face':'EXPR_Angry'},
 'Defensive_Parry':{'pelvis':(4,0,-24),'spine_02':(4,0,-14),'spine_03':(6,0,-6),'neck_01':(3,0,-4),'arm_l':(v(.40,.70,-.36),v(-.42,.25,.87),v(-.4,.2,.88),v(.62,.76,.1)),'arm_r':(v(-.30,.42,-.78),v(.62,.70,.12),v(.65,.65,.3),v(-.3,.3,.85)),'leg_l':(v(.24,.60,-.76),v(.04,-.34,-.94),v(.10,.96,-.22),v(0,.2,1)),'leg_r':(v(-.42,.20,-.88),v(-.14,-.62,-.77),v(-.62,.72,-.26),v(-.1,.2,1)),'fist_l':.12,'fist_r':.12,'wind':(-.3,.5,0),'face':'EXPR_Focused'},
 'Evasive_Slip':{'pelvis':(8,18,14),'spine_01':(12,28,16),'spine_02':(16,34,18),'spine_03':(20,36,18),'neck_01':(12,22,8),'neck_02':(6,12,4),'head':(0,8,0),'arm_l':(v(.35,.52,-.68),v(-.20,.55,.80),v(-.15,.5,.85),v(.6,.6,-.3)),'arm_r':(v(-.20,.40,-.85),v(.10,.55,.82),v(.1,.5,.85),v(-.7,.6,-.2)),'leg_l':(v(.62,.60,-.50),v(.10,-.34,-.93),v(.42,.88,-.22),v(0,.2,1)),'leg_r':(v(-.40,.36,-.84),v(-.30,-.46,-.83),v(-.30,.92,-.24),v(0,.2,1)),'fist_l':1.,'fist_r':1.,'wind':(-.8,.3,.1),'face':'EXPR_Focused'},
}
