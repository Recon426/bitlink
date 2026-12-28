import sys; sys.path.insert(0,'src'); import retarget as r,pickle,multiprocessing as mp,bpy
if __name__=='__main__':
    bpy.ops.wm.open_mainfile(filepath='../blend/Marcus_RedDragon.blend'); R=bpy.data.objects['RIG_Marcus']; R.animation_data.action=None; S=r.Src('../accad/bvh'); T=r.Target(R)
    def j(n): c,_=r.make(S,T,n); return n,c
    L=[c[0] for c in r.CLIPS if 'Form' not in c[0] and 'Victory' not in c[0]]+list(r.COMBOS)+list(r.REACT)+list(r.GROUND)
    with mp.get_context('fork').Pool(4) as p: C=dict(p.map(j,L,1))
    T.R=None; T.ps.R=None; pickle.dump((C,T),open('out/clips.pkl','wb')); print(len(C))
