"""All four interconnected monochrome atmospheric escape chapters."""

from __future__ import annotations

import math
import random
from typing import Callable, List, Optional, Tuple

import pygame

from constants import CHAPTER_PALETTES, RUNE_SYMBOLS, VIRTUAL_H, VIRTUAL_W
from entities import (
    Crate,
    Hazard,
    Interactable,
    InventoryItem,
    Ladder,
    Particle,
    Platform,
    SteamVent,
    WaterZone,
    update_crates_gravity,
)
from overlays import (
    BaseOverlay,
    BreakerOverlay,
    ClockOverlay,
    NoteOverlay,
    RuneDialOverlay,
    SafeOverlay,
    ValveGearOverlay,
)
from renderer import Renderer, draw_rune_symbol


class Chapter:
    """Base container for one atmospheric escape-room chapter."""

    def __init__(self, idx: int, world_w: int, spawn: Tuple[float, float], game) -> None:
        self.idx = idx
        self.palette = CHAPTER_PALETTES[idx]
        self.world_w = world_w
        self.spawn = spawn
        self.game = game

        self.platforms: List[Platform] = []
        self.crates: List[Crate] = []
        self.ladders: List[Ladder] = []
        self.hazards: List[Hazard] = []
        self.vents: List[SteamVent] = []
        self.interactables: List[Interactable] = []
        self.water: Optional[WaterZone] = None
        self.particles: List[Particle] = []

        self.door_x = world_w - 220
        self.door_floor_y = 600
        self.door_unlocked = False
        self.door_open = 0.0  # 0..1 animation
        self.wind = 0.25
        self.time = 0.0
        self._init_particles()

    def _init_particles(self) -> None:
        rng = random.Random(100 + self.idx)
        for _ in range(42):
            self.particles.append(
                Particle(
                    x=rng.uniform(0, self.world_w),
                    y=rng.uniform(40, 620),
                    vx=rng.uniform(-12, 18),
                    vy=rng.uniform(-8, 12),
                    size=rng.uniform(1.5, 3.5),
                    life=rng.uniform(2, 9),
                    max_life=9.0,
                    color=self.palette["light"],
                    alpha=rng.randint(55, 145),
                    kind="dust",
                )
            )

    def spawn_burst(self, x: float, y: float, count: int, color: Tuple[int, int, int], speed: float = 120.0) -> None:
        for _ in range(count):
            ang = random.uniform(0, math.pi * 2)
            spd = random.uniform(speed * 0.25, speed)
            self.particles.append(
                Particle(
                    x=x,
                    y=y,
                    vx=math.cos(ang) * spd,
                    vy=math.sin(ang) * spd - 35,
                    size=random.uniform(2.0, 4.5),
                    life=random.uniform(0.35, 0.9),
                    max_life=0.9,
                    color=color,
                    alpha=210,
                    kind="dust",
                )
            )

    def update(self, dt: float) -> None:
        self.time += dt
        if self.door_unlocked and self.door_open < 1.0:
            self.door_open = min(1.0, self.door_open + dt * 0.65)
        update_crates_gravity(self.crates, self.platforms, dt)

        for p in self.particles[:]:
            p.x += p.vx * dt
            p.y += p.vy * dt
            if p.kind == "rain":
                if p.y > 680:
                    p.y = -10
                    p.x = random.uniform(0, self.world_w)
            elif p.kind == "steam":
                p.life -= dt
                p.size += dt * 18.0
                if p.life <= 0:
                    self.particles.remove(p)
            elif p.kind == "spark":
                p.vy += 420 * dt
                p.life -= dt
                if p.life <= 0:
                    self.particles.remove(p)
            elif p.kind == "ripple":
                p.size += dt * 44.0
                p.life -= dt
                if p.life <= 0:
                    self.particles.remove(p)
            else:
                if p.x < -20:
                    p.x = self.world_w + 10
                elif p.x > self.world_w + 20:
                    p.x = -10
                if p.y < 20:
                    p.y = 620
                elif p.y > 640:
                    p.y = 40

        for lad in self.ladders:
            if lad.kind == "rope":
                lad.sway = math.sin(self.time * 1.35 + lad.sway_phase) * 7.0

    def draw_background(self, surf: pygame.Surface, renderer: Renderer, cam_x: float, cam_y: float) -> None:
        surf.blit(renderer.get_bg_gradient(self.idx, self.palette), (0, 0))

    def draw_midground(self, surf: pygame.Surface, renderer: Renderer, cam_x: float, cam_y: float) -> None:
        pass

    def draw_world(self, surf: pygame.Surface, renderer: Renderer, cam_x: float, cam_y: float) -> None:
        fg = self.palette["fg"]
        edge = self.palette["fg_edge"]

        # Platforms
        for plat in self.platforms:
            if not plat.visible:
                continue
            r = plat.rect.move(-int(cam_x), -int(cam_y))
            pygame.draw.rect(surf, fg, r)
            if plat.one_way:
                pygame.draw.line(surf, edge, (r.left, r.top), (r.right, r.top), 3)
                # Iron railing posts / cross braces
                for bx in range(r.left + 12, r.right - 8, 36):
                    pygame.draw.line(surf, edge, (bx, r.top), (bx, r.bottom), 1)
            else:
                pygame.draw.line(surf, edge, (r.left, r.top), (r.right, r.top), 2)

        # Ladders & ropes
        for lad in self.ladders:
            if not lad.active:
                continue
            r = lad.rect.move(-int(cam_x), -int(cam_y))
            if lad.kind == "rope":
                pts = []
                segs = 10
                for i in range(segs + 1):
                    t = i / segs
                    px = r.centerx + lad.sway * t * t
                    py = r.top + r.h * t
                    pts.append((px, py))
                pygame.draw.lines(surf, (148, 150, 144), False, pts, 5)
                pygame.draw.lines(surf, (32, 34, 32), False, [(p[0] + 1, p[1]) for p in pts], 2)
                for i in range(2, segs, 2):
                    pygame.draw.circle(surf, (166, 168, 160), (int(pts[i][0]), int(pts[i][1])), 4)
                pygame.draw.circle(surf, (132, 134, 128), (int(pts[-1][0]), int(pts[-1][1])), 6)
            else:
                pygame.draw.line(surf, edge, (r.left + 5, r.top), (r.left + 5, r.bottom), 3)
                pygame.draw.line(surf, edge, (r.right - 5, r.top), (r.right - 5, r.bottom), 3)
                for ry in range(r.top + 14, r.bottom, 22):
                    pygame.draw.line(surf, edge, (r.left + 4, ry), (r.right - 4, ry), 2)

        # Crates / movable props
        for c in self.crates:
            r = c.rect.move(-int(cam_x), -int(cam_y))
            if c.kind == "stone":
                pygame.draw.rect(surf, (22, 24, 26), r, border_radius=3)
                pygame.draw.rect(surf, (108, 114, 118), r, width=2, border_radius=3)
                pygame.draw.line(surf, (76, 80, 84), (r.left + 8, r.top + 14), (r.right - 10, r.bottom - 16), 1)
                pygame.draw.line(surf, (76, 80, 84), (r.right - 12, r.top + 10), (r.left + 14, r.bottom - 10), 1)
            elif c.kind == "iron":
                pygame.draw.rect(surf, (18, 17, 16), r, border_radius=2)
                pygame.draw.rect(surf, (132, 118, 102), r, width=2, border_radius=2)
                pygame.draw.line(surf, (112, 100, 86), r.topleft, r.bottomright, 2)
                pygame.draw.line(surf, (112, 100, 86), r.topright, r.bottomleft, 2)
                for rx, ry in ((r.left + 6, r.top + 6), (r.right - 6, r.top + 6), (r.left + 6, r.bottom - 6), (r.right - 6, r.bottom - 6)):
                    pygame.draw.circle(surf, (168, 150, 128), (rx, ry), 2)
            else:
                pygame.draw.rect(surf, (24, 22, 22), r, border_radius=3)
                pygame.draw.rect(surf, (124, 118, 112), r, width=2, border_radius=3)

        # Hazards (snare trap)
        for hz in self.hazards:
            if hz.kind == "snare":
                r = hz.rect.move(-int(cam_x), -int(cam_y))
                base_y = r.bottom
                pygame.draw.rect(surf, (18, 18, 20), (r.left, base_y - 5, r.w, 6))
                if hz.triggered:
                    pygame.draw.polygon(
                        surf,
                        (180, 184, 188),
                        [(r.left + 8, base_y - 4), (r.centerx, base_y - 26), (r.right - 8, base_y - 4)],
                        2,
                    )
                else:
                    # Jagged metallic teeth glint
                    teeth = []
                    for i in range(6):
                        tx = r.left + 4 + i * ((r.w - 8) / 5)
                        teeth.append((tx, base_y - 5))
                        if i < 5:
                            teeth.append((tx + (r.w - 8) / 10, base_y - 18))
                    pygame.draw.lines(surf, (186, 190, 194), False, teeth, 2)
                    pygame.draw.circle(surf, (240, 244, 248), (r.centerx, base_y - 9), 3)

    def draw_foreground_fx(self, surf: pygame.Surface, renderer: Renderer, cam_x: float, cam_y: float) -> None:
        # Drifting atmospheric particles
        for p in self.particles:
            px = p.x - cam_x
            py = p.y - cam_y
            if px < -30 or px > VIRTUAL_W + 30 or py < -30 or py > VIRTUAL_H + 30:
                continue
            if p.kind == "rain":
                pygame.draw.line(surf, p.color, (px, py), (px - 5, py + 22), 1)
            elif p.kind == "ripple":
                alpha = int(max(0, p.life / p.max_life) * 150)
                rs = pygame.Surface((int(p.size * 2) + 4, 12), pygame.SRCALPHA)
                pygame.draw.ellipse(rs, (*p.color, alpha), (2, 2, int(p.size * 2), 8), 1)
                surf.blit(rs, (int(px - p.size - 2), int(py - 5)))
            elif p.kind == "steam":
                a = int(max(0, p.life / p.max_life) * p.alpha)
                ss = pygame.Surface((int(p.size * 2) + 2, int(p.size * 2) + 2), pygame.SRCALPHA)
                pygame.draw.circle(ss, (*p.color, a), (int(p.size) + 1, int(p.size) + 1), int(p.size))
                surf.blit(ss, (int(px - p.size), int(py - p.size)))
            else:
                pygame.draw.circle(surf, p.color, (int(px), int(py)), max(1, int(p.size)))

        # Draw subtle glowing aura on unused active interactables
        for it in self.interactables:
            if it.active and it.glow and not it.used:
                cx = it.rect.centerx - cam_x
                cy = it.rect.centery - cam_y
                pulse = 0.22 + 0.14 * math.sin(self.time * 2.8 + cx * 0.02)
                renderer.draw_glow(surf, cx, cy, 48, self.palette["light"], strength=pulse)


# ==============================================================================
# CHAPTER I — MISTY RUINS
# ==============================================================================
class ChapterRuins(Chapter):
    def __init__(self, game) -> None:
        super().__init__(0, world_w=1820, spawn=(110, 534), game=game)
        self.plate_pressed = False
        self.code = [0, 1, 2]  # CRESCENT, EYE, TREE
        self.rope = Ladder(pygame.Rect(1018, 355, 22, 105), kind="rope", active=True, sway_phase=0.5)
        self.platforms = [
            Platform(pygame.Rect(0, 600, 1820, 160), kind="stone"),
            Platform(pygame.Rect(0, 0, 26, 720), kind="stone"),
            Platform(pygame.Rect(1794, 0, 26, 720), kind="stone"),
            # High ruined arch ledge holding the epitaph clue
            Platform(pygame.Rect(1048, 360, 310, 28), one_way=True, kind="stone"),
            # Low mossy stepping stone near left start for ambiance
            Platform(pygame.Rect(270, 558, 70, 42), kind="stone"),
        ]
        self.crates = [Crate(pygame.Rect(610, 544, 56, 56), kind="stone")]
        self.ladders = [self.rope]
        self.hazards = [Hazard(pygame.Rect(425, 580, 56, 22), kind="snare")]
        self.plate_rect = pygame.Rect(860, 590, 96, 12)
        self.door_x = 1560
        self.door_floor_y = 600

        self.epitaph = Interactable(
            id="epitaph",
            rect=pygame.Rect(1165, 294, 56, 66),
            prompt="[E] Read Epitaph",
            kind="note",
            on_interact=self._read_epitaph,
        )
        self.gate = Interactable(
            id="monolith_gate",
            rect=pygame.Rect(self.door_x - 36, 420, 112, 180),
            prompt="[E] Examine Seal",
            kind="dial",
            on_interact=self._open_gate,
        )
        self.sign_hint = Interactable(
            id="ruin_marker",
            rect=pygame.Rect(735, 535, 40, 65),
            prompt="[E] Read Marker",
            kind="note",
            glow=False,
            on_interact=lambda: self.game.open_overlay(
                NoteOverlay(
                    "WEATHERED MARKER",
                    [
                        "Heavy stone wakes the hanging rope.",
                        "Hold [SHIFT] beside a block to pull it back.",
                        "The gate remembers three carved names above.",
                    ],
                    subtitle="Carved into ancient ash-stone",
                )
            ),
        )
        self.interactables = [self.sign_hint, self.epitaph, self.gate]

        # Precompute static trees so silhouettes don't shimmer
        rng = random.Random(17)
        self.far_trees = [(rng.randint(20, 2100), rng.randint(15, 36)) for _ in range(18)]
        self.mid_trees = [(rng.randint(10, 1950), rng.randint(28, 56)) for _ in range(11)]

    def _read_epitaph(self) -> None:
        self.epitaph.used = True
        self.game.open_overlay(
            NoteOverlay(
                "CARVED EPITAPH",
                [
                    "When silence descends upon the gate,",
                    "turn the three stones to match the old path:",
                ],
                subtitle="High Ruin Tablet",
                runes=[RUNE_SYMBOLS[i] for i in self.code],
            )
        )

    def _open_gate(self) -> None:
        if self.door_unlocked:
            self.game.next_chapter()
            return

        def on_solve() -> None:
            self.door_unlocked = True
            self.gate.used = True
            self.gate.prompt = "[E] Enter the Foundry"
            self.game.sound.play("door", 0.85)
            self.game.shake(0.65, 9.0)
            self.game.toast("The monolith rises. Step through the light.")
            self.spawn_burst(self.door_x + 20, 560, 28, (238, 240, 238), 160.0)

        self.game.open_overlay(RuneDialOverlay(self.code, on_solve))

    def update(self, dt: float) -> None:
        super().update(dt)
        # Check pressure plate weighted by stone crate or player
        weighted = any(c.rect.colliderect(self.plate_rect.inflate(0, 18)) for c in self.crates)
        player_on = self.game.player.rect.colliderect(self.plate_rect.inflate(0, 12))
        now_pressed = weighted or player_on
        if now_pressed and not self.plate_pressed:
            self.game.sound.play("lever", 0.65)
            self.game.shake(0.18, 4.0)
            if weighted:
                self.game.toast("The weight locks the plate — the rope unspools!")
        self.plate_pressed = now_pressed

        # Rope unspools smoothly while plate is weighted (stays down permanently once stone holds it!)
        target_h = 240 if self.plate_pressed else 92
        cur_h = self.rope.rect.h
        if cur_h != target_h:
            step = int(dt * 190) + 1
            if cur_h < target_h:
                self.rope.rect.h = min(target_h, cur_h + step)
            else:
                self.rope.rect.h = max(target_h, cur_h - step)

        # Snare traps disarm cleanly if stone crate pushed onto them
        for hz in self.hazards:
            if hz.active and any(c.rect.colliderect(hz.rect) for c in self.crates):
                hz.active = False
                hz.triggered = True
                self.game.sound.play("death", 0.45)
                self.game.shake(0.22, 5.0)
                self.spawn_burst(hz.rect.centerx, hz.rect.bottom - 10, 16, (220, 224, 228), 110)

    def draw_midground(self, surf: pygame.Surface, renderer: Renderer, cam_x: float, cam_y: float) -> None:
        # Far eerie trees & ruined arches (parallax 0.28)
        px_far = cam_x * 0.28
        for tx, tw in self.far_trees:
            x = tx - px_far
            if -100 < x < VIRTUAL_W + 100:
                pygame.draw.rect(surf, self.palette["far_sil"], (x, 0, tw, 640))
                pygame.draw.polygon(surf, self.palette["far_sil"], [(x + tw // 2, 185), (x - 74, 118), (x + tw // 2, 168)])
                pygame.draw.polygon(surf, self.palette["far_sil"], [(x + tw // 2, 245), (x + 88, 168), (x + tw // 2, 226)])

        # Distant ruined arch
        arch_x = 860 - cam_x * 0.4
        pygame.draw.rect(surf, self.palette["far_sil"], (arch_x, 210, 42, 410))
        pygame.draw.rect(surf, self.palette["far_sil"], (arch_x + 210, 230, 42, 390))
        pygame.draw.arc(surf, self.palette["far_sil"], pygame.Rect(arch_x - 2, 120, 256, 180), 0, math.pi, 36)

        # Soft feathered drifting fog banks
        for i in range(5):
            fx = ((i * 330 + self.time * 16 - cam_x * 0.42) % (VIRTUAL_W + 520)) - 260
            fy = 505 + (i % 3) * 32
            renderer.draw_glow(surf, fx + 140, fy, 200, self.palette["fog"], 0.16)

        # Midground gnarled trees with tapered boughs
        px_mid = cam_x * 0.58
        for tx, tw in self.mid_trees:
            x = tx - px_mid
            if -120 < x < VIRTUAL_W + 120:
                pygame.draw.rect(surf, self.palette["mid_sil"], (x, 0, tw, 650))
                pygame.draw.polygon(surf, self.palette["mid_sil"], [(x + tw // 2, 265), (x - 105, 192), (x + tw // 2, 242)])
                pygame.draw.polygon(surf, self.palette["mid_sil"], [(x + tw // 2, 330), (x + 120, 252), (x + tw // 2, 306)])

    def draw_world(self, surf: pygame.Surface, renderer: Renderer, cam_x: float, cam_y: float) -> None:
        # Volumetric misty moon-shaft over epitaph & gate
        renderer.draw_light_cone(surf, 1185 - cam_x, 0, 1190 - cam_x, 420, 120, 260, self.palette["light"], 34)
        renderer.draw_light_cone(surf, self.door_x + 20 - cam_x, 0, self.door_x + 20 - cam_x, 600, 90, 220, self.palette["light"], 30)

        # Tree bough holding the hanging rope
        bough_x = 1018 - cam_x
        pygame.draw.line(surf, self.palette["fg"], (bough_x + 180, 270), (bough_x - 36, 358), 18)
        pygame.draw.rect(surf, self.palette["fg"], (bough_x + 168, 0, 56, 370))

        # Pressure plate visual
        pr = self.plate_rect.move(-int(cam_x), -int(cam_y))
        sink = 6 if self.plate_pressed else 0
        pygame.draw.rect(surf, (132, 138, 140), (pr.left, pr.top + sink, pr.w, pr.h - sink + 4))
        # Subtle cord/guide connecting plate right to the rope mechanism
        pygame.draw.line(surf, (92, 98, 102), (pr.right, pr.bottom), (1018 - cam_x, 594), 1)

        # Stone marker post
        mr = self.sign_hint.rect.move(-int(cam_x), -int(cam_y))
        pygame.draw.rect(surf, (24, 26, 28), (mr.left + 8, mr.top + 8, 24, mr.h - 8), border_radius=4)
        pygame.draw.rect(surf, (130, 136, 140), (mr.left + 8, mr.top + 8, 24, mr.h - 8), width=1, border_radius=4)

        # Carved epitaph tablet on high ledge
        er = self.epitaph.rect.move(-int(cam_x), -int(cam_y))
        pygame.draw.rect(surf, (20, 22, 24), er, border_radius=6)
        pygame.draw.rect(surf, (186, 192, 196), er, width=2, border_radius=6)
        for i, sym_idx in enumerate(self.code):
            draw_rune_symbol(surf, RUNE_SYMBOLS[sym_idx], er.centerx, er.top + 14 + i * 19, 6, (236, 240, 236), 1)

        # Towering Monolith Exit Gate
        gx = self.door_x - int(cam_x)
        gy = 380 - int(cam_y)
        pygame.draw.rect(surf, (14, 15, 17), (gx - 42, gy - 40, 124, 260))
        pygame.draw.rect(surf, (98, 104, 108), (gx - 42, gy - 40, 124, 260), 2)
        # Inner doorway opening glow
        door_rect = pygame.Rect(gx - 18, gy + 40, 76, 180)
        pygame.draw.rect(surf, (236, 242, 240) if self.door_unlocked else (34, 38, 40), door_rect)
        if self.door_unlocked:
            renderer.draw_glow(surf, door_rect.centerx, door_rect.centery, 160, (250, 252, 248), 0.65 * self.door_open)
        # Sliding heavy stone slab
        slab_lift = int(self.door_open * 165)
        slab = door_rect.move(0, -slab_lift)
        pygame.draw.rect(surf, (18, 20, 22), slab)
        pygame.draw.rect(surf, (162, 168, 172), slab, 2)
        # Draw rune rings carved directly onto slab
        for i, sym_idx in enumerate(self.code):
            draw_rune_symbol(surf, RUNE_SYMBOLS[sym_idx], slab.centerx, slab.top + 42 + i * 48, 12, (166, 172, 176), 2)

        super().draw_world(surf, renderer, cam_x, cam_y)


# ==============================================================================
# CHAPTER II — FORGOTTEN FOUNDRY
# ==============================================================================
class ChapterFoundry(Chapter):
    def __init__(self, game) -> None:
        super().__init__(1, world_w=1920, spawn=(105, 534), game=game)
        self.code = [3, 7, 5]
        self.crane_lowered = False
        self.cog_installed = False
        self.has_cog = False
        self.cog_picked = False

        self.platforms = [
            Platform(pygame.Rect(0, 600, 1920, 160), kind="iron"),
            Platform(pygame.Rect(0, 0, 26, 720), kind="iron"),
            Platform(pygame.Rect(1894, 0, 26, 720), kind="iron"),
            # Upper iron catwalk
            Platform(pygame.Rect(835, 370, 560, 24), one_way=True, kind="iron"),
        ]
        self.crates = [Crate(pygame.Rect(290, 544, 56, 56), kind="iron")]
        self.ladders = [Ladder(pygame.Rect(860, 368, 30, 232), kind="ladder")]
        self.vents = [
            SteamVent(x=520, y=600, width=54, height=168, period=3.5, offset=0.0),
            SteamVent(x=1095, y=370, width=48, height=118, period=3.7, offset=1.2),
        ]
        self.door_x = 1630
        self.door_floor_y = 600

        self.blueprint = Interactable(
            id="blueprint",
            rect=pygame.Rect(700, 520, 54, 80),
            prompt="[E] Inspect Blueprint",
            kind="note",
            on_interact=self._read_blueprint,
        )
        self.crane_lever = Interactable(
            id="crane_lever",
            rect=pygame.Rect(942, 314, 42, 56),
            prompt="[E] Pull Crane Lever",
            kind="lever",
            on_interact=self._pull_crane,
        )
        self.cog_item = Interactable(
            id="brass_cog",
            rect=pygame.Rect(1228, 326, 44, 44),
            prompt="[E] Take Brass Cog",
            kind="item",
            active=False,
            on_interact=self._take_cog,
        )
        self.bulkhead = Interactable(
            id="bulkhead",
            rect=pygame.Rect(self.door_x - 38, 415, 116, 185),
            prompt="[E] Furnace Regulator",
            kind="valve",
            on_interact=self._open_bulkhead,
        )
        self.interactables = [self.blueprint, self.crane_lever, self.cog_item, self.bulkhead]
        self.lanterns = [220, 725, 1015, 1340, 1650]

    def _read_blueprint(self) -> None:
        self.blueprint.used = True
        self.game.open_overlay(
            NoteOverlay(
                "BOILER BLUEPRINT",
                [
                    "1. Push an iron crate over floor steam grates to plug them.",
                    "2. Lower the overhead crane to reclaim the spare Brass Cog.",
                    "3. Set the three furnace pressure valves to:",
                ],
                subtitle="Chalked schematic beneath Lamp #2",
                highlight="3  ·  7  ·  5",
            )
        )

    def _pull_crane(self) -> None:
        if self.crane_lowered:
            return
        self.crane_lowered = True
        self.crane_lever.used = True
        self.cog_item.active = True
        self.game.sound.play("lever", 0.78)
        self.game.sound.play("door", 0.45)
        self.game.shake(0.32, 5.5)
        self.game.toast("Chain rattles—the Brass Cog drops onto the upper catwalk.")

    def _take_cog(self) -> None:
        if self.cog_picked:
            return
        self.cog_picked = True
        self.has_cog = True
        self.cog_item.active = False
        self.cog_item.used = True
        self.game.add_item(InventoryItem("cog", "Brass Cog", "cog"))
        self.game.sound.play("pickup", 0.85)
        self.game.toast("Collected: Brass Cog")

    def _open_bulkhead(self) -> None:
        if self.door_unlocked:
            self.game.next_chapter()
            return

        def on_install() -> None:
            self.cog_installed = True
            self.game.remove_item("cog")

        def on_solve() -> None:
            self.door_unlocked = True
            self.bulkhead.used = True
            self.bulkhead.prompt = "[E] Enter Midnight Study"
            self.game.sound.play("door", 0.85)
            self.game.shake(0.6, 8.5)
            self.game.toast("The furnace bulkhead unseals.")
            self.spawn_burst(self.door_x + 20, 560, 26, (250, 224, 180), 150)

        self.game.open_overlay(
            ValveGearOverlay(self.has_cog, self.cog_installed, self.code, on_install, on_solve)
        )

    def update(self, dt: float) -> None:
        super().update(dt)
        # Update steam vents & check crate blocking
        for v in self.vents:
            prev_phase = v.phase()
            v.timer += dt
            v.blocked = any(
                abs(c.rect.centerx - v.x) < 42 and abs(c.rect.bottom - v.y) < 16 for c in self.crates
            )
            ph = v.phase()
            if ph == "blast":
                if prev_phase != "blast" and not v.blocked:
                    self.game.sound.play("steam", 0.35)
                if random.random() < 0.72:
                    if v.blocked:
                        side = -1 if random.random() < 0.5 else 1
                        self.particles.append(
                            Particle(
                                v.x + side * 30,
                                v.y - 12,
                                side * random.uniform(75, 130),
                                random.uniform(-30, -8),
                                random.uniform(6, 12),
                                0.55,
                                0.55,
                                (228, 220, 208),
                                95,
                                "steam",
                            )
                        )
                    else:
                        self.particles.append(
                            Particle(
                                v.x + random.uniform(-14, 14),
                                v.y - 10,
                                random.uniform(-16, 16),
                                -random.uniform(210, 320),
                                random.uniform(8, 16),
                                0.55,
                                0.55,
                                (240, 232, 218),
                                125,
                                "steam",
                            )
                        )
            elif ph == "warn" and random.random() < 0.25:
                self.particles.append(
                    Particle(
                        v.x + random.uniform(-12, 12),
                        v.y - 4,
                        random.uniform(-12, 12),
                        -random.uniform(45, 90),
                        random.uniform(4, 7),
                        0.45,
                        0.45,
                        (212, 202, 186),
                        70,
                        "steam",
                    )
                )

    def draw_midground(self, surf: pygame.Surface, renderer: Renderer, cam_x: float, cam_y: float) -> None:
        # Huge background interlocking rotating gears
        px = cam_x * 0.35
        renderer.draw_gear(surf, 320 - px, 290, 155, 16, self.time * 0.22, self.palette["far_sil"], self.palette["bg_mid"])
        renderer.draw_gear(surf, 560 - px, 420, 112, 12, -self.time * 0.30 + 0.2, self.palette["far_sil"], self.palette["bg_mid"])
        renderer.draw_gear(surf, 980 - px, 210, 190, 18, self.time * 0.16, self.palette["far_sil"], self.palette["bg_mid"])
        renderer.draw_gear(surf, 1280 - px, 430, 128, 14, -self.time * 0.24, self.palette["far_sil"], self.palette["bg_mid"])

        # Vertical furnace columns
        for col_x in range(80, 2200, 340):
            x = col_x - cam_x * 0.55
            pygame.draw.rect(surf, self.palette["mid_sil"], (x, 0, 38, 620))

    def draw_world(self, surf: pygame.Surface, renderer: Renderer, cam_x: float, cam_y: float) -> None:
        # Swaying oil lanterns casting warm ash volumetric cones
        for i, lx in enumerate(self.lanterns):
            sway = math.sin(self.time * 1.1 + i * 1.3) * 14
            sx = lx - cam_x
            flick = 0.85 + 0.15 * math.sin(self.time * 13 + i * 3.7)
            pygame.draw.line(surf, (46, 42, 38), (sx, 0), (sx + sway, 128), 2)
            pygame.draw.rect(surf, (24, 21, 18), (sx + sway - 8, 128, 16, 22), border_radius=3)
            renderer.draw_glow(surf, sx + sway, 142, 64, self.palette["light"], 0.45 * flick)
            renderer.draw_light_cone(surf, sx + sway, 146, sx + sway * 1.8, 600, 28, 220, self.palette["light"], int(26 * flick))

        # Steam vent grates
        for v in self.vents:
            vx = v.x - cam_x
            vy = v.y - cam_y
            pygame.draw.rect(surf, (132, 118, 102), (vx - 28, vy - 5, 56, 7))
            for gx in range(-20, 24, 10):
                pygame.draw.line(surf, (16, 14, 12), (vx + gx, vy - 5), (vx + gx, vy + 2), 2)

        # Blueprint stand
        br = self.blueprint.rect.move(-int(cam_x), -int(cam_y))
        pygame.draw.rect(surf, (28, 24, 20), (br.centerx - 4, br.top + 18, 8, br.h - 18))
        pygame.draw.rect(surf, (214, 202, 182), (br.left, br.top + 4, br.w, 34))
        pygame.draw.rect(surf, (76, 68, 58), (br.left, br.top + 4, br.w, 34), 2)

        # Crane chain & hanging cog hook
        cx = 1250 - cam_x
        chain_bot = 330 if self.crane_lowered else 142
        pygame.draw.line(surf, (150, 138, 120), (cx, 0), (cx, chain_bot), 3)
        pygame.draw.arc(surf, (196, 180, 154), pygame.Rect(cx - 10, chain_bot - 4, 20, 20), math.pi * 0.2, math.pi * 1.7, 3)
        if not self.cog_picked:
            cy = 348 if self.crane_lowered else 166
            renderer.draw_gear(surf, cx, cy, 18, 8, self.time * 0.6, (238, 202, 136), (18, 16, 14))

        # Crane Lever
        lr = self.crane_lever.rect.move(-int(cam_x), -int(cam_y))
        pygame.draw.rect(surf, (38, 34, 30), (lr.left + 6, lr.bottom - 16, 30, 16), border_radius=2)
        ang = 0.55 if self.crane_lowered else -0.55
        pygame.draw.line(
            surf,
            (218, 198, 164),
            (lr.centerx, lr.bottom - 12),
            (lr.centerx + math.sin(ang) * 38, lr.bottom - 12 - math.cos(ang) * 38),
            4,
        )

        # Bulkhead furnace door
        gx = self.door_x - int(cam_x)
        gy = 390 - int(cam_y)
        pygame.draw.rect(surf, (16, 14, 13), (gx - 42, gy - 32, 124, 242))
        pygame.draw.rect(surf, (132, 118, 98), (gx - 42, gy - 32, 124, 242), 2)
        door_rect = pygame.Rect(gx - 20, gy + 32, 80, 178)
        pygame.draw.rect(surf, (250, 228, 184) if self.door_unlocked else (36, 32, 28), door_rect)
        if self.door_unlocked:
            renderer.draw_glow(surf, door_rect.centerx, door_rect.centery, 170, self.palette["light"], 0.65 * self.door_open)
        slab = door_rect.move(0, -int(self.door_open * 165))
        pygame.draw.rect(surf, (22, 19, 17), slab)
        pygame.draw.rect(surf, (176, 154, 124), slab, 2)
        renderer.draw_gear(surf, slab.centerx, slab.centery, 22, 10, self.time * 0.5 if self.cog_installed else 0.0, (186, 162, 126), (22, 19, 17))

        super().draw_world(surf, renderer, cam_x, cam_y)


# ==============================================================================
# CHAPTER III — SEALED MIDNIGHT STUDY
# ==============================================================================
class ChapterStudy(Chapter):
    def __init__(self, game) -> None:
        super().__init__(2, world_w=1820, spawn=(110, 534), game=game)
        self.clock_solved = False
        self.hearth_key_taken = False
        self.ladder_unlocked = False
        self.safe_solved = False
        self.lightning_timer = 5.0
        self.lightning_flash = 0.0
        self.safe_code = [4, 1, 7]

        self.platforms = [
            Platform(pygame.Rect(0, 600, 1820, 160), kind="wood"),
            Platform(pygame.Rect(0, 0, 26, 720), kind="wood"),
            Platform(pygame.Rect(1794, 0, 26, 720), kind="wood"),
            # Library mezzanine balcony
            Platform(pygame.Rect(955, 360, 505, 24), one_way=True, kind="wood"),
        ]
        self.crates = [Crate(pygame.Rect(615, 558, 52, 42), kind="stool")]
        self.attic_ladder = Ladder(pygame.Rect(1012, 358, 30, 242), kind="ladder", active=False)
        self.ladders = [self.attic_ladder]
        self.door_x = 1615
        self.door_floor_y = 600

        self.desk_note = Interactable(
            id="desk_note",
            rect=pygame.Rect(250, 528, 72, 72),
            prompt="[E] Read Letter",
            kind="note",
            on_interact=self._read_letter,
        )
        self.clock = Interactable(
            id="clock",
            rect=pygame.Rect(486, 422, 62, 178),
            prompt="[E] Grandfather Clock",
            kind="clock",
            on_interact=self._open_clock,
        )
        self.fireplace = Interactable(
            id="fireplace",
            rect=pygame.Rect(755, 466, 120, 134),
            prompt="[E] Inspect Hearth",
            kind="item",
            glow=False,
            on_interact=self._inspect_hearth,
        )
        self.ladder_latch = Interactable(
            id="ladder_latch",
            rect=pygame.Rect(996, 515, 62, 85),
            prompt="[E] Unfold Mezzanine Ladder",
            kind="lever",
            glow=False,
            on_interact=self._unlock_ladder,
        )
        self.tome = Interactable(
            id="tome",
            rect=pygame.Rect(1145, 298, 56, 62),
            prompt="[E] Read Open Tome",
            kind="note",
            on_interact=self._read_tome,
        )
        self.safe = Interactable(
            id="safe",
            rect=pygame.Rect(1335, 286, 70, 74),
            prompt="[E] Brass Safe",
            kind="safe",
            on_interact=self._open_safe,
        )
        self.exit_door = Interactable(
            id="study_door",
            rect=pygame.Rect(self.door_x - 36, 415, 112, 185),
            prompt="[E] Sealed Oak Door",
            kind="door",
            on_interact=self._try_exit,
        )
        self.interactables = [
            self.desk_note,
            self.clock,
            self.fireplace,
            self.ladder_latch,
            self.tome,
            self.safe,
            self.exit_door,
        ]

        # Ambient rain streaks stay clipped inside windows (drawn in midground)
        self.win_rain = [(random.uniform(0, 128), random.uniform(0, 300), random.uniform(320, 480)) for _ in range(34)]
        self.book_rows: List[List[Tuple[int, int, int]]] = []
        rng_b = random.Random(91)
        for _ in range(16):
            row = []
            bx = 8
            while bx < 118:
                bw = rng_b.randint(6, 13)
                bh = rng_b.randint(20, 34)
                shade = rng_b.randint(36, 62)
                row.append((bx, bw, bh, shade))
                bx += bw + rng_b.randint(1, 3)
            self.book_rows.append(row)

    def _read_letter(self) -> None:
        self.desk_note.used = True
        self.game.open_overlay(
            NoteOverlay(
                "TORN JOURNAL PAGE",
                [
                    "Rain masks the sound of the pendulum.",
                    "When the great clock strikes the half hour below,",
                    "the cold hearth will yield the mezzanine key.",
                ],
                subtitle="Ink smudged beneath the window",
                highlight="III : XXX   (3:30)",
            )
        )

    def _open_clock(self) -> None:
        if self.clock_solved:
            self.game.toast("The clock already rests at 3:30.")
            return

        def on_solve() -> None:
            self.clock_solved = True
            self.clock.used = True
            self.fireplace.glow = True
            self.fireplace.prompt = "[E] Take Tarnished Key"
            self.game.shake(0.35, 6.0)
            self.game.toast("The bell tolls! Embers fade inside the fireplace...")

        self.game.open_overlay(ClockOverlay(3, 30, on_solve))

    def _inspect_hearth(self) -> None:
        if not self.clock_solved:
            self.game.toast("Scalding embers hiss inside the grate. Check the journal.")
            return
        if not self.hearth_key_taken:
            self.hearth_key_taken = True
            self.fireplace.used = True
            self.fireplace.glow = False
            self.ladder_latch.glow = True
            self.game.add_item(InventoryItem("rust_key", "Tarnished Key", "key"))
            self.game.sound.play("pickup", 0.85)
            self.game.toast("Found: Tarnished Mezzanine Key")

    def _unlock_ladder(self) -> None:
        if self.ladder_unlocked:
            return
        if not self.hearth_key_taken:
            self.game.toast("The folding ladder latch is locked tight.")
            return
        self.ladder_unlocked = True
        self.attic_ladder.active = True
        self.ladder_latch.active = False
        self.game.remove_item("rust_key")
        self.game.sound.play("lever", 0.8)
        self.game.shake(0.24, 5.0)
        self.game.toast("The mezzanine ladder clatters down.")

    def _read_tome(self) -> None:
        self.tome.used = True
        self.game.open_overlay(
            NoteOverlay(
                "ILLUMINATED TOME",
                [
                    "A slip of parchment marks the ledger of brass:",
                    "Turn the three tumblers on the study safe to:",
                ],
                subtitle="Kept beside the upper balustrade",
                highlight="4  ·  1  ·  7",
            )
        )

    def _open_safe(self) -> None:
        if self.safe_solved:
            self.game.toast("The brass safe stands empty.")
            return

        def on_solve() -> None:
            self.safe_solved = True
            self.safe.used = True
            self.game.add_item(InventoryItem("brass_key", "Study Exit Key", "brass_key"))
            self.game.toast("Safe opened! Found: Study Exit Key")

        self.game.open_overlay(SafeOverlay(self.safe_code, on_solve))

    def _try_exit(self) -> None:
        if self.door_unlocked:
            self.game.next_chapter()
            return
        if self.safe_solved:
            self.door_unlocked = True
            self.exit_door.used = True
            self.exit_door.prompt = "[E] Enter Flooded Bunker"
            self.game.remove_item("brass_key")
            self.game.sound.play("door", 0.85)
            self.game.shake(0.45, 7.0)
            self.game.toast("The deadbolts retract.")
        else:
            self.game.toast("Three deadbolts hold this oak door shut.")

    def update(self, dt: float) -> None:
        super().update(dt)
        self.lightning_timer -= dt
        if self.lightning_timer <= 0.0:
            self.lightning_timer = random.uniform(6.5, 11.5)
            self.lightning_flash = 1.0
            self.game.sound.play("thunder", 0.35)
        if self.lightning_flash > 0.0:
            self.lightning_flash = max(0.0, self.lightning_flash - dt * 2.4)

    def draw_midground(self, surf: pygame.Surface, renderer: Renderer, cam_x: float, cam_y: float) -> None:
        # Tall gothic arched windows casting diagonal moonbeams + rain clipped outside
        win_xs = [240, 1120, 1400]
        flash_boost = int(self.lightning_flash * 120)
        for wi, wx in enumerate(win_xs):
            sx = wx - cam_x
            wrect = pygame.Rect(sx, 78, 128, 300)
            pane_col = (min(255, 142 + flash_boost), min(255, 154 + flash_boost), min(255, 172 + flash_boost))
            pygame.draw.rect(surf, pane_col, (wrect.left, wrect.top + 60, wrect.w, wrect.h - 60))
            pygame.draw.circle(surf, pane_col, (wrect.centerx, wrect.top + 64), wrect.w // 2)
            # Rain streaks strictly outside window panes
            rain_surf = pygame.Surface((wrect.w, wrect.h), pygame.SRCALPHA)
            for rx, ry, rspd in self.win_rain:
                yy = (ry + self.time * rspd + wi * 90) % wrect.h
                xx = (rx - self.time * 45 + wi * 23) % wrect.w
                # Keep inside upper arch approximation
                if yy < 60:
                    dx_a = xx - wrect.w * 0.5
                    dy_a = 60 - yy
                    if dx_a * dx_a + dy_a * dy_a > (wrect.w * 0.5) ** 2:
                        continue
                pygame.draw.line(rain_surf, (226, 236, 248, 145), (xx, yy), (xx - 4, yy + 18), 1)
            surf.blit(rain_surf, wrect.topleft)
            # Mullions
            pygame.draw.line(surf, self.palette["mid_sil"], (wrect.centerx, wrect.top), (wrect.centerx, wrect.bottom), 6)
            pygame.draw.line(surf, self.palette["mid_sil"], (wrect.left, wrect.top + 145), (wrect.right, wrect.top + 145), 6)
            pygame.draw.line(surf, self.palette["mid_sil"], (wrect.left, wrect.top + 225), (wrect.right, wrect.top + 225), 6)
            renderer.draw_light_cone(surf, wrect.centerx, wrect.bottom - 180, wrect.centerx + 115, 600, 110, 260, pane_col, 24 + flash_boost // 5)

        # Populated Victorian bookshelves silhouette
        for bi, bx in enumerate((500, 1230)):
            sx = bx - cam_x
            pygame.draw.rect(surf, (20, 22, 26), (sx, 260, 130, 340))
            pygame.draw.rect(surf, (44, 48, 56), (sx, 260, 130, 340), 2)
            for ri, sy in enumerate(range(296, 590, 42)):
                row = self.book_rows[(bi * 8 + ri) % len(self.book_rows)]
                for ox, bw, bh, shade in row:
                    pygame.draw.rect(surf, (shade, shade + 2, shade + 6), (sx + ox, sy - bh, bw, bh))
                pygame.draw.line(surf, (62, 66, 76), (sx + 4, sy), (sx + 126, sy), 3)

        # Creepy portrait centered cleanly between shelf & fireplace — eyes track player!
        px_p = 690 - cam_x
        pygame.draw.rect(surf, (18, 19, 22), (px_p - 38, 320, 76, 98), border_radius=3)
        pygame.draw.rect(surf, (116, 112, 108), (px_p - 38, 320, 76, 98), 3)
        pygame.draw.circle(surf, (52, 54, 60), (int(px_p), 358), 16)
        pygame.draw.ellipse(surf, (38, 40, 45), (int(px_p - 22), 374, 44, 34))
        dx = max(-3, min(3, (self.game.player.rect.centerx - 690) / 110.0))
        dy = max(-2, min(2, (self.game.player.rect.centery - 358) / 140.0))
        pygame.draw.circle(surf, (236, 238, 244), (int(px_p - 5 + dx), int(356 + dy)), 2)
        pygame.draw.circle(surf, (236, 238, 244), (int(px_p + 5 + dx), int(356 + dy)), 2)

        # Swaying chandelier
        ch_x = 840 - cam_x
        sway = math.sin(self.time * 0.85) * 18
        pygame.draw.line(surf, (38, 40, 46), (ch_x, 0), (ch_x + sway, 150), 3)
        pygame.draw.line(surf, (28, 30, 34), (ch_x + sway - 64, 150), (ch_x + sway + 64, 150), 5)
        for off in (-56, -24, 24, 56):
            renderer.draw_glow(surf, ch_x + sway + off, 138, 28, self.palette["accent"], 0.34)
            pygame.draw.circle(surf, (250, 232, 192), (int(ch_x + sway + off), 138), 3)

    def draw_world(self, surf: pygame.Surface, renderer: Renderer, cam_x: float, cam_y: float) -> None:
        # Desk + open journal
        dr = self.desk_note.rect.move(-int(cam_x), -int(cam_y))
        pygame.draw.rect(surf, (22, 20, 20), (dr.left, dr.top + 28, dr.w, 8))
        pygame.draw.rect(surf, (22, 20, 20), (dr.left + 8, dr.top + 36, 8, 36))
        pygame.draw.rect(surf, (22, 20, 20), (dr.right - 16, dr.top + 36, 8, 36))
        pygame.draw.rect(surf, (224, 218, 202), (dr.left + 22, dr.top + 21, 28, 7))

        # Grandfather clock
        cr = self.clock.rect.move(-int(cam_x), -int(cam_y))
        pygame.draw.rect(surf, (18, 17, 20), cr, border_radius=4)
        pygame.draw.rect(surf, (116, 112, 108), cr, 2, border_radius=4)
        pygame.draw.circle(surf, (232, 228, 216), (cr.centerx, cr.top + 38), 22)
        h_ang = math.radians(((3 if self.clock_solved else 12) % 12) * 30 - 90)
        m_ang = math.radians((30 if self.clock_solved else 0) * 6 - 90)
        pygame.draw.line(surf, (16, 16, 18), (cr.centerx, cr.top + 38), (cr.centerx + math.cos(h_ang) * 11, cr.top + 38 + math.sin(h_ang) * 11), 3)
        pygame.draw.line(surf, (16, 16, 18), (cr.centerx, cr.top + 38), (cr.centerx + math.cos(m_ang) * 16, cr.top + 38 + math.sin(m_ang) * 16), 2)
        # Swinging pendulum visible in glass case
        pend_x = cr.centerx + math.sin(self.time * 3.14159) * 14
        pygame.draw.line(surf, (168, 152, 124), (cr.centerx, cr.top + 76), (pend_x, cr.top + 148), 2)
        pygame.draw.circle(surf, (218, 196, 148), (int(pend_x), cr.top + 148), 6)

        # Fireplace hearth
        fr = self.fireplace.rect.move(-int(cam_x), -int(cam_y))
        pygame.draw.rect(surf, (22, 21, 24), fr)
        pygame.draw.rect(surf, (108, 104, 102), (fr.left - 8, fr.top - 10, fr.w + 16, 14))
        inner = pygame.Rect(fr.left + 22, fr.top + 42, fr.w - 44, fr.h - 42)
        pygame.draw.rect(surf, (8, 8, 10), inner)
        if not self.clock_solved:
            flick = 0.55 + 0.25 * math.sin(self.time * 11.0)
            renderer.draw_glow(surf, inner.centerx, inner.bottom - 22, 92, (242, 196, 132), 0.48 * flick)
            # Layered flickering hearth flames
            for ox, h_mul, col in ((-12, 0.72, (216, 170, 106)), (0, 1.0, (244, 212, 152)), (12, 0.68, (216, 170, 106))):
                sw = math.sin(self.time * 9.0 + ox) * 4
                pygame.draw.polygon(
                    surf,
                    col,
                    [
                        (inner.centerx + ox - 11, inner.bottom - 6),
                        (inner.centerx + ox + sw, inner.bottom - (36 * flick + 18) * h_mul),
                        (inner.centerx + ox + 11, inner.bottom - 6),
                    ],
                )
        elif not self.hearth_key_taken:
            renderer.draw_glow(surf, inner.centerx, inner.bottom - 14, 34, (246, 232, 194), 0.55)
            pygame.draw.circle(surf, (246, 232, 194), (inner.centerx, inner.bottom - 14), 5)

        # Retracted ladder stub before unlock
        if not self.ladder_unlocked:
            lx = self.attic_ladder.rect.x - int(cam_x)
            pygame.draw.rect(surf, (112, 108, 102), (lx, 360, 30, 56), 2)

        # Open Tome on mezzanine
        tr = self.tome.rect.move(-int(cam_x), -int(cam_y))
        pygame.draw.rect(surf, (28, 24, 24), (tr.centerx - 4, tr.top + 22, 8, 40))
        pygame.draw.polygon(surf, (236, 232, 218), [(tr.left, tr.top + 20), (tr.centerx, tr.top + 26), (tr.right, tr.top + 20), (tr.right, tr.top + 10), (tr.centerx, tr.top + 15), (tr.left, tr.top + 10)])

        # Brass Safe
        sr = self.safe.rect.move(-int(cam_x), -int(cam_y))
        pygame.draw.rect(surf, (26, 25, 24), sr, border_radius=4)
        pygame.draw.rect(surf, (198, 178, 138), sr, 2, border_radius=4)
        pygame.draw.circle(surf, (226, 204, 158), (sr.centerx, sr.centery), 13, 2)

        # Exit Oak Door
        gx = self.door_x - int(cam_x)
        gy = 392 - int(cam_y)
        pygame.draw.rect(surf, (18, 16, 18), (gx - 38, gy - 26, 116, 234))
        pygame.draw.rect(surf, (124, 118, 114), (gx - 38, gy - 26, 116, 234), 2)
        door_rect = pygame.Rect(gx - 18, gy + 28, 76, 180)
        pygame.draw.rect(surf, (220, 234, 244) if self.door_unlocked else (34, 30, 32), door_rect)
        if self.door_unlocked:
            renderer.draw_glow(surf, door_rect.centerx, door_rect.centery, 160, (220, 236, 248), 0.65 * self.door_open)
        slab = door_rect.move(0, -int(self.door_open * 165))
        pygame.draw.rect(surf, (22, 19, 20), slab)
        pygame.draw.rect(surf, (150, 142, 132), slab, 2)
        pygame.draw.circle(surf, (238, 214, 162), (slab.right - 14, slab.centery + 8), 4)

        super().draw_world(surf, renderer, cam_x, cam_y)


# ==============================================================================
# CHAPTER IV — FLOODED BUNKER
# ==============================================================================
class ChapterBunker(Chapter):
    def __init__(self, game) -> None:
        super().__init__(3, world_w=1920, spawn=(105, 494), game=game)
        self.breaker = {"lights": True, "pump": False, "arc": True, "airlock": False}
        self.has_card = False
        self.card_taken = False
        self.water_drain_played = False
        self.drip_timer = 0.7

        self.platforms = [
            # Left concrete deck
            Platform(pygame.Rect(0, 560, 460, 200), kind="concrete"),
            # Basin dry pit floor
            Platform(pygame.Rect(460, 650, 900, 110), kind="concrete"),
            # Right concrete deck
            Platform(pygame.Rect(1360, 560, 560, 200), kind="concrete"),
            # Outer walls
            Platform(pygame.Rect(0, 0, 26, 720), kind="concrete"),
            Platform(pygame.Rect(1894, 0, 26, 720), kind="concrete"),
            # Upper gantry running across the whole flooded basin
            Platform(pygame.Rect(380, 370, 1040, 22), one_way=True, kind="iron"),
        ]
        self.ladders = [
            Ladder(pygame.Rect(408, 368, 30, 192), kind="ladder"),
            Ladder(pygame.Rect(640, 368, 30, 282), kind="ladder"),
            Ladder(pygame.Rect(1370, 368, 30, 192), kind="ladder"),
        ]
        self.water = WaterZone(
            rect=pygame.Rect(460, 550, 900, 100),
            full_top=550.0,
            drained_top=648.0,
            current_top=550.0,
            target_top=550.0,
            electrified=True,
        )
        self.door_x = 1690
        self.door_floor_y = 560

        self.clipboard = Interactable(
            id="clipboard",
            rect=pygame.Rect(245, 488, 52, 72),
            prompt="[E] Read Schematic",
            kind="note",
            on_interact=self._read_clipboard,
        )
        self.breaker_box = Interactable(
            id="breaker_box",
            rect=pygame.Rect(885, 294, 62, 76),
            prompt="[E] Breaker Panel",
            kind="breaker",
            on_interact=self._open_breaker,
        )
        self.card_case = Interactable(
            id="card_case",
            rect=pygame.Rect(1055, 608, 54, 42),
            prompt="[E] Take Keycard",
            kind="item",
            on_interact=self._take_card,
        )
        self.airlock = Interactable(
            id="airlock",
            rect=pygame.Rect(self.door_x - 36, 375, 118, 185),
            prompt="[E] Surface Airlock",
            kind="airlock",
            on_interact=self._try_airlock,
        )
        self.interactables = [self.clipboard, self.breaker_box, self.card_case, self.airlock]

    def _read_clipboard(self) -> None:
        self.clipboard.used = True
        self.game.open_overlay(
            NoteOverlay(
                "BUNKER SCHEMATIC",
                [
                    "Max safe junction load is 3 units.",
                    "1. Cut the ARC COIL before touching water.",
                    "2. Run SUMP PUMP to drain the lower basin.",
                    "3. Grab the Override Keycard from the exposed case.",
                    "4. Shift power to SURFACE AIRLOCK to escape.",
                ],
                subtitle="Water-stained clipboard by Entrance Lamp",
            )
        )

    def _open_breaker(self) -> None:
        def on_change() -> None:
            if self.water:
                self.water.electrified = self.breaker["arc"]
                if self.breaker["pump"]:
                    self.water.target_top = self.water.drained_top
                    if not self.water_drain_played:
                        self.water_drain_played = True
                        self.game.sound.play("drain", 0.85)
                        self.game.shake(0.45, 5.0)
                        self.game.toast("Sump pump roars to life—the basin is draining!")
                else:
                    self.water.target_top = self.water.current_top

        self.game.open_overlay(BreakerOverlay(self.breaker, max_load=3, on_change=on_change))

    def _take_card(self) -> None:
        if self.card_taken:
            return
        if self.water and self.water.current_top < 612:
            self.game.toast("The locker is still submerged—drain the basin first.")
            return
        self.card_taken = True
        self.has_card = True
        self.card_case.used = True
        self.card_case.glow = False
        self.game.add_item(InventoryItem("card", "Override Keycard", "card"))
        self.game.sound.play("pickup", 0.9)
        self.game.toast("Found: Override Keycard — route power to AIRLOCK!")

    def _try_airlock(self) -> None:
        if self.door_unlocked:
            self.game.win_game()
            return
        if not self.has_card:
            self.game.toast("Keycard required. Check the locker at the bottom of the basin.")
            return
        if not self.breaker["airlock"]:
            self.game.toast("Airlock unpowered — toggle AIRLOCK ON at the Breaker Panel.")
            return
        self.door_unlocked = True
        self.airlock.used = True
        self.airlock.prompt = "[E] Step into Daylight"
        self.game.remove_item("card")
        self.game.sound.play("solved", 0.9)
        self.game.sound.play("door", 0.9)
        self.game.shake(0.75, 10.0)
        self.game.toast("Surface bulkhead unlocked. Dawn waits outside.")

    def update(self, dt: float) -> None:
        super().update(dt)
        if self.water:
            self.water.ripple_phase += dt * 2.6
            diff = self.water.target_top - self.water.current_top
            if abs(diff) > 0.5:
                self.water.current_top += math.copysign(min(abs(diff), dt * 36.0), diff)
            self.water.rect.top = int(self.water.current_top)
            self.water.rect.h = max(0, int(650 - self.water.current_top))

            # Water drip ripples
            self.drip_timer -= dt
            if self.drip_timer <= 0.0:
                self.drip_timer = random.uniform(0.55, 1.35)
                dx = random.uniform(520, 1300)
                if self.water.rect.h > 8:
                    self.particles.append(
                        Particle(dx, self.water.current_top + 2, 0, 0, 6.0, 0.85, 0.85, (206, 232, 244), 160, "ripple")
                    )

            # Live arc cable sparks
            if self.water.electrified and random.random() < 0.28:
                self.particles.append(
                    Particle(
                        820 + random.uniform(-6, 6),
                        self.water.current_top - 4,
                        random.uniform(-90, 90),
                        -random.uniform(70, 175),
                        2.5,
                        0.32,
                        0.32,
                        (230, 250, 255),
                        240,
                        "spark",
                    )
                )

    def draw_midground(self, surf: pygame.Surface, renderer: Renderer, cam_x: float, cam_y: float) -> None:
        # Heavy concrete pillars
        for px_w in range(120, 2000, 320):
            x = px_w - cam_x * 0.65
            pygame.draw.rect(surf, self.palette["mid_sil"], (x, 0, 44, 660))

        # Overhead fluorescent tubes (dim dramatically if lights breaker is off)
        lights_on = self.breaker["lights"]
        for i, lx in enumerate((260, 680, 1100, 1520)):
            sx = lx - cam_x
            pygame.draw.rect(surf, (46, 54, 58), (sx - 56, 78, 112, 10))
            if lights_on:
                flick = 1.0 if (i != 2 or math.sin(self.time * 19.0) > -0.65) else 0.35
                pygame.draw.rect(surf, (230, 248, 255), (sx - 48, 86, 96, 6))
                renderer.draw_glow(surf, sx, 92, 96, self.palette["light"], 0.36 * flick)
                renderer.draw_light_cone(surf, sx, 90, sx, 640, 88, 280, self.palette["light"], int(22 * flick))

        # Diegetic conduit power cable connecting Breaker Box -> Airlock Terminal!
        cable_col = (212, 244, 255) if self.breaker["airlock"] else (58, 70, 78)
        pts = [(916 - cam_x, 330), (1440 - cam_x, 330), (1440 - cam_x, 470), (self.door_x - 28 - cam_x, 470)]
        pygame.draw.lines(surf, cable_col, False, pts, 4 if self.breaker["airlock"] else 2)

    def draw_world(self, surf: pygame.Surface, renderer: Renderer, cam_x: float, cam_y: float) -> None:
        # Clipboard stand
        cr = self.clipboard.rect.move(-int(cam_x), -int(cam_y))
        pygame.draw.rect(surf, (38, 44, 48), (cr.centerx - 4, cr.top + 18, 8, cr.h - 18))
        pygame.draw.rect(surf, (206, 218, 224), (cr.left + 6, cr.top + 6, 40, 32))

        # Breaker Box on upper gantry (industrial panel with 4 vertical toggle slots)
        br = self.breaker_box.rect.move(-int(cam_x), -int(cam_y))
        pygame.draw.rect(surf, (20, 26, 30), br, border_radius=4)
        pygame.draw.rect(surf, (150, 174, 186), br, 2, border_radius=4)
        pygame.draw.rect(surf, (12, 16, 20), br.inflate(-14, -18))
        for i, key in enumerate(("lights", "pump", "arc", "airlock")):
            sx = br.left + 14 + (i % 2) * 20
            sy = br.top + 18 + (i // 2) * 26
            on = self.breaker[key]
            pygame.draw.rect(surf, (38, 46, 52), (sx, sy, 12, 18), border_radius=2)
            col = (212, 248, 255) if on else (82, 92, 98)
            knob_y = sy + 2 if on else sy + 10
            pygame.draw.rect(surf, col, (sx + 2, knob_y, 8, 6), border_radius=1)

        # Hanging exposed arc cable
        ax = 820 - cam_x
        pygame.draw.line(surf, (46, 54, 58), (ax, 392), (ax + math.sin(self.time * 2.1) * 5, 558), 3)
        if self.breaker["arc"]:
            renderer.draw_glow(surf, ax, 548, 54, (220, 248, 255), 0.45 + 0.25 * math.sin(self.time * 28.0))

        # Keycard locker in basin
        kr = self.card_case.rect.move(-int(cam_x), -int(cam_y))
        pygame.draw.rect(surf, (24, 30, 34), kr, border_radius=3)
        pygame.draw.rect(surf, (148, 172, 182), kr, 2, border_radius=3)
        if not self.card_taken:
            pygame.draw.rect(surf, (218, 244, 255), (kr.centerx - 10, kr.centery - 6, 20, 12))

        # Massive Final Surface Airlock
        gx = self.door_x - int(cam_x)
        gy = 350 - int(cam_y)
        pygame.draw.rect(surf, (18, 22, 26), (gx - 42, gy - 32, 128, 242))
        pygame.draw.rect(surf, (148, 174, 186) if self.breaker["airlock"] else (76, 88, 96), (gx - 42, gy - 32, 128, 242), 2)
        door_rect = pygame.Rect(gx - 20, gy + 32, 84, 178)
        # Warm golden-white dawn breaks monochrome when escaped!
        pygame.draw.rect(surf, (254, 248, 232) if self.door_unlocked else (28, 34, 38), door_rect)
        if self.door_unlocked:
            renderer.draw_glow(surf, door_rect.centerx, door_rect.centery, 260, (255, 246, 224), 0.85 * self.door_open)
            renderer.draw_light_cone(surf, door_rect.centerx, door_rect.top, door_rect.left - 180, 560, 80, 360, (255, 248, 228), int(75 * self.door_open))
        slab = door_rect.move(0, -int(self.door_open * 165))
        pygame.draw.rect(surf, (22, 26, 30), slab)
        pygame.draw.rect(surf, (166, 192, 204), slab, 2)
        pygame.draw.circle(surf, (216, 244, 255) if self.breaker["airlock"] else (76, 88, 96), (slab.centerx, slab.centery), 24, 3)

        super().draw_world(surf, renderer, cam_x, cam_y)

        # Translucent animated flooded water drawn on top of basin walls & locker
        if self.water and self.water.rect.h > 2:
            wr = self.water.rect.move(-int(cam_x), -int(cam_y))
            wsurf = pygame.Surface((wr.w, wr.h), pygame.SRCALPHA)
            wsurf.fill((48, 72, 84, 138))
            surf.blit(wsurf, wr.topleft)
            wave_pts = []
            for x in range(0, wr.w + 12, 16):
                wy = wr.top + math.sin(self.water.ripple_phase + x * 0.045) * 3.0
                wave_pts.append((wr.left + x, wy))
            pygame.draw.lines(surf, (206, 236, 248), False, wave_pts, 2)
            # Electric surface crackle when ARC coil is live
            if self.water.electrified and random.random() < 0.55:
                zx = wr.left + random.randint(20, wr.w - 40)
                pts = [(zx, wr.top), (zx + 16, wr.top - 10), (zx + 34, wr.top + 4), (zx + 52, wr.top - 6)]
                pygame.draw.lines(surf, (238, 252, 255), False, pts, 2)
