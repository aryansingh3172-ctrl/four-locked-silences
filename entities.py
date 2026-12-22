"""Game world entities: Player, platforms, crates, ladders, hazards, particles, interactables."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Tuple

import pygame

from constants import (
    COYOTE_TIME,
    GRAVITY,
    JUMP_BUFFER,
    JUMP_VELOCITY,
    MAX_FALL_SPEED,
    PLAYER_CLIMB_SPEED,
    PLAYER_H,
    PLAYER_PUSH_SPEED,
    PLAYER_SPEED,
    PLAYER_W,
)


@dataclass
class Platform:
    rect: pygame.Rect
    one_way: bool = False
    kind: str = "stone"  # stone, iron, wood, concrete, grate, ledge
    visible: bool = True
    solid: bool = True


@dataclass
class Crate:
    rect: pygame.Rect
    kind: str = "stone"  # stone, iron, stool
    vx: float = 0.0
    vy: float = 0.0
    on_ground: bool = False
    start_pos: Tuple[int, int] = (0, 0)

    def __post_init__(self) -> None:
        self.start_pos = (self.rect.x, self.rect.y)

    def reset(self) -> None:
        self.rect.x, self.rect.y = self.start_pos
        self.vx = 0.0
        self.vy = 0.0


@dataclass
class Ladder:
    rect: pygame.Rect
    kind: str = "ladder"  # ladder, rope
    active: bool = True
    sway: float = 0.0
    sway_phase: float = 0.0


@dataclass
class Hazard:
    rect: pygame.Rect
    kind: str = "snare"  # snare, spark
    active: bool = True
    triggered: bool = False


@dataclass
class SteamVent:
    x: float
    y: float  # floor surface y
    width: float
    height: float
    period: float = 3.6
    offset: float = 0.0
    active_frac: float = 0.36
    blocked: bool = False
    timer: float = 0.0

    def phase(self) -> str:
        p = ((self.timer + self.offset) % self.period) / self.period
        if p < self.active_frac:
            return "blast"
        if p > 0.84:
            return "warn"
        return "idle"

    def hitbox(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - self.width * 0.5), int(self.y - self.height), int(self.width), int(self.height))


@dataclass
class Interactable:
    id: str
    rect: pygame.Rect
    prompt: str
    kind: str  # note, item, lever, door, dial, valve, clock, safe, breaker, airlock, plate
    active: bool = True
    used: bool = False
    glow: bool = True
    hint_label: str = ""
    on_interact: Optional[Callable[[], None]] = None


@dataclass
class WaterZone:
    rect: pygame.Rect
    full_top: float
    drained_top: float
    current_top: float
    target_top: float
    electrified: bool = True
    ripple_phase: float = 0.0


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    size: float
    life: float
    max_life: float
    color: Tuple[int, int, int]
    alpha: int = 160
    kind: str = "dust"  # dust, steam, rain, spark, ripple, firefly, ash


@dataclass
class InventoryItem:
    id: str
    name: str
    icon: str  # key, cog, card, brass_key, rust_key


class Player:
    """Articulated Limbo-style silhouette protagonist with scarf physics."""

    def __init__(self, x: float, y: float) -> None:
        self.rect = pygame.Rect(int(x), int(y), PLAYER_W, PLAYER_H)
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1
        self.on_ground = False
        self.climbing = False
        self.pushing = False
        self.pulling = False
        self.crouching = False
        self.alive = True
        self.coyote_timer = 0.0
        self.jump_buffer = 0.0
        self.anim_time = 0.0
        self.step_timer = 0.0
        self.blink_timer = 2.6
        self.blinking = False
        self.in_water = False
        self.reach_timer = 0.0
        self.squash = 1.0
        self.near_interact = False
        self.look_angle = 0.0
        # Simple chained scarf segments (world positions)
        self.scarf: List[Tuple[float, float]] = [(x + PLAYER_W * 0.5, y + 20.0) for _ in range(7)]

    def reset(self, x: float, y: float) -> None:
        self.rect.x = int(x)
        self.rect.y = int(y)
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.climbing = False
        self.pushing = False
        self.pulling = False
        self.crouching = False
        self.alive = True
        self.coyote_timer = 0.0
        self.jump_buffer = 0.0
        self.squash = 1.0
        self.scarf = [(x + PLAYER_W * 0.5, y + 20.0) for _ in range(7)]

    def update_scarf(self, dt: float, wind: float) -> None:
        anchor_x = self.rect.centerx - self.facing * 4.0
        anchor_y = self.rect.top + 22.0 + (8.0 if self.crouching else 0.0)
        self.scarf[0] = (anchor_x, anchor_y)
        seg_len = 7.0
        for i in range(1, len(self.scarf)):
            px, py = self.scarf[i - 1]
            cx, cy = self.scarf[i]
            # Slight wind & gravity
            cx += (-self.facing * 26.0 + wind * 24.0 + math.sin(self.anim_time * 5.0 + i * 0.8) * 18.0) * dt
            cy += (48.0 - abs(self.vx) * 0.14) * dt
            dx = cx - px
            dy = cy - py
            dist = math.hypot(dx, dy) or 0.001
            cx = px + dx / dist * seg_len
            cy = py + dy / dist * seg_len
            self.scarf[i] = (cx, cy)

    def update_timers(self, dt: float) -> None:
        self.anim_time += dt
        self.squash += (1.0 - self.squash) * min(1.0, dt * 14.0)
        if self.reach_timer > 0.0:
            self.reach_timer = max(0.0, self.reach_timer - dt)
        self.blink_timer -= dt
        if self.blink_timer <= 0.0:
            if self.blinking:
                self.blinking = False
                self.blink_timer = random.uniform(2.2, 5.2)
            else:
                self.blinking = True
                self.blink_timer = 0.11

    def request_jump(self) -> None:
        self.jump_buffer = JUMP_BUFFER

    def step_physics(
        self,
        dt: float,
        move_x: float,
        move_y: float,
        hold_pull: bool,
        platforms: List[Platform],
        crates: List[Crate],
        ladders: List[Ladder],
        world_w: int,
        water_surface: Optional[float] = None,
        on_step: Optional[Callable[[str], None]] = None,
        on_jump: Optional[Callable[[], None]] = None,
        on_land: Optional[Callable[[float], None]] = None,
        on_scrape: Optional[Callable[[], None]] = None,
        surface_kind: str = "stone",
    ) -> None:
        if not self.alive:
            return

        self.update_timers(dt)
        self.pushing = False
        self.pulling = False

        if self.on_ground:
            self.coyote_timer = COYOTE_TIME
        else:
            self.coyote_timer = max(0.0, self.coyote_timer - dt)

        if self.jump_buffer > 0.0:
            self.jump_buffer = max(0.0, self.jump_buffer - dt)

        # Detect ladder/rope overlap
        near_ladder: Optional[Ladder] = None
        pc = self.rect.center
        for lad in ladders:
            if lad.active and lad.rect.inflate(14, 8).collidepoint(pc):
                near_ladder = lad
                break

        if near_ladder and abs(move_y) > 0.1:
            self.climbing = True
            self.crouching = False
        elif not near_ladder:
            self.climbing = False

        if self.climbing and near_ladder:
            # Softly snap toward ladder axis
            target_cx = near_ladder.rect.centerx
            self.rect.centerx += int((target_cx - self.rect.centerx) * min(1.0, dt * 10.0))
            self.vx = move_x * PLAYER_SPEED * 0.45
            self.vy = move_y * PLAYER_CLIMB_SPEED
            if abs(move_x) > 0.1:
                self.facing = 1 if move_x > 0 else -1
            if self.jump_buffer > 0.0:
                self.climbing = False
                self.vy = JUMP_VELOCITY * 0.88
                self.vx = move_x * PLAYER_SPEED * 1.05
                self.jump_buffer = 0.0
                self.squash = 1.24
                if on_jump:
                    on_jump()
        else:
            self.crouching = self.on_ground and move_y > 0.5 and abs(move_x) < 0.1
            speed = PLAYER_PUSH_SPEED if self.crouching else PLAYER_SPEED
            if water_surface is not None and self.rect.bottom > water_surface + 12:
                self.in_water = True
                speed *= 0.72
            else:
                self.in_water = False

            target_vx = move_x * speed
            if abs(move_x) > 0.1 and not hold_pull:
                self.facing = 1 if move_x > 0 else -1

            accel = 17.0 if self.on_ground else 11.0
            self.vx += (target_vx - self.vx) * min(1.0, dt * accel)

            # Pull crate while holding Shift
            if hold_pull and self.on_ground and abs(move_x) > 0.1:
                for crate in crates:
                    adj = crate.rect.inflate(16, -6)
                    if adj.colliderect(self.rect) and abs(crate.rect.bottom - self.rect.bottom) < 20:
                        pull_dir = -1 if move_x < 0 else 1
                        if (pull_dir < 0 and crate.rect.centerx > self.rect.centerx) or (
                            pull_dir > 0 and crate.rect.centerx < self.rect.centerx
                        ):
                            self.pulling = True
                            self.vx = move_x * PLAYER_PUSH_SPEED
                            crate.vx = self.vx
                            self._move_crate_x(crate, crate.vx * dt, platforms, crates, world_w)
                            if on_scrape and int(self.anim_time * 5.0) != int((self.anim_time - dt) * 5.0):
                                on_scrape()
                            break

            # Jump execution
            if self.jump_buffer > 0.0 and self.coyote_timer > 0.0:
                self.vy = JUMP_VELOCITY * (0.90 if self.in_water else 1.0)
                self.on_ground = False
                self.coyote_timer = 0.0
                self.jump_buffer = 0.0
                self.squash = 1.24
                if on_jump:
                    on_jump()

            grav = GRAVITY * (0.72 if self.in_water else 1.0)
            self.vy = min(MAX_FALL_SPEED, self.vy + grav * dt)

        # Horizontal movement + crate pushing
        prev_bottom = self.rect.bottom
        dx = self.vx * dt
        self.rect.x += int(round(dx))
        self.rect.x = max(12, min(world_w - self.rect.w - 12, self.rect.x))

        for plat in platforms:
            if not plat.solid or plat.one_way:
                continue
            if self.rect.colliderect(plat.rect):
                if dx > 0:
                    self.rect.right = plat.rect.left
                elif dx < 0:
                    self.rect.left = plat.rect.right
                self.vx = 0.0

        for crate in crates:
            if self.rect.colliderect(crate.rect):
                # Standing mostly above crate? Skip horizontal push
                if prev_bottom <= crate.rect.top + 10:
                    continue
                if self.on_ground and not self.climbing and abs(move_x) > 0.1:
                    push_dx = (1 if move_x > 0 else -1) * PLAYER_PUSH_SPEED * dt
                    moved = self._move_crate_x(crate, push_dx, platforms, crates, world_w)
                    self.pushing = True
                    if moved != 0 and on_scrape and int(self.anim_time * 5.0) != int((self.anim_time - dt) * 5.0):
                        on_scrape()
                if dx > 0:
                    self.rect.right = crate.rect.left
                elif dx < 0:
                    self.rect.left = crate.rect.right

        # Vertical movement
        was_on_ground = self.on_ground
        pre_fall_vy = self.vy
        self.on_ground = False
        dy = self.vy * dt
        self.rect.y += int(round(dy))

        for plat in platforms:
            if not plat.solid:
                continue
            if plat.one_way:
                if self.vy >= 0 and prev_bottom <= plat.rect.top + 12 and self.rect.colliderect(plat.rect):
                    if not (move_y > 0.6 and not self.climbing):
                        self.rect.bottom = plat.rect.top
                        self.vy = 0.0
                        self.on_ground = True
                continue
            if self.rect.colliderect(plat.rect):
                if dy >= 0:
                    self.rect.bottom = plat.rect.top
                    self.vy = 0.0
                    self.on_ground = True
                elif dy < 0:
                    self.rect.top = plat.rect.bottom
                    self.vy = 0.0

        for crate in crates:
            if self.rect.colliderect(crate.rect):
                if dy >= 0 and prev_bottom <= crate.rect.top + 18:
                    self.rect.bottom = crate.rect.top
                    self.vy = 0.0
                    self.on_ground = True
                elif dy < 0 and self.rect.top >= crate.rect.bottom - 18:
                    self.rect.top = crate.rect.bottom
                    self.vy = 0.0

        # Landing thud + squash
        if self.on_ground and not was_on_ground and pre_fall_vy > 190.0:
            self.squash = max(0.76, 1.0 - min(0.24, pre_fall_vy / 2600.0))
            if on_land:
                on_land(pre_fall_vy)

        # Footsteps
        if self.on_ground and abs(self.vx) > 30.0:
            interval = 0.36 if (self.pushing or self.pulling or self.in_water) else 0.25
            self.step_timer += dt
            if self.step_timer >= interval:
                self.step_timer = 0.0
                if on_step:
                    on_step("water" if self.in_water else surface_kind)
        else:
            self.step_timer = 0.14

    def _move_crate_x(
        self,
        crate: Crate,
        dx: float,
        platforms: List[Platform],
        crates: List[Crate],
        world_w: int,
    ) -> float:
        old_x = crate.rect.x
        step = int(round(dx))
        if step == 0:
            step = 1 if dx > 0 else -1
        crate.rect.x += step
        crate.rect.x = max(16, min(world_w - crate.rect.w - 16, crate.rect.x))
        for plat in platforms:
            if not plat.solid or plat.one_way:
                continue
            if crate.rect.colliderect(plat.rect):
                if step > 0:
                    crate.rect.right = plat.rect.left
                else:
                    crate.rect.left = plat.rect.right
        for other in crates:
            if other is crate:
                continue
            if crate.rect.colliderect(other.rect):
                if step > 0:
                    crate.rect.right = other.rect.left
                else:
                    crate.rect.left = other.rect.right
        return float(crate.rect.x - old_x)


def update_crates_gravity(crates: List[Crate], platforms: List[Platform], dt: float) -> None:
    for crate in crates:
        crate.vy = min(MAX_FALL_SPEED, crate.vy + GRAVITY * dt)
        crate.rect.y += int(round(crate.vy * dt))
        crate.on_ground = False
        for plat in platforms:
            if not plat.solid or plat.one_way:
                continue
            if crate.rect.colliderect(plat.rect) and crate.vy >= 0:
                crate.rect.bottom = plat.rect.top
                crate.vy = 0.0
                crate.on_ground = True
