import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core.ai_engines import choose_chess,choose_checkers,checkers_evaluate
from app.preferences import load_settings

def test_evaluation_finite():
    assert checkers_evaluate([[0]*8 for _ in range(8)])==0

def test_checkers_simple_forced_move():
    # Avoid importing pygame: supply pure minimal move rules for this algorithm test.
    b=[[0]*8 for _ in range(8)]
    b[2][1]=-1;b[4][3]=1
    def moves(board,turn):
        own=[(r,c) for r in range(8) for c in range(8) if board[r][c]*turn>0]
        return [([(r,c),(r+1 if turn==-1 else r-1,c+1)],[]) for r,c in own if 0<=r+(1 if turn==-1 else -1)<8 and c<7]
    def perform(board,move):
        out=[row[:] for row in board];start,end=move[0][0],move[0][-1]
        out[end[0]][end[1]]=out[start[0]][start[1]];out[start[0]][start[1]]=0
        return out
    assert choose_checkers(b,0,moves,perform) in moves(b,-1)
    assert choose_checkers(b,1,moves,perform) in moves(b,-1)

def test_default_preferences_shape():
    assert {'muted','fullscreen'} <= set(load_settings())

def test_chess_import_available_when_installed():
    try:import chess
    except ImportError:return
    import chess as c
    move=choose_chess(c.STARTING_FEN,0)
    assert c.Move.from_uci(move) in c.Board().legal_moves
