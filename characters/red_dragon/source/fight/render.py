"""render.py k K : resumable share of the final frames"""
import bpy,sys,os
k,K=map(int,sys.argv[1:3]); bpy.ops.wm.open_mainfile(filepath=os.path.abspath('out/fight.blend')); s=bpy.context.scene; s.render.threads_mode='FIXED'; s.render.threads=1; s.cycles.samples=5; os.makedirs('out/fr',exist_ok=True); s.render.image_settings.file_format='PNG'
[setattr(o,'hide_render',True) for o in s.objects if o.name.startswith('FX_')]; N=s.frame_end; B=12
for f in [f for f in range(1,N+1) if ((f-1)//B)%K==k]:
    p=os.path.abspath(f'out/fr/{f:04d}.png')
    if os.path.exists(p): continue
    s.frame_set(f); s.render.filepath=p[:-4]+'_t.png'; bpy.ops.render.render(write_still=True); os.rename(p[:-4]+'_t.png',p)
