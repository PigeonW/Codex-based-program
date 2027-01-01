"""Probabilistic opponent. One distribution powers both the preview and actual play."""
import math
from functools import lru_cache
from forcing import continuation, proof, drawn
import random
import chess as c
from lab import options,scores,delta
from tactics import analyze,threat,mate,MATE

# Temperature and maximum tolerated score gap, in pawn units.
LEVELS={'easy':(.77,2.20),'medium':(.33,1.15),'hard':(.16,.60)}
STYLES={'calm':-.7,'balanced':0.,'bold':1.4}

def mate_in_two(b):
    """Test every first move, including quiet threats, against every legal reply."""
    for attack in b.legal_moves:
        b.push(attack)
        try:
            if drawn(b): continue
            replies=list(b.legal_moves)
            if not replies: continue
            # A single escape refutes this plan. Test forcing replies first.
            replies.sort(key=b.is_capture,reverse=True)
            for reply in replies:
                b.push(reply)
                try:
                    if drawn(b) or not mate(b): break
                finally:
                    b.pop()
            else:
                return True
        finally:
            b.pop()
    return False

def danger_after(b):
    """Absolute safety tier, independent of model scores and personality."""
    if b.is_checkmate(): return (4,0)
    if drawn(b) or b.is_stalemate(): return (3,0)
    if mate(b): return (0,1)
    if mate_in_two(b): return (0,2)
    limited=[]
    line=proof(b,nodes=850,report=limited)
    if line: return (0,(len(line)+1)//2)
    # Prefer completed searches to interrupted searches. Never call a timeout mate.
    return (1 if limited else 3,0)

@lru_cache(maxsize=64)
def defense_pool(fen,history):
    """Cache by full game history so repetitions and draw clocks are preserved."""
    b=c.Board(fen)
    for u in history: b.push_uci(u)
    tiers={}
    for m in b.legal_moves:
        b.push(m)
        tiers[m]=danger_after(b)
        b.pop()
    # Immediate wins first. If every defense loses, delay the proven mate.
    best=max(tiers.values(),default=None)
    return frozenset(m for m,tier in tiers.items() if tier==best)

def distribution(b,w,level,style):
    temp,window=LEVELS[level]
    aggression=STYLES[style]
    allowed=defense_pool(b.root().fen(en_passant='fen'),tuple(m.uci() for m in b.move_stack))
    o=options(b,level!='easy')
    raw=scores(o,None if level=='easy' else w)
    pool=[]
    for m,base in zip(o[0],raw):
        if m not in allowed: continue
        tags=[]
        if b.is_capture(m): tags.append('吃子')
        positional=delta(b,m)/100
        b.push(m)
        won=b.is_checkmate()
        draw=b.is_game_over() or b.is_repetition(3)
        if won:
            quality=10000
            tags=['将死']
        elif draw:
            quality=-.55
            tags=['和棋']
        else:
            if b.is_check(): tags.append('将军')
            elif threat(b): tags.append('做杀')
            targets=b.attacks_mask(m.to_square)&b.occupied_co[c.WHITE]&~b.pawns&~b.kings
            if targets: tags.append('攻子')
            quality=float(base)
            if level=='hard':
                reply,cost,_,forced,_=analyze(b)
                quality=positional-cost/100+.08*max(-2,min(2,quality))
                if forced: quality=9000;tags=['两步强杀']
                elif cost==MATE: quality=-9000
                elif ('将军' in tags or '做杀' in tags) and (win:=continuation(b)):
                    quality=9000-10*len(win);tags=[f'{1+len(win)//2}步强杀']
                elif b.is_capture(reply) and cost>0: quality-=.05
            if b.is_repetition(2): quality-=.85
        b.pop()
        pool.append((m,quality,tags))
    if not pool: return []
    peak=max(q for _,q,_ in pool)
    weights=[]
    for m,q,tags in pool:
        if peak-q>window: continue
        pressure=sum({'做杀':1.4,'将军':1.,'吃子':.55,'攻子':.7}.get(t,0) for t in tags)
        mass=math.exp((q-peak)/temp+aggression*min(1.7,pressure))
        weights.append((m,mass,'、'.join(tags) or '调位'))
    total=sum(t[1] for t in weights)
    return sorted([(m,mass/total,label) for m,mass,label in weights],key=lambda t:-t[1])

def sample_move(pool,rng=random):
    return rng.choices(pool,weights=[p for _,p,_ in pool],k=1)[0]
