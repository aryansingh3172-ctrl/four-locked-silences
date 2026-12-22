// All four atmospheric escape-room chapters (Web port)

(function () {
  const {
    VIRTUAL_W,
    VIRTUAL_H,
    CHAPTER_PALETTES,
    RUNE_SYMBOLS,
    rgb,
    rectsOverlap,
    inflateRect,
    rand,
    seededRandom,
    drawRuneSymbol,
    NoteOverlay,
    RuneDialOverlay,
    ValveGearOverlay,
    ClockOverlay,
    SafeOverlay,
    BreakerOverlay,
    PHYSICS,
  } = FLS;

  class Chapter {
    constructor(idx, worldW, spawn, game) {
      this.idx = idx;
      this.palette = CHAPTER_PALETTES[idx];
      this.worldW = worldW;
      this.spawn = spawn;
      this.game = game;

      this.platforms = [];
      this.crates = [];
      this.ladders = [];
      this.hazards = [];
      this.vents = [];
      this.interactables = [];
      this.water = null;
      this.particles = [];

      this.doorX = worldW - 220;
      this.doorFloorY = 600;
      this.doorUnlocked = false;
      this.doorOpen = 0;
      this.wind = 0.25;
      this.time = 0;
      this._initParticles();
    }

    _initParticles() {
      const r = seededRandom(100 + this.idx);
      for (let i = 0; i < 42; i++) {
        this.particles.push({
          x: r() * this.worldW,
          y: 40 + r() * 580,
          vx: -12 + r() * 30,
          vy: -8 + r() * 20,
          size: 1.5 + r() * 2.0,
          life: 2 + r() * 7,
          maxLife: 9,
          color: this.palette.light,
          alpha: 0.35 + r() * 0.35,
          kind: "dust",
        });
      }
    }

    spawnBurst(x, y, count, color, speed = 120) {
      for (let i = 0; i < count; i++) {
        const ang = Math.random() * Math.PI * 2;
        const spd = speed * (0.25 + Math.random() * 0.75);
        this.particles.push({
          x,
          y,
          vx: Math.cos(ang) * spd,
          vy: Math.sin(ang) * spd - 35,
          size: rand(2, 4.5),
          life: rand(0.35, 0.9),
          maxLife: 0.9,
          color,
          alpha: 0.85,
          kind: "dust",
        });
      }
    }

    update(dt) {
      this.time += dt;
      if (this.doorUnlocked && this.doorOpen < 1) {
        this.doorOpen = Math.min(1, this.doorOpen + dt * 0.65);
      }
      // Crate gravity
      for (const c of this.crates) {
        c.vy = Math.min(PHYSICS.MAX_FALL_SPEED, (c.vy || 0) + PHYSICS.GRAVITY * dt);
        c.rect.y += c.vy * dt;
        for (const p of this.platforms) {
          if (!p.solid || p.oneWay) continue;
          if (rectsOverlap(c.rect, p.rect) && c.vy >= 0) {
            c.rect.y = p.rect.y - c.rect.h;
            c.vy = 0;
          }
        }
      }
      // Particles
      for (let i = this.particles.length - 1; i >= 0; i--) {
        const p = this.particles[i];
        p.x += p.vx * dt;
        p.y += p.vy * dt;
        if (p.kind === "steam") {
          p.life -= dt;
          p.size += dt * 18;
          if (p.life <= 0) this.particles.splice(i, 1);
        } else if (p.kind === "spark") {
          p.vy += 420 * dt;
          p.life -= dt;
          if (p.life <= 0) this.particles.splice(i, 1);
        } else if (p.kind === "ripple") {
          p.size += dt * 44;
          p.life -= dt;
          if (p.life <= 0) this.particles.splice(i, 1);
        } else {
          if (p.x < -20) p.x = this.worldW + 10;
          else if (p.x > this.worldW + 20) p.x = -10;
          if (p.y < 20) p.y = 620;
          else if (p.y > 640) p.y = 40;
        }
      }
      for (const lad of this.ladders) {
        if (lad.kind === "rope") {
          lad.sway = Math.sin(this.time * 1.35 + (lad.swayPhase || 0)) * 7;
        }
      }
    }

    drawBackground(ctx, renderer) {
      renderer.drawBgGradient(ctx, this.palette);
    }

    drawMidground() {}

    drawWorld(ctx, renderer, camX, camY) {
      const fg = rgb(this.palette.fg);
      const edge = rgb(this.palette.fgEdge);

      for (const plat of this.platforms) {
        if (plat.visible === false) continue;
        const x = plat.rect.x - camX;
        const y = plat.rect.y - camY;
        ctx.fillStyle = fg;
        ctx.fillRect(x, y, plat.rect.w, plat.rect.h);
        ctx.strokeStyle = edge;
        ctx.lineWidth = plat.oneWay ? 3 : 2;
        ctx.beginPath();
        ctx.moveTo(x, y);
        ctx.lineTo(x + plat.rect.w, y);
        ctx.stroke();
        if (plat.oneWay) {
          ctx.lineWidth = 1;
          for (let bx = x + 12; bx < x + plat.rect.w - 8; bx += 36) {
            ctx.beginPath();
            ctx.moveTo(bx, y);
            ctx.lineTo(bx, y + plat.rect.h);
            ctx.stroke();
          }
        }
      }

      for (const lad of this.ladders) {
        if (!lad.active) continue;
        const x = lad.rect.x - camX;
        const y = lad.rect.y - camY;
        if (lad.kind === "rope") {
          ctx.save();
          const cx = x + lad.rect.w / 2;
          ctx.strokeStyle = "#949690";
          ctx.lineWidth = 5;
          ctx.lineCap = "round";
          ctx.beginPath();
          for (let i = 0; i <= 10; i++) {
            const t = i / 10;
            const px = cx + (lad.sway || 0) * t * t;
            const py = y + lad.rect.h * t;
            if (i === 0) ctx.moveTo(px, py);
            else ctx.lineTo(px, py);
          }
          ctx.stroke();
          ctx.fillStyle = "#848680";
          ctx.beginPath();
          ctx.arc(cx + (lad.sway || 0), y + lad.rect.h, 6, 0, Math.PI * 2);
          ctx.fill();
          ctx.restore();
        } else {
          ctx.strokeStyle = edge;
          ctx.lineWidth = 3;
          ctx.beginPath();
          ctx.moveTo(x + 5, y);
          ctx.lineTo(x + 5, y + lad.rect.h);
          ctx.moveTo(x + lad.rect.w - 5, y);
          ctx.lineTo(x + lad.rect.w - 5, y + lad.rect.h);
          ctx.stroke();
          ctx.lineWidth = 2;
          for (let ry = y + 14; ry < y + lad.rect.h; ry += 22) {
            ctx.beginPath();
            ctx.moveTo(x + 4, ry);
            ctx.lineTo(x + lad.rect.w - 4, ry);
            ctx.stroke();
          }
        }
      }

      for (const c of this.crates) {
        const x = c.rect.x - camX;
        const y = c.rect.y - camY;
        const { w, h } = c.rect;
        if (c.kind === "stone") {
          renderer.roundRect(ctx, x, y, w, h, 3, "#16181a", "#6c7276", 2);
          ctx.strokeStyle = "#4c5054";
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(x + 8, y + 14);
          ctx.lineTo(x + w - 10, y + h - 16);
          ctx.moveTo(x + w - 12, y + 10);
          ctx.lineTo(x + 14, y + h - 10);
          ctx.stroke();
        } else if (c.kind === "iron") {
          renderer.roundRect(ctx, x, y, w, h, 2, "#121110", "#847666", 2);
          ctx.strokeStyle = "#706456";
          ctx.beginPath();
          ctx.moveTo(x, y);
          ctx.lineTo(x + w, y + h);
          ctx.moveTo(x + w, y);
          ctx.lineTo(x, y + h);
          ctx.stroke();
          ctx.fillStyle = "#a89680";
          for (const [rx, ry] of [[x + 6, y + 6], [x + w - 6, y + 6], [x + 6, y + h - 6], [x + w - 6, y + h - 6]]) {
            ctx.beginPath();
            ctx.arc(rx, ry, 2, 0, Math.PI * 2);
            ctx.fill();
          }
        } else {
          renderer.roundRect(ctx, x, y, w, h, 3, "#181616", "#7c7670", 2);
        }
      }

      for (const hz of this.hazards) {
        if (hz.kind !== "snare") continue;
        const x = hz.rect.x - camX;
        const baseY = hz.rect.y + hz.rect.h - camY;
        ctx.fillStyle = "#121214";
        ctx.fillRect(x, baseY - 5, hz.rect.w, 6);
        ctx.strokeStyle = "#babec2";
        ctx.lineWidth = 2;
        ctx.beginPath();
        if (hz.triggered) {
          ctx.moveTo(x + 8, baseY - 4);
          ctx.lineTo(x + hz.rect.w / 2, baseY - 26);
          ctx.lineTo(x + hz.rect.w - 8, baseY - 4);
        } else {
          for (let i = 0; i < 6; i++) {
            const tx = x + 4 + i * ((hz.rect.w - 8) / 5);
            if (i === 0) ctx.moveTo(tx, baseY - 5);
            else ctx.lineTo(tx, baseY - 5);
            if (i < 5) ctx.lineTo(tx + (hz.rect.w - 8) / 10, baseY - 18);
          }
        }
        ctx.stroke();
        if (!hz.triggered) {
          ctx.fillStyle = "#f0f4f8";
          ctx.beginPath();
          ctx.arc(x + hz.rect.w / 2, baseY - 9, 3, 0, Math.PI * 2);
          ctx.fill();
        }
      }
    }

    drawForegroundFx(ctx, renderer, camX, camY) {
      for (const p of this.particles) {
        const px = p.x - camX;
        const py = p.y - camY;
        if (px < -30 || px > VIRTUAL_W + 30 || py < -30 || py > VIRTUAL_H + 30) continue;
        if (p.kind === "ripple") {
          const a = Math.max(0, p.life / p.maxLife) * 0.6;
          ctx.strokeStyle = rgb(p.color, a);
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.ellipse(px, py, p.size, 4, 0, 0, Math.PI * 2);
          ctx.stroke();
        } else if (p.kind === "steam") {
          const a = Math.max(0, p.life / p.maxLife) * p.alpha;
          ctx.fillStyle = rgb(p.color, a);
          ctx.beginPath();
          ctx.arc(px, py, p.size, 0, Math.PI * 2);
          ctx.fill();
        } else {
          ctx.fillStyle = rgb(p.color, p.alpha);
          ctx.beginPath();
          ctx.arc(px, py, Math.max(1, p.size), 0, Math.PI * 2);
          ctx.fill();
        }
      }
      for (const it of this.interactables) {
        if (it.active && it.glow && !it.used) {
          const cx = it.rect.x + it.rect.w / 2 - camX;
          const cy = it.rect.y + it.rect.h / 2 - camY;
          const pulse = 0.22 + 0.14 * Math.sin(this.time * 2.8 + cx * 0.02);
          renderer.drawGlow(ctx, cx, cy, 48, this.palette.light, pulse);
        }
      }
    }
  }

  // ---- CHAPTER I: MISTY RUINS ----
  class ChapterRuins extends Chapter {
    constructor(game) {
      super(0, 1820, [110, 534], game);
      this.platePressed = false;
      this.code = [0, 1, 2];
      this.rope = { rect: { x: 1018, y: 355, w: 22, h: 105 }, kind: "rope", active: true, sway: 0, swayPhase: 0.5 };
      this.platforms = [
        { rect: { x: 0, y: 600, w: 1820, h: 160 }, solid: true, oneWay: false },
        { rect: { x: 0, y: 0, w: 26, h: 720 }, solid: true, oneWay: false },
        { rect: { x: 1794, y: 0, w: 26, h: 720 }, solid: true, oneWay: false },
        { rect: { x: 1048, y: 360, w: 310, h: 28 }, solid: true, oneWay: true },
        { rect: { x: 270, y: 558, w: 70, h: 42 }, solid: true, oneWay: false },
      ];
      this.crates = [{ rect: { x: 610, y: 544, w: 56, h: 56 }, kind: "stone", vy: 0 }];
      this.ladders = [this.rope];
      this.hazards = [{ rect: { x: 425, y: 580, w: 56, h: 22 }, kind: "snare", active: true, triggered: false }];
      this.plateRect = { x: 860, y: 590, w: 96, h: 12 };
      this.doorX = 1560;
      this.doorFloorY = 600;

      this.epitaph = {
        id: "epitaph",
        rect: { x: 1165, y: 294, w: 56, h: 66 },
        prompt: "[E] Read Epitaph",
        active: true, used: false, glow: true,
        onInteract: () => {
          this.epitaph.used = true;
          this.game.openOverlay(
            new NoteOverlay(
              "CARVED EPITAPH",
              ["When silence descends upon the gate,", "turn the three stones to match the old path:"],
              "High Ruin Tablet",
              this.code.map((i) => RUNE_SYMBOLS[i])
            )
          );
        },
      };
      this.gate = {
        id: "monolith_gate",
        rect: { x: this.doorX - 36, y: 420, w: 112, h: 180 },
        prompt: "[E] Examine Seal",
        active: true, used: false, glow: true,
        onInteract: () => {
          if (this.doorUnlocked) { this.game.nextChapter(); return; }
          this.game.openOverlay(
            new RuneDialOverlay(this.code, () => {
              this.doorUnlocked = true;
              this.gate.used = true;
              this.gate.prompt = "[E] Enter the Foundry";
              this.game.sound.play("door", 0.9);
              this.game.shake(0.65, 9);
              this.game.toast("The monolith rises. Step through the light.");
              this.spawnBurst(this.doorX + 20, 560, 28, [238, 240, 238], 160);
            })
          );
        },
      };
      this.signHint = {
        id: "ruin_marker",
        rect: { x: 735, y: 535, w: 40, h: 65 },
        prompt: "[E] Read Marker",
        active: true, used: false, glow: false,
        onInteract: () =>
          this.game.openOverlay(
            new NoteOverlay(
              "WEATHERED MARKER",
              [
                "Heavy stone wakes the hanging rope.",
                "Hold [SHIFT] beside a block to pull it back.",
                "The gate remembers three carved names above.",
              ],
              "Carved into ancient ash-stone"
            )
          ),
      };
      this.interactables = [this.signHint, this.epitaph, this.gate];

      const r = seededRandom(17);
      this.farTrees = Array.from({ length: 18 }, () => [20 + r() * 2080, 15 + r() * 22]);
      this.midTrees = Array.from({ length: 11 }, () => [10 + r() * 1940, 28 + r() * 28]);
    }

    update(dt) {
      super.update(dt);
      const weighted = this.crates.some((c) => rectsOverlap(c.rect, inflateRect(this.plateRect, 0, 18)));
      const playerOn = rectsOverlap(this.game.player.rect, inflateRect(this.plateRect, 0, 12));
      const now = weighted || playerOn;
      if (now && !this.platePressed) {
        this.game.sound.play("lever", 0.65);
        this.game.shake(0.18, 4);
        if (weighted) this.game.toast("The weight locks the plate — the rope unspools!");
      }
      this.platePressed = now;
      const targetH = this.platePressed ? 240 : 92;
      if (this.rope.rect.h !== targetH) {
        const step = dt * 190;
        this.rope.rect.h = this.rope.rect.h < targetH
          ? Math.min(targetH, this.rope.rect.h + step)
          : Math.max(targetH, this.rope.rect.h - step);
      }
      for (const hz of this.hazards) {
        if (hz.active && this.crates.some((c) => rectsOverlap(c.rect, hz.rect))) {
          hz.active = false;
          hz.triggered = true;
          this.game.sound.play("death", 0.45);
          this.game.shake(0.22, 5);
          this.spawnBurst(hz.rect.x + hz.rect.w / 2, hz.rect.y + 12, 16, [220, 224, 228], 110);
        }
      }
    }

    drawMidground(ctx, renderer, camX) {
      const pxFar = camX * 0.28;
      ctx.fillStyle = rgb(this.palette.farSil);
      for (const [tx, tw] of this.farTrees) {
        const x = tx - pxFar;
        if (x > -100 && x < VIRTUAL_W + 100) {
          ctx.fillRect(x, 0, tw, 640);
          ctx.beginPath();
          ctx.moveTo(x + tw / 2, 185); ctx.lineTo(x - 74, 118); ctx.lineTo(x + tw / 2, 168);
          ctx.moveTo(x + tw / 2, 245); ctx.lineTo(x + 88, 168); ctx.lineTo(x + tw / 2, 226);
          ctx.fill();
        }
      }
      const ax = 860 - camX * 0.4;
      ctx.fillRect(ax, 210, 42, 410);
      ctx.fillRect(ax + 210, 230, 42, 390);
      ctx.strokeStyle = rgb(this.palette.farSil);
      ctx.lineWidth = 36;
      ctx.beginPath();
      ctx.arc(ax + 126, 215, 110, Math.PI, 0);
      ctx.stroke();

      for (let i = 0; i < 5; i++) {
        const fx = ((i * 330 + this.time * 16 - camX * 0.42) % (VIRTUAL_W + 520) + (VIRTUAL_W + 520)) % (VIRTUAL_W + 520) - 260;
        renderer.drawGlow(ctx, fx + 140, 505 + (i % 3) * 32, 200, this.palette.fog, 0.16);
      }

      const pxMid = camX * 0.58;
      ctx.fillStyle = rgb(this.palette.midSil);
      for (const [tx, tw] of this.midTrees) {
        const x = tx - pxMid;
        if (x > -120 && x < VIRTUAL_W + 120) {
          ctx.fillRect(x, 0, tw, 650);
          ctx.beginPath();
          ctx.moveTo(x + tw / 2, 265); ctx.lineTo(x - 105, 192); ctx.lineTo(x + tw / 2, 242);
          ctx.moveTo(x + tw / 2, 330); ctx.lineTo(x + 120, 252); ctx.lineTo(x + tw / 2, 306);
          ctx.fill();
        }
      }
    }

    drawWorld(ctx, renderer, camX, camY) {
      renderer.drawLightCone(ctx, 1185 - camX, 0, 1190 - camX, 420, 120, 260, this.palette.light, 0.13);
      renderer.drawLightCone(ctx, this.doorX + 20 - camX, 0, this.doorX + 20 - camX, 600, 90, 220, this.palette.light, 0.12);

      const bx = 1018 - camX;
      ctx.strokeStyle = rgb(this.palette.fg);
      ctx.lineWidth = 18;
      ctx.beginPath();
      ctx.moveTo(bx + 180, 270);
      ctx.lineTo(bx - 36, 358);
      ctx.stroke();
      ctx.fillStyle = rgb(this.palette.fg);
      ctx.fillRect(bx + 168, 0, 56, 370);

      const sink = this.platePressed ? 6 : 0;
      ctx.fillStyle = "#848a8c";
      ctx.fillRect(this.plateRect.x - camX, this.plateRect.y + sink - camY, this.plateRect.w, this.plateRect.h - sink + 4);
      ctx.strokeStyle = "#5c6266";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(this.plateRect.x + this.plateRect.w - camX, this.plateRect.y + this.plateRect.h - camY);
      ctx.lineTo(1018 - camX, 594);
      ctx.stroke();

      renderer.roundRect(ctx, this.signHint.rect.x + 8 - camX, this.signHint.rect.y + 8 - camY, 24, 57, 4, "#181a1c", "#82888c", 1);

      const er = { x: this.epitaph.rect.x - camX, y: this.epitaph.rect.y - camY, w: this.epitaph.rect.w, h: this.epitaph.rect.h };
      renderer.roundRect(ctx, er.x, er.y, er.w, er.h, 6, "#141618", "#bac0c4", 2);
      this.code.forEach((si, i) => drawRuneSymbol(ctx, RUNE_SYMBOLS[si], er.x + er.w / 2, er.y + 14 + i * 19, 6, "#ecf0ec", 1.5, "#141618"));

      const gx = this.doorX - camX;
      const gy = 380 - camY;
      ctx.fillStyle = "#0e0f11";
      ctx.fillRect(gx - 42, gy - 40, 124, 260);
      ctx.strokeStyle = "#62686c";
      ctx.lineWidth = 2;
      ctx.strokeRect(gx - 42, gy - 40, 124, 260);
      ctx.fillStyle = this.doorUnlocked ? "#ecf2f0" : "#222628";
      ctx.fillRect(gx - 18, gy + 40, 76, 180);
      if (this.doorUnlocked) renderer.drawGlow(ctx, gx + 20, gy + 130, 160, [250, 252, 248], 0.65 * this.doorOpen);
      const lift = this.doorOpen * 165;
      ctx.fillStyle = "#121416";
      ctx.fillRect(gx - 18, gy + 40 - lift, 76, 180);
      ctx.strokeStyle = "#a2a8ac";
      ctx.strokeRect(gx - 18, gy + 40 - lift, 76, 180);
      this.code.forEach((si, i) => drawRuneSymbol(ctx, RUNE_SYMBOLS[si], gx + 20, gy + 82 - lift + i * 48, 12, "#a6acb0", 2, "#121416"));

      super.drawWorld(ctx, renderer, camX, camY);
    }
  }

  // ---- CHAPTER II: FORGOTTEN FOUNDRY ----
  class ChapterFoundry extends Chapter {
    constructor(game) {
      super(1, 1920, [105, 534], game);
      this.code = [3, 7, 5];
      this.craneLowered = false;
      this.cogInstalled = false;
      this.hasCog = false;
      this.cogPicked = false;

      this.platforms = [
        { rect: { x: 0, y: 600, w: 1920, h: 160 }, solid: true, oneWay: false },
        { rect: { x: 0, y: 0, w: 26, h: 720 }, solid: true, oneWay: false },
        { rect: { x: 1894, y: 0, w: 26, h: 720 }, solid: true, oneWay: false },
        { rect: { x: 835, y: 370, w: 560, h: 24 }, solid: true, oneWay: true },
      ];
      this.crates = [{ rect: { x: 290, y: 544, w: 56, h: 56 }, kind: "iron", vy: 0 }];
      this.ladders = [{ rect: { x: 860, y: 368, w: 30, h: 232 }, kind: "ladder", active: true }];
      this.vents = [
        { x: 520, y: 600, width: 54, height: 168, period: 3.5, offset: 0, timer: 0, blocked: false },
        { x: 1095, y: 370, width: 48, height: 118, period: 3.7, offset: 1.2, timer: 0, blocked: false },
      ];
      this.doorX = 1630;
      this.lanterns = [220, 725, 1015, 1340, 1650];

      this.blueprint = {
        id: "blueprint", rect: { x: 700, y: 520, w: 54, h: 80 }, prompt: "[E] Inspect Blueprint", active: true, used: false, glow: true,
        onInteract: () => {
          this.blueprint.used = true;
          this.game.openOverlay(
            new NoteOverlay("BOILER BLUEPRINT", [
              "1. Push an iron crate over floor steam grates to plug them.",
              "2. Lower the overhead crane to reclaim the spare Brass Cog.",
              "3. Set the three furnace pressure valves to:",
            ], "Chalked schematic beneath Lamp #2", null, "3  ·  7  ·  5")
          );
        },
      };
      this.craneLever = {
        id: "crane_lever", rect: { x: 942, y: 314, w: 42, h: 56 }, prompt: "[E] Pull Crane Lever", active: true, used: false, glow: true,
        onInteract: () => {
          if (this.craneLowered) return;
          this.craneLowered = true;
          this.craneLever.used = true;
          this.cogItem.active = true;
          this.game.sound.play("lever", 0.8);
          this.game.sound.play("door", 0.45);
          this.game.shake(0.32, 5.5);
          this.game.toast("Chain rattles — the Brass Cog drops onto the upper catwalk.");
        },
      };
      this.cogItem = {
        id: "brass_cog", rect: { x: 1228, y: 326, w: 44, h: 44 }, prompt: "[E] Take Brass Cog", active: false, used: false, glow: true,
        onInteract: () => {
          if (this.cogPicked) return;
          this.cogPicked = true;
          this.hasCog = true;
          this.cogItem.active = false;
          this.cogItem.used = true;
          this.game.addItem({ id: "cog", icon: "cog" });
          this.game.sound.play("pickup", 0.9);
          this.game.toast("Collected: Brass Cog");
        },
      };
      this.bulkhead = {
        id: "bulkhead", rect: { x: this.doorX - 38, y: 415, w: 116, h: 185 }, prompt: "[E] Furnace Regulator", active: true, used: false, glow: true,
        onInteract: () => {
          if (this.doorUnlocked) { this.game.nextChapter(); return; }
          this.game.openOverlay(
            new ValveGearOverlay(
              this.hasCog, this.cogInstalled, this.code,
              () => { this.cogInstalled = true; this.game.removeItem("cog"); },
              () => {
                this.doorUnlocked = true;
                this.bulkhead.used = true;
                this.bulkhead.prompt = "[E] Enter Midnight Study";
                this.game.sound.play("door", 0.9);
                this.game.shake(0.6, 8.5);
                this.game.toast("The furnace bulkhead unseals.");
                this.spawnBurst(this.doorX + 20, 560, 26, [250, 224, 180], 150);
              }
            )
          );
        },
      };
      this.interactables = [this.blueprint, this.craneLever, this.cogItem, this.bulkhead];
    }

    ventPhase(v) {
      const p = ((v.timer + v.offset) % v.period) / v.period;
      if (p < 0.36) return "blast";
      if (p > 0.84) return "warn";
      return "idle";
    }

    update(dt) {
      super.update(dt);
      for (const v of this.vents) {
        const prev = this.ventPhase(v);
        v.timer += dt;
        v.blocked = this.crates.some(
          (c) => Math.abs(c.rect.x + c.rect.w / 2 - v.x) < 42 && Math.abs(c.rect.y + c.rect.h - v.y) < 16
        );
        const ph = this.ventPhase(v);
        if (ph === "blast") {
          if (prev !== "blast" && !v.blocked) this.game.sound.play("steam", 0.35);
          if (Math.random() < 0.72) {
            if (v.blocked) {
              const side = Math.random() < 0.5 ? -1 : 1;
              this.particles.push({ x: v.x + side * 30, y: v.y - 12, vx: side * rand(75, 130), vy: rand(-30, -8), size: rand(6, 12), life: 0.55, maxLife: 0.55, color: [228, 220, 208], alpha: 0.38, kind: "steam" });
            } else {
              this.particles.push({ x: v.x + rand(-14, 14), y: v.y - 10, vx: rand(-16, 16), vy: -rand(210, 320), size: rand(8, 16), life: 0.55, maxLife: 0.55, color: [240, 232, 218], alpha: 0.5, kind: "steam" });
            }
          }
        } else if (ph === "warn" && Math.random() < 0.25) {
          this.particles.push({ x: v.x + rand(-12, 12), y: v.y - 4, vx: rand(-12, 12), vy: -rand(45, 90), size: rand(4, 7), life: 0.45, maxLife: 0.45, color: [212, 202, 186], alpha: 0.28, kind: "steam" });
        }
      }
    }

    drawMidground(ctx, renderer, camX) {
      const px = camX * 0.35;
      const far = rgb(this.palette.farSil);
      const midBg = rgb(this.palette.bgMid);
      renderer.drawGear(ctx, 320 - px, 290, 155, 16, this.time * 0.22, far, midBg);
      renderer.drawGear(ctx, 560 - px, 420, 112, 12, -this.time * 0.3 + 0.2, far, midBg);
      renderer.drawGear(ctx, 980 - px, 210, 190, 18, this.time * 0.16, far, midBg);
      renderer.drawGear(ctx, 1280 - px, 430, 128, 14, -this.time * 0.24, far, midBg);
      ctx.fillStyle = rgb(this.palette.midSil);
      for (let colX = 80; colX < 2200; colX += 340) ctx.fillRect(colX - camX * 0.55, 0, 38, 620);
    }

    drawWorld(ctx, renderer, camX, camY) {
      this.lanterns.forEach((lx, i) => {
        const sway = Math.sin(this.time * 1.1 + i * 1.3) * 14;
        const sx = lx - camX;
        const flick = 0.85 + 0.15 * Math.sin(this.time * 13 + i * 3.7);
        ctx.strokeStyle = "#2e2a26";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(sx, 0);
        ctx.lineTo(sx + sway, 128);
        ctx.stroke();
        renderer.roundRect(ctx, sx + sway - 8, 128, 16, 22, 3, "#181512", null);
        renderer.drawGlow(ctx, sx + sway, 142, 64, this.palette.light, 0.45 * flick);
        renderer.drawLightCone(ctx, sx + sway, 146, sx + sway * 1.8, 600, 28, 220, this.palette.light, 0.11 * flick);
      });

      for (const v of this.vents) {
        const vx = v.x - camX, vy = v.y - camY;
        ctx.fillStyle = "#847666";
        ctx.fillRect(vx - 28, vy - 5, 56, 7);
        ctx.strokeStyle = "#100e0c";
        ctx.lineWidth = 2;
        for (let gx = -20; gx < 24; gx += 10) {
          ctx.beginPath();
          ctx.moveTo(vx + gx, vy - 5);
          ctx.lineTo(vx + gx, vy + 2);
          ctx.stroke();
        }
      }

      const br = this.blueprint.rect;
      ctx.fillStyle = "#1c1814";
      ctx.fillRect(br.x + br.w / 2 - 4 - camX, br.y + 18 - camY, 8, br.h - 18);
      ctx.fillStyle = "#d6cab6";
      ctx.fillRect(br.x - camX, br.y + 4 - camY, br.w, 34);
      ctx.strokeStyle = "#4c443a";
      ctx.lineWidth = 2;
      ctx.strokeRect(br.x - camX, br.y + 4 - camY, br.w, 34);

      const cx = 1250 - camX;
      const chainBot = this.craneLowered ? 330 : 142;
      ctx.strokeStyle = "#968a78";
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(cx, 0);
      ctx.lineTo(cx, chainBot);
      ctx.stroke();
      ctx.strokeStyle = "#c4b49a";
      ctx.beginPath();
      ctx.arc(cx, chainBot + 6, 9, 0.3, Math.PI * 1.6);
      ctx.stroke();
      if (!this.cogPicked) {
        renderer.drawGear(ctx, cx, this.craneLowered ? 348 : 166, 18, 8, this.time * 0.6, "#eeca88", "#12100e");
      }

      const lr = this.craneLever.rect;
      renderer.roundRect(ctx, lr.x + 6 - camX, lr.y + lr.h - 16 - camY, 30, 16, 2, "#26221e", null);
      const ang = this.craneLowered ? 0.55 : -0.55;
      ctx.strokeStyle = "#dac6a4";
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.moveTo(lr.x + lr.w / 2 - camX, lr.y + lr.h - 12 - camY);
      ctx.lineTo(lr.x + lr.w / 2 - camX + Math.sin(ang) * 38, lr.y + lr.h - 12 - camY - Math.cos(ang) * 38);
      ctx.stroke();

      const gx = this.doorX - camX, gy = 390 - camY;
      ctx.fillStyle = "#100e0d";
      ctx.fillRect(gx - 42, gy - 32, 124, 242);
      ctx.strokeStyle = "#847662";
      ctx.lineWidth = 2;
      ctx.strokeRect(gx - 42, gy - 32, 124, 242);
      ctx.fillStyle = this.doorUnlocked ? "#fae4b8" : "#24201c";
      ctx.fillRect(gx - 20, gy + 32, 80, 178);
      if (this.doorUnlocked) renderer.drawGlow(ctx, gx + 20, gy + 121, 170, this.palette.light, 0.65 * this.doorOpen);
      const lift = this.doorOpen * 165;
      ctx.fillStyle = "#161311";
      ctx.fillRect(gx - 20, gy + 32 - lift, 80, 178);
      ctx.strokeStyle = "#b09a7c";
      ctx.strokeRect(gx - 20, gy + 32 - lift, 80, 178);
      renderer.drawGear(ctx, gx + 20, gy + 121 - lift, 22, 10, this.cogInstalled ? this.time * 0.5 : 0, "#baa27e", "#161311");

      super.drawWorld(ctx, renderer, camX, camY);
    }
  }

  // ---- CHAPTER III: MIDNIGHT STUDY ----
  class ChapterStudy extends Chapter {
    constructor(game) {
      super(2, 1820, [110, 534], game);
      this.clockSolved = false;
      this.hearthKeyTaken = false;
      this.ladderUnlocked = false;
      this.safeSolved = false;
      this.lightningTimer = 5;
      this.lightningFlash = 0;
      this.safeCode = [4, 1, 7];

      this.platforms = [
        { rect: { x: 0, y: 600, w: 1820, h: 160 }, solid: true, oneWay: false },
        { rect: { x: 0, y: 0, w: 26, h: 720 }, solid: true, oneWay: false },
        { rect: { x: 1794, y: 0, w: 26, h: 720 }, solid: true, oneWay: false },
        { rect: { x: 955, y: 360, w: 505, h: 24 }, solid: true, oneWay: true },
      ];
      this.crates = [{ rect: { x: 615, y: 558, w: 52, h: 42 }, kind: "stool", vy: 0 }];
      this.atticLadder = { rect: { x: 1012, y: 358, w: 30, h: 242 }, kind: "ladder", active: false };
      this.ladders = [this.atticLadder];
      this.doorX = 1615;

      const r = seededRandom(91);
      this.winRain = Array.from({ length: 34 }, () => [r() * 128, r() * 300, 320 + r() * 160]);
      this.bookRows = Array.from({ length: 16 }, () => {
        const row = [];
        let bx = 8;
        while (bx < 118) {
          const bw = 6 + ((r() * 7) | 0);
          const bh = 20 + ((r() * 15) | 0);
          const shade = 36 + ((r() * 26) | 0);
          row.push([bx, bw, bh, shade]);
          bx += bw + 1 + ((r() * 3) | 0);
        }
        return row;
      });

      this.deskNote = {
        id: "desk_note", rect: { x: 250, y: 528, w: 72, h: 72 }, prompt: "[E] Read Letter", active: true, used: false, glow: true,
        onInteract: () => {
          this.deskNote.used = true;
          this.game.openOverlay(
            new NoteOverlay("TORN JOURNAL PAGE", [
              "Rain masks the sound of the pendulum.",
              "When the great clock strikes the half hour below,",
              "the cold hearth will yield the mezzanine key.",
            ], "Ink smudged beneath the window", null, "III : XXX   (3:30)")
          );
        },
      };
      this.clock = {
        id: "clock", rect: { x: 486, y: 422, w: 62, h: 178 }, prompt: "[E] Grandfather Clock", active: true, used: false, glow: true,
        onInteract: () => {
          if (this.clockSolved) { this.game.toast("The clock already rests at 3:30."); return; }
          this.game.openOverlay(
            new ClockOverlay(3, 30, () => {
              this.clockSolved = true;
              this.clock.used = true;
              this.fireplace.glow = true;
              this.fireplace.prompt = "[E] Take Tarnished Key";
              this.game.shake(0.35, 6);
              this.game.toast("The bell tolls! Embers fade inside the fireplace...");
            })
          );
        },
      };
      this.fireplace = {
        id: "fireplace", rect: { x: 755, y: 466, w: 120, h: 134 }, prompt: "[E] Inspect Hearth", active: true, used: false, glow: false,
        onInteract: () => {
          if (!this.clockSolved) { this.game.toast("Scalding embers hiss inside the grate. Check the journal."); return; }
          if (!this.hearthKeyTaken) {
            this.hearthKeyTaken = true;
            this.fireplace.used = true;
            this.fireplace.glow = false;
            this.ladderLatch.glow = true;
            this.game.addItem({ id: "rust_key", icon: "key" });
            this.game.sound.play("pickup", 0.9);
            this.game.toast("Found: Tarnished Mezzanine Key");
          }
        },
      };
      this.ladderLatch = {
        id: "ladder_latch", rect: { x: 996, y: 515, w: 62, h: 85 }, prompt: "[E] Unfold Mezzanine Ladder", active: true, used: false, glow: false,
        onInteract: () => {
          if (this.ladderUnlocked) return;
          if (!this.hearthKeyTaken) { this.game.toast("The folding ladder latch is locked tight."); return; }
          this.ladderUnlocked = true;
          this.atticLadder.active = true;
          this.ladderLatch.active = false;
          this.game.removeItem("rust_key");
          this.game.sound.play("lever", 0.8);
          this.game.shake(0.24, 5);
          this.game.toast("The mezzanine ladder clatters down.");
        },
      };
      this.tome = {
        id: "tome", rect: { x: 1145, y: 298, w: 56, h: 62 }, prompt: "[E] Read Open Tome", active: true, used: false, glow: true,
        onInteract: () => {
          this.tome.used = true;
          this.game.openOverlay(
            new NoteOverlay("ILLUMINATED TOME", [
              "A slip of parchment marks the ledger of brass:",
              "Turn the three tumblers on the study safe to:",
            ], "Kept beside the upper balustrade", null, "4  ·  1  ·  7")
          );
        },
      };
      this.safe = {
        id: "safe", rect: { x: 1335, y: 286, w: 70, h: 74 }, prompt: "[E] Brass Safe", active: true, used: false, glow: true,
        onInteract: () => {
          if (this.safeSolved) { this.game.toast("The brass safe stands empty."); return; }
          this.game.openOverlay(
            new SafeOverlay(this.safeCode, () => {
              this.safeSolved = true;
              this.safe.used = true;
              this.game.addItem({ id: "brass_key", icon: "brass_key" });
              this.game.toast("Safe opened! Found: Study Exit Key");
            })
          );
        },
      };
      this.exitDoor = {
        id: "study_door", rect: { x: this.doorX - 36, y: 415, w: 112, h: 185 }, prompt: "[E] Sealed Oak Door", active: true, used: false, glow: true,
        onInteract: () => {
          if (this.doorUnlocked) { this.game.nextChapter(); return; }
          if (this.safeSolved) {
            this.doorUnlocked = true;
            this.exitDoor.used = true;
            this.exitDoor.prompt = "[E] Enter Flooded Bunker";
            this.game.removeItem("brass_key");
            this.game.sound.play("door", 0.9);
            this.game.shake(0.45, 7);
            this.game.toast("The deadbolts retract.");
          } else {
            this.game.toast("Three deadbolts hold this oak door shut.");
          }
        },
      };
      this.interactables = [this.deskNote, this.clock, this.fireplace, this.ladderLatch, this.tome, this.safe, this.exitDoor];
    }

    update(dt) {
      super.update(dt);
      this.lightningTimer -= dt;
      if (this.lightningTimer <= 0) {
        this.lightningTimer = rand(6.5, 11.5);
        this.lightningFlash = 1;
        this.game.sound.play("thunder", 0.4);
      }
      if (this.lightningFlash > 0) this.lightningFlash = Math.max(0, this.lightningFlash - dt * 2.4);
    }

    drawMidground(ctx, renderer, camX) {
      const fb = Math.floor(this.lightningFlash * 115);
      const paneCol = [Math.min(255, 142 + fb), Math.min(255, 154 + fb), Math.min(255, 172 + fb)];
      [240, 1120, 1400].forEach((wx, wi) => {
        const sx = wx - camX;
        ctx.save();
        ctx.beginPath();
        ctx.rect(sx, 138, 128, 240);
        ctx.arc(sx + 64, 142, 64, Math.PI, 0);
        ctx.closePath();
        ctx.fillStyle = rgb(paneCol);
        ctx.fill();
        ctx.clip();
        ctx.strokeStyle = "rgba(226,236,248,0.58)";
        ctx.lineWidth = 1.2;
        for (const [rx, ry, rspd] of this.winRain) {
          const yy = ((ry + this.time * rspd + wi * 90) % 300) + 78;
          const xx = ((rx - this.time * 45 + wi * 23) % 128 + 128) % 128 + sx;
          ctx.beginPath();
          ctx.moveTo(xx, yy);
          ctx.lineTo(xx - 4, yy + 18);
          ctx.stroke();
        }
        ctx.restore();
        ctx.strokeStyle = rgb(this.palette.midSil);
        ctx.lineWidth = 6;
        ctx.beginPath();
        ctx.moveTo(sx + 64, 78); ctx.lineTo(sx + 64, 378);
        ctx.moveTo(sx, 223); ctx.lineTo(sx + 128, 223);
        ctx.moveTo(sx, 303); ctx.lineTo(sx + 128, 303);
        ctx.stroke();
        renderer.drawLightCone(ctx, sx + 64, 198, sx + 179, 600, 110, 260, paneCol, 0.095 + this.lightningFlash * 0.08);
      });

      [500, 1230].forEach((bx, bi) => {
        const sx = bx - camX;
        ctx.fillStyle = "#14161a";
        ctx.fillRect(sx, 260, 130, 340);
        ctx.strokeStyle = "#2c3038";
        ctx.lineWidth = 2;
        ctx.strokeRect(sx, 260, 130, 340);
        for (let ri = 0, sy = 296; sy < 590; sy += 42, ri++) {
          const row = this.bookRows[(bi * 8 + ri) % this.bookRows.length];
          for (const [ox, bw, bh, sh] of row) {
            ctx.fillStyle = `rgb(${sh},${sh + 2},${sh + 6})`;
            ctx.fillRect(sx + ox, sy - bh, bw, bh);
          }
          ctx.strokeStyle = "#3e424c";
          ctx.lineWidth = 3;
          ctx.beginPath();
          ctx.moveTo(sx + 4, sy);
          ctx.lineTo(sx + 126, sy);
          ctx.stroke();
        }
      });

      // Portrait whose eyes track the player
      const pxP = 690 - camX;
      renderer.roundRect(ctx, pxP - 38, 320, 76, 98, 3, "#121316", "#74706c", 3);
      ctx.fillStyle = "#34363c";
      ctx.beginPath(); ctx.arc(pxP, 358, 16, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#26282d";
      ctx.beginPath(); ctx.ellipse(pxP, 391, 22, 17, 0, 0, Math.PI * 2); ctx.fill();
      const dx = FLS.clamp((this.game.player.rect.x + 13 - 690) / 110, -3, 3);
      const dy = FLS.clamp((this.game.player.rect.y + 33 - 358) / 140, -2, 2);
      ctx.fillStyle = "#eceef4";
      ctx.beginPath();
      ctx.arc(pxP - 5 + dx, 356 + dy, 2, 0, Math.PI * 2);
      ctx.arc(pxP + 5 + dx, 356 + dy, 2, 0, Math.PI * 2);
      ctx.fill();

      // Swaying chandelier
      const chX = 840 - camX;
      const sway = Math.sin(this.time * 0.85) * 18;
      ctx.strokeStyle = "#26282e";
      ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(chX, 0); ctx.lineTo(chX + sway, 150); ctx.stroke();
      ctx.lineWidth = 5;
      ctx.beginPath(); ctx.moveTo(chX + sway - 64, 150); ctx.lineTo(chX + sway + 64, 150); ctx.stroke();
      for (const off of [-56, -24, 24, 56]) {
        renderer.drawGlow(ctx, chX + sway + off, 138, 28, this.palette.accent, 0.34);
        ctx.fillStyle = "#fae8c0";
        ctx.beginPath(); ctx.arc(chX + sway + off, 138, 3, 0, Math.PI * 2); ctx.fill();
      }
    }

    drawWorld(ctx, renderer, camX, camY) {
      const dr = this.deskNote.rect;
      ctx.fillStyle = "#161414";
      ctx.fillRect(dr.x - camX, dr.y + 28 - camY, dr.w, 8);
      ctx.fillRect(dr.x + 8 - camX, dr.y + 36 - camY, 8, 36);
      ctx.fillRect(dr.x + dr.w - 16 - camX, dr.y + 36 - camY, 8, 36);
      ctx.fillStyle = "#e0daca";
      ctx.fillRect(dr.x + 22 - camX, dr.y + 21 - camY, 28, 7);

      const cr = this.clock.rect;
      renderer.roundRect(ctx, cr.x - camX, cr.y - camY, cr.w, cr.h, 4, "#121114", "#74706c", 2);
      ctx.fillStyle = "#e8e4d8";
      ctx.beginPath(); ctx.arc(cr.x + cr.w / 2 - camX, cr.y + 38 - camY, 22, 0, Math.PI * 2); ctx.fill();
      const hAng = ((((this.clockSolved ? 3 : 12) % 12) * 30 - 90) * Math.PI) / 180;
      const mAng = (((this.clockSolved ? 30 : 0) * 6 - 90) * Math.PI) / 180;
      ctx.strokeStyle = "#101012";
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(cr.x + cr.w / 2 - camX, cr.y + 38 - camY);
      ctx.lineTo(cr.x + cr.w / 2 - camX + Math.cos(hAng) * 11, cr.y + 38 - camY + Math.sin(hAng) * 11);
      ctx.stroke();
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(cr.x + cr.w / 2 - camX, cr.y + 38 - camY);
      ctx.lineTo(cr.x + cr.w / 2 - camX + Math.cos(mAng) * 16, cr.y + 38 - camY + Math.sin(mAng) * 16);
      ctx.stroke();
      const pendX = cr.x + cr.w / 2 - camX + Math.sin(this.time * Math.PI) * 14;
      ctx.strokeStyle = "#a8987c";
      ctx.beginPath(); ctx.moveTo(cr.x + cr.w / 2 - camX, cr.y + 76 - camY); ctx.lineTo(pendX, cr.y + 148 - camY); ctx.stroke();
      ctx.fillStyle = "#dac494";
      ctx.beginPath(); ctx.arc(pendX, cr.y + 148 - camY, 6, 0, Math.PI * 2); ctx.fill();

      const fr = this.fireplace.rect;
      const fx = fr.x - camX, fy = fr.y - camY;
      ctx.fillStyle = "#161518"; ctx.fillRect(fx, fy, fr.w, fr.h);
      ctx.fillStyle = "#6c6866"; ctx.fillRect(fx - 8, fy - 10, fr.w + 16, 14);
      ctx.fillStyle = "#08080a"; ctx.fillRect(fx + 22, fy + 42, fr.w - 44, fr.h - 42);
      const fcx = fx + fr.w / 2, fbot = fy + fr.h - 6;
      if (!this.clockSolved) {
        const flick = 0.55 + 0.25 * Math.sin(this.time * 11);
        renderer.drawGlow(ctx, fcx, fbot - 18, 92, [242, 196, 132], 0.48 * flick);
        for (const [ox, hm, col] of [[-12, 0.72, "#d8aa6a"], [0, 1.0, "#f4d498"], [12, 0.68, "#d8aa6a"]]) {
          const sw = Math.sin(this.time * 9 + ox) * 4;
          ctx.fillStyle = col;
          ctx.beginPath();
          ctx.moveTo(fcx + ox - 11, fbot);
          ctx.lineTo(fcx + ox + sw, fbot - (36 * flick + 18) * hm);
          ctx.lineTo(fcx + ox + 11, fbot);
          ctx.closePath();
          ctx.fill();
        }
      } else if (!this.hearthKeyTaken) {
        renderer.drawGlow(ctx, fcx, fbot - 8, 34, [246, 232, 194], 0.55);
        ctx.fillStyle = "#f6e8c2";
        ctx.beginPath(); ctx.arc(fcx, fbot - 8, 5, 0, Math.PI * 2); ctx.fill();
      }

      if (!this.ladderUnlocked) {
        ctx.strokeStyle = "#706c66";
        ctx.lineWidth = 2;
        ctx.strokeRect(this.atticLadder.rect.x - camX, 360 - camY, 30, 56);
      }

      const tr = this.tome.rect;
      ctx.fillStyle = "#1c1818"; ctx.fillRect(tr.x + tr.w / 2 - 4 - camX, tr.y + 22 - camY, 8, 40);
      ctx.fillStyle = "#ece8da";
      ctx.beginPath();
      ctx.moveTo(tr.x - camX, tr.y + 20 - camY);
      ctx.lineTo(tr.x + tr.w / 2 - camX, tr.y + 26 - camY);
      ctx.lineTo(tr.x + tr.w - camX, tr.y + 20 - camY);
      ctx.lineTo(tr.x + tr.w - camX, tr.y + 10 - camY);
      ctx.lineTo(tr.x + tr.w / 2 - camX, tr.y + 15 - camY);
      ctx.lineTo(tr.x - camX, tr.y + 10 - camY);
      ctx.closePath();
      ctx.fill();

      const sr = this.safe.rect;
      renderer.roundRect(ctx, sr.x - camX, sr.y - camY, sr.w, sr.h, 4, "#1a1918", "#c6b28a", 2);
      ctx.strokeStyle = "#e2cc9e";
      ctx.beginPath(); ctx.arc(sr.x + sr.w / 2 - camX, sr.y + sr.h / 2 - camY, 13, 0, Math.PI * 2); ctx.stroke();

      const gx = this.doorX - camX, gy = 392 - camY;
      ctx.fillStyle = "#121012"; ctx.fillRect(gx - 38, gy - 26, 116, 234);
      ctx.strokeStyle = "#7c7672"; ctx.lineWidth = 2; ctx.strokeRect(gx - 38, gy - 26, 116, 234);
      ctx.fillStyle = this.doorUnlocked ? "#dceaf4" : "#221e20";
      ctx.fillRect(gx - 18, gy + 28, 76, 180);
      if (this.doorUnlocked) renderer.drawGlow(ctx, gx + 20, gy + 118, 160, [220, 236, 248], 0.65 * this.doorOpen);
      const lift = this.doorOpen * 165;
      ctx.fillStyle = "#161314"; ctx.fillRect(gx - 18, gy + 28 - lift, 76, 180);
      ctx.strokeStyle = "#968e84"; ctx.strokeRect(gx - 18, gy + 28 - lift, 76, 180);
      ctx.fillStyle = "#eed6a2";
      ctx.beginPath(); ctx.arc(gx + 44, gy + 126 - lift, 4, 0, Math.PI * 2); ctx.fill();

      super.drawWorld(ctx, renderer, camX, camY);
    }
  }

  // ---- CHAPTER IV: FLOODED BUNKER ----
  class ChapterBunker extends Chapter {
    constructor(game) {
      super(3, 1920, [105, 494], game);
      this.breaker = { lights: true, pump: false, arc: true, airlock: false };
      this.hasCard = false;
      this.cardTaken = false;
      this.waterDrainPlayed = false;
      this.dripTimer = 0.7;

      this.platforms = [
        { rect: { x: 0, y: 560, w: 460, h: 200 }, solid: true, oneWay: false },
        { rect: { x: 460, y: 650, w: 900, h: 110 }, solid: true, oneWay: false },
        { rect: { x: 1360, y: 560, w: 560, h: 200 }, solid: true, oneWay: false },
        { rect: { x: 0, y: 0, w: 26, h: 720 }, solid: true, oneWay: false },
        { rect: { x: 1894, y: 0, w: 26, h: 720 }, solid: true, oneWay: false },
        { rect: { x: 380, y: 370, w: 1040, h: 22 }, solid: true, oneWay: true },
      ];
      this.ladders = [
        { rect: { x: 408, y: 368, w: 30, h: 192 }, kind: "ladder", active: true },
        { rect: { x: 640, y: 368, w: 30, h: 282 }, kind: "ladder", active: true },
        { rect: { x: 1370, y: 368, w: 30, h: 192 }, kind: "ladder", active: true },
      ];
      this.water = {
        rect: { x: 460, y: 550, w: 900, h: 100 },
        fullTop: 550, drainedTop: 648, currentTop: 550, targetTop: 550,
        electrified: true, ripplePhase: 0,
      };
      this.doorX = 1690;
      this.doorFloorY = 560;

      this.clipboard = {
        id: "clipboard", rect: { x: 245, y: 488, w: 52, h: 72 }, prompt: "[E] Read Schematic", active: true, used: false, glow: true,
        onInteract: () => {
          this.clipboard.used = true;
          this.game.openOverlay(
            new NoteOverlay("BUNKER SCHEMATIC", [
              "Max safe junction load is 3 units.",
              "1. Cut the ARC COIL before touching water.",
              "2. Run SUMP PUMP to drain the lower basin.",
              "3. Grab the Override Keycard from the exposed case.",
              "4. Shift power to SURFACE AIRLOCK to escape.",
            ], "Water-stained clipboard by Entrance Lamp")
          );
        },
      };
      this.breakerBox = {
        id: "breaker_box", rect: { x: 885, y: 294, w: 62, h: 76 }, prompt: "[E] Breaker Panel", active: true, used: false, glow: true,
        onInteract: () => {
          this.game.openOverlay(
            new BreakerOverlay(this.breaker, 3, () => {
              this.water.electrified = this.breaker.arc;
              if (this.breaker.pump) {
                this.water.targetTop = this.water.drainedTop;
                if (!this.waterDrainPlayed) {
                  this.waterDrainPlayed = true;
                  this.game.sound.play("drain", 0.9);
                  this.game.shake(0.45, 5);
                  this.game.toast("Sump pump roars to life — the basin is draining!");
                }
              } else {
                this.water.targetTop = this.water.currentTop;
              }
            })
          );
        },
      };
      this.cardCase = {
        id: "card_case", rect: { x: 1055, y: 608, w: 54, h: 42 }, prompt: "[E] Take Keycard", active: true, used: false, glow: true,
        onInteract: () => {
          if (this.cardTaken) return;
          if (this.water.currentTop < 612) {
            this.game.toast("The locker is still submerged — drain the basin first.");
            return;
          }
          this.cardTaken = true;
          this.hasCard = true;
          this.cardCase.used = true;
          this.cardCase.glow = false;
          this.game.addItem({ id: "card", icon: "card" });
          this.game.sound.play("pickup", 0.9);
          this.game.toast("Found: Override Keycard — route power to AIRLOCK!");
        },
      };
      this.airlock = {
        id: "airlock", rect: { x: this.doorX - 36, y: 375, w: 118, h: 185 }, prompt: "[E] Surface Airlock", active: true, used: false, glow: true,
        onInteract: () => {
          if (this.doorUnlocked) { this.game.winGame(); return; }
          if (!this.hasCard) { this.game.toast("Keycard required. Check the locker at the bottom of the basin."); return; }
          if (!this.breaker.airlock) { this.game.toast("Airlock unpowered — toggle AIRLOCK ON at the Breaker Panel."); return; }
          this.doorUnlocked = true;
          this.airlock.used = true;
          this.airlock.prompt = "[E] Step into Daylight";
          this.game.removeItem("card");
          this.game.sound.play("solved", 0.9);
          this.game.sound.play("door", 0.9);
          this.game.shake(0.75, 10);
          this.game.toast("Surface bulkhead unlocked. Dawn waits outside.");
        },
      };
      this.interactables = [this.clipboard, this.breakerBox, this.cardCase, this.airlock];
    }

    update(dt) {
      super.update(dt);
      const w = this.water;
      w.ripplePhase += dt * 2.6;
      const diff = w.targetTop - w.currentTop;
      if (Math.abs(diff) > 0.5) w.currentTop += Math.sign(diff) * Math.min(Math.abs(diff), dt * 36);
      w.rect.y = w.currentTop;
      w.rect.h = Math.max(0, 650 - w.currentTop);

      this.dripTimer -= dt;
      if (this.dripTimer <= 0) {
        this.dripTimer = rand(0.55, 1.35);
        if (w.rect.h > 8) {
          this.particles.push({ x: rand(520, 1300), y: w.currentTop + 2, vx: 0, vy: 0, size: 6, life: 0.85, maxLife: 0.85, color: [206, 232, 244], alpha: 0.6, kind: "ripple" });
        }
      }
      if (w.electrified && Math.random() < 0.28) {
        this.particles.push({ x: 820 + rand(-6, 6), y: w.currentTop - 4, vx: rand(-90, 90), vy: -rand(70, 175), size: 2.5, life: 0.32, maxLife: 0.32, color: [230, 250, 255], alpha: 0.95, kind: "spark" });
      }
    }

    drawMidground(ctx, renderer, camX) {
      ctx.fillStyle = rgb(this.palette.midSil);
      for (let pxW = 120; pxW < 2000; pxW += 320) ctx.fillRect(pxW - camX * 0.65, 0, 44, 660);

      [260, 680, 1100, 1520].forEach((lx, i) => {
        const sx = lx - camX;
        ctx.fillStyle = "#2e363a";
        ctx.fillRect(sx - 56, 78, 112, 10);
        if (this.breaker.lights) {
          const flick = i !== 2 || Math.sin(this.time * 19) > -0.65 ? 1 : 0.35;
          ctx.fillStyle = "#e6f8ff";
          ctx.fillRect(sx - 48, 86, 96, 6);
          renderer.drawGlow(ctx, sx, 92, 96, this.palette.light, 0.36 * flick);
          renderer.drawLightCone(ctx, sx, 90, sx, 640, 88, 280, this.palette.light, 0.09 * flick);
        }
      });

      ctx.strokeStyle = this.breaker.airlock ? "#d4f4ff" : "#3a464e";
      ctx.lineWidth = this.breaker.airlock ? 4 : 2;
      ctx.beginPath();
      ctx.moveTo(916 - camX, 330);
      ctx.lineTo(1440 - camX, 330);
      ctx.lineTo(1440 - camX, 470);
      ctx.lineTo(this.doorX - 28 - camX, 470);
      ctx.stroke();
    }

    drawWorld(ctx, renderer, camX, camY) {
      const cr = this.clipboard.rect;
      ctx.fillStyle = "#262c30"; ctx.fillRect(cr.x + cr.w / 2 - 4 - camX, cr.y + 18 - camY, 8, cr.h - 18);
      ctx.fillStyle = "#cedae0"; ctx.fillRect(cr.x + 6 - camX, cr.y + 6 - camY, 40, 32);

      const br = this.breakerBox.rect;
      const bx = br.x - camX, by = br.y - camY;
      renderer.roundRect(ctx, bx, by, br.w, br.h, 4, "#141a1e", "#96aeba", 2);
      ctx.fillStyle = "#0c1014"; ctx.fillRect(bx + 7, by + 9, br.w - 14, br.h - 18);
      ["lights", "pump", "arc", "airlock"].forEach((k, i) => {
        const sx = bx + 14 + (i % 2) * 20;
        const sy = by + 18 + Math.floor(i / 2) * 26;
        const on = this.breaker[k];
        renderer.roundRect(ctx, sx, sy, 12, 18, 2, "#262e34", null);
        renderer.roundRect(ctx, sx + 2, on ? sy + 2 : sy + 10, 8, 6, 1, on ? "#d4f8ff" : "#525c62", null);
      });

      const ax = 820 - camX;
      ctx.strokeStyle = "#2e363a"; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(ax, 392); ctx.lineTo(ax + Math.sin(this.time * 2.1) * 5, 558); ctx.stroke();
      if (this.breaker.arc) renderer.drawGlow(ctx, ax, 548, 54, [220, 248, 255], 0.45 + 0.25 * Math.sin(this.time * 28));

      const kr = this.cardCase.rect;
      renderer.roundRect(ctx, kr.x - camX, kr.y - camY, kr.w, kr.h, 3, "#181e22", "#94acb6", 2);
      if (!this.cardTaken) { ctx.fillStyle = "#daf4ff"; ctx.fillRect(kr.x + kr.w / 2 - 10 - camX, kr.y + kr.h / 2 - 6 - camY, 20, 12); }

      const gx = this.doorX - camX, gy = 350 - camY;
      ctx.fillStyle = "#12161a"; ctx.fillRect(gx - 42, gy - 32, 128, 242);
      ctx.strokeStyle = this.breaker.airlock ? "#94aeba" : "#4c5860";
      ctx.lineWidth = 2; ctx.strokeRect(gx - 42, gy - 32, 128, 242);
      ctx.fillStyle = this.doorUnlocked ? "#fef8e8" : "#1c2226";
      ctx.fillRect(gx - 20, gy + 32, 84, 178);
      if (this.doorUnlocked) {
        renderer.drawGlow(ctx, gx + 22, gy + 121, 260, [255, 246, 224], 0.85 * this.doorOpen);
        renderer.drawLightCone(ctx, gx + 22, gy + 32, gx - 200, 560, 80, 360, [255, 248, 228], 0.3 * this.doorOpen);
      }
      const lift = this.doorOpen * 165;
      ctx.fillStyle = "#161a1e"; ctx.fillRect(gx - 20, gy + 32 - lift, 84, 178);
      ctx.strokeStyle = "#a6c0cc"; ctx.strokeRect(gx - 20, gy + 32 - lift, 84, 178);
      ctx.strokeStyle = this.breaker.airlock ? "#d8f4ff" : "#4c5860";
      ctx.lineWidth = 3;
      ctx.beginPath(); ctx.arc(gx + 22, gy + 121 - lift, 24, 0, Math.PI * 2); ctx.stroke();

      super.drawWorld(ctx, renderer, camX, camY);

      if (this.water && this.water.rect.h > 2) {
        const wr = this.water.rect;
        const wx = wr.x - camX, wy = wr.y - camY;
        ctx.fillStyle = "rgba(48,72,84,0.54)";
        ctx.fillRect(wx, wy, wr.w, wr.h);
        ctx.strokeStyle = "#ceecf8";
        ctx.lineWidth = 2;
        ctx.beginPath();
        for (let x = 0; x <= wr.w; x += 16) {
          const y = wy + Math.sin(this.water.ripplePhase + x * 0.045) * 3;
          if (x === 0) ctx.moveTo(wx + x, y);
          else ctx.lineTo(wx + x, y);
        }
        ctx.stroke();
        if (this.water.electrified && Math.random() < 0.55) {
          const zx = wx + rand(20, wr.w - 40);
          ctx.strokeStyle = "#eefcff";
          ctx.beginPath();
          ctx.moveTo(zx, wy); ctx.lineTo(zx + 16, wy - 10); ctx.lineTo(zx + 34, wy + 4); ctx.lineTo(zx + 52, wy - 6);
          ctx.stroke();
        }
      }
    }
  }

  FLS.CHAPTER_CLASSES = [ChapterRuins, ChapterFoundry, ChapterStudy, ChapterBunker];
})();
