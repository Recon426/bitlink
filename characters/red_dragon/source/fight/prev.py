"""quick contact sheet : prev.py k K perShot shots..."""
import bpy,sys,os,cv2,numpy as np; sys.path.insert(0,'src'); import shots
k,K,m=map(int,sys.argv[1:4]); w=sys.argv[4:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath('out/fight.blend')); s=bpy.context.scene; s.render.threads_mode='FIXED'; s.render.threads=1; s.render.resolution_x,s.render.resolution_y=400,225; s.cycles.samples=5; s.render.use_motion_blur=False; q=1; J=[]
os.makedirs('out/pv',exist_ok=True)
for x in shots.SH:
    if not w or x['id'][:2] in w:
        ev=sorted({h[2] for h in x.get('hits',[])}|set(x.get('imp',[]))); fs=sorted(set(ev)); 
        g=[int(v) for v in np.linspace(1,x['n']-2,m)]
        for h in fs: j=min(range(m),key=lambda i:abs(g[i]-h)); g[j]=h
        J+=[(x['id'],i,q+f,f) for i,f in enumerate(sorted(g))]
    q+=x['n']
for id_,i,f,l in J[k::K]:
    s.frame_set(f); p=os.path.abspath(f'out/pv/{id_}_{i}.png'); s.render.filepath=p; bpy.ops.render.render(write_still=True); im=cv2.imread(p); cv2.putText(im,f'{id_[:2]} f{l}',(6,18),0,.5,(60,255,255),1); cv2.imwrite(p,im)
