"""Resolução virtual e conversão de eventos do mouse."""
import pygame
from core.shared import WIDTH, HEIGHT, set_virtual_mouse_pos

def display_viewport(size):
    """Mantém proporção 900x650, sem distorcer o tabuleiro ou mudar a física."""
    sw, sh = size
    scale = min(sw / WIDTH, sh / HEIGHT)
    w, h = max(1, round(WIDTH * scale)), max(1, round(HEIGHT * scale))
    return pygame.Rect((sw-w)//2, (sh-h)//2, w, h)


def to_virtual(pos, viewport):
    """Converte cliques do monitor para as coordenadas usadas por todos os jogos."""
    x = int((pos[0]-viewport.x)*WIDTH/viewport.w)
    y = int((pos[1]-viewport.y)*HEIGHT/viewport.h)
    return x, y




class DisplayManager:
    def __init__(self, fullscreen=True):
        self.fullscreen=fullscreen
        self.screen=self._open()
        self.canvas=pygame.Surface((WIDTH,HEIGHT)).convert()

    def _open(self):
        if self.fullscreen:
            return pygame.display.set_mode((0,0), pygame.FULLSCREEN)
        return pygame.display.set_mode((WIDTH,HEIGHT), pygame.RESIZABLE)

    @property
    def viewport(self):
        return display_viewport(self.screen.get_size())

    def toggle_fullscreen(self):
        self.fullscreen=not self.fullscreen
        self.screen=self._open()
        self.refresh_mouse_position()

    def resize(self,width,height):
        if not self.fullscreen:
            self.screen=pygame.display.set_mode((max(WIDTH,width),max(HEIGHT,height)),pygame.RESIZABLE)
            self.refresh_mouse_position()

    def refresh_mouse_position(self):
        set_virtual_mouse_pos(to_virtual(pygame.mouse.get_pos(),self.viewport))

    def translate_mouse_event(self,event):
        vp=self.viewport
        pos=to_virtual(event.pos,vp)
        set_virtual_mouse_pos(pos)
        payload=dict(event.dict)
        payload['pos']=pos
        if event.type==pygame.MOUSEMOTION:
            payload['rel']=(int(event.rel[0]*WIDTH/vp.w),int(event.rel[1]*HEIGHT/vp.h))
        if event.type in (pygame.MOUSEBUTTONDOWN,pygame.MOUSEBUTTONUP) and not (0<=pos[0]<WIDTH and 0<=pos[1]<HEIGHT):
            return None
        return pygame.event.Event(event.type,payload)

    def present(self,offset=(0,0)):
        vp=self.viewport
        dest=(vp.x+offset[0],vp.y+offset[1])
        self.screen.fill((0,0,0))
        if vp.size==(WIDTH,HEIGHT):
            self.screen.blit(self.canvas,dest)
        else:
            self.screen.blit(pygame.transform.smoothscale(self.canvas,vp.size),dest)
        pygame.display.flip()
