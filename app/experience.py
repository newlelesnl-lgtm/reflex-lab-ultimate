"""App-wide visual help and small synthesized UI sound effects (optional)."""
import math
import array
import pygame
from core.shared import WIDTH,HEIGHT,FONTS,draw_text,WHITE,MUTED,ACCENT,PANEL

class Experience:
    def __init__(self, muted=False):
        self.muted=muted
        self.help=False
        self.sound=None
        try:
            if pygame.mixer.get_init():
                rate=pygame.mixer.get_init()[0]
                duration=.075
                buf=array.array('h',(int(8000*math.sin(2*math.pi*660*i/rate)*(1-i/(duration*rate))) for i in range(int(rate*duration))))
                self.sound=pygame.mixer.Sound(buffer=buf.tobytes())
                self.sound.set_volume(.12)
        except (pygame.error,ValueError):pass

    def sound_click(self):
        if not self.muted and self.sound:self.sound.play()

    def draw(self,canvas):
        if not self.help:
            draw_text(canvas,'F1 ajuda  |  F11 tela cheia  |  M som',FONTS['label'],MUTED,topright=(WIDTH-8,10))
            return
        shade=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA)
        shade.fill((4,7,18,215));canvas.blit(shade,(0,0))
        pygame.draw.rect(canvas,PANEL,(145,135,610,380),border_radius=20)
        pygame.draw.rect(canvas,ACCENT,(145,135,610,380),2,border_radius=20)
        draw_text(canvas,'AJUDA E CONTROLES',FONTS['h1'],WHITE,center=(450,185))
        for i,line in enumerate((
            'F1  —  Mostrar/ocultar ajuda',
            'F11 —  Alternar tela cheia e janela',
            'M   —  Ativar ou silenciar efeitos sonoros',
            'ESC —  Voltar, conforme o jogo',
            'R   —  Reiniciar partida (na maioria dos jogos)',
            'Damas e Xadrez: 1 contra PC; 2 multiplayer local',
            'Seleção de dificuldade: tecla 3 (Easy até Broken)',
            'Os recordes ficam salvos em arquivo JSON.'
        )):
            draw_text(canvas,line,FONTS['body'],WHITE,topleft=(177,225+i*32))
        draw_text(canvas,'F1 ou ESC fecha esta janela',FONTS['small'],MUTED,center=(450,492))
