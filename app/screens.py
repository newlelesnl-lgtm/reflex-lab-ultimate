"""Menu e placar, separados do loop principal."""
import math
import pygame
from core.shared import *
from app.game_registry import ORDER, DESCRIPTIONS, PAGE_COUNT

class MenuScene(Scene):
    def __init__(self,scores):super().__init__();self.scores=scores;self.page=0
    def handle_event(self,e):
        if e.type==pygame.KEYDOWN:
            if e.key==pygame.K_ESCAPE:return 'quit'
            if e.key==pygame.K_p:return 'scores'
            if e.key in (pygame.K_RIGHT,pygame.K_TAB):self.page=(self.page+1)%PAGE_COUNT
            if e.key==pygame.K_LEFT:self.page=(self.page-1)%PAGE_COUNT
            if e.key in (pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4,pygame.K_5):return ORDER[self.page*5+e.key-pygame.K_1] if self.page*5+e.key-pygame.K_1<len(ORDER) else None
        if e.type==pygame.MOUSEBUTTONDOWN and e.button==1:
            for k in range(5):
                if self.page*5+k<len(ORDER) and pygame.Rect(145,196+k*72,610,61).collidepoint(e.pos):return ORDER[self.page*5+k]
            if pygame.Rect(600,580,190,42).collidepoint(e.pos):self.page=(self.page+1)%PAGE_COUNT
        return None
    def draw(self,s):
        super().draw(s)
        t=pygame.time.get_ticks()/1000
        draw_glow(s,(450,70),200,lerp_color(ACCENT,ACCENT_2,(math.sin(t*0.8)+1)/2))
        draw_text(s,'REFLEX LAB',FONTS['title'],WHITE,center=(450,64))
        draw_text(s,'U L T I M A T E',FONTS['h2'],ACCENT_2,center=(450,120))
        draw_text(s,f'{len(ORDER)} jogos  •  Página {self.page+1}/{PAGE_COUNT}',FONTS['small'],MUTED,center=(450,158))
        mouse=virtual_mouse_pos()
        for k in range(5):
            idx=self.page*5+k
            if idx>=len(ORDER):continue
            mode=ORDER[idx];name,color=MODE_INFO[mode]
            rect=pygame.Rect(145,196+k*72,610,61)
            hover=rect.collidepoint(mouse)
            if hover:
                draw_glow(s,rect.center,230,color)
                rect=rect.inflate(14,4)
            pygame.draw.rect(s,lerp_color(PANEL,color,0.16) if hover else PANEL,rect,border_radius=13)
            pygame.draw.rect(s,color,rect,3 if hover else 2,border_radius=13)
            badge=pygame.Rect(rect.x+14,rect.y+11,38,rect.height-22)
            pygame.draw.rect(s,color,badge,border_radius=9)
            draw_text(s,str(k+1),FONTS['value'],DARK,center=badge.center)
            draw_text(s,name,FONTS['h2'],WHITE,midleft=(rect.x+72,rect.centery-11))
            draw_text(s,DESCRIPTIONS[idx],FONTS['small'],MUTED,midleft=(rect.x+74,rect.centery+16))
            if mode in ('checkers','chess'):
                st=self.scores.stats(mode)
                best=f"{st['vitorias']}V {st['empates']}E {st['derrotas']}D"
            else:
                best=f'{self.scores.best_hits(mode)} pts'
            draw_text(s,best,FONTS['small'],color,midright=(rect.right-20,rect.centery))
        draw_text(s,'1-5 jogar  |  ← → trocar página  |  P placar  |  F1 ajuda  |  ESC sair',FONTS['small'],MUTED,center=(450,620))

class ScoresScene(Scene):
    """All games accessible through pages; one selected game's detailed history."""
    def __init__(self,scores):
        super().__init__();self.scores=scores;self.page=0;self.selected=ORDER[0]
    def on_enter(self):self.page=0;self.selected=ORDER[0]
    def handle_event(self,e):
        if e.type==pygame.KEYDOWN:
            if e.key==pygame.K_ESCAPE:return 'menu'
            if e.key in (pygame.K_RIGHT,pygame.K_TAB):self.page=(self.page+1)%PAGE_COUNT;self.selected=ORDER[self.page*5]
            if e.key==pygame.K_LEFT:self.page=(self.page-1)%PAGE_COUNT;self.selected=ORDER[self.page*5]
            if pygame.K_1<=e.key<=pygame.K_5:
                idx=self.page*5+e.key-pygame.K_1
                if idx<len(ORDER):self.selected=ORDER[idx]
        if e.type==pygame.MOUSEBUTTONDOWN and e.button==1:
            x,y=e.pos
            if pygame.Rect(590,590,220,42).collidepoint(x,y):self.page=(self.page+1)%PAGE_COUNT;self.selected=ORDER[self.page*5]
            elif pygame.Rect(80,590,220,42).collidepoint(x,y):self.page=(self.page-1)%PAGE_COUNT;self.selected=ORDER[self.page*5]
            else:
                for i in range(5):
                    idx=self.page*5+i
                    if idx<len(ORDER) and pygame.Rect(22,128+i*85,265,73).collidepoint(x,y):self.selected=ORDER[idx]
        return None
    def draw(self,s):
        super().draw(s)
        draw_text(s,'PLACAR E HISTÓRICO',FONTS['h1'],WHITE,center=(450,52))
        draw_text(s,'Escolha um jogo à esquerda para ver os resultados',FONTS['small'],MUTED,center=(450,87))
        for i in range(5):
            idx=self.page*5+i
            if idx>=len(ORDER):continue
            mode=ORDER[idx];name,color=MODE_INFO[mode]
            rect=pygame.Rect(22,128+i*85,265,73)
            pygame.draw.rect(s,PANEL,rect,border_radius=11)
            pygame.draw.rect(s,color if mode==self.selected else PANEL_LINE,rect,3 if mode==self.selected else 1,border_radius=11)
            draw_text(s,str(i+1)+'  '+name,FONTS['small'],WHITE,topleft=(35,rect.y+11))
            draw_text(s,f'{len(self.scores.top(mode))} resultados salvos',FONTS['label'],MUTED,topleft=(57,rect.y+44))
        mode=self.selected;name,color=MODE_INFO[mode]
        rect=pygame.Rect(305,126,571,438)
        pygame.draw.rect(s,PANEL,rect,border_radius=14);pygame.draw.rect(s,color,rect,2,border_radius=14)
        draw_text(s,name,FONTS['h2'],WHITE,topleft=(326,145))
        entries=self.scores.top(mode,10)
        if mode in ('checkers','chess'):
            st=self.scores.stats(mode)
            draw_text(s,f'Vitórias {st["vitorias"]}   Empates {st["empates"]}   Derrotas {st["derrotas"]}',FONTS['small'],GOOD,topleft=(326,182))
        else:
            draw_text(s,'TOP 10 — pontos, erros, nível e duração',FONTS['small'],MUTED,topleft=(326,184))
        if not entries:draw_text(s,'Sem partidas registradas.',FONTS['body'],MUTED,topleft=(326,252))
        for j,e in enumerate(entries[:10]):
            y=215+j*32
            if j%2==0:pygame.draw.rect(s,(40,48,76),(317,y-2,547,31),border_radius=5)
            if mode in ('checkers','chess') and e.get('resultado'):
                diff=e.get('dificuldade','');op=e.get('adversario','')
                msg=f'{e["resultado"]} | {op} {diff}'
            else:
                msg=f'{e["acertos"]} pts | {e["erros"]} erros | nível {e["nivel"] or "-"}'
            draw_text(s,f'{j+1:>2}. {msg}',FONTS['small'],WHITE,topleft=(325,y+3))
            draw_text(s,e['data'][8:10]+'/'+e['data'][5:7],FONTS['label'],MUTED,topright=(850,y+5))
        draw_text(s,f'Página {self.page+1}/{PAGE_COUNT}   |   1-5 selecionar  |  ← → páginas  |  ESC menu',FONTS['small'],MUTED,center=(450,610))

