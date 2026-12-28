"""assemble the scene : set + cast + baked fight + cameras -> out/fight.blend"""
import sys; sys.path.insert(0,'src'); import cast,stair,shots,stage,pickle,math,bpy,numpy as np,time
import retarget as r
from mathutils import Matrix,Vector
from scipy.ndimage import gaussian_filter1d as gf
def main(out):
    t0=time.time(); G=pickle.load(open('out/staged.pkl','rb')); T=stage.T; Rg=dict(zip('MAB',cast.load())); s=bpy.context.scene
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    for o in list(bpy.data.objects):
        if o.type in('LIGHT','CAMERA') or o.name.startswith('Ground'): bpy.data.objects.remove(o)
    S=stair.build(); bpy.data.objects['Marcus_Mask'].hide_render=True; bpy.data.objects['Marcus_Mask'].hide_viewport=True; N=sum(x['n'] for x in shots.SH); st=[]; f0=1; rng=np.random.default_rng(3)
    for x in shots.SH: st.append(f0); f0+=x['n']
    [bpy.data.objects['Marcus_Beard'].driver_remove(p) for p in('hide_viewport','hide_render')]
    for k,R in Rg.items():
        T.R=T.ps.R=R
        parts=[]; sa=[]; vis=[]; hold=None
        for x in shots.SH:
            c=G[x['id']].get(k); vis+= [c is not None]*x['n']
            if c is None:
                src=hold or next(G[y['id']][k] for y in shots.SH if k in G[y['id']]); c=r.cut(src,0,1); c=dict(W={b:np.repeat(w[:1],x['n'],0) for b,w in c['W'].items()},loc=np.repeat(c['loc'][:1],x['n'],0),root=np.repeat(c['root'][:1],x['n'],0),fist=np.repeat(c['fist'][:1],x['n']))
            else: hold=c
            parts.append(c); sa+=r.sash(T,r.ms(T,c),False) if k=='M' and vis[-1] else [{}]*x['n']
        c=dict(W={b:np.concatenate([p['W'][b] for p in parts]) for b in parts[0]['W']},loc=np.concatenate([p['loc'] for p in parts]),root=np.concatenate([p['root'] for p in parts]),fist=np.concatenate([p['fist'] for p in parts]),con={d:np.zeros(N,bool) for d in('_l','_r')},hits=[],sash=sa); T.R=T.ps.R=R; R.location=(0,0,0); R.rotation_euler=(0,0,0)
        if k!='M':
            for b in T.ps.order:
                if b.startswith('sash'): R.pose.bones[b].matrix_basis.identity()
        try: r.bake(T,'FIGHT_'+dict(M='Marcus',A='Rival_A',B='Rival_B')[k],c,'CMU/ACCAD')
        except Exception as e: print('bake tail',repr(e)[:200])
        a=R.animation_data.action; a['source']='Motion data: ACCAD, The Ohio State University (CC BY 3.0), edited; grapples, sweep and contacts hand-made'; ends={float(q+x['n']-1) for q,x in zip(st,shots.SH)}
        for fc in a.layers[0].strips[0].channelbag(R.animation_data.action_slot).fcurves:
            for p in fc.keyframe_points:
                if p.co.x in ends: p.interpolation='CONSTANT'
        for o in bpy.data.objects:
            if o.type=='MESH' and (o.parent is R or any(m.type=='ARMATURE' and m.object is R for m in o.modifiers) or k=='M' and o.name.startswith('Marcus_')) and 'Mask' not in o.name and not o.name.startswith('FX_'):
                for q,x in zip(st,shots.SH): o.hide_render=o.hide_viewport=k not in G[x['id']]; o.keyframe_insert('hide_render',frame=q); o.keyframe_insert('hide_viewport',frame=q)
        if k=='M':
            for o in bpy.data.objects:
                if o.type=='MESH' and o.name.startswith('Marcus_') and o.data.shape_keys:
                    for kb in o.data.shape_keys.key_blocks:
                        if kb.name.startswith('EXPR_'):
                            for q,x in zip(st,shots.SH): kb.value=float(kb.name==x.get('M',{}).get('face','EXPR_Focused')); kb.keyframe_insert('value',frame=q); kb.keyframe_insert('value',frame=q+x['n']-1)
    cams=bpy.data.collections.new('CAMERAS'); s.collection.children.link(cams)
    for q,x in zip(st,shots.SH):
        X=G[x['id']]; MM={k:r.ms(T,c) for k,c in X.items()}; n=x['n']; K=x['cam']['k']; kf=np.array([k[0] for k in K],float); e=np.arange(n)
        def ev(t):
            if not isinstance(t,str): return np.tile(np.array(t,float),(n,1))
            z=0.
            for sg in '+-':
                if sg in t: t,v=t.split(sg); z=float(sg+v)
            if ':' in t: a,b=t.split(':'); p=stage.pt(MM[a],b)
            else: p=np.mean([stage.pt(MM[a],'spine_02') for a in t],0)
            return gf(p,5,axis=0,mode='nearest')+[0,0,z]
        L=np.stack([np.interp(e,kf,[k[1][i] for k in K]) for i in range(3)],1); mid=np.interp; W=np.stack([np.interp(e,kf,np.eye(len(K))[i]) for i in range(len(K))],1); W=W*W*(3-2*W); W/=W.sum(1,keepdims=True); L=sum(W[:,i:i+1]*np.array(K[i][1]) for i in range(len(K))); tg=sum(W[:,i:i+1]*ev(K[i][2]) for i in range(len(K))); mm=sum(W[:,i]*K[i][3] for i in range(len(K))); ro=sum(W[:,i]*K[i][4] for i in range(len(K)))
        sh=x['cam']['sh']; nz=lambda sg,am:gf(rng.normal(size=(n+40,3)),sg,axis=0)[20:20+n]*am*np.sqrt(sg)*1.9; L=L+nz(7,.012*sh); tg=tg+nz(4,.013*sh); ro=ro+nz(6,.8*sh)[:,0]
        for f in [h[2] for h in x.get('hits',[])]+x.get('imp',[]):
            d=e-f; w=np.where(d>=0,np.exp(-d/2.6)*np.cos(d*1.9),0); v=rng.normal(size=3); v/=np.linalg.norm(v); tg=tg+w[:,None]*v*.045*max(sh,.6); ro=ro+w*v[0]*1.6
        L[:,1]=np.clip(L[:,1],-1.84,1.8) if L[:,2].max()<3.1 else L[:,1]
        cd=bpy.data.cameras.new('CAM_'+x['id']); co=bpy.data.objects.new('CAM_'+x['id'],cd); cams.objects.link(co); cd.clip_start=.04; cd.sensor_width=36; co.rotation_mode='QUATERNION'; pq=None
        for i in range(n):
            R3=(Vector(tg[i])-Vector(L[i])).to_track_quat('-Z','Y') if x['id'][:2]!='23' else Matrix.Identity(3).to_quaternion(); R3=R3@Matrix.Rotation(math.radians(ro[i]),3,'Z').to_quaternion()
            if pq and pq.dot(R3)<0: R3.negate()
            pq=R3.copy(); co.location=L[i]; co.rotation_quaternion=R3; cd.lens=mm[i]; co.keyframe_insert('location',frame=q+i); co.keyframe_insert('rotation_quaternion',frame=q+i); cd.keyframe_insert('lens',frame=q+i)
        m=s.timeline_markers.new(x['id'],frame=q); m.camera=co
        for o in S.G['ceil']: o.hide_render=x['id'][:2]=='23'; o.keyframe_insert('hide_render',frame=q)
    for o in list(s.objects):
        if o.name.startswith('FX_'): bpy.data.objects.remove(o)
    s.camera=s.timeline_markers[0].camera; s.frame_start,s.frame_end=1,N; s.render.fps=30; s.render.engine='CYCLES'; c=s.cycles; c.use_denoising=True; c.samples=16; c.max_bounces=2; c.diffuse_bounces=1; c.glossy_bounces=1; c.use_fast_gi=True; c.fast_gi_method='REPLACE'; c.ao_bounces_render=1; s.world.light_settings.distance=1.2; s.view_settings.view_transform='Standard'; s.render.use_persistent_data=True; s.render.use_motion_blur=True; s.render.motion_blur_shutter=.45; s.render.motion_blur_position='START'; s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=1280,720,100
    bpy.ops.wm.save_as_mainfile(filepath=out,compress=False); print('built',N,round(time.time()-t0))
import os
if __name__=='__main__': main(os.path.abspath('out/fight.blend'))
