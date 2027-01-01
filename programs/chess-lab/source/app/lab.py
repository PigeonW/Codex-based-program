import chess as c, sunfish, random, time, json, pathlib, numpy as np
S=range(64)
P=[0,1,3,3.2,5,9,0]
T=[[0]*64]+[[sunfish.pst[k][91-10*(s//8)+s%8] for s in S] for k in "PNBRQK"]
def delta(b,m):
    """Sunfish static piece-square change, in centipawns."""
    a,z=m.from_square,m.to_square
    p=b.piece_type_at(a)
    i=0 if b.turn else 63
    v=T[m.promotion or p][z^i]-T[p][a^i]+T[b.piece_type_at(z) or 0][z^i^63]
    if b.is_en_passant(m): v+=T[1][(z^8)^i^63]
    if b.is_castling(m):
        r=a+3 if z>a else a-4
        v+=T[4][((a+z)//2)^i]-T[4][r^i]
    return v

from reach import influence
DEPTH=2
center=np.array([1/(1+abs(s%8-3.5)+abs(s//8-3.5)) for s in S])
def field(b):
    h,direct,_=influence(b,DEPTH)
    value=np.zeros(64)
    for s in c.scan_forward(b.occupied):
        value[s]=(1 if b.color_at(s) else -1)*(P[b.piece_type_at(s)] or 12)
    return h,value,direct

def features(b):
    # Evaluate from the perspective of the side that just moved.
    h,v,direct=field(b)
    protect,attack=direct[int(not b.turn)],direct[int(b.turn)]
    us,them=h[int(not b.turn)],h[int(b.turn)]
    v=v*(1-2*int(b.turn))
    own=np.maximum(v,0)
    foe=np.maximum(-v,0)
    risk=own*(attack>=1)*(1-.55*(protect>=1))
    return [v.sum(),(us-them).sum(),(us-them)@center,
            np.minimum(us,1).sum()-np.minimum(them,1).sum(),
            risk.sum(),risk.max(),foe@(protect>=1),own@us,
            them[v==12][0],us[v==-12][0],int(b.is_check())]


W=np.array([1,.01,.05,.01,0,0,.02,0,-.1,.1,.05])
def options(b,model=True,teacher=False):
    moves=list(b.legal_moves)
    x=[]; base=[]; y=[]; end=[]
    for m in moves:
        d=delta(b,m)
        b.push(m)
        replies=list(b.legal_moves) if teacher else None
        has=bool(replies) if teacher else any(b.generate_legal_moves())
        end.append(10000 if not has and b.is_check() else -10000 if not has or b.is_insufficient_material() else 0)
        if model: x.append(features(b))
        if teacher: y.append((d-max((delta(b,r) for r in replies),default=0))/100)
        base.append(d/100)
        b.pop()
    if -10000 in end:
        before=sum((1 if b.color_at(s)==b.turn else -1)*T[b.piece_type_at(s)][s if b.color_at(s) else 63-s] for s in c.scan_forward(b.occupied))/100
        base=np.array(base)+before
        y=np.array(y)+before
    return moves,np.array(x),np.array(base),np.array(y),np.array(end)

def scores(o,w):
    _,x,d,y,e=o
    v=d if w is None else y if isinstance(w,str) else x@w
    # Prefer mate. Draw is valued as zero net material advantage.
    return np.where(e>0,e,np.where(e<0,0,v))

def sample(seed,n):
    rng=random.Random(seed)
    for g in range(1,n+1):
        b=c.Board()
        for ply in range(48):
            if b.is_game_over(): break
            if ply%6==g%6 and ply>=6:
                o=options(b,True,True)
                if not o[-1].any(): yield g,b.fen(),o
            moves=list(b.legal_moves)
            m=rng.choice(moves) if ply<6 or rng.random()<.32 else max(moves,key=lambda m:delta(b,m)+rng.gauss(0,45))
            b.push(m)


def fit(data):
    x=np.vstack([a-a.mean(0) for _,_,(_,a,_,_,_) in data])
    y=np.concatenate([v-v.mean() for _,_,(_,_,_,v,_) in data])
    return np.linalg.solve(x.T@x+10*np.eye(len(W)),x.T@y+10*W)

def test(data,w):
    loss=[]
    for _,_,o in data:
        y=o[3]
        loss.append(y.max()-y[scores(o,w).argmax()])
    return np.round([np.mean(loss),100*np.mean(np.array(loss)>=2),100*np.mean(np.array(loss)<.001)],3).tolist()

def duel(w,seed,color,strong=False):
    b=c.Board()
    rng=random.Random(seed)
    for _ in range(6): b.push(rng.choice(list(b.legal_moves)))
    log=[]; costs=[[],[]]
    while not b.is_game_over() and not b.is_repetition(3) and b.ply()<100:
        i=int(b.turn==color)
        t=time.perf_counter_ns()
        o=options(b,bool(i),strong and not i)
        m=o[0][scores(o,w if i else ("teacher" if strong else None)).argmax()]
        costs[i].append((time.perf_counter_ns()-t)/1e6)
        b.push(m)
    result=b.outcome()
    reason=result.termination.name if result else 'repeat' if b.is_repetition(3) else 'limit'
    r='U' if reason=='limit' else 'D' if not result or result.winner is None else 'W' if result.winner==color else 'L'
    return dict(seed=seed,white=color,result=r,reason=reason,moves=[m.uci() for m in b.move_stack]),costs

if __name__=='__main__':
    start=time.perf_counter()
    train=list(sample(24,80))
    models={'PST':None,'0':W}
    for n in [5,20,40,80]: models[str(n)]=fit([a for a in train if a[0]<=n])
    print('train',len(train),sum(len(o[0]) for _,_,o in train),time.perf_counter()-start,flush=True)
    pathlib.Path('weights.json').write_text(json.dumps(models['80'].tolist()))
    testset=list(sample(702,20))
    print('test',len(testset),len(set(a[1].split(' 0 ')[0] for a in testset)&set(a[1].split(' 0 ')[0] for a in train)),flush=True)
    games=[]
    for name,w in models.items():
        print(name,test(testset,w),flush=True)
        if w is None: continue
        costs=[[],[]]; res=''
        for seed in range(300,312):
            for color in (True,False):
                game,cost=duel(w,seed,color)
                games.append(dict(stage=name,**game))
                res+=game['result']
                for i in range(2): costs[i]+=cost[i]
        print([res.count(k) for k in 'WDLU'],[round(float(np.mean(a)),3) for a in costs],flush=True)
        pathlib.Path('games.json').write_text(json.dumps(games))


