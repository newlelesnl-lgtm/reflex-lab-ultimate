"""Pure search functions: no pygame calls and no mutable UI state.
AI uses bounded node/time budgets; Broken is stronger, not unbeatable.
"""
import random
import time

def checkers_evaluate(board):
    total=0
    for r,row in enumerate(board):
        for c,p in enumerate(row):
            if not p:continue
            king=abs(p)==2
            center= max(0, 7-abs(2*r-7)-abs(2*c-7))
            development=(r if p<0 else 7-r)
            value=(335+center*5) if king else (105+development*4+center*2)
            # Positive = computer (black)
            total+= value if p<0 else -value
    return total

def choose_checkers(board,level,possible,perform):
    moves=possible(board,-1)
    if not moves:return None
    if level==0:return random.choice(moves)
    settings={1:(2,900,.12),2:(5,7000,.65),3:(10,50000,2.0)}
    max_depth,max_nodes,max_time=settings[level]
    deadline=time.monotonic()+max_time
    nodes=[0]
    tt={}
    class Stop(Exception):pass
    def evaluate(b,turn):
        own=possible(b,turn)
        if not own:return -1000000 if turn==-1 else 1000000
        return checkers_evaluate(b)
    def minimax(b,turn,depth,alpha,beta):
        nodes[0]+=1
        if nodes[0]>max_nodes or time.monotonic()>deadline:raise Stop
        if depth==0:return evaluate(b,turn)
        key=(tuple(tuple(row) for row in b),turn,depth)
        if key in tt:return tt[key]
        options=possible(b,turn)
        if not options:return -1000000-depth if turn==-1 else 1000000+depth
        # Alpha-beta with quick move ordering.
        options.sort(key=lambda m:(len(m[1]),checkers_evaluate(perform(b,m))*(1 if turn==-1 else -1)),reverse=True)
        best=-float('inf') if turn==-1 else float('inf')
        cutoff=False
        for move in options:
            result=minimax(perform(b,move),-turn,depth-1,alpha,beta)
            if turn==-1:best=max(best,result);alpha=max(alpha,best)
            else:best=min(best,result);beta=min(beta,best)
            if alpha>=beta:cutoff=True;break
        if not cutoff and len(tt)<50000:tt[key]=best
        return best
    selected=moves[0]
    for depth in range(1,max_depth+1):
        candidate=selected
        best=-float('inf')
        try:
            ordered=sorted(moves,key=lambda m:(m==selected,len(m[1])),reverse=True)
            for move in ordered:
                val=minimax(perform(board,move),1,depth-1,-float('inf'),float('inf'))
                if val>best:best=val;candidate=move
        except Stop:
            break
        selected=candidate
    return selected


def choose_chess(fen,level):
    import chess
    board=chess.Board(fen)
    moves=list(board.legal_moves)
    if not moves:return None
    if level==0:return random.choice(moves).uci()
    settings={1:(2,600,.15),2:(4,6000,.7),3:(7,35000,2.0)}
    max_depth,max_nodes,max_time=settings[level]
    deadline=time.monotonic()+max_time
    nodes=[0];tt={}
    values={chess.PAWN:100,chess.KNIGHT:325,chess.BISHOP:335,chess.ROOK:510,chess.QUEEN:900,chess.KING:0}
    class Stop(Exception):pass
    def eval_white():
        if board.is_checkmate():return -1000000 if board.turn else 1000000
        if board.is_stalemate() or board.is_insufficient_material():return 0
        total=0
        for sq,p in board.piece_map().items():
            r=chess.square_rank(sq);f=chess.square_file(sq)
            central=(3.5-abs(f-3.5))+(3.5-abs(r-3.5))
            develop=(r if p.color else 7-r)
            extra=(central*3 if p.piece_type in (chess.KNIGHT,chess.BISHOP) else (develop*3 if p.piece_type==chess.PAWN else 0))
            total+=(values[p.piece_type]+extra)*(1 if p.color else -1)
        return total
    def search(depth,alpha,beta):
        nodes[0]+=1
        if nodes[0]>max_nodes or time.monotonic()>deadline:raise Stop
        if depth==0 or board.is_game_over(claim_draw=False):return eval_white()
        key=(board._transposition_key(),depth)
        if key in tt:return tt[key]
        cand=list(board.legal_moves)
        cand.sort(key=lambda m:(bool(m.promotion),board.is_capture(m),board.gives_check(m)),reverse=True)
        maximize=board.turn
        best=-float('inf') if maximize else float('inf')
        cutoff=False
        for m in cand:
            board.push(m)
            v=search(depth-1,alpha,beta)
            board.pop()
            if maximize:best=max(best,v);alpha=max(alpha,best)
            else:best=min(best,v);beta=min(beta,best)
            if beta<=alpha:cutoff=True;break
        if not cutoff and len(tt)<45000:tt[key]=best
        return best
    chosen=moves[0]
    for depth in range(1,max_depth+1):
        best=float('inf');candidate=chosen
        try:
            ordered=sorted(moves,key=lambda m:(m==chosen,board.is_capture(m),board.gives_check(m)),reverse=True)
            for m in ordered:
                board.push(m);v=search(depth-1,-float('inf'),float('inf'));board.pop()
                if v<best:best=v;candidate=m
        except Stop:
            # A canceled branch may leave board with pushed moves, but the board
            # is discarded after this function returns.
            break
        chosen=candidate
    return chosen.uci()
