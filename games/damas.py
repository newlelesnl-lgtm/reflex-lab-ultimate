"""Brazilian 8x8 checkers: forced maximum captures, flying kings, promotion."""
import random
import time
import pygame
from core.ai_tasks import ThinkingTask
from core.ai_engines import choose_checkers
from core.shared import Scene, draw_text, FONTS, WHITE, MUTED, GOOD, ACCENT, ACCENT_2, BAD, WARN, PANEL, draw_glow, lerp_color

BX,BY,SZ=177,104,55
DIFFICULTIES=("Easy", "Medium", "Hard", "Broken")
# positive = white, negative = black; abs 2 = king

def initial():
    b=[[0]*8 for _ in range(8)]
    for r in range(8):
        for c in range(8):
            if (r+c)%2==1 and r<3:b[r][c]=-1
            if (r+c)%2==1 and r>4:b[r][c]=1
    return b

def inside(r,c):return 0<=r<8 and 0<=c<8

def captures(b,r,c,sign):
    """Sequências completas de captura a partir de (r,c).

    Regras brasileiras: as peças capturadas só saem do tabuleiro no fim da jogada (continuam
    bloqueando o caminho), nenhuma peça é capturada duas vezes e a promoção só vale se a jogada
    terminar na última fileira (um homem que chega lá e ainda pode capturar continua como homem).
    """
    start=(r,c);king=abs(b[r][c])==2
    def occ(rr,cc):return 0 if (rr,cc)==start else b[rr][cc]
    def walk(pr,pc,taken):
        out=[]
        for dr in (-1,1):
            for dc in (-1,1):
                if not king:
                    mr,mc,lr,lc=pr+dr,pc+dc,pr+2*dr,pc+2*dc
                    lands=[((lr,lc),(mr,mc))] if (inside(lr,lc) and (mr,mc) not in taken and occ(mr,mc)*sign<0 and occ(lr,lc)==0) else []
                else:
                    lands=[];rr,cc=pr+dr,pc+dc;found=None
                    while inside(rr,cc):
                        if (rr,cc) in taken:break
                        v=occ(rr,cc)
                        if v*sign>0:break
                        if v*sign<0:
                            if found is not None:break
                            found=(rr,cc)
                        elif found is not None:lands.append(((rr,cc),found))
                        rr+=dr;cc+=dc
                for land,cap in lands:
                    tail=walk(land[0],land[1],taken|{cap})
                    if tail:out.extend(([(pr,pc)]+path,[cap]+caps) for path,caps in tail)
                    else:out.append(([(pr,pc),land],[cap]))
        return out
    return walk(r,c,frozenset())

def possible(b,turn):
    take=[];quiet=[]
    for r in range(8):
        for c in range(8):
            p=b[r][c]
            if p*turn<=0:continue
            take+=captures(b,r,c,turn)
            for dr in (-1,1):
                if abs(p)==1 and dr!=-turn:continue
                for dc in (-1,1):
                    rr,cc=r+dr,c+dc
                    while inside(rr,cc) and b[rr][cc]==0:
                        quiet.append(([(r,c),(rr,cc)],[]))
                        if abs(p)==1:break
                        rr+=dr;cc+=dc
    if take:
        max_n=max(len(caps) for _,caps in take)
        return [m for m in take if len(m[1])==max_n]
    return quiet

def perform(b,move):
    path,taken=move;rr,cc=path[0];er,ec=path[-1];p=b[rr][cc]
    bb=[r[:] for r in b];bb[rr][cc]=0
    for r,c in taken:bb[r][c]=0
    if abs(p)==1 and er==(0 if p>0 else 7):p=2 if p>0 else -2
    bb[er][ec]=p
    return bb

def score(b):return sum((100 if abs(v)==1 else 290)*(1 if v>0 else -1) for row in b for v in row)

class CheckersScene(Scene):
    def __init__(self,scores):super().__init__();self.scores=scores;self.mode=None;self.level=0;self.thinking=ThinkingTask();self.request_token=-1;self.reset()
    def reset(self):
        self.thinking.invalidate();self.request_token=-1
        self.board=initial();self.turn=1;self.selected=None;self.moves=0;self.ai_delay=.5;self.winner=None;self.saved=False;self.elapsed=0.0;self.last=None;self.fx.clear()
    def on_enter(self):self.mode=None;self.reset()
    def on_exit(self):
        self.thinking.invalidate();self.record()
    def record(self):
        if self.saved or self.winner is None:return
        self.saved=True
        result = 'Empate' if self.winner == 0 else ('Vitória' if self.winner == 1 else 'Derrota')
        self.scores.add_match('checkers', result, 'Computador' if self.mode == 'ai' else 'Local',
                              DIFFICULTIES[self.level] if self.mode == 'ai' else '-',self.moves,self.elapsed)
    def square_center(self,r,c):return (BX+c*SZ+SZ//2,BY+r*SZ+SZ//2)
    def fx_move(self,m):
        """Efeitos da jogada: faíscas no destino, explosão nas peças capturadas, coroação."""
        path,taken=m;self.last=(path[0],path[-1]);er,ec=path[-1];piece=self.board[path[0][0]][path[0][1]]
        x,y=self.square_center(er,ec)
        self.fx.burst(x,y,WHITE,count=6,speed=110,size=3,life=0.35)
        for r,c in taken:
            v=self.board[r][c];cx,cy=self.square_center(r,c)
            self.fx.burst(cx,cy,(240,242,250) if v>0 else (167,139,250),count=18,speed=260,size=5,life=0.7)
        if taken:
            self.fx.shake(2+2*len(taken))
            if len(taken)>1:self.fx.text(x,y-34,f'x{len(taken)} CAPTURAS!',WARN,'h2',life=1.1,rise=36)
        if abs(piece)==1 and er==(0 if piece>0 else 7):
            self.fx.burst(x,y,WARN,count=26,speed=300,size=5,life=0.9);self.fx.text(x,y-34,'DAMA!',WARN,'h2',life=1.1,rise=36)
    def fx_end(self):
        if self.winner==0:return
        good=(self.winner==1) or self.mode=='local'
        self.fx.flash_screen(GOOD if good else BAD,0.3);self.fx.shake(0 if good else 10)
        for _ in range(4):self.fx.burst(450,330,GOOD if good else BAD,count=24,speed=380,size=5,life=1.0)
    def available(self):return possible(self.board,self.turn) if self.winner is None else []
    def move(self,m):
        self.fx_move(m);self.board=perform(self.board,m);self.moves+=1;self.turn=-self.turn;self.selected=None
        if self.moves>=160:self.winner=0
        elif not possible(self.board,self.turn):self.winner=-self.turn
        if self.winner is not None:self.record();self.fx_end()
        self.ai_delay=.45
    def handle_event(self,e):
        if e.type==pygame.KEYDOWN:
            if e.key==pygame.K_ESCAPE:
                if self.mode:self.mode=None;self.reset()
                else:return 'menu'
            elif self.mode is None and e.key in (pygame.K_1,pygame.K_2):self.mode='ai' if e.key==pygame.K_1 else 'local';self.reset()
            elif self.mode is None and e.key==pygame.K_3:self.level=(self.level+1)%4
            elif self.mode and e.key==pygame.K_r:self.reset()
        if e.type==pygame.MOUSEBUTTONDOWN and e.button==1 and self.mode and self.winner is None:
            if self.mode=='ai' and self.turn==-1:return
            c=(e.pos[0]-BX)//SZ;r=(e.pos[1]-BY)//SZ
            if not inside(r,c):return
            options=self.available()
            if self.selected:
                dest=[m for m in options if m[0][0]==self.selected and m[0][-1]==(r,c)]
                if dest:self.move(dest[0]);return
            self.selected=(r,c) if any(m[0][0]==(r,c) for m in options) else None
    def evaluate(self, b):
        """Positive is good for black, the computer."""
        val=0
        for r in range(8):
            for c in range(8):
                p=b[r][c]
                if not p:continue
                material=115 if abs(p)==1 else 340
                center=12-(abs(3.5-r)+abs(3.5-c))*2
                advance=(r if p<0 else 7-r)*3 if abs(p)==1 else 0
                edge=5 if c in (0,7) else 0
                val+=(1 if p<0 else -1)*(material+center+advance+edge)
        return val

    def search(self, board, turn, depth, alpha, beta, budget):
        budget[0]+=1
        if budget[0]>=budget[1] or depth==0:return self.evaluate(board)
        moves=possible(board,turn)
        if not moves:return -100000 if turn==-1 else 100000
        # Captures first, then promising static evaluations.
        moves.sort(key=lambda m: (len(m[1]), -self.evaluate(perform(board,m)) if turn==-1 else self.evaluate(perform(board,m))),reverse=True)
        if turn==-1:
            best=-10**9
            for m in moves:
                best=max(best,self.search(perform(board,m),1,depth-1,alpha,beta,budget))
                alpha=max(alpha,best)
                if beta<=alpha or budget[0]>=budget[1]:break
            return best
        best=10**9
        for m in moves:
            best=min(best,self.search(perform(board,m),-1,depth-1,alpha,beta,budget))
            beta=min(beta,best)
            if beta<=alpha or budget[0]>=budget[1]:break
        return best

    def update(self,dt):
        if self.mode and self.winner is None:self.elapsed+=dt
        if self.mode!='ai' or self.turn!=-1 or self.winner is not None:return
        self.ai_delay-=dt
        if self.ai_delay>0:return
        result=self.thinking.poll()
        if result is not None:
            state,move=result
            if state=='ok' and move in self.available() and self.request_token==self.thinking.token:
                self.move(move)
            else:
                # If the search failed, play a legal fallback rather than freeze.
                opts=self.available()
                if opts and self.request_token==self.thinking.token:self.move(random.choice(opts))
            self.request_token=-1
        elif self.thinking.future is None and self.request_token==-1:
            snapshot=[row[:] for row in self.board]
            if self.thinking.submit(choose_checkers,snapshot,self.level,possible,perform):
                self.request_token=self.thinking.token

    def draw(self,s):
        super().draw(s);draw_text(s,'DAMAS',FONTS['h1'],WHITE,center=(450,36))
        if self.mode is None:
            draw_text(s,'1 — Contra computador',FONTS['h1'],GOOD,center=(450,225))
            draw_text(s,'2 — Duas pessoas no mesmo PC',FONTS['h1'],ACCENT,center=(450,295))
            draw_text(s,f'3 — Dificuldade: {DIFFICULTIES[self.level]}',FONTS['h2'],WARN,center=(450,365))
            draw_text(s,'ESC — Menu principal',FONTS['body'],MUTED,center=(450,510));return
        moves=self.available();dest={m[0][-1] for m in moves if self.selected and m[0][0]==self.selected}
        frame=pygame.Rect(BX-10,BY-10,SZ*8+20,SZ*8+20)
        draw_glow(s,frame.center,330,GOOD if self.turn==1 else ACCENT_2)
        pygame.draw.rect(s,(42,34,30),frame,border_radius=12);pygame.draw.rect(s,(120,96,70),frame,3,border_radius=12)
        for i in range(8):
            draw_text(s,'abcdefgh'[i],FONTS['label'],MUTED,center=(BX+i*SZ+SZ//2,BY+SZ*8+20))
            draw_text(s,str(8-i),FONTS['label'],MUTED,center=(BX-22,BY+i*SZ+SZ//2))
        for r in range(8):
            for c in range(8):
                rect=pygame.Rect(BX+c*SZ,BY+r*SZ,SZ,SZ)
                pygame.draw.rect(s,(231,210,174) if (r+c)%2==0 else (96,117,128),rect)
                if self.last and (r,c) in self.last:pygame.draw.rect(s,(255,226,120),rect.inflate(-4,-4),3)
                if self.selected==(r,c):pygame.draw.rect(s,WARN,rect,4)
                if (r,c) in dest:pygame.draw.circle(s,GOOD,rect.center,7)
                v=self.board[r][c]
                if v:
                    cx,cy=rect.center;body=(241,243,239) if v>0 else (29,38,55)
                    if self.selected==(r,c):draw_glow(s,(cx,cy),46,WARN)
                    pygame.draw.circle(s,(20,24,40),(cx+2,cy+4),21)
                    pygame.draw.circle(s,lerp_color(body,(0,0,0),.28),(cx,cy),21)
                    pygame.draw.circle(s,body,(cx,cy-1),18)
                    pygame.draw.circle(s,lerp_color(body,WHITE,.4),(cx-6,cy-7),4)
                    pygame.draw.circle(s,(76,85,106),(cx,cy),21,2)
                    if abs(v)==2:pygame.draw.polygon(s,WARN,[(cx-9,cy+6),(cx-9,cy-5),(cx-4,cy),(cx,cy-8),(cx+4,cy),(cx+9,cy-5),(cx+9,cy+6)])
        status='Empate' if self.winner==0 else ('Vencedor: Brancas' if self.winner==1 else 'Vencedor: Pretas') if self.winner else ('Vez: Brancas' if self.turn==1 else 'Vez: Pretas')
        draw_text(s,status + ('  •  Pensando...' if self.mode=='ai' and self.turn==-1 and self.thinking.future else ''),FONTS['h2'],WHITE,center=(450,562))
        st=self.scores.stats('checkers')
        draw_text(s,f'Placar: {st["vitorias"]} V  {st["empates"]} E  {st["derrotas"]} D  |  {DIFFICULTIES[self.level]}',FONTS['small'],ACCENT,center=(450,585))
        if any(m[1] for m in moves):draw_text(s,'Captura obrigatória: maior sequência',FONTS['small'],WARN,center=(450,605))
        draw_text(s,'Clique peça e destino | R reinicia | ESC seleção',FONTS['small'],MUTED,center=(450,623))
