import sys; sys.path.insert(0,'src'); import stage,shots,pickle,multiprocessing as mp,traceback
def f(s):
    try: return s['id'],stage.stage(s)
    except BaseException as e: return s['id'],(None,['ERR '+' '.join(traceback.format_exc()[-260:].split())])
if __name__=='__main__':
    L=[s for s in shots.SH if len(sys.argv)<2 or s['id'][:2] in sys.argv[1:]]
    with mp.get_context('fork').Pool(4) as p: R=dict(p.map(f,L,1))
    try: old=pickle.load(open('out/staged.pkl','rb')) if len(sys.argv)>1 else {}
    except Exception: old={}
    for k,(X,l) in R.items(): print(k,'|',' ; '.join(l)); old[k]=X
    pickle.dump(old,open('out/staged.pkl','wb')); print('frames',sum(s['n'] for s in shots.SH))
