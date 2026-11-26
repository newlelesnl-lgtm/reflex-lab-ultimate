"""Reflex Lab Chess Deluxe: readable pieces, full rules, local multiplayer and AI."""
import random
import pygame
import chess
from core.ai_tasks import ThinkingTask
from core.ai_engines import choose_chess
from core.shared import Scene, draw_text, FONTS, WHITE, MUTED, PANEL, PANEL_LINE, ACCENT, ACCENT_2, GOOD, BAD, WARN, DARK

DIFFICULTIES=("Easy", "Medium", "Hard", "Broken")
BOARD_X, BOARD_Y, CELL = 44, 107, 56
BOARD_SIZE = CELL * 8
SIDE_X, SIDE_W = 525, 334
LIGHT, DARK_SQ = (238, 225, 201), (108, 139, 122)
PIECE_CHARS = {'K':'♔','Q':'♕','R':'♖','B':'♗','N':'♘','P':'♙','k':'♚','q':'♛','r':'♜','b':'♝','n':'♞','p':'♟'}
NAMES = {chess.KING:'Rei',chess.QUEEN:'Rainha',chess.ROOK:'Torre',chess.BISHOP:'Bispo',chess.KNIGHT:'Cavalo',chess.PAWN:'Peão'}
LETTERS = {chess.KING:'K',chess.QUEEN:'Q',chess.ROOK:'R',chess.BISHOP:'B',chess.KNIGHT:'N',chess.PAWN:'P'}
VALUES = {chess.PAWN:100,chess.KNIGHT:320,chess.BISHOP:330,chess.ROOK:500,chess.QUEEN:900,chess.KING:20000}

class ChessScene(Scene):
    def __init__(self, scores):
        super().__init__()
        self.scores = scores
        self.mode = None
        self.level = 0
        self.thinking = ThinkingTask()
        self.request_token = -1
        self.glyph_font = None
        self.small_bold = None
        self.reset()

    def reset(self):
        self.thinking.invalidate()
        self.request_token = -1
        self.board = chess.Board()
        self.selected = None
        self.pending = None
        self.ai_delay = 0.5
        self.moves = []
        self.saved = False
        self.elapsed = 0.0
        self.message = 'Selecione uma peça para ver suas jogadas.'

    def on_enter(self):
        self.mode = None
        self.reset()

    def on_exit(self):
        self.thinking.invalidate()
        self.record()

    def record(self):
        if self.saved or not self.board.is_game_over(claim_draw=True):
            return
        self.saved = True
        result = self.board.result(claim_draw=True)
        status='Empate' if result=='1/2-1/2' else ('Vitória' if result=='1-0' else 'Derrota')
        self.scores.add_match('chess', status, 'Computador' if self.mode=='ai' else 'Local',
                              DIFFICULTIES[self.level] if self.mode=='ai' else '-',len(self.moves),self.elapsed)

    def square_center(self, sq):
        return (BOARD_X + chess.square_file(sq) * CELL + CELL // 2,
                BOARD_Y + (7 - chess.square_rank(sq)) * CELL + CELL // 2)

    def fx_before(self, move):
        """Efeitos que dependem do tabuleiro ANTES da jogada: captura, promoção, roque."""
        x, y = self.square_center(move.to_square)
        mover_white = self.board.turn
        if self.board.is_capture(move):
            self.fx.burst(x, y, (167, 139, 250) if mover_white else (240, 242, 250), count=22, speed=270, size=5, life=0.7)
            self.fx.shake(3)
        else:
            self.fx.burst(x, y, WHITE, count=6, speed=110, size=3, life=0.35)
        if move.promotion:
            self.fx.burst(x, y, WARN, count=26, speed=300, size=5, life=0.9)
            self.fx.text(x, y - 36, 'PROMOÇÃO!', WARN, 'h2', life=1.1, rise=36)
        elif self.board.is_castling(move):
            self.fx.text(x, y - 36, 'ROQUE', ACCENT, 'h2', life=1.0, rise=30)
        return mover_white

    def fx_after(self, mover_white):
        """Efeitos depois da jogada: xeque e xeque-mate."""
        king = self.board.king(self.board.turn)
        kx, ky = self.square_center(king) if king is not None else (BOARD_X + BOARD_SIZE // 2, BOARD_Y + BOARD_SIZE // 2)
        if self.board.is_checkmate():
            good = mover_white or self.mode == 'local'
            self.fx.flash_screen(GOOD if good else BAD, 0.3)
            self.fx.shake(0 if good else 10)
            for _ in range(4):
                self.fx.burst(kx, ky, BAD, count=26, speed=360, size=5, life=1.0)
            self.fx.text(BOARD_X + BOARD_SIZE // 2, BOARD_Y + BOARD_SIZE // 2, 'XEQUE-MATE!', WARN, 'big', life=2.0, rise=20)
        elif self.board.is_check():
            self.fx.burst(kx, ky, BAD, count=14, speed=220, size=4)
            self.fx.text(kx, ky - 36, 'XEQUE!', BAD, 'h2', life=1.0, rise=30)
            self.fx.shake(4)

    def select_move(self, move):
        if move not in self.board.legal_moves:
            return
        notation = self.board.san(move)
        self.moves.append(notation)
        info = self.fx_before(move)
        self.board.push(move)
        self.fx_after(info)
        self.selected = None
        self.pending = None
        self.message = 'Última jogada: ' + notation
        if self.board.is_game_over(claim_draw=True):
            self.record()
        elif self.mode == 'ai' and not self.board.turn:
            self.ai_delay = 0.38

    def undo(self):
        self.thinking.invalidate()
        self.request_token=-1
        if self.pending:
            self.pending = None
            return
        count = 2 if self.mode == 'ai' and len(self.board.move_stack) >= 2 else 1
        for _ in range(min(count, len(self.board.move_stack))):
            self.board.pop()
            if self.moves:
                self.moves.pop()
        self.selected = None
        self.saved = False
        self.ai_delay = 0.5
        self.message = 'Jogada desfeita.'

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.pending:
                    self.pending = None
                elif self.mode:
                    self.mode = None
                    self.reset()
                else:
                    return 'menu'
                return None
            if self.mode is None:
                if event.key in (pygame.K_1, pygame.K_2):
                    self.mode = 'ai' if event.key == pygame.K_1 else 'local'
                    self.reset()
                elif event.key == pygame.K_3:
                    self.level = (self.level + 1) % 4
                return None
            if self.pending:
                choices = {pygame.K_q: chess.QUEEN, pygame.K_r: chess.ROOK,
                           pygame.K_b: chess.BISHOP, pygame.K_n: chess.KNIGHT}
                if event.key in choices:
                    self.select_move(chess.Move(self.pending[0], self.pending[1], promotion=choices[event.key]))
                return None
            if event.key == pygame.K_r:
                self.reset()
            elif event.key in (pygame.K_u, pygame.K_BACKSPACE):
                self.undo()

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.mode:
            x, y = event.pos
            if self.pending:
                # Four clickable promotion choices in the side panel.
                for idx, piece_type in enumerate((chess.QUEEN,chess.ROOK,chess.BISHOP,chess.KNIGHT)):
                    if pygame.Rect(SIDE_X+12+idx*77, 487, 69, 50).collidepoint(x,y):
                        self.select_move(chess.Move(*self.pending, promotion=piece_type))
                        return None
                return None
            if pygame.Rect(SIDE_X+15, 555, 143, 36).collidepoint(x,y):
                self.undo()
                return None
            if pygame.Rect(SIDE_X+173, 555, 145, 36).collidepoint(x,y):
                self.reset()
                return None
            if self.board.is_game_over(claim_draw=True):
                return None
            if self.mode == 'ai' and not self.board.turn:
                return None
            col = (x - BOARD_X) // CELL
            row = (y - BOARD_Y) // CELL
            if not (0 <= col < 8 and 0 <= row < 8):
                return None
            square = chess.square(col, 7-row)
            piece = self.board.piece_at(square)
            if self.selected is not None:
                options = [m for m in self.board.legal_moves if m.from_square==self.selected and m.to_square==square]
                if options:
                    if len(options)>1:
                        self.pending=(self.selected,square)
                        self.message='Escolha a peça para promoção.'
                    else:
                        self.select_move(options[0])
                    return None
            self.selected = square if piece and piece.color == self.board.turn else None
            if self.selected is not None:
                self.message = f'{NAMES[piece.piece_type]} {"branco" if piece.color else "preto"} em {chess.square_name(square)}'
            else:
                self.message = 'Selecione uma peça da sua cor.'
        return None

    def evaluate(self, board):
        if board.is_checkmate():
            return -100000 if board.turn==chess.WHITE else 100000
        if board.is_stalemate() or board.is_insufficient_material():
            return 0
        return sum(VALUES[p.piece_type] * (1 if p.color else -1) for p in board.piece_map().values())

    def search(self, board, depth, alpha, beta):
        if depth == 0 or board.is_game_over():
            return self.evaluate(board)
        moves = list(board.legal_moves)
        moves.sort(key=lambda m: board.is_capture(m) or bool(m.promotion), reverse=True)
        if board.turn:
            best = -10**9
            for m in moves:
                board.push(m); best=max(best,self.search(board,depth-1,alpha,beta));board.pop()
                alpha=max(alpha,best)
                if beta<=alpha:break
            return best
        best=10**9
        for m in moves:
            board.push(m);best=min(best,self.search(board,depth-1,alpha,beta));board.pop()
            beta=min(beta,best)
            if beta<=alpha:break
        return best

    def update(self,dt):
        if self.mode and not self.board.is_game_over(claim_draw=True):self.elapsed+=dt
        if self.mode!='ai' or self.board.turn or self.board.is_game_over(claim_draw=True):return
        self.ai_delay-=dt
        if self.ai_delay>0:return
        result=self.thinking.poll()
        if result is not None:
            state,m=result
            move=None
            if state=='ok' and m:
                try:move=chess.Move.from_uci(m)
                except ValueError:pass
            if self.request_token==self.thinking.token:
                if move not in self.board.legal_moves:
                    choices=list(self.board.legal_moves)
                    move=random.choice(choices) if choices else None
                if move:self.select_move(move)
            self.request_token=-1
        elif self.thinking.future is None and self.request_token==-1:
            if self.thinking.submit(choose_chess,self.board.fen(),self.level):
                self.request_token=self.thinking.token

    def _fonts(self):
        if self.glyph_font is None:
            # Reliable fallback on Windows; letters remain readable if glyphs are unavailable.
            self.glyph_font=pygame.font.SysFont('segoeuisymbol,dejavusans,arialunicode,arial',43)
            self.small_bold=pygame.font.SysFont('segoeui,arial,dejavusans',14,bold=True)

    def _piece(self,s,piece,center,scale=1):
        self._fonts()
        cx,cy=center
        radius=int(23*scale)
        fill=(248,246,235) if piece.color else (40,49,59)
        border=(46,56,70) if piece.color else (230,229,211)
        pygame.draw.circle(s,(20,25,30),(cx+2,cy+3),radius+1)
        pygame.draw.circle(s,fill,(cx,cy),radius)
        pygame.draw.circle(s,border,(cx,cy),radius,2)
        glyph=PIECE_CHARS[piece.symbol()]
        if self.glyph_font.size(glyph)[0]>0:
            ink=(28,35,45) if piece.color else (247,241,224)
            img=self.glyph_font.render(glyph,True,ink)
            if img.get_width()>radius*1.8 or img.get_height()>radius*1.9:
                img=pygame.transform.smoothscale(img,(int(radius*1.8),int(radius*1.9)))
            s.blit(img,img.get_rect(center=(cx,cy-2)))
        # Always-visible western chess notation as a secondary identifier.
        badge=pygame.Rect(cx+radius-12,cy+radius-15,19,18)
        pygame.draw.rect(s,ACCENT if piece.color else WARN,badge,border_radius=5)
        letter=self.small_bold.render(LETTERS[piece.piece_type],True,DARK)
        s.blit(letter,letter.get_rect(center=badge.center))

    def _button(self,s,rect,label):
        pygame.draw.rect(s,(53,66,94),rect,border_radius=9)
        pygame.draw.rect(s,PANEL_LINE,rect,2,border_radius=9)
        draw_text(s,label,FONTS['small'],WHITE,center=rect.center)

    def _render_board(self,s):
        targets={}
        if self.selected is not None:
            targets={m.to_square:self.board.is_capture(m) for m in self.board.legal_moves if m.from_square==self.selected}
        last=self.board.peek() if self.board.move_stack else None
        king_sq=self.board.king(self.board.turn) if self.board.is_check() else None
        for row in range(8):
            for col in range(8):
                rect=pygame.Rect(BOARD_X+col*CELL,BOARD_Y+row*CELL,CELL,CELL)
                sq=chess.square(col,7-row)
                pygame.draw.rect(s,LIGHT if (row+col)%2==0 else DARK_SQ,rect)
                if last and sq in (last.from_square,last.to_square):
                    shade=pygame.Surface((CELL,CELL),pygame.SRCALPHA);shade.fill((255,227,85,95));s.blit(shade,rect)
                if sq==king_sq:
                    shade=pygame.Surface((CELL,CELL),pygame.SRCALPHA);shade.fill((245,62,68,130));s.blit(shade,rect)
                if sq==self.selected:
                    pygame.draw.rect(s,ACCENT,rect,4)
                piece=self.board.piece_at(sq)
                if sq in targets:
                    if piece is not None or targets[sq]:
                        pygame.draw.circle(s,BAD,rect.center,23,4)
                    else:
                        pygame.draw.circle(s,(34,132,78),rect.center,9)
                if piece:
                    self._piece(s,piece,rect.center)
                if col==0:
                    draw_text(s,str(8-row),FONTS['label'],(50,60,65),topleft=(rect.left+3,rect.top+2))
                if row==7:
                    draw_text(s,'abcdefgh'[col],FONTS['label'],(50,60,65),bottomright=(rect.right-4,rect.bottom-2))
        pygame.draw.rect(s,(192,205,225),(BOARD_X-2,BOARD_Y-2,BOARD_SIZE+4,BOARD_SIZE+4),2)

    def _render_side(self,s):
        panel=pygame.Rect(SIDE_X,BOARD_Y,SIDE_W,BOARD_SIZE+55)
        pygame.draw.rect(s,PANEL,panel,border_radius=15)
        pygame.draw.rect(s,PANEL_LINE,panel,2,border_radius=15)
        mode_name='VS COMPUTADOR' if self.mode=='ai' else '2 JOGADORES'
        draw_text(s,mode_name,FONTS['small'],ACCENT,topleft=(SIDE_X+17,BOARD_Y+14))
        turn='BRANCAS' if self.board.turn else 'PRETAS'
        draw_text(s,'Vez das '+turn.lower(),FONTS['h2'],WHITE,topleft=(SIDE_X+17,BOARD_Y+37))
        status='Computador pensando...' if self.mode=='ai' and not self.board.turn and self.thinking.future else 'XEQUE!' if self.board.is_check() else ('Fim de jogo' if self.board.is_game_over(claim_draw=True) else 'Partida em andamento')
        draw_text(s,status,FONTS['body'],BAD if self.board.is_check() else GOOD,topleft=(SIDE_X+17,BOARD_Y+74))
        pygame.draw.line(s,PANEL_LINE,(SIDE_X+15,BOARD_Y+107),(SIDE_X+SIDE_W-15,BOARD_Y+107))
        st=self.scores.stats('chess')
        draw_text(s,f'Placar: {st["vitorias"]}V  {st["empates"]}E  {st["derrotas"]}D  | {DIFFICULTIES[self.level]}',FONTS['small'],ACCENT,topleft=(SIDE_X+17,BOARD_Y+94))
        draw_text(s,'PEÇA SELECIONADA',FONTS['label'],MUTED,topleft=(SIDE_X+17,BOARD_Y+120))
        if self.selected is not None:
            p=self.board.piece_at(self.selected)
            if p:
                draw_text(s,f'{NAMES[p.piece_type]} {"branco" if p.color else "preto"}',FONTS['body'],WHITE,topleft=(SIDE_X+17,BOARD_Y+145))
                draw_text(s,f'Casa: {chess.square_name(self.selected)}',FONTS['small'],MUTED,topleft=(SIDE_X+17,BOARD_Y+170))
        else:
            draw_text(s,'Clique em uma peça',FONTS['body'],MUTED,topleft=(SIDE_X+17,BOARD_Y+146))
        pygame.draw.line(s,PANEL_LINE,(SIDE_X+15,BOARD_Y+203),(SIDE_X+SIDE_W-15,BOARD_Y+203))
        draw_text(s,'ÚLTIMOS LANCES',FONTS['label'],MUTED,topleft=(SIDE_X+17,BOARD_Y+216))
        pairs=[]
        for idx in range(0,len(self.moves),2):
            w=self.moves[idx];b=self.moves[idx+1] if idx+1<len(self.moves) else '...'
            pairs.append(f'{idx//2+1}.  {w:<10}  {b}')
        for n,line in enumerate(pairs[-6:]):
            draw_text(s,line,FONTS['small'],WHITE,topleft=(SIDE_X+17,BOARD_Y+243+n*23))
        if not pairs:
            draw_text(s,'Nenhuma jogada ainda',FONTS['small'],MUTED,topleft=(SIDE_X+17,BOARD_Y+244))
        if self.board.is_game_over(claim_draw=True):
            draw_text(s,'Resultado: '+self.board.result(claim_draw=True),FONTS['body'],WARN,topleft=(SIDE_X+17,BOARD_Y+392))
        if self.pending:
            draw_text(s,'PROMOVER PARA:',FONTS['small'],WARN,topleft=(SIDE_X+15,466))
            for idx,t in enumerate((chess.QUEEN,chess.ROOK,chess.BISHOP,chess.KNIGHT)):
                r=pygame.Rect(SIDE_X+12+idx*77,487,69,50)
                pygame.draw.rect(s,(65,78,111),r,border_radius=7)
                draw_text(s,f'{LETTERS[t]}',FONTS['h2'],WHITE,center=r.center)
        self._button(s,pygame.Rect(SIDE_X+15,555,143,36),'Desfazer [U]')
        self._button(s,pygame.Rect(SIDE_X+173,555,145,36),'Reiniciar [R]')

    def draw(self,s):
        super().draw(s)
        draw_text(s,'XADREZ  •  DELUXE',FONTS['h1'],WHITE,center=(450,43))
        if self.mode is None:
            draw_text(s,'1 — Contra o computador',FONTS['h1'],GOOD,center=(450,220))
            draw_text(s,'2 — Duas pessoas no mesmo PC',FONTS['h1'],ACCENT,center=(450,292))
            draw_text(s,f'3 — Dificuldade: {DIFFICULTIES[self.level]}',FONTS['h2'],WARN,center=(450,366))
            draw_text(s,'ESC — Menu principal',FONTS['body'],MUTED,center=(450,512))
            return
        self._render_board(s)
        self._render_side(s)
        draw_text(s,'Azul: selecionada   •   Verde: mover   •   Vermelho: capturar   •   Amarelo: último lance',
                  FONTS['small'],MUTED,center=(450,78))
        draw_text(s,'Clique na peça e no destino  |  U desfaz  |  R reinicia  |  ESC volta',
                  FONTS['small'],MUTED,center=(450,625))
