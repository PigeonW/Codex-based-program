"""Short tactical lines for the coach, independent of trained game weights."""
import chess as c
from lab import delta

MATE=100000
VALUE=(0,100,300,320,500,900,0)

def mate(b):
    for m in b.legal_moves:
        if b.gives_check(m):
            b.push(m)
            won=b.is_checkmate()
            b.pop()
            if won: return m
    return None

def threat(b):
    """What immediate mate would the other side have if we did nothing?"""
    if b.is_check(): return None
    b.push(c.Move.null())
    m=mate(b)
    b.pop()
    return m

def loot(b,m):
    t=1 if b.is_en_passant(m) else b.piece_type_at(m.to_square)
    return VALUE[t or 0]+(VALUE[m.promotion]-100 if m.promotion else 0)

def exchange(b,target=None,depth=4):
    """Choose a legal capture, then alternate recaptures on that square."""
    if not depth: return 0,[]
    best,line=0,[]
    mask=c.BB_ALL if target is None else c.BB_SQUARES[target]
    for m in b.generate_legal_captures(to_mask=mask):
        gain=loot(b,m)
        if gain<=best: continue
        b.push(m)
        cost,rest=exchange(b,m.to_square,depth-1)
        b.pop()
        if gain-cost>best: best,line=gain-cost,[m]+rest
    return best,line

def analyze(b):
    """After White's move: test every defense until forced mate is disproved.
    Rank replies by their immediate gain less White's capture sequence.
    """
    lines=[]
    for r in b.legal_moves:
        gain,taken=delta(b,r),loot(b,r)
        b.push(r)
        check=b.is_check()
        if check and b.is_checkmate():
            b.pop()
            return r,MATE,[],False,taken
        draw=b.is_insufficient_material() or b.is_repetition(3) or b.is_seventyfive_moves() or not any(b.generate_legal_moves())
        back,line=(0,[]) if draw else exchange(b)
        lines.append((gain-back+(25 if check else 0),r,line,taken-back,draw))
        b.pop()
    for cost,r,line,net,draw in sorted(lines,key=lambda v:v[0],reverse=True):
        if draw: return r,0,[],False,0
        b.push(r)
        finish=mate(b)
        b.pop()
        if not finish: return r,cost,line,False,net
    # All legal replies have a verified mate in one.
    return r,-MATE+10,[finish],True,net
