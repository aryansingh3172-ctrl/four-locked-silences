"""FOUR LOCKED SILENCES — A monochrome atmospheric escape-room anthology in Python/Pygame."""

from __future__ import annotations

import math
import random
import sys
from typing import List, Optional, Tuple

import pygame

from audio import SoundEngine
from constants import CHAPTER_PALETTES, FPS, VIRTUAL_H, VIRTUAL_W
from entities import InventoryItem, Player
from levels import Chapter, ChapterBunker, ChapterFoundry, ChapterRuins, ChapterStudy
from overlays import BaseOverlay
from renderer import Renderer


CHAPTER_CLASSES = [ChapterRuins, ChapterFoundry, ChapterStudy, ChapterBunker]


class Game:
    """Main controller managing states, rendering scale, camera, transitions, and chapter flow."""

    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("FOUR LOCKED SILENCES")
        self.screen = pygame.display.set_mode((VIRTUAL_W, VIRTUAL_H), pygame.RESIZABLE)
        self.canvas = pygame.Surface((VIRTUAL_W, VIRTUAL_H)).convert()
        self.clock = pygame.time.Clock()
        self.fullscreen = False

        self.sound = SoundEngine()
        self.renderer = Renderer()

        self.state = "TITLE"  # TITLE, PLAYING, OVERLAY, PAUSE, ENDING
        self.chapter_idx = 0
        self.chapter: Chapter = ChapterRuins(self)
        self.player = Player(*self.chapter.spawn)
        self.inventory: List[InventoryItem] = []
        self.overlay: Optional[BaseOverlay] = None

        self.cam_x = 0.0
        self.cam_y = 0.0
        self.shake_timer = 0.0
        self.shake_mag = 0.0

        self.fade_alpha = 0.0
        self.fade_target = 0.0
        self.fade_callback = None

        self.title_timer = 0.0
        self.toast_text = ""
        self.toast_timer = 0.0
        self.frame_idx = 0
        self.elapsed_time = 0.0
        self.deaths = 0
        self.respawn_timer = 0.0

        # Menu hitboxes
        self._title_buttons: List[Tuple[pygame.Rect, str, object]] = []
        self._pause_buttons: List[Tuple[pygame.Rect, str, object]] = []
        self._ending_buttons: List[Tuple[pygame.Rect, str, object]] = []

        self.sound.set_ambient(self.chapter.palette["ambient"])

    # ---- Helpers called by chapters/overlays ----
    def toast(self, text: str, duration: float = 3.2) -> None:
        self.toast_text = text
        self.toast_timer = duration

    def shake(self, duration: float, mag: float) -> None:
        self.shake_timer = max(self.shake_timer, duration)
        self.shake_mag = max(self.shake_mag, mag)

    def add_item(self, item: InventoryItem) -> None:
        if all(i.id != item.id for i in self.inventory):
            self.inventory.append(item)

    def remove_item(self, item_id: str) -> None:
        self.inventory = [i for i in self.inventory if i.id != item_id]

    def open_overlay(self, overlay: BaseOverlay) -> None:
        self.overlay = overlay
        self.state = "OVERLAY"
        self.player.vx = 0.0

    def fade_to(self, callback, speed_reset: bool = True) -> None:
        self.fade_target = 255.0
        self.fade_callback = callback

    def load_chapter(self, idx: int, reset_run: bool = False) -> None:
        self.chapter_idx = idx % len(CHAPTER_CLASSES)
        self.chapter = CHAPTER_CLASSES[self.chapter_idx](self)
        self.player.reset(*self.chapter.spawn)
        self.inventory.clear()
        self.overlay = None
        self.cam_x = max(0.0, self.player.rect.centerx - VIRTUAL_W * 0.35)
        self.cam_y = 0.0
        self.title_timer = 4.3
        self.toast_timer = 0.0
        self.respawn_timer = 0.0
        if reset_run:
            self.elapsed_time = 0.0
            self.deaths = 0
        self.sound.set_ambient(self.chapter.palette["ambient"])
        self.state = "PLAYING"
        self.fade_target = 0.0

    def start_chapter_with_fade(self, idx: int, reset_run: bool = False) -> None:
        self.sound.play("click", 0.55)
        self.fade_to(lambda: self.load_chapter(idx, reset_run=reset_run))

    def next_chapter(self) -> None:
        if self.chapter_idx + 1 < len(CHAPTER_CLASSES):
            self.sound.play("door", 0.55)
            self.fade_to(lambda: self.load_chapter(self.chapter_idx + 1))
        else:
            self.win_game()

    def win_game(self) -> None:
        self.sound.play("solved", 0.9)
        self.fade_to(lambda: self._enter_ending())

    def _enter_ending(self) -> None:
        self.state = "ENDING"
        self.fade_target = 0.0

    def kill_player(self, sound_name: str = "death", msg: str = "") -> None:
        if not self.player.alive:
            return
        self.player.alive = False
        self.deaths += 1
        self.sound.play(sound_name, 0.8)
        self.shake(0.35, 8.5)
        self.chapter.spawn_burst(self.player.rect.centerx, self.player.rect.centery, 22, (238, 240, 244), 190)
        if msg:
            self.toast(msg, 2.0)
        self.respawn_timer = 0.72

    def _respawn_in_chapter(self) -> None:
        self.player.reset(*self.chapter.spawn)
        self.respawn_timer = 0.0
        self.fade_alpha = 210.0
        self.fade_target = 0.0

    # ---- Display coordinate mapping ----
    def _to_virtual(self, pos: Tuple[int, int]) -> Tuple[int, int]:
        sw, sh = self.screen.get_size()
        scale = min(sw / VIRTUAL_W, sh / VIRTUAL_H)
        dw = int(VIRTUAL_W * scale)
        dh = int(VIRTUAL_H * scale)
        ox = (sw - dw) // 2
        oy = (sh - dh) // 2
        vx = int((pos[0] - ox) / max(0.001, scale))
        vy = int((pos[1] - oy) / max(0.001, scale))
        return (vx, vy)

    def _toggle_fullscreen(self) -> None:
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode((VIRTUAL_W, VIRTUAL_H), pygame.RESIZABLE)

    # ---- Main loop ----
    def run(self) -> None:
        while True:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            self.frame_idx += 1

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit(0)
                if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                    self._toggle_fullscreen()
                    continue
                if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
                    muted = self.sound.toggle_mute()
                    self.toast("Sound muted" if muted else "Sound enabled", 1.5)
                    continue
                self._handle_event(event)

            self._update(dt)
            self._render()
            pygame.display.flip()

    def _handle_event(self, event: pygame.event.Event) -> None:
        vpos = self._to_virtual(event.pos) if hasattr(event, "pos") else (0, 0)

        if self.state == "TITLE":
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.start_chapter_with_fade(0, reset_run=True)
                elif pygame.K_1 <= event.key <= pygame.K_4:
                    self.start_chapter_with_fade(event.key - pygame.K_1, reset_run=True)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for rect, _, action in self._title_buttons:
                    if rect.collidepoint(vpos):
                        action()
                        return
            return

        if self.state == "PAUSE":
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.state = "PLAYING"
                self.sound.play("click", 0.45)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for rect, _, action in self._pause_buttons:
                    if rect.collidepoint(vpos):
                        action()
                        return
            return

        if self.state == "ENDING":
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.start_chapter_with_fade(0, reset_run=True)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for rect, _, action in self._ending_buttons:
                    if rect.collidepoint(vpos):
                        action()
                        return
            return

        if self.state == "OVERLAY" and self.overlay:
            self.overlay.handle_event(event, self.sound, vpos)
            if self.overlay.done:
                self.overlay = None
                self.state = "PLAYING"
            return

        if self.state == "PLAYING":
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.state = "PAUSE"
                    self.sound.play("click", 0.45)
                elif event.key == pygame.K_r:
                    self.sound.play("click", 0.5)
                    self.load_chapter(self.chapter_idx)
                    self.toast("Chapter reset", 1.5)
                elif event.key in (pygame.K_SPACE, pygame.K_w, pygame.K_UP):
                    self.player.request_jump()
                elif event.key in (pygame.K_e, pygame.K_RETURN):
                    self._try_interact()

    def _nearest_interactable(self):
        best = None
        best_dist = 9999.0
        px, py = self.player.rect.center
        for it in self.chapter.interactables:
            if not it.active:
                continue
            if it.rect.inflate(44, 34).collidepoint(px, py):
                d = math.hypot(it.rect.centerx - px, it.rect.centery - py)
                if d < best_dist:
                    best = it
                    best_dist = d
        return best

    def _try_interact(self) -> None:
        if not self.player.alive:
            return
        it = self._nearest_interactable()
        if it and it.on_interact:
            self.player.reach_timer = 0.28
            self.sound.play("click", 0.5)
            it.on_interact()

    def _update(self, dt: float) -> None:
        # Fade transitions
        if abs(self.fade_alpha - self.fade_target) > 1.0:
            step = 520.0 * dt
            if self.fade_alpha < self.fade_target:
                self.fade_alpha = min(self.fade_target, self.fade_alpha + step)
            else:
                self.fade_alpha = max(self.fade_target, self.fade_alpha - step)
            if self.fade_alpha >= 254.0 and self.fade_callback:
                cb = self.fade_callback
                self.fade_callback = None
                cb()

        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)

        if self.toast_timer > 0.0:
            self.toast_timer = max(0.0, self.toast_timer - dt)

        if self.title_timer > 0.0 and self.state == "PLAYING":
            self.title_timer = max(0.0, self.title_timer - dt)

        if self.state == "TITLE":
            # Animate live atmospheric ruins scene behind title
            self.chapter.update(dt)
            self.player.update_timers(dt)
            self.player.update_scarf(dt, wind=0.55)
            self.cam_x = 120.0 + math.sin(self.chapter.time * 0.22) * 85.0
            return

        if self.state == "OVERLAY" and self.overlay:
            self.chapter.update(dt)
            self.overlay.update(dt)
            if self.overlay.done:
                self.overlay = None
                self.state = "PLAYING"
            return

        if self.state != "PLAYING":
            return

        self.elapsed_time += dt
        self.chapter.update(dt)

        if not self.player.alive:
            self.respawn_timer -= dt
            if self.respawn_timer <= 0.0:
                self._respawn_in_chapter()
            return

        keys = pygame.key.get_pressed()
        move_x = (1.0 if (keys[pygame.K_d] or keys[pygame.K_RIGHT]) else 0.0) - (
            1.0 if (keys[pygame.K_a] or keys[pygame.K_LEFT]) else 0.0
        )
        move_y = (1.0 if (keys[pygame.K_s] or keys[pygame.K_DOWN]) else 0.0) - (
            1.0 if (keys[pygame.K_w] or keys[pygame.K_UP]) else 0.0
        )
        hold_pull = bool(keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT])

        water_surf = self.chapter.water.current_top if self.chapter.water else None
        self.player.step_physics(
            dt=dt,
            move_x=move_x,
            move_y=move_y,
            hold_pull=hold_pull,
            platforms=self.chapter.platforms,
            crates=self.chapter.crates,
            ladders=self.chapter.ladders,
            world_w=self.chapter.world_w,
            water_surface=water_surf,
            on_step=self.sound.play_step,
            on_jump=lambda: self.sound.play("jump", 0.55),
            on_land=lambda vy: (
                self.sound.play("land", min(0.85, vy / 800.0)),
                self.shake(0.1, min(4.5, vy / 210.0)),
            ),
            on_scrape=lambda: self.sound.play("scrape", 0.35),
            surface_kind=self.chapter.palette["footstep"],
        )
        self.player.update_scarf(dt, wind=self.chapter.wind)

        # Check hazards (snare trap)
        for hz in self.chapter.hazards:
            if hz.active and self.player.rect.colliderect(hz.rect.inflate(-8, -4)):
                hz.triggered = True
                hz.active = False
                self.kill_player("death", "Caught in the iron snare.")
                return

        # Check steam vents (Chapter II)
        for v in self.chapter.vents:
            if not v.blocked and v.phase() == "blast":
                if self.player.rect.colliderect(v.hitbox().inflate(-10, -8)):
                    self.kill_player("steam", "Scalded by boiler steam.")
                    return

        # Check electrified water (Chapter IV)
        if self.chapter.water and self.chapter.water.electrified and self.chapter.water.rect.h > 10:
            if self.player.rect.bottom > self.chapter.water.current_top + 10 and self.chapter.water.rect.left < self.player.rect.centerx < self.chapter.water.rect.right:
                self.kill_player("zap", "The basin is live — cut the ARC COIL first.")
                return

        # Seamless walk-through once exit door is fully unlocked & open
        if self.chapter.door_unlocked and self.chapter.door_open > 0.72 and self.fade_target == 0.0:
            if abs(self.player.rect.centerx - (self.chapter.door_x + 20)) < 30 and abs(
                self.player.rect.bottom - self.chapter.door_floor_y
            ) < 40:
                self.next_chapter()

        # Smooth camera follow
        target_cam_x = self.player.rect.centerx - VIRTUAL_W * 0.44
        max_cam_x = max(0.0, float(self.chapter.world_w - VIRTUAL_W))
        target_cam_x = max(0.0, min(max_cam_x, target_cam_x))
        self.cam_x += (target_cam_x - self.cam_x) * min(1.0, dt * 6.0)

    # ---- Rendering ----
    def _render(self) -> None:
        if self.state == "ENDING":
            self._render_ending()
        else:
            sx_off = random.uniform(-self.shake_mag, self.shake_mag) if self.shake_timer > 0 else 0.0
            sy_off = random.uniform(-self.shake_mag, self.shake_mag) if self.shake_timer > 0 else 0.0
            cx = self.cam_x + sx_off
            cy = self.cam_y + sy_off

            self.chapter.draw_background(self.canvas, self.renderer, cx, cy)
            self.chapter.draw_midground(self.canvas, self.renderer, cx, cy)
            self.chapter.draw_world(self.canvas, self.renderer, cx, cy)
            self.renderer.draw_player(self.canvas, self.player, cx, cy, self.chapter.palette["light"])
            self.chapter.draw_foreground_fx(self.canvas, self.renderer, cx, cy)

            # Floating diegetic interact prompt
            if self.state == "PLAYING" and self.player.alive:
                it = self._nearest_interactable()
                if it:
                    self.renderer.draw_prompt(
                        self.canvas,
                        it.rect.centerx - cx,
                        it.rect.top - 26 - cy,
                        it.prompt,
                        self.chapter.time,
                    )

            self.renderer.apply_post_fx(self.canvas, self.frame_idx)

            if self.state == "PLAYING":
                self.renderer.draw_hud(
                    self.canvas,
                    self.chapter.palette["name"],
                    self.chapter.palette["subtitle"],
                    self.title_timer,
                    self.inventory,
                    self.toast_text,
                    self.toast_timer,
                    self.sound.muted,
                )
            elif self.state == "TITLE":
                self._render_title_overlay()
            elif self.state == "OVERLAY" and self.overlay:
                self.overlay.draw(self.canvas, self.renderer)
            elif self.state == "PAUSE":
                self._render_pause_overlay()

        # Global black fade
        if self.fade_alpha > 1.0:
            fade = pygame.Surface((VIRTUAL_W, VIRTUAL_H), pygame.SRCALPHA)
            fade.fill((0, 0, 0, int(min(255, self.fade_alpha))))
            self.canvas.blit(fade, (0, 0))

        # Scale letterboxed virtual canvas cleanly onto window
        sw, sh = self.screen.get_size()
        scale = min(sw / VIRTUAL_W, sh / VIRTUAL_H)
        dw = max(1, int(VIRTUAL_W * scale))
        dh = max(1, int(VIRTUAL_H * scale))
        ox = (sw - dw) // 2
        oy = (sh - dh) // 2
        self.screen.fill((0, 0, 0))
        scaled = pygame.transform.smoothscale(self.canvas, (dw, dh)) if (dw != VIRTUAL_W or dh != VIRTUAL_H) else self.canvas
        self.screen.blit(scaled, (ox, oy))

    def _draw_button(self, surf: pygame.Surface, rect: pygame.Rect, text: str, mouse_pos: Tuple[int, int]) -> None:
        hover = rect.collidepoint(mouse_pos)
        bg = (42, 46, 50, 220) if hover else (16, 18, 21, 185)
        border = (242, 244, 246) if hover else (150, 156, 162)
        box = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        pygame.draw.rect(box, bg, (0, 0, rect.w, rect.h), border_radius=6)
        pygame.draw.rect(box, border, (0, 0, rect.w, rect.h), width=2 if hover else 1, border_radius=6)
        lbl = self.renderer.font_ui.render(text, True, (246, 248, 250) if hover else (216, 220, 224))
        box.blit(lbl, (rect.w // 2 - lbl.get_width() // 2, rect.h // 2 - lbl.get_height() // 2))
        surf.blit(box, rect.topleft)

    def _render_title_overlay(self) -> None:
        dim = pygame.Surface((VIRTUAL_W, VIRTUAL_H), pygame.SRCALPHA)
        dim.fill((8, 10, 12, 105))
        self.canvas.blit(dim, (0, 0))

        cx = VIRTUAL_W // 2
        title_font = self.renderer.font_chapter if self.renderer.font_title.size("FOUR LOCKED SILENCES")[0] > 1020 else self.renderer.font_title
        title = title_font.render("FOUR LOCKED SILENCES", True, (246, 248, 248))
        sub = self.renderer.font_sub.render("Between shadow, iron, rain, and dawn", True, (206, 210, 214))
        self.canvas.blit(title, (cx - title.get_width() // 2, 162))
        line_half = min(280, title.get_width() // 2)
        pygame.draw.line(self.canvas, (196, 200, 204), (cx - line_half, 246), (cx + line_half, 246), 1)
        self.canvas.blit(sub, (cx - sub.get_width() // 2, 262))

        mpos = self._to_virtual(pygame.mouse.get_pos())
        self._title_buttons = []
        play_rect = pygame.Rect(cx - 130, 340, 260, 48)
        self._title_buttons.append((play_rect, "ENTER THE RUINS", lambda: self.start_chapter_with_fade(0, True)))
        self._draw_button(self.canvas, play_rect, "ENTER THE RUINS", mpos)

        # Quick chapter selector strip
        chap_labels = ["I · RUINS", "II · FOUNDRY", "III · STUDY", "IV · BUNKER"]
        btn_w = 138
        gap = 14
        sx = cx - (len(chap_labels) * btn_w + (len(chap_labels) - 1) * gap) // 2
        for i, lbl in enumerate(chap_labels):
            r = pygame.Rect(sx + i * (btn_w + gap), 416, btn_w, 36)
            self._title_buttons.append((r, lbl, lambda idx=i: self.start_chapter_with_fade(idx, True)))
            self._draw_button(self.canvas, r, lbl, mpos)

        ctrl = self.renderer.font_small.render(
            "Move: A/D or Arrows   Jump: Space/W   Pull Crate: Shift   Interact: E   Fullscreen: F11",
            True,
            (206, 210, 216),
        )
        ctrl.set_alpha(180)
        self.canvas.blit(ctrl, (cx - ctrl.get_width() // 2, VIRTUAL_H - 54))

    def _render_pause_overlay(self) -> None:
        dim = pygame.Surface((VIRTUAL_W, VIRTUAL_H), pygame.SRCALPHA)
        dim.fill((6, 7, 9, 185))
        self.canvas.blit(dim, (0, 0))

        cx = VIRTUAL_W // 2
        t = self.renderer.font_chapter.render("PAUSED", True, (244, 246, 248))
        self.canvas.blit(t, (cx - t.get_width() // 2, 148))

        mpos = self._to_virtual(pygame.mouse.get_pos())
        self._pause_buttons = []
        items = [
            ("RESUME", lambda: setattr(self, "state", "PLAYING")),
            ("RESTART CHAPTER", lambda: self.load_chapter(self.chapter_idx)),
            ("I · MISTY RUINS", lambda: self.start_chapter_with_fade(0)),
            ("II · FORGOTTEN FOUNDRY", lambda: self.start_chapter_with_fade(1)),
            ("III · MIDNIGHT STUDY", lambda: self.start_chapter_with_fade(2)),
            ("IV · FLOODED BUNKER", lambda: self.start_chapter_with_fade(3)),
            ("TITLE SCREEN", lambda: self.fade_to(lambda: self._go_title())),
        ]
        y = 218
        for text, action in items:
            r = pygame.Rect(cx - 150, y, 300, 40)
            self._pause_buttons.append((r, text, action))
            self._draw_button(self.canvas, r, text, mpos)
            y += 50

    def _go_title(self) -> None:
        self.chapter_idx = 0
        self.chapter = ChapterRuins(self)
        self.player.reset(*self.chapter.spawn)
        self.sound.set_ambient(self.chapter.palette["ambient"])
        self.state = "TITLE"
        self.fade_target = 0.0

    def _render_ending(self) -> None:
        # Soft morning mist gradient breaking out of darkness
        for y in range(VIRTUAL_H):
            t = y / (VIRTUAL_H - 1)
            c = (
                int(242 - 90 * t),
                int(238 - 88 * t),
                int(226 - 82 * t),
            )
            pygame.draw.line(self.canvas, c, (0, y), (VIRTUAL_W, y))

        # Distant silhouette horizon & small protagonist stepping toward dawn
        pygame.draw.rect(self.canvas, (44, 42, 40), (0, 560, VIRTUAL_W, 160))
        self.renderer.draw_glow(self.canvas, VIRTUAL_W // 2, 440, 260, (255, 250, 232), 0.72)

        cx = VIRTUAL_W // 2
        mins = int(self.elapsed_time) // 60
        secs = int(self.elapsed_time) % 60
        title = self.renderer.font_title.render("DAYLIGHT", True, (34, 34, 36))
        sub = self.renderer.font_sub.render("Every locked room eventually remembers how to open.", True, (66, 64, 62))
        stats = self.renderer.font_ui.render(f"Time: {mins:02d}:{secs:02d}    ·    Deaths: {self.deaths}", True, (52, 50, 48))

        self.canvas.blit(title, (cx - title.get_width() // 2, 165))
        self.canvas.blit(sub, (cx - sub.get_width() // 2, 264))
        self.canvas.blit(stats, (cx - stats.get_width() // 2, 326))

        mpos = self._to_virtual(pygame.mouse.get_pos())
        self._ending_buttons = []
        r1 = pygame.Rect(cx - 140, 398, 280, 46)
        r2 = pygame.Rect(cx - 140, 458, 280, 42)
        self._ending_buttons.append((r1, "PLAY AGAIN", lambda: self.start_chapter_with_fade(0, True)))
        self._ending_buttons.append((r2, "TITLE SCREEN", lambda: self.fade_to(lambda: self._go_title())))
        self._draw_button(self.canvas, r1, "PLAY AGAIN", mpos)
        self._draw_button(self.canvas, r2, "TITLE SCREEN", mpos)


if __name__ == "__main__":
    Game().run()
