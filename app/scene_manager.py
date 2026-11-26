"""Gerencia o ciclo de vida das cenas sem conhecer jogos específicos."""

class SceneManager:
    def __init__(self, scenes, initial='menu'):
        if initial not in scenes:
            raise KeyError(f'Cena inicial inválida: {initial}')
        self.scenes = dict(scenes)
        self.name = initial
        self.current = self.scenes[initial]
        self.closed = False
        self.current.on_enter()

    def handle_event(self, event):
        """Retorna False quando a aplicação precisa encerrar."""
        destination = self.current.handle_event(event)
        if destination == 'quit':
            return False
        if destination and destination in self.scenes and destination != self.name:
            self.change(destination)
        return True

    def change(self, name):
        if name not in self.scenes:
            raise KeyError(f'Cena não registrada: {name}')
        if name == self.name:
            return
        next_scene = self.scenes[name]
        self.current.on_exit()
        self.name = name
        self.current = next_scene
        self._fx_call('clear')           # limpa partículas e textos da cena anterior
        self.current.on_enter()

    def update(self, dt):
        self.current.update(dt)
        self._fx_call('update', dt)

    def draw(self, canvas):
        self.current.draw(canvas)
        self._fx_call('draw', canvas)    # partículas, textos flutuantes e clarões por cima da cena

    def shake_offset(self):
        """Deslocamento (px) da tremida de tela da cena atual."""
        fx = getattr(self.current, 'fx', None)
        return fx.offset() if fx else (0, 0)

    def _fx_call(self, method, *args):
        """Chama o efeito da cena atual, se ela tiver (cenas simples não precisam de fx)."""
        fx = getattr(self.current, 'fx', None)
        if fx:
            getattr(fx, method)(*args)

    def close(self):
        if not self.closed:
            self.closed = True
            self.current.on_exit()
