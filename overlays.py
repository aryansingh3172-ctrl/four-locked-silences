"""Interactive tactile Escape-Room puzzle overlays (mouse + keyboard friendly)."""

from __future__ import annotations

import math
from typing import Callable, List, Optional, Tuple

import pygame

from constants import RUNE_SYMBOLS, VIRTUAL_H, VIRTUAL_W
from renderer import Renderer, draw_rune_symbol


class BaseOverlay:
    """Base modal overlay dimmed over the active room."""

    def __init__(self, title: str, subtitle: str = "") -> None:
        self.title = title
        self.subtitle = subtitle
        self.done = False
        self.solved = False
        self.time = 0.0
        self.feedback = ""
        self.feedback_timer = 0.0

    def update(self, dt: float) -> None:
        self.time += dt
        if self.feedback_timer > 0.0:
            self.feedback_timer = max(0.0, self.feedback_timer - dt)

    def show_feedback(self, msg: str, duration: float = 2.0) -> None:
        self.feedback = msg
        self.feedback_timer = duration

    def handle_event(self, event: pygame.event.Event, sound, virtual_pos: Tuple[int, int]) -> None:
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_e):
            self.done = True

    def draw_frame(self, surf: pygame.Surface, renderer: Renderer, w: int, h: int) -> pygame.Rect:
        dim = pygame.Surface((VIRTUAL_W, VIRTUAL_H), pygame.SRCALPHA)
        dim.fill((6, 7, 9, 198))
        surf.blit(dim, (0, 0))

        rect = pygame.Rect(VIRTUAL_W // 2 - w // 2, VIRTUAL_H // 2 - h // 2, w, h)
        pygame.draw.rect(surf, (18, 20, 23), rect, border_radius=10)
        pygame.draw.rect(surf, (176, 180, 186), rect, width=2, border_radius=10)
        pygame.draw.rect(surf, (78, 82, 88), rect.inflate(-14, -14), width=1, border_radius=6)

        t_surf = renderer.font_chapter.render(self.title, True, (240, 242, 246))
        surf.blit(t_surf, (rect.centerx - t_surf.get_width() // 2, rect.top + 26))
        if self.subtitle:
            s_surf = renderer.font_sub.render(self.subtitle, True, (182, 188, 196))
            surf.blit(s_surf, (rect.centerx - s_surf.get_width() // 2, rect.top + 68))

        close_hint = renderer.font_small.render("[ESC] Close", True, (150, 156, 164))
        surf.blit(close_hint, (rect.right - close_hint.get_width() - 24, rect.bottom - 34))

        if self.feedback_timer > 0.0 and self.feedback:
            fb = renderer.font_ui.render(self.feedback, True, (244, 224, 184))
            surf.blit(fb, (rect.centerx - fb.get_width() // 2, rect.bottom - 68))
        return rect

    def draw(self, surf: pygame.Surface, renderer: Renderer) -> None:
        self.draw_frame(surf, renderer, 640, 420)


class NoteOverlay(BaseOverlay):
    """Parchment/slate clue tablet or blueprint with optional illustrated rune icons."""

    def __init__(
        self,
        title: str,
        lines: List[str],
        subtitle: str = "",
        runes: Optional[List[str]] = None,
        highlight: str = "",
    ) -> None:
        super().__init__(title, subtitle)
        self.lines = lines
        self.runes = runes or []
        self.highlight = highlight

    def handle_event(self, event: pygame.event.Event, sound, virtual_pos: Tuple[int, int]) -> None:
        if event.type == pygame.KEYDOWN and event.key in (
            pygame.K_ESCAPE,
            pygame.K_e,
            pygame.K_RETURN,
            pygame.K_SPACE,
        ):
            sound.play("click", 0.5)
            self.done = True
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            sound.play("click", 0.5)
            self.done = True

    def draw(self, surf: pygame.Surface, renderer: Renderer) -> None:
        rect = self.draw_frame(surf, renderer, 680, 430)
        y = rect.top + 114
        for line in self.lines:
            ls = renderer.font_ui.render(line, True, (226, 230, 234))
            surf.blit(ls, (rect.centerx - ls.get_width() // 2, y))
            y += 30

        if self.runes:
            y += 22
            gap = 126
            sx = rect.centerx - (len(self.runes) - 1) * gap // 2
            for i, rname in enumerate(self.runes):
                rx = sx + i * gap
                pygame.draw.circle(surf, (28, 31, 35), (rx, y + 32), 44)
                pygame.draw.circle(surf, (152, 158, 166), (rx, y + 32), 44, 1)
                draw_rune_symbol(surf, rname, rx, y + 32, 24, (238, 242, 238), 3)
                lbl = renderer.font_small.render(rname, True, (176, 182, 188))
                surf.blit(lbl, (rx - lbl.get_width() // 2, y + 86))
        elif self.highlight:
            y += 30
            box = pygame.Rect(rect.centerx - 160, y, 320, 68)
            pygame.draw.rect(surf, (28, 31, 36), box, border_radius=6)
            pygame.draw.rect(surf, (216, 220, 224), box, width=1, border_radius=6)
            hs = renderer.font_chapter.render(self.highlight, True, (246, 242, 230))
            surf.blit(hs, (box.centerx - hs.get_width() // 2, box.centery - hs.get_height() // 2))


class RuneDialOverlay(BaseOverlay):
    """Chapter I: 3-ring carved stone monolith seal."""

    def __init__(self, target: List[int], on_solve: Callable[[], None]) -> None:
        super().__init__("MONOLITH SEAL", "Align the three carved glyphs, then press the seal")
        self.target = target
        self.on_solve = on_solve
        self.values = [0, 3, 5]
        self.cursor = 0
        self.ring_rects: List[pygame.Rect] = []
        self.btn_rect = pygame.Rect(0, 0, 220, 48)

    def handle_event(self, event: pygame.event.Event, sound, virtual_pos: Tuple[int, int]) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.done = True
            elif event.key in (pygame.K_LEFT, pygame.K_a):
                self.cursor = (self.cursor - 1) % 3
                sound.play("click", 0.45)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self.cursor = (self.cursor + 1) % 3
                sound.play("click", 0.45)
            elif event.key in (pygame.K_UP, pygame.K_w):
                self.values[self.cursor] = (self.values[self.cursor] + 1) % len(RUNE_SYMBOLS)
                sound.play("dial", 0.65)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.values[self.cursor] = (self.values[self.cursor] - 1) % len(RUNE_SYMBOLS)
                sound.play("dial", 0.65)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e):
                self._try_unlock(sound)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
            for i, r in enumerate(self.ring_rects):
                if r.collidepoint(virtual_pos):
                    self.cursor = i
                    delta = 1 if event.button == 1 else -1
                    self.values[i] = (self.values[i] + delta) % len(RUNE_SYMBOLS)
                    sound.play("dial", 0.65)
                    return
            if self.btn_rect.collidepoint(virtual_pos):
                self._try_unlock(sound)

    def _try_unlock(self, sound) -> None:
        if self.values == self.target:
            sound.play("solved", 0.8)
            self.solved = True
            self.done = True
            self.on_solve()
        else:
            sound.play("lever", 0.55)
            self.show_feedback("The monolith shudders... one or more glyphs ring hollow.")

    def draw(self, surf: pygame.Surface, renderer: Renderer) -> None:
        rect = self.draw_frame(surf, renderer, 700, 450)
        self.ring_rects = []
        cy = rect.centery + 4
        gap = 186
        for i in range(3):
            cx = rect.centerx + (i - 1) * gap
            r = 68
            ring_r = pygame.Rect(cx - r, cy - r, r * 2, r * 2)
            self.ring_rects.append(ring_r)
            selected = i == self.cursor
            pygame.draw.circle(surf, (24, 27, 30), (cx, cy), r)
            pygame.draw.circle(surf, (238, 242, 238) if selected else (130, 136, 142), (cx, cy), r, 3 if selected else 2)
            pygame.draw.circle(surf, (66, 70, 76), (cx, cy), r - 10, 1)
            sym = RUNE_SYMBOLS[self.values[i]]
            draw_rune_symbol(surf, sym, cx, cy, 34, (244, 248, 244), 3)
            lbl = renderer.font_small.render(sym, True, (190, 196, 202))
            surf.blit(lbl, (cx - lbl.get_width() // 2, cy + r + 14))
            # Arrows hint
            a_up = [(cx, cy - r - 22), (cx - 9, cy - r - 10), (cx + 9, cy - r - 10)]
            pygame.draw.polygon(surf, (200, 204, 208) if selected else (105, 110, 116), a_up)

        self.btn_rect = pygame.Rect(rect.centerx - 110, rect.bottom - 112, 220, 44)
        pygame.draw.rect(surf, (38, 42, 46), self.btn_rect, border_radius=6)
        pygame.draw.rect(surf, (226, 230, 234), self.btn_rect, width=2, border_radius=6)
        bt = renderer.font_ui_bold.render("PRESS SEAL", True, (244, 246, 248))
        surf.blit(bt, (self.btn_rect.centerx - bt.get_width() // 2, self.btn_rect.centery - bt.get_height() // 2))


class ValveGearOverlay(BaseOverlay):
    """Chapter II: Slot the missing Brass Cog and align 3 boiler pressure valves."""

    def __init__(
        self,
        has_cog: bool,
        cog_installed: bool,
        target: List[int],
        on_install_cog: Callable[[], None],
        on_solve: Callable[[], None],
    ) -> None:
        super().__init__("FURNACE REGULATOR", "Fit the brass cog & tune pressure valves (click or arrows)")
        self.has_cog = has_cog
        self.cog_installed = cog_installed
        self.target = target  # values 1..9
        self.values = [1, 1, 1]
        self.on_install_cog = on_install_cog
        self.on_solve = on_solve
        self.cursor = 0
        self.gear_angle = 0.0
        self.cog_rect = pygame.Rect(0, 0, 110, 110)
        self.dial_rects: List[pygame.Rect] = []
        self.btn_rect = pygame.Rect(0, 0, 230, 44)

    def update(self, dt: float) -> None:
        super().update(dt)
        if self.cog_installed:
            self.gear_angle += dt * 1.15

    def handle_event(self, event: pygame.event.Event, sound, virtual_pos: Tuple[int, int]) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.done = True
            elif event.key in (pygame.K_LEFT, pygame.K_a):
                self.cursor = (self.cursor - 1) % 3
                sound.play("click", 0.45)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self.cursor = (self.cursor + 1) % 3
                sound.play("click", 0.45)
            elif event.key in (pygame.K_UP, pygame.K_w):
                self.values[self.cursor] = (self.values[self.cursor] % 9) + 1
                sound.play("dial", 0.6)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.values[self.cursor] = ((self.values[self.cursor] - 2) % 9) + 1
                sound.play("dial", 0.6)
            elif event.key == pygame.K_c and self.has_cog and not self.cog_installed:
                self._install_cog(sound)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e):
                if not self.cog_installed and self.has_cog:
                    self._install_cog(sound)
                else:
                    self._try_unlock(sound)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
            if self.cog_rect.collidepoint(virtual_pos) and not self.cog_installed:
                self._install_cog(sound)
                return
            for i, r in enumerate(self.dial_rects):
                if r.collidepoint(virtual_pos):
                    self.cursor = i
                    if event.button == 1:
                        self.values[i] = (self.values[i] % 9) + 1
                    else:
                        self.values[i] = ((self.values[i] - 2) % 9) + 1
                    sound.play("dial", 0.6)
                    return
            if self.btn_rect.collidepoint(virtual_pos):
                self._try_unlock(sound)

    def _install_cog(self, sound) -> None:
        if not self.has_cog:
            sound.play("click", 0.4)
            self.show_feedback("Missing a Brass Cog. Check the upper catwalk crane.")
            return
        self.cog_installed = True
        sound.play("lever", 0.75)
        self.on_install_cog()
        self.show_feedback("The Brass Cog locks in. The drive train begins to turn.")

    def _try_unlock(self, sound) -> None:
        if not self.cog_installed:
            sound.play("click", 0.4)
            self.show_feedback("Install the missing Brass Cog first.")
            return
        if self.values == self.target:
            sound.play("solved", 0.85)
            self.solved = True
            self.done = True
            self.on_solve()
        else:
            sound.play("steam", 0.65)
            self.show_feedback("Steam hisses back—recheck the boiler blueprint values.")

    def draw(self, surf: pygame.Surface, renderer: Renderer) -> None:
        rect = self.draw_frame(surf, renderer, 760, 470)

        # Left side: interlocking gears housing
        housing = pygame.Rect(rect.left + 44, rect.top + 116, 224, 210)
        pygame.draw.rect(surf, (13, 12, 11), housing, border_radius=8)
        pygame.draw.rect(surf, (124, 114, 102), housing, width=1, border_radius=8)
        renderer.draw_gear(surf, housing.left + 72, housing.top + 78, 42, 10, self.gear_angle, (168, 152, 126), (13, 12, 11))
        self.cog_rect = pygame.Rect(housing.left + 100, housing.top + 88, 106, 106)
        cx_c, cy_c = self.cog_rect.center
        if self.cog_installed:
            renderer.draw_gear(surf, cx_c, cy_c, 36, 9, -self.gear_angle * 1.11 + 0.25, (238, 200, 134), (13, 12, 11))
        else:
            pygame.draw.circle(surf, (78, 70, 62), (cx_c, cy_c), 34, 2)
            pygame.draw.circle(surf, (160, 146, 128), (cx_c, cy_c), 8, 2)
            lbl = "CLICK TO FIT COG" if self.has_cog else "MISSING COG"
            lt = renderer.font_small.render(lbl, True, (236, 208, 160) if self.has_cog else (150, 142, 134))
            surf.blit(lt, (housing.centerx - lt.get_width() // 2, housing.bottom - 26))

        # Right side: 3 pressure gauges
        self.dial_rects = []
        gx_start = rect.left + 356
        for i in range(3):
            gx = gx_start + i * 144
            gy = rect.top + 220
            r = 56
            dr = pygame.Rect(gx - r, gy - r, r * 2, r * 2)
            self.dial_rects.append(dr)
            sel = i == self.cursor
            pygame.draw.circle(surf, (24, 22, 20), (gx, gy), r)
            pygame.draw.circle(surf, (244, 214, 160) if sel else (132, 124, 114), (gx, gy), r, 3 if sel else 2)
            # Tick marks 1..9
            for v in range(1, 10):
                ang = math.radians(140 + (v - 1) * (260 / 8))
                x1 = gx + math.cos(ang) * (r - 12)
                y1 = gy + math.sin(ang) * (r - 12)
                x2 = gx + math.cos(ang) * (r - 5)
                y2 = gy + math.sin(ang) * (r - 5)
                pygame.draw.line(surf, (186, 178, 166), (x1, y1), (x2, y2), 2)
            # Needle
            n_ang = math.radians(140 + (self.values[i] - 1) * (260 / 8))
            nx = gx + math.cos(n_ang) * (r - 16)
            ny = gy + math.sin(n_ang) * (r - 16)
            pygame.draw.line(surf, (248, 222, 172), (gx, gy), (nx, ny), 3)
            pygame.draw.circle(surf, (226, 202, 162), (gx, gy), 5)
            # Value & label
            vs = renderer.font_ui_bold.render(str(self.values[i]), True, (244, 238, 228))
            surf.blit(vs, (gx - vs.get_width() // 2, gy + r + 10))
            name = renderer.font_small.render(f"VALVE {i + 1}", True, (176, 168, 158))
            surf.blit(name, (gx - name.get_width() // 2, gy - r - 24))

        self.btn_rect = pygame.Rect(rect.centerx - 115, rect.bottom - 114, 230, 44)
        pygame.draw.rect(surf, (44, 38, 32), self.btn_rect, border_radius=6)
        pygame.draw.rect(surf, (238, 210, 160), self.btn_rect, width=2, border_radius=6)
        bt = renderer.font_ui_bold.render("OPEN BULKHEAD", True, (248, 236, 214))
        surf.blit(bt, (self.btn_rect.centerx - bt.get_width() // 2, self.btn_rect.centery - bt.get_height() // 2))


class ClockOverlay(BaseOverlay):
    """Chapter III: Grandfather clock face — set hour & minute hands to 3:30."""

    def __init__(self, target_hour: int, target_min: int, on_solve: Callable[[], None]) -> None:
        super().__init__("GRANDFATHER CLOCK", "Click arrows or use [A/D] Hour · [W/S] Minutes · [ENTER] Chime")
        self.target_hour = target_hour
        self.target_min = target_min
        self.hour = 12
        self.minute = 0
        self.on_solve = on_solve
        self.h_minus = pygame.Rect(0, 0, 44, 36)
        self.h_plus = pygame.Rect(0, 0, 44, 36)
        self.m_minus = pygame.Rect(0, 0, 44, 36)
        self.m_plus = pygame.Rect(0, 0, 44, 36)
        self.btn_rect = pygame.Rect(0, 0, 210, 44)

    def handle_event(self, event: pygame.event.Event, sound, virtual_pos: Tuple[int, int]) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.done = True
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self.hour = (self.hour % 12) + 1
                sound.play("dial", 0.5)
            elif event.key in (pygame.K_LEFT, pygame.K_a):
                self.hour = ((self.hour - 2) % 12) + 1
                sound.play("dial", 0.5)
            elif event.key in (pygame.K_UP, pygame.K_w):
                self.minute = (self.minute + 15) % 60
                sound.play("click", 0.5)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.minute = (self.minute - 15) % 60
                sound.play("click", 0.5)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e):
                self._try_chime(sound)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.h_minus.collidepoint(virtual_pos):
                self.hour = ((self.hour - 2) % 12) + 1
                sound.play("dial", 0.5)
            elif self.h_plus.collidepoint(virtual_pos):
                self.hour = (self.hour % 12) + 1
                sound.play("dial", 0.5)
            elif self.m_minus.collidepoint(virtual_pos):
                self.minute = (self.minute - 15) % 60
                sound.play("click", 0.5)
            elif self.m_plus.collidepoint(virtual_pos):
                self.minute = (self.minute + 15) % 60
                sound.play("click", 0.5)
            elif self.btn_rect.collidepoint(virtual_pos):
                self._try_chime(sound)

    def _try_chime(self, sound) -> None:
        if self.hour == self.target_hour and self.minute == self.target_min:
            sound.play("bell", 0.85)
            self.solved = True
            self.done = True
            self.on_solve()
        else:
            sound.play("click", 0.45)
            self.show_feedback("Only silence answers from the hearth.")

    def draw(self, surf: pygame.Surface, renderer: Renderer) -> None:
        rect = self.draw_frame(surf, renderer, 640, 490)
        cx = rect.centerx - 92
        cy = rect.centery + 8
        r = 122

        # Clock dial
        pygame.draw.circle(surf, (232, 232, 224), (cx, cy), r)
        pygame.draw.circle(surf, (44, 42, 40), (cx, cy), r, 6)
        pygame.draw.circle(surf, (108, 104, 98), (cx, cy), r - 12, 1)
        romans = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
        for i, rn in enumerate(romans):
            ang = math.radians(i * 30 - 90)
            tx = cx + math.cos(ang) * (r - 28)
            ty = cy + math.sin(ang) * (r - 28)
            rs = renderer.font_small.render(rn, True, (24, 24, 28))
            surf.blit(rs, (tx - rs.get_width() // 2, ty - rs.get_height() // 2))

        # Hands
        h_ang = math.radians((self.hour % 12 + self.minute / 60.0) * 30 - 90)
        m_ang = math.radians(self.minute * 6 - 90)
        pygame.draw.line(surf, (18, 18, 22), (cx, cy), (cx + math.cos(h_ang) * 62, cy + math.sin(h_ang) * 62), 7)
        pygame.draw.line(surf, (18, 18, 22), (cx, cy), (cx + math.cos(m_ang) * 90, cy + math.sin(m_ang) * 90), 4)
        pygame.draw.circle(surf, (18, 18, 22), (cx, cy), 8)

        # Controls on right
        rx = rect.left + 448
        ts = renderer.font_chapter.render(f"{self.hour}:{self.minute:02d}", True, (244, 242, 236))
        surf.blit(ts, (rx - ts.get_width() // 2, rect.top + 132))

        hl = renderer.font_small.render("HOUR", True, (176, 182, 190))
        surf.blit(hl, (rx - hl.get_width() // 2, rect.top + 190))
        self.h_minus = pygame.Rect(rx - 62, rect.top + 214, 48, 36)
        self.h_plus = pygame.Rect(rx + 14, rect.top + 214, 48, 36)
        ml = renderer.font_small.render("MINUTE", True, (176, 182, 190))
        surf.blit(ml, (rx - ml.get_width() // 2, rect.top + 266))
        self.m_minus = pygame.Rect(rx - 62, rect.top + 290, 48, 36)
        self.m_plus = pygame.Rect(rx + 14, rect.top + 290, 48, 36)

        for b, txt in ((self.h_minus, "-"), (self.h_plus, "+"), (self.m_minus, "-"), (self.m_plus, "+")):
            pygame.draw.rect(surf, (34, 38, 44), b, border_radius=4)
            pygame.draw.rect(surf, (196, 200, 208), b, width=1, border_radius=4)
            bt = renderer.font_ui_bold.render(txt, True, (242, 244, 246))
            surf.blit(bt, (b.centerx - bt.get_width() // 2, b.centery - bt.get_height() // 2))

        self.btn_rect = pygame.Rect(rx - 95, rect.bottom - 122, 190, 44)
        pygame.draw.rect(surf, (38, 42, 48), self.btn_rect, border_radius=6)
        pygame.draw.rect(surf, (236, 218, 180), self.btn_rect, width=2, border_radius=6)
        ct = renderer.font_ui_bold.render("STRIKE CHIME", True, (248, 240, 224))
        surf.blit(ct, (self.btn_rect.centerx - ct.get_width() // 2, self.btn_rect.centery - ct.get_height() // 2))


class SafeOverlay(BaseOverlay):
    """Chapter III: 3-digit rotary tumbler safe."""

    def __init__(self, target: List[int], on_solve: Callable[[], None]) -> None:
        super().__init__("BRASS STUDY SAFE", "Enter the three-digit code from the mezzanine tome")
        self.target = target
        self.values = [0, 0, 0]
        self.cursor = 0
        self.on_solve = on_solve
        self.digit_rects: List[pygame.Rect] = []
        self.btn_rect = pygame.Rect(0, 0, 210, 44)

    def handle_event(self, event: pygame.event.Event, sound, virtual_pos: Tuple[int, int]) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.done = True
            elif event.key in (pygame.K_LEFT, pygame.K_a):
                self.cursor = (self.cursor - 1) % 3
                sound.play("click", 0.45)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self.cursor = (self.cursor + 1) % 3
                sound.play("click", 0.45)
            elif event.key in (pygame.K_UP, pygame.K_w):
                self.values[self.cursor] = (self.values[self.cursor] + 1) % 10
                sound.play("dial", 0.55)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.values[self.cursor] = (self.values[self.cursor] - 1) % 10
                sound.play("dial", 0.55)
            elif pygame.K_0 <= event.key <= pygame.K_9:
                self.values[self.cursor] = event.key - pygame.K_0
                self.cursor = (self.cursor + 1) % 3
                sound.play("dial", 0.55)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e):
                self._try_open(sound)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
            for i, r in enumerate(self.digit_rects):
                if r.collidepoint(virtual_pos):
                    self.cursor = i
                    delta = 1 if event.button == 1 else -1
                    self.values[i] = (self.values[i] + delta) % 10
                    sound.play("dial", 0.55)
                    return
            if self.btn_rect.collidepoint(virtual_pos):
                self._try_open(sound)

    def _try_open(self, sound) -> None:
        if self.values == self.target:
            sound.play("solved", 0.85)
            self.solved = True
            self.done = True
            self.on_solve()
        else:
            sound.play("lever", 0.45)
            self.show_feedback("The bolt refuses to turn.")

    def draw(self, surf: pygame.Surface, renderer: Renderer) -> None:
        rect = self.draw_frame(surf, renderer, 600, 410)
        self.digit_rects = []
        cy = rect.centery + 4
        for i in range(3):
            cx = rect.centerx + (i - 1) * 136
            dr = pygame.Rect(cx - 46, cy - 60, 92, 120)
            self.digit_rects.append(dr)
            sel = i == self.cursor
            pygame.draw.rect(surf, (28, 30, 34), dr, border_radius=8)
            pygame.draw.rect(surf, (240, 218, 174) if sel else (130, 134, 140), dr, width=3 if sel else 2, border_radius=8)
            ds = renderer.font_title.render(str(self.values[i]), True, (246, 244, 238))
            surf.blit(ds, (dr.centerx - ds.get_width() // 2, dr.centery - ds.get_height() // 2))

        self.btn_rect = pygame.Rect(rect.centerx - 105, rect.bottom - 108, 210, 44)
        pygame.draw.rect(surf, (38, 40, 46), self.btn_rect, border_radius=6)
        pygame.draw.rect(surf, (238, 216, 174), self.btn_rect, width=2, border_radius=6)
        bt = renderer.font_ui_bold.render("UNLOCK SAFE", True, (248, 242, 226))
        surf.blit(bt, (self.btn_rect.centerx - bt.get_width() // 2, self.btn_rect.centery - bt.get_height() // 2))


class BreakerOverlay(BaseOverlay):
    """Chapter IV: Electrical breaker panel with max power load budget."""

    def __init__(self, state: dict, max_load: int, on_change: Callable[[], None]) -> None:
        super().__init__("JUNCTION BREAKER", f"Max safe load: {max_load} units — click or press [1-4]")
        self.state = state  # keys: lights, pump, arc, airlock
        self.max_load = max_load
        self.on_change = on_change
        self.costs = {"lights": 1, "pump": 2, "arc": 2, "airlock": 2}
        self.labels = {
            "lights": "OVERHEAD LAMPS",
            "pump": "BASIN SUMP PUMP",
            "arc": "EXPOSED ARC COIL",
            "airlock": "SURFACE AIRLOCK",
        }
        self.keys = ["lights", "pump", "arc", "airlock"]
        self.row_rects: List[pygame.Rect] = []

    def current_load(self) -> int:
        return sum(self.costs[k] for k in self.keys if self.state[k])

    def handle_event(self, event: pygame.event.Event, sound, virtual_pos: Tuple[int, int]) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_e):
                self.done = True
            elif pygame.K_1 <= event.key <= pygame.K_4:
                self._toggle(self.keys[event.key - pygame.K_1], sound)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, r in enumerate(self.row_rects):
                if r.collidepoint(virtual_pos):
                    self._toggle(self.keys[i], sound)
                    return

    def _toggle(self, key: str, sound) -> None:
        if self.state[key]:
            self.state[key] = False
            sound.play("lever", 0.55)
            self.on_change()
        else:
            if self.current_load() + self.costs[key] > self.max_load:
                sound.play("zap", 0.45)
                self.show_feedback("OVERLOAD — shut down another circuit first.")
                return
            self.state[key] = True
            sound.play("lever", 0.72)
            self.on_change()

    def draw(self, surf: pygame.Surface, renderer: Renderer) -> None:
        rect = self.draw_frame(surf, renderer, 680, 470)

        # Load gauge bar
        load = self.current_load()
        bar_w = 420
        bx = rect.centerx - bar_w // 2
        by = rect.top + 110
        for i in range(self.max_load):
            seg = pygame.Rect(bx + i * (bar_w // self.max_load) + 4, by, bar_w // self.max_load - 8, 18)
            pygame.draw.rect(surf, (214, 238, 248) if i < load else (38, 46, 52), seg, border_radius=3)
            pygame.draw.rect(surf, (132, 152, 164), seg, width=1, border_radius=3)
        ls = renderer.font_small.render(f"LOAD  {load} / {self.max_load}", True, (206, 224, 232))
        surf.blit(ls, (rect.centerx - ls.get_width() // 2, by + 24))

        self.row_rects = []
        ry = by + 62
        for i, key in enumerate(self.keys):
            row = pygame.Rect(rect.left + 72, ry, rect.w - 144, 48)
            self.row_rects.append(row)
            on = self.state[key]
            pygame.draw.rect(surf, (28, 38, 44) if on else (20, 22, 26), row, border_radius=6)
            pygame.draw.rect(surf, (212, 238, 248) if on else (98, 108, 116), row, width=2 if on else 1, border_radius=6)
            lbl = renderer.font_ui.render(f"[{i + 1}]  {self.labels[key]}", True, (238, 246, 250) if on else (164, 172, 178))
            cost_lbl = renderer.font_small.render(f"LOAD {self.costs[key]}", True, (176, 194, 204))
            state_lbl = renderer.font_ui_bold.render("ON" if on else "OFF", True, (226, 248, 255) if on else (112, 120, 128))
            surf.blit(lbl, (row.left + 18, row.centery - lbl.get_height() // 2))
            surf.blit(cost_lbl, (row.right - 166, row.centery - cost_lbl.get_height() // 2))
            surf.blit(state_lbl, (row.right - 58, row.centery - state_lbl.get_height() // 2))
            ry += 60
