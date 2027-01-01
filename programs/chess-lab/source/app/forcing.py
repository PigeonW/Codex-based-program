"""Bounded mate proofs: checking attacks only, every legal defense."""
import chess as c

class Limit(Exception):
    pass

def drawn(b):
    return b.is_insufficient_material() or b.is_repetition(3) or b.is_seventyfive_moves()

class Search:
    """A successful line is a witness against a longest defense. None means unknown."""
    def __init__(self, nodes):
        self.left=nodes

    def charge(self):
        self.left-=1
        if self.left<0: raise Limit

    def attack(self,b,n,checks=None):
        self.charge()
        if drawn(b): return None
        if checks is None:
            checks=(m for m in b.legal_moves if b.gives_check(m))
        for m in checks:
            b.push(m)
            try:
                tail=self.defend(b,n-1)
            finally:
                b.pop()
            if tail is not None: return [m]+tail
        return None

    def defend(self,b,n):
        self.charge()
        if b.is_checkmate(): return []
        if not n or drawn(b): return None
        longest=None
        for r in b.legal_moves:
            b.push(r)
            try:
                tail=self.attack(b,n)
            finally:
                b.pop()
            # One escape disproves this attack. Never prune a defense to claim mate.
            if tail is None: return None
            if longest is None or len(tail)+1>len(longest):
                longest=[r]+tail
        return longest

def proof(b,defending=False,nodes=180,depth=4,report=None):
    """Iterative deepening. If defending, the first attack is already on the board."""
    checks=None
    if not defending:
        checks=[m for m in b.legal_moves if b.gives_check(m)]
        if not checks: return None
    search=Search(nodes)
    try:
        for n in range(1,depth+1):
            line=search.defend(b,n-1) if defending else search.attack(b,n,checks)
            if line is not None: return line
    except Limit:
        if report is not None: report.append("limit")
    return None

def continuation(b):
    """Extend checking moves and quiet one-move mate threats to four attacking moves."""
    return proof(b,defending=True,nodes=850)

def latent(b):
    if b.is_check(): return None
    b.push(c.Move.null())
    try:
        return proof(b,nodes=450)
    finally:
        b.pop()
