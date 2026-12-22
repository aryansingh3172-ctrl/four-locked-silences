"""Limbo-inspired monochrome renderer: lighting, grain, vignette, silhouettes, HUD."""

from __future__ import annotations

import math
import random
from typing import Dict, List, Optional, Tuple

import numpy as np
import pygame

from constants import VIRTUAL_H, VIRTUAL_W
from entities import InventoryItem, Player


def draw_rune_symbol(
    surf: pygame.Surface,
    symbol: str,
    cx: float,
    cy: float,
    r: float,
    color: Tuple[int, int, int],
    width: int = 3,
) -> None:
    """Draw clean carved geometric rune icons for Chapter I clues & monolith dial."""
    icx, icy = int(cx), int(cy)
    ir = int(r)
    if symbol == "CRESCENT":
        pygame.draw.circle(surf, color, (icx, icy), ir, width)
        pygame.draw.circle(surf, (18, 20, 22), (icx + int(r * 0.42), icy - int(r * 0.14)), int(r * 0.80))
        pygame.draw.arc(
            surf,
            color,
            pygame.Rect(icx - ir, icy - ir, ir * 2, ir * 2),
            math.radians(55),
            math.radians(305),
            width,
        )
    elif symbol == "EYE":
        pts_top = []
        pts_bot = []
        for i in range(13):
            t = i / 12.0
            x = cx - r + 2 * r * t
            dy = math.sin(t * math.pi) * r * 0.58
            pts_top.append((x, cy - dy))
            pts_bot.append((x, cy + dy))
        pygame.draw.lines(surf, color, False, pts_top, width)
        pygame.draw.lines(surf, color, False, pts_bot, width)
        pygame.draw.circle(surf, color, (icx, icy), max(3, int(r * 0.30)), width)
        pygame.draw.circle(surf, color, (icx, icy), max(2, int(r * 0.12)))
    elif symbol == "TREE":
        pygame.draw.line(surf, color, (icx, int(cy + r)), (icx, int(cy - r * 0.9)), width)
        pygame.draw.line(surf, color, (icx, int(cy - r * 0.1)), (int(cx - r * 0.65), int(cy - r * 0.55)), width)
        pygame.draw.line(surf, color, (icx, int(cy - r * 0.1)), (int(cx + r * 0.65), int(cy - r * 0.55)), width)
        pygame.draw.line(surf, color, (icx, int(cy + r * 0.42)), (int(cx - r * 0.55), int(cy + r * 0.05)), width)
        pygame.draw.line(surf, color, (icx, int(cy + r * 0.42)), (int(cx + r * 0.55), int(cy + r * 0.05)), width)
        pygame.draw.line(surf, color, (int(cx - r * 0.5), int(cy + r)), (int(cx + r * 0.5), int(cy + r)), width)
    elif symbol == "KEY":
        pygame.draw.circle(surf, color, (icx, int(cy - r * 0.46)), int(r * 0.34), width)
        pygame.draw.line(surf, color, (icx, int(cy - r * 0.12)), (icx, int(cy + r * 0.88)), width)
        pygame.draw.line(surf, color, (icx, int(cy + r * 0.52)), (int(cx + r * 0.42), int(cy + r * 0.52)), width)
        pygame.draw.line(surf, color, (icx, int(cy + r * 0.82)), (int(cx + r * 0.30), int(cy + r * 0.82)), width)
    elif symbol == "SPIRAL":
        pts = []
        steps = 40
        for i in range(steps):
            t = i / (steps - 1)
            ang = t * math.pi * 4.2
            rad = r * (0.12 + 0.82 * t)
            pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
        pygame.draw.lines(surf, color, False, pts, max(2, width - 1))
    elif symbol == "DIAMOND":
        pts = [
            (icx, int(cy - r * 0.92)),
            (int(cx + r * 0.72), icy),
            (icx, int(cy + r * 0.92)),
            (int(cx - r * 0.72), icy),
        ]
        pygame.draw.polygon(surf, color, pts, width)
        pygame.draw.circle(surf, color, (icx, icy), max(3, int(r * 0.18)))


class Renderer:
    """Caches expensive atmosphere layers (gradients, vignette, film grain, radial glows)."""

    def __init__(self) -> None:
        self._bg_cache: Dict[int, pygame.Surface] = {}
        self._glow_cache: Dict[Tuple[int, Tuple[int, int, int]], pygame.Surface] = {}
        self._grain_frames: List[pygame.Surface] = []
        self._vignette = self._build_vignette()
        self._init_grain()

        # Crisp system fonts with graceful fallbacks
        self.font_title = self._load_font(["georgia", "timesnewroman", "serif"], 76, bold=False)
        self.font_chapter = self._load_font(["georgia", "timesnewroman", "serif"], 34, bold=False)
        self.font_sub = self._load_font(["georgia", "timesnewroman", "serif"], 19, italic=True)
        self.font_ui = self._load_font(["consolas", "segoeui", "arial"], 16, bold=False)
        self.font_ui_bold = self._load_font(["consolas", "segoeui", "arial"], 18, bold=True)
        self.font_prompt = self._load_font(["consolas", "segoeui", "arial"], 14, bold=True)
        self.font_small = self._load_font(["georgia", "segoeui", "arial"], 14, bold=False)

    @staticmethod
    def _load_font(names: List[str], size: int, bold: bool = False, italic: bool = False) -> pygame.font.Font:
        for n in names:
            path = pygame.font.match_font(n, bold=bold, italic=italic)
            if path:
                return pygame.font.Font(path, size)
        f = pygame.font.Font(None, size)
        f.set_bold(bold)
        f.set_italic(italic)
        return f

    def _build_vignette(self) -> pygame.Surface:
        w, h = VIRTUAL_W // 2, VIRTUAL_H // 2
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        nx = (xx / w - 0.5) * 2.0
        ny = (yy / h - 0.5) * 2.0
        dist = np.sqrt(nx * nx * 0.92 + ny * ny * 1.15)
        alpha = np.clip((dist - 0.42) / 0.88, 0.0, 1.0) ** 1.75 * 228.0
        arr = np.zeros((h, w, 4), dtype=np.uint8)
        arr[:, :, 3] = alpha.astype(np.uint8)
        surf = pygame.image.frombuffer(arr.tobytes(), (w, h), "RGBA")
        return pygame.transform.smoothscale(surf, (VIRTUAL_W, VIRTUAL_H)).convert_alpha()

    def _init_grain(self) -> None:
        rng = np.random.default_rng(7)
        gw, gh = 640, 360
        for _ in range(4):
            noise = rng.integers(0, 255, size=(gh, gw), dtype=np.uint8)
            arr = np.empty((gh, gw, 4), dtype=np.uint8)
            arr[:, :, 0] = noise
            arr[:, :, 1] = noise
            arr[:, :, 2] = noise
            arr[:, :, 3] = 11  # delicate silver-halide film grain
            s = pygame.image.frombuffer(arr.tobytes(), (gw, gh), "RGBA")
            self._grain_frames.append(pygame.transform.scale(s, (VIRTUAL_W, VIRTUAL_H)).convert_alpha())

    def get_bg_gradient(self, chapter_idx: int, palette: dict) -> pygame.Surface:
        if chapter_idx in self._bg_cache:
            return self._bg_cache[chapter_idx]
        s = pygame.Surface((VIRTUAL_W, VIRTUAL_H)).convert()
        top = palette["bg_top"]
        mid = palette["bg_mid"]
        bot = palette["bg_bot"]
        for y in range(VIRTUAL_H):
            t = y / (VIRTUAL_H - 1)
            if t < 0.54:
                k = t / 0.54
                col = tuple(int(top[i] + (mid[i] - top[i]) * k) for i in range(3))
            else:
                k = (t - 0.54) / 0.46
                col = tuple(int(mid[i] + (bot[i] - mid[i]) * k) for i in range(3))
            pygame.draw.line(s, col, (0, y), (VIRTUAL_W, y))
        self._bg_cache[chapter_idx] = s
        return s

    def get_glow(self, radius: int, color: Tuple[int, int, int]) -> pygame.Surface:
        r = max(16, (radius // 16) * 16)
        key = (r, color)
        if key in self._glow_cache:
            return self._glow_cache[key]
        d = r * 2
        yy, xx = np.mgrid[0:d, 0:d].astype(np.float32)
        dist = np.sqrt((xx - r) ** 2 + (yy - r) ** 2) / r
        a = np.clip(1.0 - dist, 0.0, 1.0) ** 2.15 * 255.0
        arr = np.zeros((d, d, 4), dtype=np.uint8)
        arr[:, :, 0] = color[0]
        arr[:, :, 1] = color[1]
        arr[:, :, 2] = color[2]
        arr[:, :, 3] = a.astype(np.uint8)
        surf = pygame.image.frombuffer(arr.tobytes(), (d, d), "RGBA").convert_alpha()
        self._glow_cache[key] = surf
        return surf

    def draw_glow(
        self,
        surf: pygame.Surface,
        x: float,
        y: float,
        radius: int,
        color: Tuple[int, int, int],
        strength: float = 0.55,
    ) -> None:
        g = self.get_glow(radius, color)
        g.set_alpha(int(max(0.0, min(1.0, strength)) * 255))
        surf.blit(g, (int(x - g.get_width() // 2), int(y - g.get_height() // 2)))

    def draw_light_cone(
        self,
        surf: pygame.Surface,
        top_x: float,
        top_y: float,
        bot_x: float,
        bot_y: float,
        top_w: float,
        bot_w: float,
        color: Tuple[int, int, int],
        alpha: int = 38,
    ) -> None:
        overlay = pygame.Surface((VIRTUAL_W, VIRTUAL_H), pygame.SRCALPHA)
        pts = [
            (top_x - top_w * 0.5, top_y),
            (top_x + top_w * 0.5, top_y),
            (bot_x + bot_w * 0.5, bot_y),
            (bot_x - bot_w * 0.5, bot_y),
        ]
        pygame.draw.polygon(overlay, (*color, alpha), pts)
        # Inner core beam
        pts_in = [
            (top_x - top_w * 0.25, top_y),
            (top_x + top_w * 0.25, top_y),
            (bot_x + bot_w * 0.24, bot_y),
            (bot_x - bot_w * 0.24, bot_y),
        ]
        pygame.draw.polygon(overlay, (*color, max(4, alpha // 2)), pts_in)
        surf.blit(overlay, (0, 0))

    def draw_gear(
        self,
        surf: pygame.Surface,
        cx: float,
        cy: float,
        radius: float,
        teeth: int,
        angle: float,
        color: Tuple[int, int, int],
        hole_color: Optional[Tuple[int, int, int]] = None,
    ) -> None:
        pts = []
        outer = radius + max(5.0, radius * 0.14)
        inner = radius * 0.88
        step = (2.0 * math.pi) / teeth
        for i in range(teeth):
            a0 = angle + i * step
            pts.append((cx + math.cos(a0) * inner, cy + math.sin(a0) * inner))
            pts.append((cx + math.cos(a0 + step * 0.18) * outer, cy + math.sin(a0 + step * 0.18) * outer))
            pts.append((cx + math.cos(a0 + step * 0.50) * outer, cy + math.sin(a0 + step * 0.50) * outer))
            pts.append((cx + math.cos(a0 + step * 0.68) * inner, cy + math.sin(a0 + step * 0.68) * inner))
        pygame.draw.polygon(surf, color, pts)
        if hole_color is not None:
            pygame.draw.circle(surf, hole_color, (int(cx), int(cy)), max(4, int(radius * 0.54)))
            # Spokes
            for s in range(4):
                sa = angle + s * (math.pi * 0.5)
                x1 = cx + math.cos(sa) * radius * 0.18
                y1 = cy + math.sin(sa) * radius * 0.18
                x2 = cx + math.cos(sa) * radius * 0.58
                y2 = cy + math.sin(sa) * radius * 0.58
                pygame.draw.line(surf, color, (x1, y1), (x2, y2), max(3, int(radius * 0.11)))
            pygame.draw.circle(surf, color, (int(cx), int(cy)), max(4, int(radius * 0.22)))
            pygame.draw.circle(surf, hole_color, (int(cx), int(cy)), max(2, int(radius * 0.09)))

    def draw_player(
        self,
        surf: pygame.Surface,
        player: Player,
        cam_x: float,
        cam_y: float,
        eye_color: Tuple[int, int, int] = (255, 255, 255),
    ) -> None:
        if not player.alive:
            return

        cx = player.rect.centerx - cam_x
        bot_y = player.rect.bottom - cam_y
        sy = player.squash
        sx = 1.0 / max(0.75, math.sqrt(sy))

        # Trailing scarf behind body
        scarf_pts = [(p[0] - cam_x, p[1] - cam_y) for p in player.scarf]
        for i in range(len(scarf_pts) - 1):
            w = max(2, int(6 - i * 0.7))
            pygame.draw.line(surf, (18, 19, 22), scarf_pts[i], scarf_pts[i + 1], w)
        # Faint rim highlight on scarf edge
        if len(scarf_pts) >= 3:
            pygame.draw.lines(surf, (96, 102, 110), False, scarf_pts[:5], 1)

        crouch_drop = 12.0 if player.crouching else 0.0
        speed_ratio = min(1.0, abs(player.vx) / 230.0)
        lean = player.facing * (speed_ratio * 4.5 + (6.5 if player.pushing else 0.0) - (4.5 if player.pulling else 0.0))

        hip_x = cx + lean * 0.35
        hip_y = bot_y - 24.0 * sy + crouch_drop
        sh_x = cx + lean * 0.85
        sh_y = hip_y - 21.0 * sy + crouch_drop * 0.3
        head_x = sh_x + player.facing * 2.0 + lean * 0.3
        head_y = sh_y - 13.0 * sy

        body_col = (8, 9, 11)
        rim_col = (86, 92, 98)

        # Legs
        if player.climbing:
            cycle = math.sin(player.anim_time * 10.0)
            l_foot = (hip_x - 6, bot_y - 2 + cycle * 9)
            r_foot = (hip_x + 6, bot_y - 2 - cycle * 9)
            l_knee = (hip_x - 9, (hip_y + l_foot[1]) * 0.5)
            r_knee = (hip_x + 9, (hip_y + r_foot[1]) * 0.5)
        elif not player.on_ground:
            tuck = 1.0 if player.vy < 0 else 0.35
            l_knee = (hip_x + player.facing * 7, hip_y + 10)
            l_foot = (hip_x - player.facing * 4, bot_y - 7 * tuck)
            r_knee = (hip_x - player.facing * 6, hip_y + 12)
            r_foot = (hip_x - player.facing * 11, bot_y - 3)
        elif speed_ratio > 0.08:
            phase = player.anim_time * (8.5 if (player.pushing or player.pulling) else 12.0)
            stride = 12.0 * speed_ratio
            l_swing = math.sin(phase)
            r_swing = math.sin(phase + math.pi)
            l_foot = (hip_x + l_swing * stride, bot_y - max(0.0, math.cos(phase)) * 6.0)
            r_foot = (hip_x + r_swing * stride, bot_y - max(0.0, math.cos(phase + math.pi)) * 6.0)
            l_knee = ((hip_x + l_foot[0]) * 0.5 + player.facing * 3, (hip_y + l_foot[1]) * 0.5 - 2)
            r_knee = ((hip_x + r_foot[0]) * 0.5 + player.facing * 3, (hip_y + r_foot[1]) * 0.5 - 2)
        else:
            breath = math.sin(player.anim_time * 2.2) * 0.8
            sh_y += breath
            head_y += breath
            l_knee = (hip_x - 4, hip_y + 12)
            r_knee = (hip_x + 4, hip_y + 12)
            l_foot = (hip_x - 5, bot_y)
            r_foot = (hip_x + 5, bot_y)

        for knee, foot in ((l_knee, l_foot), (r_knee, r_foot)):
            pygame.draw.line(surf, body_col, (hip_x, hip_y), knee, max(4, int(5 * sx)))
            pygame.draw.line(surf, body_col, knee, foot, max(3, int(4.5 * sx)))

        # Torso (coat silhouette widening slightly at hem)
        hem_w = 11.5 * sx
        sh_w = 7.5 * sx
        torso_pts = [
            (sh_x - sh_w, sh_y),
            (sh_x + sh_w, sh_y),
            (hip_x + hem_w, hip_y + 5),
            (hip_x - hem_w, hip_y + 5),
        ]
        pygame.draw.polygon(surf, body_col, torso_pts)
        # Subtle back-rim edge for crisp figure-ground contrast
        edge_a = torso_pts[0] if player.facing > 0 else torso_pts[1]
        edge_b = torso_pts[3] if player.facing > 0 else torso_pts[2]
        pygame.draw.line(surf, rim_col, edge_a, edge_b, 1)

        # Arms
        if player.pushing or player.pulling or player.reach_timer > 0.0:
            hand_x = sh_x + player.facing * 19.0
            hand_y = sh_y + 5.0
            pygame.draw.line(surf, body_col, (sh_x, sh_y + 3), (hand_x, hand_y), 4)
        elif player.climbing:
            c = math.sin(player.anim_time * 10.0)
            pygame.draw.line(surf, body_col, (sh_x, sh_y + 2), (sh_x - 6, sh_y - 14 - c * 8), 4)
            pygame.draw.line(surf, body_col, (sh_x, sh_y + 2), (sh_x + 6, sh_y - 14 + c * 8), 4)
        else:
            arm_sw = -math.sin(player.anim_time * 12.0) * 9.0 * speed_ratio
            pygame.draw.line(surf, body_col, (sh_x, sh_y + 3), (sh_x + arm_sw, hip_y + 3), 4)

        # Head (classic oversized Limbo silhouette)
        head_r = max(9, int(11.0 * sx))
        pygame.draw.circle(surf, body_col, (int(head_x), int(head_y)), head_r)
        # Slight back-rim arc
        pygame.draw.arc(
            surf,
            rim_col,
            pygame.Rect(int(head_x - head_r), int(head_y - head_r), head_r * 2, head_r * 2),
            math.radians(105 if player.facing > 0 else -15),
            math.radians(195 if player.facing > 0 else 75),
            1,
        )

        # Iconic glowing eyes
        if not player.blinking:
            ex = head_x + player.facing * 4.5
            ey = head_y - 1.0
            eye_offset = 3.2
            self.draw_glow(surf, ex + player.facing * 1.5, ey, 18, eye_color, strength=0.18)
            pygame.draw.circle(surf, eye_color, (int(ex - eye_offset * 0.45), int(ey)), 2)
            pygame.draw.circle(surf, eye_color, (int(ex + eye_offset * 0.95), int(ey)), 2)

    def draw_prompt(self, surf: pygame.Surface, x: float, y: float, text: str, pulse: float) -> None:
        alpha = int(175 + 65 * math.sin(pulse * 4.0))
        label = self.font_prompt.render(text, True, (242, 244, 246))
        pw = label.get_width() + 20
        ph = 28
        box = pygame.Surface((pw, ph), pygame.SRCALPHA)
        pygame.draw.rect(box, (10, 12, 14, min(230, alpha)), (0, 0, pw, ph), border_radius=5)
        pygame.draw.rect(box, (220, 224, 228, min(215, alpha)), (0, 0, pw, ph), width=1, border_radius=5)
        box.blit(label, (10, (ph - label.get_height()) // 2))
        surf.blit(box, (int(x - pw // 2), int(y - ph // 2 + math.sin(pulse * 3.0) * 3.0)))

    def draw_hud(
        self,
        surf: pygame.Surface,
        chapter_name: str,
        chapter_sub: str,
        title_timer: float,
        inventory: List[InventoryItem],
        toast_text: str,
        toast_timer: float,
        muted: bool,
    ) -> None:
        # Fading chapter title card on entry
        if title_timer > 0.0:
            a = 1.0
            if title_timer > 3.6:
                a = max(0.0, (4.3 - title_timer) / 0.7)
            elif title_timer < 1.1:
                a = max(0.0, title_timer / 1.1)
            ia = int(a * 255)
            title_s = self.font_chapter.render(chapter_name, True, (240, 242, 244))
            sub_s = self.font_sub.render(chapter_sub, True, (196, 200, 206))
            title_s.set_alpha(ia)
            sub_s.set_alpha(int(ia * 0.85))
            cx = VIRTUAL_W // 2
            surf.blit(title_s, (cx - title_s.get_width() // 2, 74))
            pygame.draw.line(surf, (190, 194, 200), (cx - 90, 118), (cx + 90, 118), 1) if ia > 110 else None
            surf.blit(sub_s, (cx - sub_s.get_width() // 2, 126))

        # Toast message (e.g. pickup / locked hint / solved)
        if toast_timer > 0.0 and toast_text:
            a = min(1.0, toast_timer * 1.4)
            msg = self.font_ui.render(toast_text, True, (240, 242, 246))
            pw = msg.get_width() + 28
            ph = 34
            bg = pygame.Surface((pw, ph), pygame.SRCALPHA)
            pygame.draw.rect(bg, (10, 12, 15, int(205 * a)), (0, 0, pw, ph), border_radius=5)
            pygame.draw.rect(bg, (186, 190, 196, int(185 * a)), (0, 0, pw, ph), width=1, border_radius=5)
            msg.set_alpha(int(255 * a))
            bg.blit(msg, (14, (ph - msg.get_height()) // 2))
            surf.blit(bg, (VIRTUAL_W // 2 - pw // 2, VIRTUAL_H - 92))

        # Minimal top-right controls hint
        hint = f"[ESC] Menu   [R] Reset   [M] {'Muted' if muted else 'Sound'}"
        hs = self.font_small.render(hint, True, (206, 210, 214))
        hs.set_alpha(155)
        surf.blit(hs, (VIRTUAL_W - hs.get_width() - 22, 16))

        # Small top-left chapter label after big title fades
        if title_timer < 1.2:
            cs = self.font_small.render(chapter_name, True, (210, 214, 218))
            cs.set_alpha(145)
            surf.blit(cs, (22, 16))

        # Bottom-center inventory strip (only if player holds items)
        if inventory:
            slot = 48
            gap = 10
            total_w = len(inventory) * slot + (len(inventory) - 1) * gap
            start_x = VIRTUAL_W // 2 - total_w // 2
            y = VIRTUAL_H - 58
            for i, item in enumerate(inventory):
                sx = start_x + i * (slot + gap)
                box = pygame.Surface((slot, slot), pygame.SRCALPHA)
                pygame.draw.rect(box, (12, 14, 16, 210), (0, 0, slot, slot), border_radius=6)
                pygame.draw.rect(box, (195, 200, 206, 185), (0, 0, slot, slot), width=1, border_radius=6)
                self._draw_item_icon(box, item.icon, slot // 2, slot // 2)
                surf.blit(box, (sx, y))

    def _draw_item_icon(self, surf: pygame.Surface, icon: str, cx: int, cy: int) -> None:
        col = (238, 240, 244)
        if icon == "cog":
            self.draw_gear(surf, cx, cy, 11, 8, 0.25, col, (12, 14, 16))
        elif icon in ("key", "brass_key", "rust_key"):
            c = (242, 214, 152) if icon == "brass_key" else col
            pygame.draw.circle(surf, c, (cx - 7, cy), 6, 2)
            pygame.draw.line(surf, c, (cx - 1, cy), (cx + 12, cy), 2)
            pygame.draw.line(surf, c, (cx + 7, cy), (cx + 7, cy + 5), 2)
            pygame.draw.line(surf, c, (cx + 11, cy), (cx + 11, cy + 4), 2)
        elif icon == "card":
            pygame.draw.rect(surf, (212, 238, 246), (cx - 13, cy - 9, 26, 18), width=2, border_radius=2)
            pygame.draw.rect(surf, (212, 238, 246), (cx - 9, cy - 4, 7, 5))
            pygame.draw.line(surf, (212, 238, 246), (cx + 1, cy - 3), (cx + 9, cy - 3), 2)
            pygame.draw.line(surf, (212, 238, 246), (cx + 1, cy + 2), (cx + 7, cy + 2), 2)

    def apply_post_fx(self, surf: pygame.Surface, frame_idx: int) -> None:
        grain = self._grain_frames[(frame_idx // 3) % len(self._grain_frames)]
        surf.blit(grain, (0, 0))
        surf.blit(self._vignette, (0, 0))
