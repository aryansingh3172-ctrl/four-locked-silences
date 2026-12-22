"""Procedural atmospheric sound synthesizer using NumPy + pygame.sndarray."""

from __future__ import annotations

import math
import random
from typing import Dict, Optional

import numpy as np
import pygame


SAMPLE_RATE = 22050


def _to_sound(samples: np.ndarray) -> Optional[pygame.mixer.Sound]:
    """Convert mono float32 array in [-1, 1] into a stereo pygame Sound."""
    try:
        clipped = np.clip(samples, -1.0, 1.0)
        pcm = (clipped * 32767.0).astype(np.int16)
        stereo = np.column_stack((pcm, pcm))
        return pygame.sndarray.make_sound(stereo)
    except Exception:
        return None


def _noise(duration: float, rng: np.random.Generator) -> np.ndarray:
    n = int(SAMPLE_RATE * duration)
    return rng.uniform(-1.0, 1.0, n).astype(np.float32)


def _lowpass(signal: np.ndarray, alpha: float) -> np.ndarray:
    """Fast vectorized-ish one-pole lowpass via scipy-free cumulative smoothing approximation."""
    out = np.empty_like(signal)
    acc = 0.0
    a = float(alpha)
    b = 1.0 - a
    for i in range(len(signal)):
        acc = a * acc + b * float(signal[i])
        out[i] = acc
    return out


def _env_exp(n: int, decay: float) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n, dtype=np.float32)
    return np.exp(-decay * t)


def _smooth_loop(signal: np.ndarray, fade_samples: int = 2000) -> np.ndarray:
    if len(signal) <= fade_samples * 2:
        return signal
    w = np.linspace(0.0, 1.0, fade_samples, dtype=np.float32)
    out = signal.copy()
    head = out[:fade_samples]
    tail = out[-fade_samples:]
    cross = tail * (1.0 - w) + head * w
    out[:fade_samples] = cross
    return out[:-fade_samples]


class SoundEngine:
    """Lightweight procedural audio engine with zero external asset dependencies."""

    def __init__(self) -> None:
        self.enabled = False
        self.muted = False
        self.sounds: Dict[str, Optional[pygame.mixer.Sound]] = {}
        self.ambients: Dict[str, Optional[pygame.mixer.Sound]] = {}
        self.current_ambient: Optional[str] = None
        self.ambient_channel: Optional[pygame.mixer.Channel] = None
        self._step_toggle = 0

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=2, buffer=512)
            pygame.mixer.set_num_channels(16)
            self.ambient_channel = pygame.mixer.Channel(0)
            self.enabled = True
        except Exception:
            self.enabled = False
            return

        self._generate_all()

    def _generate_all(self) -> None:
        rng = np.random.default_rng(42)

        # ---- SFX ----
        # Footsteps tuned per surface
        self.sounds["step_stone"] = self._make_step(rng, 0.085, 0.72, 110.0, 0.24)
        self.sounds["step_iron"] = self._make_step(rng, 0.11, 0.48, 390.0, 0.20)
        self.sounds["step_wood"] = self._make_step(rng, 0.09, 0.76, 155.0, 0.24)
        self.sounds["step_concrete"] = self._make_step(rng, 0.075, 0.65, 190.0, 0.21)
        self.sounds["step_water"] = self._make_splash(rng, 0.18, 0.22)

        # Jump / Land
        t_j = np.linspace(0.0, 0.11, int(SAMPLE_RATE * 0.11), dtype=np.float32)
        jump = np.sin(2.0 * np.pi * (140.0 + 200.0 * t_j) * t_j) * _env_exp(len(t_j), 9.0) * 0.16
        jump += _lowpass(_noise(0.11, rng), 0.7) * _env_exp(len(t_j), 12.0) * 0.16
        self.sounds["jump"] = _to_sound(jump)

        t_l = np.linspace(0.0, 0.16, int(SAMPLE_RATE * 0.16), dtype=np.float32)
        land = np.sin(2.0 * np.pi * np.maximum(35.0, 95.0 - 300.0 * t_l) * t_l) * _env_exp(len(t_l), 10.0) * 0.34
        land += _lowpass(_noise(0.16, rng), 0.80) * _env_exp(len(t_l), 14.0) * 0.28
        self.sounds["land"] = _to_sound(land)

        # Crate scrape
        sc = _lowpass(_noise(0.18, rng), 0.84) * 0.32
        t_sc = np.linspace(0.0, 0.18, len(sc), dtype=np.float32)
        sc += np.sin(2.0 * np.pi * 68.0 * t_sc) * 0.08
        sc *= np.sin(np.pi * np.linspace(0.0, 1.0, len(sc), dtype=np.float32))
        self.sounds["scrape"] = _to_sound(sc)

        # UI / mechanical clicks
        t_c = np.linspace(0.0, 0.055, int(SAMPLE_RATE * 0.055), dtype=np.float32)
        click = np.sin(2.0 * np.pi * 760.0 * t_c) * _env_exp(len(t_c), 26.0) * 0.22
        click += _noise(0.055, rng) * _env_exp(len(t_c), 42.0) * 0.16
        self.sounds["click"] = _to_sound(click)

        # Gear / stone dial turn
        t_g = np.linspace(0.0, 0.14, int(SAMPLE_RATE * 0.14), dtype=np.float32)
        gear = (np.sin(2.0 * np.pi * 195.0 * t_g) + 0.5 * np.sin(2.0 * np.pi * 412.0 * t_g)) * _env_exp(len(t_g), 14.0) * 0.18
        gear += _lowpass(_noise(0.14, rng), 0.72) * _env_exp(len(t_g), 12.0) * 0.22
        self.sounds["dial"] = _to_sound(gear)

        # Key / item pickup chime (eerie harmonic minor bell)
        t_k = np.linspace(0.0, 0.65, int(SAMPLE_RATE * 0.65), dtype=np.float32)
        pickup = (
            np.sin(2.0 * np.pi * 523.25 * t_k) * 0.35
            + np.sin(2.0 * np.pi * 622.25 * t_k) * 0.22
            + np.sin(2.0 * np.pi * 1046.5 * t_k) * 0.16
        ) * _env_exp(len(t_k), 4.6) * 0.32
        self.sounds["pickup"] = _to_sound(pickup)

        # Heavy lever clunk
        t_lv = np.linspace(0.0, 0.28, int(SAMPLE_RATE * 0.28), dtype=np.float32)
        lever = (np.sin(2.0 * np.pi * 130.0 * t_lv) + 0.6 * np.sin(2.0 * np.pi * 310.0 * t_lv)) * _env_exp(len(t_lv), 9.0) * 0.28
        lever += _lowpass(_noise(0.28, rng), 0.78) * _env_exp(len(t_lv), 8.0) * 0.25
        self.sounds["lever"] = _to_sound(lever)

        # Grandfather clock deep bell chime
        t_b = np.linspace(0.0, 2.2, int(SAMPLE_RATE * 2.2), dtype=np.float32)
        bell = (
            np.sin(2.0 * np.pi * 164.81 * t_b) * 0.50
            + np.sin(2.0 * np.pi * 329.63 * t_b) * 0.24
            + np.sin(2.0 * np.pi * 493.88 * t_b) * 0.15
            + np.sin(2.0 * np.pi * 698.46 * t_b) * 0.08
        ) * _env_exp(len(t_b), 2.1) * 0.42
        self.sounds["bell"] = _to_sound(bell)

        # Unlock / door grind rumble
        t_d = np.linspace(0.0, 1.3, int(SAMPLE_RATE * 1.3), dtype=np.float32)
        door = _lowpass(_noise(1.3, rng), 0.92) * 0.65
        door += np.sin(2.0 * np.pi * (46.0 + 18.0 * np.sin(t_d * 5.0)) * t_d) * 0.24
        door *= np.minimum(1.0, t_d / 0.12) * np.minimum(1.0, (1.3 - t_d) / 0.28)
        self.sounds["door"] = _to_sound(door)

        # Trap snap / death sting
        t_t = np.linspace(0.0, 0.55, int(SAMPLE_RATE * 0.55), dtype=np.float32)
        trap = _noise(0.55, rng) * _env_exp(len(t_t), 15.0) * 0.52
        trap += np.sin(2.0 * np.pi * (105.0 - 55.0 * t_t) * t_t) * _env_exp(len(t_t), 4.2) * 0.45
        trap += np.sin(2.0 * np.pi * 920.0 * t_t) * _env_exp(len(t_t), 22.0) * 0.26
        self.sounds["death"] = _to_sound(trap)

        # Steam hiss
        t_st = np.linspace(0.0, 0.6, int(SAMPLE_RATE * 0.6), dtype=np.float32)
        steam = _noise(0.6, rng) * 0.14
        steam *= np.sin(np.pi * np.linspace(0.0, 1.0, len(t_st), dtype=np.float32))
        self.sounds["steam"] = _to_sound(steam)

        # Electric spark zap
        t_z = np.linspace(0.0, 0.22, int(SAMPLE_RATE * 0.22), dtype=np.float32)
        zap = (np.sign(np.sin(2.0 * np.pi * 120.0 * t_z)) * 0.22 + _noise(0.22, rng) * 0.35) * _env_exp(len(t_z), 12.0)
        self.sounds["zap"] = _to_sound(zap)

        # Water drain whoosh
        t_w = np.linspace(0.0, 1.8, int(SAMPLE_RATE * 1.8), dtype=np.float32)
        drain = _lowpass(_noise(1.8, rng), 0.78) * 0.48
        drain += np.sin(2.0 * np.pi * (92.0 - 22.0 * t_w) * t_w) * 0.14
        drain *= np.minimum(1.0, t_w / 0.18) * np.minimum(1.0, (1.8 - t_w) / 0.35)
        self.sounds["drain"] = _to_sound(drain)

        # Thunder distant roll
        t_th = np.linspace(0.0, 2.4, int(SAMPLE_RATE * 2.4), dtype=np.float32)
        thunder = _lowpass(_noise(2.4, rng), 0.94) * 0.9
        thunder *= np.minimum(1.0, t_th / 0.08) * _env_exp(len(t_th), 1.9)
        self.sounds["thunder"] = _to_sound(thunder * 0.55)

        # Solved chord (haunting warm-cool resolution)
        t_s = np.linspace(0.0, 1.5, int(SAMPLE_RATE * 1.5), dtype=np.float32)
        solved = (
            np.sin(2.0 * np.pi * 220.0 * t_s) * 0.28
            + np.sin(2.0 * np.pi * 329.63 * t_s) * 0.22
            + np.sin(2.0 * np.pi * 440.0 * t_s) * 0.18
            + np.sin(2.0 * np.pi * 554.37 * t_s) * 0.14
        ) * _env_exp(len(t_s), 2.2) * 0.42
        self.sounds["solved"] = _to_sound(solved)

        # ---- Ambient loops (3.5s seamless) ----
        self.ambients["wind"] = self._make_wind_loop(rng)
        self.ambients["foundry"] = self._make_foundry_loop(rng)
        self.ambients["study"] = self._make_study_loop(rng)
        self.ambients["bunker"] = self._make_bunker_loop(rng)

    def _make_step(
        self,
        rng: np.random.Generator,
        duration: float,
        lp_alpha: float,
        tone_freq: float,
        gain: float,
    ) -> Optional[pygame.mixer.Sound]:
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0.0, duration, n, dtype=np.float32)
        body = _lowpass(_noise(duration, rng), lp_alpha) * 0.85
        thump = np.sin(2.0 * np.pi * tone_freq * t) * 0.35
        s = (body + thump) * _env_exp(n, 11.0) * gain
        return _to_sound(s)

    def _make_splash(self, rng: np.random.Generator, duration: float, gain: float) -> Optional[pygame.mixer.Sound]:
        n = int(SAMPLE_RATE * duration)
        s = _lowpass(_noise(duration, rng), 0.55) * _env_exp(n, 7.0) * gain
        return _to_sound(s)

    def _make_wind_loop(self, rng: np.random.Generator) -> Optional[pygame.mixer.Sound]:
        dur = 4.2
        t = np.linspace(0.0, dur, int(SAMPLE_RATE * dur), dtype=np.float32)
        base = _lowpass(_noise(dur, rng), 0.96) * 1.15
        mod = 0.62 + 0.38 * np.sin(2.0 * np.pi * t / dur)
        drone = (np.sin(2.0 * np.pi * 55.0 * t) * 0.08 + np.sin(2.0 * np.pi * 82.41 * t) * 0.04)
        s = (base * mod + drone) * 0.22
        return _to_sound(_smooth_loop(s, 3000))

    def _make_foundry_loop(self, rng: np.random.Generator) -> Optional[pygame.mixer.Sound]:
        dur = 4.0
        t = np.linspace(0.0, dur, int(SAMPLE_RATE * dur), dtype=np.float32)
        rumble = _lowpass(_noise(dur, rng), 0.95) * 0.95
        hum = np.sin(2.0 * np.pi * 48.0 * t) * 0.14 + np.sin(2.0 * np.pi * 96.0 * t) * 0.06
        pulse = 0.72 + 0.28 * np.sin(2.0 * np.pi * t * 1.0)
        # subtle distant clank once per cycle
        clank_pos = int(SAMPLE_RATE * 1.9)
        clank_len = int(SAMPLE_RATE * 0.35)
        clank = np.zeros_like(t)
        tc = np.linspace(0.0, 0.35, clank_len, dtype=np.float32)
        clank[clank_pos : clank_pos + clank_len] = (
            np.sin(2.0 * np.pi * 210.0 * tc) * _env_exp(clank_len, 10.0) * 0.09
        )
        s = (rumble * 0.7 + hum * pulse + clank) * 0.24
        return _to_sound(_smooth_loop(s, 3000))

    def _make_study_loop(self, rng: np.random.Generator) -> Optional[pygame.mixer.Sound]:
        dur = 4.0
        t = np.linspace(0.0, dur, int(SAMPLE_RATE * dur), dtype=np.float32)
        rain = _lowpass(_noise(dur, rng), 0.62) * 0.14
        drone = np.sin(2.0 * np.pi * 65.41 * t) * 0.055
        # Soft grandfather clock tick-tock every 1.0s
        ticks = np.zeros_like(t)
        for idx, freq in ((0.4, 880.0), (1.4, 710.0), (2.4, 880.0), (3.4, 710.0)):
            p = int(SAMPLE_RATE * idx)
            ln = int(SAMPLE_RATE * 0.04)
            tt = np.linspace(0.0, 0.04, ln, dtype=np.float32)
            ticks[p : p + ln] += np.sin(2.0 * np.pi * freq * tt) * _env_exp(ln, 32.0) * 0.10
        s = (rain + drone + ticks) * 0.32
        return _to_sound(_smooth_loop(s, 2500))

    def _make_bunker_loop(self, rng: np.random.Generator) -> Optional[pygame.mixer.Sound]:
        dur = 4.0
        t = np.linspace(0.0, dur, int(SAMPLE_RATE * dur), dtype=np.float32)
        buzz = (
            np.sin(2.0 * np.pi * 60.0 * t) * 0.09
            + np.sin(2.0 * np.pi * 120.0 * t) * 0.045
            + np.sin(2.0 * np.pi * 180.0 * t) * 0.02
        )
        air = _lowpass(_noise(dur, rng), 0.90) * 0.35
        # Distant water drip
        drip = np.zeros_like(t)
        for idx in (0.9, 2.75):
            p = int(SAMPLE_RATE * idx)
            ln = int(SAMPLE_RATE * 0.09)
            td = np.linspace(0.0, 0.09, ln, dtype=np.float32)
            drip[p : p + ln] += np.sin(2.0 * np.pi * (980.0 + 700.0 * td) * td) * _env_exp(ln, 18.0) * 0.12
        s = (buzz + air * 0.4 + drip) * 0.28
        return _to_sound(_smooth_loop(s, 2500))

    def set_ambient(self, kind: str) -> None:
        if not self.enabled or self.ambient_channel is None:
            return
        if self.current_ambient == kind:
            return
        self.current_ambient = kind
        snd = self.ambients.get(kind)
        if snd is None or self.muted:
            self.ambient_channel.stop()
            return
        self.ambient_channel.play(snd, loops=-1, fade_ms=650)

    def play(self, name: str, volume: float = 1.0) -> None:
        if not self.enabled or self.muted:
            return
        snd = self.sounds.get(name)
        if snd is None:
            return
        try:
            snd.set_volume(max(0.0, min(1.0, volume)))
            snd.play()
        except Exception:
            pass

    def play_step(self, surface: str) -> None:
        self._step_toggle ^= 1
        vol = 0.48 if self._step_toggle else 0.38
        key = f"step_{surface}"
        if key not in self.sounds:
            key = "step_stone"
        self.play(key, volume=vol)

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        if not self.enabled or self.ambient_channel is None:
            return self.muted
        if self.muted:
            self.ambient_channel.stop()
        elif self.current_ambient:
            snd = self.ambients.get(self.current_ambient)
            if snd:
                self.ambient_channel.play(snd, loops=-1, fade_ms=250)
        return self.muted
