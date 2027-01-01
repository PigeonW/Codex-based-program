"""按同一棋子实际可走路线，计算最早能控制的格子。"""
import chess as c
import numpy as np

def attacks(kind, side, s, occupied):
    if kind == c.PAWN: return c.BB_PAWN_ATTACKS[side][s]
    if kind == c.KNIGHT: return c.BB_KNIGHT_ATTACKS[s]
    if kind == c.KING: return c.BB_KING_ATTACKS[s]
    mask = 0
    if kind != c.ROOK:
        mask = c.BB_DIAG_ATTACKS[s][occupied & c.BB_DIAG_MASKS[s]]
    if kind != c.BISHOP:
        mask |= c.BB_RANK_ATTACKS[s][occupied & c.BB_RANK_MASKS[s]]
        mask |= c.BB_FILE_ATTACKS[s][occupied & c.BB_FILE_MASKS[s]]
    return mask

def side_board(board, side):
    b = board.copy(stack=False)
    if side != b.turn:
        b.ep_square = None
        b.turn = side
    return b

def layers(b, s, first):
    """Direct attacks, then new attacks after one and two moves. Other pieces wait."""
    now = b.attacks_mask(s)
    one = two = 0
    for move in first:
        b.push(move)
        z = move.to_square
        one |= b.attacks_mask(z)
        # The opponent stays still. Never capture its king in a hypothetical line.
        b.turn = not b.turn
        b.ep_square = None
        kind = b.piece_type_at(z)
        occ = b.occupied ^ c.BB_SQUARES[z]
        for r in b.generate_legal_moves(c.BB_SQUARES[z], ~b.kings):
            t = r.to_square
            after = occ
            if kind == c.KING and abs(t-z)==2:
                after ^= c.BB_SQUARES[z+3 if t>z else z-4] | c.BB_SQUARES[(t+z)//2]
            two |= attacks(r.promotion or kind,b.turn,t,after | c.BB_SQUARES[t])
        b.pop()
    return now, one & ~now, two & ~(now|one)

def influence(board, depth=2):
    direct=np.zeros((2,64))
    future=np.zeros((2,64))
    routes={}
    for side in (0,1):
        b=side_board(board,side)
        moves={}
        if depth:
            for m in b.generate_legal_moves(to_mask=~b.kings):
                moves.setdefault(m.from_square,[]).append(m)
        for s in c.scan_forward(b.occupied_co[side]):
            a,u,v=layers(b,s,moves.get(s,()))
            routes[s]=(a,u,v)
            for t in c.scan_forward(a): direct[side,t]+=1
            for t in c.scan_forward(u): future[side,t]+=.4
            for t in c.scan_forward(v): future[side,t]+=.16
    return direct+future,direct,routes
