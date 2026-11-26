"""Loop principal da aplicação; funções dos jogos permanecem nos módulos games/."""
import pygame
from core.shared import FPS, init_fonts, ScoreBoard
from app.display import DisplayManager
from app.game_registry import create_game_scenes
from app.scene_manager import SceneManager
from app.screens import MenuScene, ScoresScene
from app.preferences import load_settings,save_settings
from app.experience import Experience


def main():
    pygame.init()
    settings=load_settings()
    experience=Experience(settings["muted"])
    pygame.display.set_caption('Reflex Lab Ultimate — F11 tela cheia / janela')
    manager = None
    try:
        display=DisplayManager(fullscreen=settings["fullscreen"])
        clock=pygame.time.Clock()
        init_fonts()
        scores=ScoreBoard()
        scenes={'menu':MenuScene(scores),'scores':ScoresScene(scores)}
        scenes.update(create_game_scenes(scores))
        manager=SceneManager(scenes)
        running=True
        while running:
            dt=min(clock.tick(FPS)/1000,.05)
            display.refresh_mouse_position()
            for event in pygame.event.get():
                if event.type==pygame.QUIT:
                    running=False
                    break
                if event.type==pygame.KEYDOWN and event.key==pygame.K_F1:
                    experience.help=not experience.help
                    continue
                if event.type==pygame.KEYDOWN and event.key==pygame.K_m:
                    experience.muted=not experience.muted
                    settings['muted']=experience.muted
                    save_settings(settings)
                    continue
                if event.type==pygame.KEYDOWN and event.key==pygame.K_F11:
                    display.toggle_fullscreen()
                    settings['fullscreen']=display.fullscreen
                    save_settings(settings)
                    continue
                if event.type==pygame.VIDEORESIZE and not display.fullscreen:
                    display.resize(event.w,event.h)
                    continue
                if event.type in (pygame.MOUSEMOTION,pygame.MOUSEBUTTONDOWN,pygame.MOUSEBUTTONUP):
                    event=display.translate_mouse_event(event)
                    if event is None:
                        continue
                if experience.help:
                    if event.type==pygame.KEYDOWN and event.key==pygame.K_ESCAPE:
                        experience.help=False
                    continue
                if event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
                    experience.sound_click()
                if not manager.handle_event(event):
                    running=False
                    break
            if running:
                if not experience.help:
                    manager.update(dt)
                manager.draw(display.canvas)
                experience.draw(display.canvas)
                display.present(manager.shake_offset())
    finally:
        if manager is not None:
            manager.close()
        pygame.quit()
