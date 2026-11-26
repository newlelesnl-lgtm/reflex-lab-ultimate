"""Inspetor de Documentos: compare o documento com o cadastro e decida antes do tempo acabar."""
import datetime
import random
import string
import pygame
from core.shared import *
from core.arcade import ArcadeScene

NAMES = ['ANA', 'JOAO', 'LIA', 'PEDRO', 'MARA', 'CAIO', 'BRUNO', 'CLARA', 'DIEGO', 'ELISA',
         'FABIO', 'GABRIELA', 'HELENA', 'IGOR', 'JULIA', 'LUCAS', 'MARTA', 'NUNO', 'OLGA', 'PAULO']
TODAY = datetime.date.today()


def fmt_date_br(d):
    return d.strftime('%d/%m/%Y')


class InspectorScene(ArcadeScene):
    mode = 'inspector'
    title = 'Inspetor de Documentos'
    duration = 90
    APPROVE = pygame.Rect(190, 520, 230, 62)
    REJECT = pygame.Rect(480, 520, 230, 62)

    def setup(self):
        self.message = 'A / → aprovar  |  N / ← rejeitar'
        self.lives = 3
        self.feedback = ''
        self.feedback_color = GOOD
        self.feedback_t = 0.0
        self.new_doc()

    # --- regras e geração -------------------------------------------------------
    def limit(self):
        """Tempo (s) para decidir cada documento: diminui com o nível."""
        return max(3.5, 9.0 - 0.6 * self.level)

    def rules(self):
        rules = ['nome e código iguais']
        if self.level >= 2:
            rules.append('validade em dia')
        if self.level >= 3:
            rules.append('nascimento igual')
        return rules

    def mutate_name(self, name):
        if self.level < 3:                                        # nome totalmente diferente
            return random.choice([n for n in NAMES if n != name])
        i = random.randrange(len(name))                           # nível 3+: uma letra trocada
        return name[:i] + random.choice([c for c in string.ascii_uppercase if c != name[i]]) + name[i + 1:]

    def mutate_code(self, code):
        i = random.randrange(len(code))
        pool = string.digits if code[i].isdigit() else string.ascii_uppercase
        return code[:i] + random.choice([c for c in pool if c != code[i]]) + code[i + 1:]

    def new_doc(self):
        name = random.choice(NAMES)
        code = ''.join(random.choices(string.ascii_uppercase, k=2)) + ''.join(random.choices(string.digits, k=3))
        birth = datetime.date(random.randint(1960, 2005), random.randint(1, 12), random.randint(1, 28))
        self.record = {'name': name, 'code': code, 'birth': birth}
        self.doc = dict(self.record, expiry=TODAY + datetime.timedelta(days=random.randint(40, 900)))
        self.reason = ''
        if random.random() < 0.5:                                 # documento inválido
            kinds = ['name', 'code'] + (['expired'] if self.level >= 2 else []) + (['birth'] if self.level >= 3 else [])
            kind = random.choice(kinds)
            if kind == 'name':
                self.doc['name'], self.reason = self.mutate_name(name), 'nome diferente'
            elif kind == 'code':
                self.doc['code'], self.reason = self.mutate_code(code), 'código diferente'
            elif kind == 'expired':
                self.doc['expiry'], self.reason = TODAY - datetime.timedelta(days=random.randint(1, 400)), 'documento vencido'
            else:
                shift = random.choice([-1, 1]) * random.randint(1, 60)
                self.doc['birth'], self.reason = birth + datetime.timedelta(days=shift), 'nascimento diferente'
        self.valid = not self.reason
        self.timer = self.limit()

    # --- decisão ------------------------------------------------------------------
    def decide(self, approve, timeout=False):
        center = self.APPROVE.center if approve else self.REJECT.center
        detail = self.reason or 'documento válido'
        if timeout:
            self.errors += 1
            self.lives -= 1
            self.feedback, self.feedback_color = 'Tempo esgotado!', BAD
            self.blunder(450, 400)
        elif approve == self.valid:
            self.hits += 1
            self.level = 1 + self.hits // 6
            self.feedback, self.feedback_color = f'Correto: {detail}', GOOD
            self.celebrate(650, 330, GOOD)
        else:
            self.errors += 1
            self.lives -= 1
            self.feedback, self.feedback_color = f'Errado: {detail}', BAD
            self.blunder(center[0], center[1])
        self.feedback_t = 1.4
        if self.lives <= 0:
            self.finish()
        else:
            self.new_doc()

    def input(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_a, pygame.K_RIGHT):
                self.decide(True)
            elif e.key in (pygame.K_n, pygame.K_LEFT):
                self.decide(False)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.APPROVE.collidepoint(e.pos):
                self.decide(True)
            elif self.REJECT.collidepoint(e.pos):
                self.decide(False)

    def tick(self, dt):
        self.feedback_t = max(0.0, self.feedback_t - dt)
        self.timer -= dt
        if self.timer <= 0:
            self.decide(False, timeout=True)

    # --- desenho ------------------------------------------------------------------
    def draw_card(self, s, rect, heading, color, rows):
        pygame.draw.rect(s, (22, 26, 48), rect.move(4, 5), border_radius=14)          # sombra
        pygame.draw.rect(s, (236, 238, 246), rect, border_radius=14)                  # papel
        head = pygame.Rect(rect.x, rect.y, rect.width, 38)
        pygame.draw.rect(s, color, head, border_top_left_radius=14, border_top_right_radius=14)
        draw_text(s, heading, FONTS['small'], DARK, center=head.center)
        for i, (label, value) in enumerate(rows):
            y = rect.y + 78 + i * 44
            draw_text(s, label, FONTS['label'], (110, 116, 140), topleft=(rect.x + 22, y - 14))
            draw_text(s, value, FONTS['h2'], DARK, topleft=(rect.x + 22, y))

    def playfield(self, s):
        draw_text(s, 'Regras: ' + '  •  '.join(self.rules()), FONTS['small'], WARN, center=(450, 134))
        draw_text(s, f'Hoje: {fmt_date_br(TODAY)}', FONTS['small'], MUTED, center=(450, 156))

        rec = [('NOME', self.record['name']), ('CÓDIGO', self.record['code'])]
        doc = [('NOME', self.doc['name']), ('CÓDIGO', self.doc['code'])]
        if self.level >= 2:
            doc.append(('VALIDADE', fmt_date_br(self.doc['expiry'])))
        if self.level >= 3:
            rec.append(('NASCIMENTO', fmt_date_br(self.record['birth'])))
            doc.append(('NASCIMENTO', fmt_date_br(self.doc['birth'])))
        self.draw_card(s, pygame.Rect(70, 178, 360, 250), 'CADASTRO', ACCENT, rec)
        self.draw_card(s, pygame.Rect(470, 178, 360, 250), 'DOCUMENTO APRESENTADO', ACCENT_2, doc)

        # Barra de tempo do documento atual
        frac = max(0.0, self.timer / self.limit())
        pygame.draw.rect(s, PANEL, (70, 452, 760, 12), border_radius=6)
        pygame.draw.rect(s, danger_color(1 - frac), (70, 452, int(760 * frac), 12), border_radius=6)

        for rect, label, color in ((self.APPROVE, 'APROVAR (A)', GOOD), (self.REJECT, 'REJEITAR (N)', BAD)):
            draw_glow(s, rect.center, 120, color)
            pygame.draw.rect(s, PANEL, rect, border_radius=14)
            pygame.draw.rect(s, color, rect, 3, border_radius=14)
            draw_text(s, label, FONTS['h2'], color, center=rect.center)
        if self.feedback_t > 0:
            draw_text(s, self.feedback, FONTS['h2'], self.feedback_color, center=(450, 490))
