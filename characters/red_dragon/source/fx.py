"""Red Loong effects: chi flames, glowing markings, strike trails, spirit dragon. All separate from the base character."""
import bpy,numpy as np,cv2,math,os
from mathutils import Matrix,Vector
import geo,rig,paint
from geo import Part,loft,tube,catmull
from rig import N_
from paint import noise,tri,sst,mix,line
RED=np.array([.93,.02,.03]);HOT=np.array([1.,.30,.17])
def textures(out='tex'):
    N=512; X,Y=np.meshgrid((np.arange(N)+.5)/N,(np.arange(N)+.5)/N); fl=lambda f:f.reshape(X.shape); ac=np.abs(X-.5)*2
    sv=lambda n_,c,al:cv2.imwrite(f'{out}/T_FX_{n_}.png',(np.clip(np.dstack([c[...,::-1],al]),0,1)[::-1]*255).astype(np.uint8))
    ORG=np.array([1.,.62,.30])
    # flame lick : x across (.5 = core), y 0 knuckles .. 1 tip
    n=fl(noise(np.c_[X.ravel()*2.2,Y.ravel()*1.6],5,8,.9)); n2=fl(noise(np.c_[X.ravel()*7,Y.ravel()*2.0],6,8,.8)); e=1-ac+.22*n*sst(Y,.05,.5)-.45*Y**1.5+.10*n2; al=sst(e,.12,.62)*sst(Y,0,.10)*(1-sst(Y+.10*n2,.72,1.)); core=sst(e,.55,1.05)*(1-sst(Y,.15,.75))
    c=mix(np.tile(RED,(N,N,1)),HOT,sst(e,.35,.8)*(1-.6*Y)); c=mix(c,ORG,core); sv('Flame',c,al*(.50+.45*core))
    # strike trail : x across (1 = leading edge), y 0 oldest .. 1 now ; dry-brush streaks that break up with age
    st=.5+.5*fl(noise(np.c_[X.ravel()*9,Y.ravel()*.55],8,9,1.)); fine=.5+.5*fl(noise(np.c_[X.ravel()*26,Y.ravel()*1.3],9,9,1.)); k=.65*st+.35*fine; al=sst(k,1.05-1.05*Y**.7,1.25-1.0*Y**.7)*sst(X+.10*(fine-.5),.02,.18)*(1-sst(X+.05*(fine-.5),.93,.99))*Y**.6*(1-.7*sst(Y+.05*fine,.965,1.)); core=np.exp(-((X-.76)/.10)**2)*sst(Y,.25,.9)*(.55+.45*st)
    c=mix(np.tile(RED,(N,N,1)),HOT,np.clip(core*1.4,0,1)); c=mix(c,ORG,sst(core,.6,1.)); sv('Trail',c,np.clip(al*(.42+.55*core),0,1))
    # spirit dragon : u round the body (.5 = spine), v 0 tail .. .9 neck ; .9-1 = head paint (u<.62) and fin / mane blades (u>.66)
    W_,H_=512,4096; X,Y=np.meshgrid((np.arange(W_)+.5)/W_,(np.arange(H_)+.5)/H_); V=Y/.9; u=X*14; v=V*150; e=np.zeros(X.shape)
    for o in(0,1):
        uu=(u+.5*o)%1-.5; vv=(v+o*.5)%1; r=np.hypot(uu*1.05,vv-.05); e=np.maximum(e,np.exp(-((r-.52)/.075)**2)*sst(vv,.10,.34)*(1-.55*np.abs(uu)*2))
    br=fl(noise(np.c_[X.ravel()*5,V.ravel()*46],21,9,1.)); e*=sst(br,-.25,.75)*sst(np.abs(X-.5),.03,.10); wash=.5+.5*fl(noise(np.c_[X.ravel()*2.2,V.ravel()*13],22,9,1.)); belly=sst(np.abs(X-.5),.38,.42); bl=np.exp(-(((V*110)%1-.5)/.20)**2)*(.35+.65*wash); e=mix(e[...,None],bl[...,None]*.6,belly)[...,0]
    spine=np.exp(-((X-.5)/.030)**2); side=np.exp(-((np.abs(X-.5)-.24)/.10)**2); rag=.10*br; fade=sst(V+rag*.35,.03,.34); al=(.09+.13*wash+.42*e+.55*spine+.05*side)*fade; c=mix(np.tile(RED*np.array([.80,1,1]),(H_,W_,1)),HOT,np.clip(e*.60+spine*.9,0,1))
    hd=Y>.9; q=(Y-.9)/.1; nb=.5+.5*fl(noise(np.c_[X.ravel()*9,q.ravel()*2.4],23,9,1.)); ah=.30+.42*sst(nb,.45,.85); bx=np.clip((X-.68)/.28,0,1); bl=(1-sst(q,.15,1.))*(1-sst(np.abs(bx-.5)*2,.75,1.)*.4)*(.65+.35*nb); sh_=np.clip(q+.22*(nb-.5),0,1); ah=.34+.46*sst(sh_,.45,.80); al=np.where(hd,np.where(X>.65,.55*bl,ah),al*.85); ch=mix(np.tile(RED*np.array([.85,1,1]),(H_,W_,1)),HOT,np.where(X>.65,bl**2*.5,sst(sh_,.55,.98)))*np.where(hd&(X<=.65),.22+.78*sst(sh_,.18,.62),1.)[...,None]; c=np.where(hd[...,None],ch,c); sv('LoongScales',c,al)
    E=cv2.imread(f'{out}/T_Body_Emissive.png'); al=E[...,2].astype('f')/255; al=np.clip(al*.85+.30*cv2.GaussianBlur(al,(0,0),E.shape[0]/220),0,1); c=mix(np.tile(RED,(*al.shape,1)),HOT,sst(al,.8,1.)*.35); cv2.imwrite(f'{out}/T_FX_TattooGlow.png',(np.dstack([c[...,::-1],al])*255).astype(np.uint8))
def mat(name,tex,strength,R,alpha=1.,tdir='tex'):
    m=bpy.data.materials.new('M_FX_'+name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(os.path.abspath(f'{tdir}/T_FX_{tex}.png'),check_existing=True); t.location=(-700,200); L=nt.links; L.new(t.outputs[0],b.inputs['Emission Color']); L.new(t.outputs[1],b.inputs['Alpha']); b.inputs['Base Color'].default_value=(.05,.002,.002,1); b.inputs['Roughness'].default_value=1.; b.inputs['Specular IOR Level'].default_value=0
    b.inputs['Emission Strength'].default_value=strength; d=b.inputs['Emission Strength'].driver_add('default_value').driver; v=d.variables.new(); v.name='p'; v.targets[0].id=R; v.targets[0].data_path='["chi_power"]'; d.expression=f'p*{strength}'; m.surface_render_method='BLENDED'; m.use_backface_culling=False; return m
def obj(P,col,m):
    me=bpy.data.meshes.new('SM_'+P.name); me.from_pydata([tuple(x) for x in P.v],[],P.f); l=me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.array([t for q in P.uv for t in q],'f').ravel()); me.update(); me.shade_smooth(); me.materials.append(m); o=bpy.data.objects.new(P.name,me); col.objects.link(o); o.visible_shadow=False; return o
def unituv(P): # loft param uv 0..1 , v along
    n=[]; 
    for q in P.f:
        u=np.array([P.loc[i] for i in q]); 
        if u[:,0].max()-u[:,0].min()>.5: u[u[:,0]<.5,0]+=1
        n.append([tuple(x) for x in u])
    P.uv=n; return P
def fists(PS,O,R,col,m):
    """a crown of flame licks that starts at the knuckles, hugs the back of the fist and streams off behind the forearm"""
    o=[]
    for s in 'lr':
        rng=np.random.RandomState(4); M=PS.rest['hand_'+s]; ax=M[:3,1]; c=M[:3,3]+ax*.060; e1=M[:3,0];e2=M[:3,2]; sh=[]
        for k in range(11):
            big=k<6; a=(k/6 if big else (k-6)/5+.1)*2*np.pi+rng.uniform(-.2,.2); L=rng.uniform(.34,.50) if big else rng.uniform(.16,.26); r0=.050 if big else .058; w=rng.uniform(.060,.078) if big else rng.uniform(.030,.042); tw=rng.choice([-1,1])*rng.uniform(.5,1.1); ph=rng.uniform(0,6.28); G=[]
            for t in np.linspace(0,1,15):
                b=a+tw*t; rd=np.cos(b)*e1+np.sin(b)*e2*.9; tg=-np.sin(b)*e1+np.cos(b)*e2; r=r0*np.interp(t,[0,.12,.35,.7,1],[.45,1.02,1.18,1.55,2.2])+.010*np.sin(7*t+ph)*t; z=.052*(1-t*3) if t<.12 else .033-(t-.12)*L/.88; x=w*.5*np.interp(t,[0,.12,.35,.7,1],[.55,1.,1.05,.62,.10]); p=c+ax*z+rd*r; G.append([p+tg*x*q-rd*.010*q*q for q in(-1,-.5,0,.5,1)])
            sh.append(unituv(loft(np.array(G),closed_u=False,name='s')))
        P=geo.join('FX_ChiFist_'+s.upper(),sh,'fx'); P.W=None; x=obj(P,col,m); g=x.vertex_groups.new(name='hand_'+s); g.add(list(range(len(P.v))),1.,'REPLACE'); x.parent=R; x.modifiers.new('Armature','ARMATURE').object=R; o.append(x)
    return o
def tattoo(O,R,col,m):
    b=O['Body']; n=geo.normals(b.v,b.f); k=[i for i,q in enumerate(b.f) if b.zone[i]==1 and b.v[q,0].min()>.12 and b.v[q,2].min()>1.0]; f=[b.f[i] for i in k]; ids=np.unique(np.concatenate(f)); mp=-np.ones(len(b.v),int); mp[ids]=np.arange(len(ids))
    P=Part('FX_TattooGlow',b.v[ids]+n[ids]*.0011,[list(mp[q]) for q in f],b.W[ids],'fx',[b.uv[i] for i in k]); x=obj(P,col,m); rig.bind(R,x,P.W); return x
def trail(PS,A,B,bone,off,wd,name,col,m,n=36,t0=0.,arc=0.):
    """ribbon swept by a bone between two poses (quaternion-interpolated, so it follows the true strike arc)"""
    QA,LA=PS.solve(PS.grounded(A));QB,LB=PS.solve(PS.grounded(B)); G=[]
    for t in np.linspace(t0,1,n):
        M={}
        for b in PS.order:
            p=PS.par[b]; base=M[p]@np.linalg.inv(PS.rest[p])@PS.rest[b] if p else PS.rest[b].copy(); T=np.eye(4); T[:3,:3]=np.array(QA[b].slerp(QB[b],t).to_matrix()); T[:3,3]=(1-t)*np.array(LA[b])+t*np.array(LB[b]); M[b]=base@T
        X=M[bone]; c=X[:3,3]+X[:3,:3]@np.array(off); w=X[:3,:3]@np.array(wd); g=.35+.65*t; G.append([c+w*x*g+np.array([0,0,0]) for x in np.linspace(-1,1,5)])
    P=unituv(loft(np.array(G),closed_u=False,name=name)); return obj(P,col,m)
# ------------------------------------------------------------------ spirit dragon
NB=48; LEN=10.4; HS=1.5
def dragon_mesh():
    parts=[]; S=20; an=np.arange(S)/S*2*np.pi; y=np.linspace(0,LEN,150) # tail y=0 -> neck y=LEN , dorsal +z
    rad=lambda t:np.interp(t,[0,.05,.2,.45,.7,.88,.95,1],[.004,.016,.052,.108,.138,.114,.092,.100])
    G=np.array([[ (np.sin(a)*rad(q/LEN),q,-np.cos(a)*rad(q/LEN)*1.05) for a in an] for q in y]); P=loft(G,name='body'); P.uv=[[((P.loc[i,0]+(1 if P.loc[q[1],0]<P.loc[q[0],0]-.5 and P.loc[i,0]<.5 else 0)),G.reshape(-1,3)[i,1]/LEN*.9) for i in q] for q in P.f]; P.zone[:]=0; parts.append(P)
    blade=lambda b,t,w,nrm,k=5:_blade(b,t,w,nrm,k)
    for i,t in enumerate(np.linspace(.14,.975,92)): # dorsal flame fins
        r=rad(t); q=t*LEN; h=(.020+.55*r)*(1+.45*np.sin(i*2.4)*np.sin(i*.7)+.15*(i%2)); parts.append(_blade(np.array([0,q+.02,r*.9]),np.array([0,q-.085-h*1.0,r*1.03+h]),.034+.25*r,(1,0,0)))
    for a in []: parts.append(_blade(np.array([0,.06,0]),np.array([.13*np.cos(a)*.55,-.30-.06*np.sin(2*a),.13*np.sin(a)]),.055,(np.sin(a),0,-np.cos(a)))) # tail tuft
    NPB=len(parts)
    # head : skull + open jaws
    H=np.array([0,LEN,0]); sec=[(-.05,.068,.072,0),(.02,.092,.090,.008),(.09,.094,.078,.022),(.16,.070,.056,.022),(.23,.054,.042,.014),(.30,.058,.044,.012),(.345,.046,.036,.012),(.365,.014,.014,.010)]; sec=catmull(np.array(sec),18)
    parts.append(loft(np.array([[H+[np.sin(a)*w,d,z-np.cos(a)*h*(1. if np.cos(a)<0 else .55)] for a in an] for d,w,h,z in sec]),name='skull',cap=False))
    js=catmull(np.array([(.03,.066,.030,-.050),(.12,.056,.026,-.088),(.20,.042,.022,-.125),(.27,.036,.020,-.150),(.30,.012,.010,-.156)]),12); J=loft(np.array([[H+[np.sin(a)*w,d,z-np.cos(a)*h] for a in an] for d,w,h,z in js]),name='jaw'); J.zone[:]=1; parts.append(J)
    for sg in(1,-1):
        parts.append(tube(catmull([H+[sg*.050,.02,.075],H+[sg*.095,-.10,.165],H+[sg*.105,-.26,.215],H+[sg*.150,-.40,.300]],14),np.linspace(.019,.003,14),seg=7,name='horn')); parts.append(tube(catmull([H+[sg*.100,-.17,.190],H+[sg*.165,-.23,.200],H+[sg*.215,-.32,.250]],7),np.linspace(.011,.002,7),seg=6,name='tine'))
        parts.append(tube(catmull([H+[sg*.040,.325,.012],H+[sg*.16,.40,.08],H+[sg*.30,.22,.00],H+[sg*.34,-.06,.12],H+[sg*.50,-.36,.00],H+[sg*.54,-.66,.16]],26),np.linspace(.0085,.0015,26),seg=6,name='whisker')); parts.append(tube(catmull([H+[sg*.030,.27,-.160],H+[sg*.07,.22,-.24],H+[sg*.09,.08,-.29],H+[sg*.14,-.05,-.27]],14),np.linspace(.006,.001,14),seg=5,name='barbel'))
        th=np.linspace(0,np.pi,7); E=H+[sg*.066,.118,.052]; e=loft(np.array([[E+.0155*np.array([.8*np.sin(t)*np.cos(a),1.55*np.sin(t)*np.sin(a),.42*np.cos(t)+.45*np.sin(t)*np.sin(a)*-.5]) for a in np.arange(10)/10*2*np.pi] for t in th]),name='eye'); e.zone[:]=2; parts.append(e); parts.append(_blade(H+[sg*.045,.170,.060],H+[sg*.115,-.02,.135],.040,(sg*.3,0,1.))) # brow
        for d,k,l in((.33,.030,.050),(.285,.040,.034),(.24,.036,.026),(.195,.042,.024)): t=tube([H+[sg*k,d,-.008],H+[sg*k,d+.004,-.008-l*.6],H+[sg*k*.95,d-.006,-.012-l]],[.0085,.006,.0008],seg=5,name='fang'); t.zone[:]=2; parts.append(t)
        for d,k,z in((.26,.026,-.135),(.20,.032,-.108)): t=tube([H+[sg*k,d,z],H+[sg*k,d,z+.022],H+[sg*k,d-.004,z+.040]],[.007,.005,.0008],seg=5,name='fang2'); t.zone[:]=3; parts.append(t)
    for i in range(26): a=np.radians(-135+270*i/25); r=.082; parts.append(_blade(H+[np.sin(a)*r,-.02-.03*(i%2),np.cos(a)*r],H+[np.sin(a)*(.20+.07*(i%3)),-.30-.13*(i%2)-.05*(i%5),np.cos(a)*(.18+.07*((i+1)%3))],.052,(np.cos(a),0,-np.sin(a)))) # mane
    for i in range(5): t=_blade(H+[(i-2)*.016,.22+.01*abs(i-2)*-1,-.150],H+[(i-2)*.035,.13,-.265+.02*abs(i-2)],.026,(0,1,0)); t.zone[:]=1; parts.append(t) # beard
    for p in parts[NPB:]: p.v=H+(p.v-H)*HS
    # four clawed legs
    for t,z0 in((.80,1.35),(.40,1.2)):
        for sg in(1,-1):
            r=rad(t); b=np.array([sg*r*.8,t*LEN,-r*.35]); el=b+np.array([sg*.13,-.10,-.10])*z0; wr=el+np.array([sg*.05,.14,-.12])*z0; pa=wr+np.array([sg*.01,.05,-.02])*z0; q=catmull([b-[sg*.03,0,0],b+(el-b)*.5+[0,-.01,.02],el,wr,pa],13); parts.append(tube(q,np.interp(np.linspace(0,1,13),[0,.3,.5,.8,1],[.050,.040,.027,.020,.028])*z0,seg=9,name='leg')); parts.append(_blade(el,el+[sg*.05,-.17,.05],.05,(1,0,.3)))
            for k in range(-1,3):
                d=np.array([sg*.02+k*.035-.017,.075 if k<2 else -.03,-.012]); f=pa+d; parts.append(tube([pa,f,f+d*.35+[0,.012,-.012],f+d*.55+[0,.022,-.046]],[.016*z0,.013*z0,.010*z0,.001],seg=6,name='claw'))
    for p in parts:
        if p.name=='blade': unituv(p); p.uv=[[(.68+.28*(u%1.0001),.905+.09*v) for u,v in q] for q in p.uv]
        elif p.name!='body': nn=geo.normals(p.v,p.f); cv=nn@np.array([.0,.45,.89]); sh_=np.clip(.46+.50*cv+.10*np.abs(nn[:,0]),0,1); p.uv=[[(.02+.58*np.clip((p.v[i,1]%1.5)/1.5*.8+p.v[i,0]*.3,0,1),.905+.09*sh_[i]) for i in q] for q in p.f]
        p.W=np.zeros((len(p.v),1))
    for p in parts: p.tag=1 if p.name=='jaw' or (p.zone==1).all() or (p.zone==3).all() else 0
    P=geo.join('FX_RedLoong',parts,'fx'); P.tagfin=np.concatenate([np.full(len(p.v),int(1<=i<93)) for i,p in enumerate(parts)]); P.jaw=np.concatenate([np.full(len(p.v),p.tag) for p in parts]); return P
def _blade(b,t,w,nrm,k=5):
    b=np.array(b,float);t=np.array(t,float); d=t-b; sd=np.cross(d,np.asarray(nrm,float)); sd/=np.linalg.norm(sd)+1e-9; up=np.cross(sd,d); up/=np.linalg.norm(up)+1e-9; G=[]
    for s in np.linspace(0,1,k+1): c=b+d*s+sd*np.linalg.norm(d)*.16*np.sin(s*np.pi); x=w*.5*np.interp(s,[0,.3,.7,1],[.8,1,.55,.02]); G.append([c-sd*x,c+up*x*.22,c+sd*x,c-up*x*.22])
    return loft(np.array(G),name='blade')
def loong_path(u,ph=0.):
    """u 0 tail .. 1 neck: rises from behind his feet, coils once around him, head breaks forward over the left shoulder"""
    u=np.asarray(u,float); K=np.array([(-1.05,-.80,.10),(.40,-1.10,.24),(1.35,-.15,.48),(.75,.95,.80),(-.75,1.05,1.05),(-1.42,.55,1.55),(-.85,.55,2.12),(.15,.70,2.12),(.95,.32,2.28),(1.08,-.38,2.12),(.86,-.92,1.98)]); d=catmull(K,400); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(d,axis=0),axis=1))]; s=u*L[-1]; p=np.stack([np.interp(s,L,d[:,i]) for i in range(3)],-1); w=.055*np.sin(u*5*2*np.pi-ph)*np.clip((1-u)*5,0,1)*np.clip(u*6,0,1); p[...,2]+=w; p[...,0]+=.6*w*np.cos(u*7); return p,L[-1]
def dragon(R,col,m,meye,frames=48):
    P=dragon_mesh(); A=bpy.data.armatures.new('SKEL_RedLoong'); D=bpy.data.objects.new('RIG_RedLoong',A); col.objects.link(D); bpy.context.view_layer.objects.active=D; bpy.ops.object.mode_set(mode='EDIT'); seg=LEN/NB; pr=None
    rt=A.edit_bones.new('loong_root'); rt.head=(0,0,0); rt.tail=(0,.2,0); rt.use_deform=False
    for i in range(NB): b=A.edit_bones.new(f'loong_{i+1:02d}'); b.head=(0,i*seg,0); b.tail=(0,(i+1)*seg,0); b.align_roll((0,0,1)); b.parent=pr or rt; pr=b
    h=A.edit_bones.new('loong_head'); h.head=(0,LEN,0);h.tail=(0,LEN+.45,0);h.align_roll((0,0,1));h.parent=pr; j=A.edit_bones.new('loong_jaw'); j.head=(0,LEN+.045,-.045);j.tail=(0,LEN+.37,-.2);j.align_roll((0,0,1));j.parent=h; bpy.ops.object.mode_set(mode='OBJECT')
    o=obj(P,col,m); o.data.materials.append(meye); o.data.polygons.foreach_set('material_index',[int(z>=2) for z in P.zone]); y=P.v[:,1]; g=[o.vertex_groups.new(name=f'loong_{i+1:02d}') for i in range(NB)]; gh=o.vertex_groups.new(name='loong_head'); gj=o.vertex_groups.new(name='loong_jaw')
    for v in range(len(y)):
        if P.jaw[v]: gj.add([v],1.,'REPLACE'); continue
        t=y[v]/seg-.5; k=np.clip((y[v]-(LEN-.06))/.05,0,1) if abs(P.v[v,0])<.5 else 1.
        if (y[v]>LEN-1.35 and abs(P.v[v,0])>.150) or (y[v]>LEN-1.0 and P.v[v,2]>.19 and P.tagfin[v]==0): k=1.
        i=int(np.clip(np.floor(t),0,NB-1)); f=np.clip(t-i,0,1); i2=min(i+1,NB-1)
        for q,w in((g[i],(1-f)*(1-k)),(g[i2],f*(1-k)),(gh,k)):
            if w>.004: q.add([v],float(w),'ADD')
    o.parent=D; o.modifiers.new('Armature','ARMATURE').object=D; D.parent=R; c=D.constraints.new('COPY_LOCATION'); c.name='Follow Marcus'; c.target=R; c.subtarget='root'; c.use_offset=True; c.influence=0.
    act=bpy.data.actions.new('Loong_Coil'); D.animation_data_create().action=act
    for b in D.pose.bones: b.rotation_mode='QUATERNION'
    rest={b.name:np.array(b.matrix_local) for b in A.bones}
    for fr in range(0,frames+1,4):
        q,Lp=loong_path(np.linspace(0,1,NB+2),2*np.pi*fr/frames); M=None; prev=None
        for i in range(NB+1):
            n=f'loong_{i+1:02d}' if i<NB else 'loong_head'; yv=N_(q[min(i+1,NB+1)]-q[min(i,NB)]) if i<NB else N_(np.array([.10,-.93,-.30])); ax=np.array([0,0,1.])*1.0+N_((q[min(i,NB)]-[0,0,q[min(i,NB)][2]]))*.0; 
            zv=ax-(ax@yv)*yv; zv=N_(zv); zv=N_(zv if prev is None else .55*zv+.45*(prev-(prev@yv)*yv)); prev=zv; X=np.eye(4); X[:3,:3]=np.stack([np.cross(yv,zv),yv,zv],1); X[:3,3]=q[0] if M is None else M[:3,3]+M[:3,1]*seg
            base=rest[n] if M is None else M@np.linalg.inv(rest[pn])@rest[n]; T=np.linalg.inv(base)@X; pb=D.pose.bones[n]; pb.rotation_quaternion=Matrix(T[:3,:3].tolist()).to_quaternion(); pb.keyframe_insert('rotation_quaternion',frame=fr)
            if i==0: pb.location=Vector(T[:3,3]); pb.keyframe_insert('location',frame=fr)
            M=X;pn=n
        jb=D.pose.bones['loong_jaw']; jb.rotation_quaternion=Matrix.Rotation(math.radians(-10-7*math.sin(2*np.pi*fr/frames)),3,'X').to_quaternion(); jb.keyframe_insert('rotation_quaternion',frame=fr)
    print('loong tris',sum(len(q)-2 for q in P.f),'path',round(Lp,2)); return D,o
def build(O,PS,R,tdir='tex'):
    col=bpy.data.collections.new('FX_RedLoong'); bpy.context.scene.collection.children.link(col)
    mf=mat('ChiFlame','Flame',2.2,R,tdir=tdir);mt=mat('TattooGlow','TattooGlow',1.5,R,tdir=tdir);mr=mat('StrikeTrail','Trail',2.0,R,tdir=tdir);md=mat('RedLoong','LoongScales',1.5,R,tdir=tdir)
    me=bpy.data.materials.new('M_FX_LoongEye'); me.use_nodes=True; b=me.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value=(1,.55,.22,1); b.inputs['Emission Strength'].default_value=2.2; b.inputs['Base Color'].default_value=(1,.5,.2,1)
    F={'fists':fists(PS,O,R,col,mf),'tattoo':[tattoo(O,R,col,mt)]}
    P=rig.POSES; wind=dict(P['Combat_Stance']); F['trail_punch']=[trail(PS,dict(P['Combat_Stance'],loc=(0,.25,0)),P['Straight_Punch'],'hand_r',(0,.05,0),(.075,0,0),'FX_Trail_StraightPunch',col,mr)]
    F['trail_kick']=[trail(PS,dict(P['Combat_Stance']),P['High_Kick'],'foot_r',(0,.05,0),(.115,0,0),'FX_Trail_HighKick',col,mr)]; F['trail_spin']=[trail(PS,dict(P['Combat_Stance']),P['Spinning_Kick'],'foot_r',(0,.05,0),(0,0,.10),'FX_Trail_SpinningKick',col,mr)]
    D,o=dragon(R,col,md,me); F['dragon']=[o]; F['rig']=D; return F
