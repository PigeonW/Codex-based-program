"""Teaching snapshots. Coordinates are a1=0 through h8=63."""
import chess as c
from reach import influence,side_board
from lab import delta
from tactics import MATE, analyze, threat, loot
from forcing import continuation, latent, proof

NAMES=' 兵马象车后王'
def piece(b,s):
    return ('白' if b.color_at(s) else '黑')+NAMES[b.piece_type_at(s)]+' '+c.square_name(s)

def describe(b,m):
    a,t=m.from_square,m.to_square
    text=piece(b,a)+' → '+c.square_name(t)
    if b.is_castling(m): text+=' 王车易位'
    if b.is_en_passant(m): text+=' 吃过路兵'
    elif b.is_capture(m): text+=' 吃掉'+piece(b,t).split()[0]
    if m.promotion: text+=' 升为'+NAMES[m.promotion]
    return text

def status(b):
    if b.is_checkmate(): return '将死，'+('黑' if b.turn else '白')+'方胜'
    if b.is_repetition(3): return '和棋 · 同一局面第三次出现'
    if b.is_stalemate(): return '和棋 · 无子可动且未被将军'
    if b.is_insufficient_material(): return '和棋 · 子力不足'
    if b.is_game_over(): return '和棋 · 75 回合规则'
    return ''

def snapshot(b):
    h,d,routes=influence(b)
    danger=[{},{}]
    for side in (0,1):
        tmp=side_board(b,side)
        for m in tmp.generate_legal_captures():
            t=m.to_square ^ (8 if tmp.is_en_passant(m) else 0)
            if m.from_square not in danger[1-side].setdefault(t,[]):
                danger[1-side][t].append(m.from_square)
    return dict(pieces=[b.piece_at(i).symbol() if b.piece_at(i) else '' for i in range(64)],
                h=h.round(2).tolist(),direct=d.astype(int).tolist(),danger=danger,
                routes={s:[list(c.scan_forward(mask)) for mask in seq] for s,seq in routes.items()},
                check=b.king(b.turn) if b.is_check() else None,end=status(b))

def changes(b,m,before,after):
    a,t=m.from_square,m.to_square
    side=int(not b.turn)
    notes=[]
    if after['end']: notes.append(after['end'])
    elif b.is_check(): notes.append('将军，迫使对方先解围')
    if before['check'] is not None: notes.append('解除了将军')
    if a in before['danger'][side] and t not in after['danger'][side]:
        notes.append(piece(b,t)+' 脱离攻击')
    targets=after['danger'][1-side]
    for s in targets:
        if s not in before['danger'][1-side] or t in targets[s]:
            notes.append('瞄准'+piece(b,s))
    for s,attackers in after['danger'][side].items():
        if s not in before['danger'][side] or s==t:
            notes.append(piece(b,s)+' 可被'+piece(b,attackers[0])+'吃掉')
    gained=[c.square_name(s) for s in (27,28,35,36)
            if not before['direct'][side][s] and after['direct'][side][s]]
    if gained: notes.append('新控制中心格 '+'、'.join(gained))
    for s in before['danger'][side]:
        if s in after['danger'][side] and not before['direct'][side][s] and after['direct'][side][s]:
            notes.append('给'+piece(b,s)+'增加保护')
    return notes


def shield(b,m,danger):
    """Explain a specific refutation after White has played m."""
    a,z=danger.from_square,danger.to_square
    if m.to_square==a: return '吃掉了发动杀棋的棋子'
    if c.between(a,z)&c.BB_SQUARES[m.to_square]:
        return '在 '+c.square_name(m.to_square)+' 挡住了攻击线'
    if not b.is_legal(danger):
        return '先将军，迫使黑方应将' if b.is_check() else '原来的起手已经不能走'
    b.push(danger)
    try:
        if not b.is_check(): return '原来的起手已不能将军'
        replies=list(b.legal_moves)
        if replies:
            reply=next((r for r in replies if r.to_square==z),replies[0])
            return '若黑方照走，可用'+describe(b,reply)+' 解将'
    finally:
        b.pop()
    return '阻断了原有连杀'

def review(b,now):
    table={}
    pending=latent(b)
    danger=pending[0] if pending else None
    now['threatLength']=(len(pending)+1)//2 if pending else 0
    now['dangerMate']=danger.uci() if danger else ''
    for m in list(b.legal_moves):
        label=describe(b,m)
        score=delta(b,m)
        taken=loot(b,m)
        b.push(m)
        after=snapshot(b)
        notes=changes(b,m,now,after)
        item=dict(label=label,after=after,notes=notes,reply='',counter=None,
                  reason='',capture=bool(taken),score=score,plan='',line=[],follow='',loss=0,tag='',path=[])
        if after['end']:
            item.update(score=MATE if b.is_checkmate() else 0,reason=after['end'])
            if b.is_checkmate(): item.update(tag='杀',path=[m.uci()])
        else:
            repeat=b.is_repetition(2)
            r,cost,line,forced,net=analyze(b)
            idea=threat(b) if not b.is_check() else None
            win=([r]+line if forced else continuation(b) if b.is_check() or idea else None)
            limited=[]
            fail=None if win else ([r] if cost==MATE else proof(b,nodes=650 if danger else 180,report=limited))
            if win or fail:
                seq=win or fail
                r,line=seq[0],seq[1:]
                item.update(tag='杀' if win else '漏防',path=[m.uci()]+[u.uci() for u in seq])
            elif danger and not limited:
                item['tag']='解杀'
                item['shield']=shield(b,m,danger) if len(pending)==1 else '原来的连续将军路线已不能强制将死'
            elif danger:
                item['notes'].insert(0,'尚未核实这步能否解杀')
            elif idea:
                item['tag']='做杀'
            item.update(reply=r.uci(),replyLabel=describe(b,r),score=score-cost,
                        plan=idea.uci() if idea else '',loss=net-taken)
            b.push(r)
            counter=snapshot(b)
            item.update(counter=counter,consequences=changes(b,r,after,counter))
            for u in line:
                item['line'].append(describe(b,u))
                b.push(u)
            for _ in line: b.pop()
            if line: item['follow']=line[0].uci()
            if fail:
                n=(len(fail)+1)//2
                item.update(score=-MATE+10*(n-1),reason=f'黑方可在 {n} 步内强制将死白王',loss=0)
            elif counter['end']:
                item.update(score=0,reason='这条回应会形成'+counter['end'],loss=0)
            elif win:
                n=1+len(win)//2
                item.update(score=MATE-10*(n-1),reason=f'白方可在 {n} 步内强制将死，已检查全部合法防守',loss=0)
            else:
                if item['tag']=='解杀':
                    item['notes'].insert(0,'防住了黑方 '+danger.uci()[:2]+' → '+danger.uci()[2:]+' 起手的杀法')
                if idea:
                    item['notes'].insert(0,'做杀。若黑方不防，下一步 '+idea.uci()[:2]+' → '+idea.uci()[2:]+' 将死')
                    item['score']+=28
                if repeat or b.is_repetition(2):
                    item['score']-=80
                    item['notes'].insert(0,'回到已出现过的局面，再重复可能和棋')
                if net-taken>=90:
                    item['reason']='按下方应对，换子后白方损失更大' if taken or line else '黑方可以得子，白方没有等价回吃'
            b.pop()
        b.pop()
        if item['path']:
            item['frames']=explain_path(b,item['path'])
        table[m.uci()]=item
    best=max(table,key=lambda k:table[k]['score'],default='')
    for key,item in table.items():
        gap=table[best]['score']-item['score']
        if item['score']>=MATE-30:
            grade='good'
        elif item['score']<=-MATE+30 or gap>=150 or item['loss']>=150:
            grade='bad'
            if not item['reason']:
                item['reason']='错过强制将死' if table[best]['score']>=MATE-30 else '黑方回应后，比其他走法吃亏较多'
        elif gap>50 or item['loss']>=90 or item['after']['end'] or item.get('counter',{}).get('end'):
            grade='warn'
            if not item['reason']: item['reason']='有更稳妥的选择，先看黑方能做什么'
        elif item['capture'] or item['notes'] or key==best:
            grade='good'
            if not item['reason']: item['reason']='短线检查未见明显损失'
        else:
            grade='quiet'
            item['reason']='暂未看到明显战术收益，可能是在为后续铺路'
        item['grade']=grade
    return table,best

def explain_path(b,path):
    """Walk a verified variation on a copy, recording legal defenses and board frames."""
    tmp=b.copy()
    frames=[]
    for u in path:
        m=tmp.parse_uci(u)
        label=describe(tmp,m)
        under=tmp.is_check()
        king=tmp.piece_type_at(m.from_square)==c.KING
        takes=tmp.is_capture(m)
        tmp.push(m)
        if tmp.is_checkmate():
            text='将死 · 王不能逃，其他棋子也无法吃掉攻击者或挡住将军'
        elif tmp.is_check():
            text=f'将军 · 对方有 {tmp.legal_moves.count()} 种合法解将'
        elif under:
            text='解将 · '+('王移出攻击范围' if king else '吃掉将军的棋子' if takes else '挡住攻击路线')
        else:
            text=('布置杀网' if len(path)%2 else '漏防，给了黑方杀棋机会') if not frames else '应对'
        frames.append(dict(label=label,why=text,move=u,board=snapshot(tmp)))
    return frames
