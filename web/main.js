// Main game loop, player physics, input & state machine (Web port)

(function () {
  const { VIRTUAL_W, VIRTUAL_H, PHYSICS, CHAPTER_PALETTES, rectsOverlap, inflateRect, pointInRect, clamp, rand } = FLS;

  class Player {
    constructor(x, y) {
      this.rect = { x, y, w: PHYSICS.PLAYER_W, h: PHYSICS.PLAYER_H };
      this.reset(x, y);
    }

    reset(x, y) {
      this.rect.x = x;
      this.rect.y = y;
      this.vx = 0;
      this.vy = 0;
      this.facing = 1;
      this.onGround = false;
      this.climbing = false;
      this.pushing = false;
      this.pulling = false;
      this.crouching = false;
      this.alive = true;
      this.coyote = 0;
      this.jumpBuf = 0;
      this.animTime = 0;
      this.stepTimer = 0;
      this.blinkTimer = 2.6;
      this.blinking = false;
      this.inWater = false;
      this.reachTimer = 0;
      this.squash = 1;
      this.scarf = Array.from({ length: 7 }, () => ({ x: x + 13, y: y + 20 }));
    }

    updateTimers(dt) {
      this.animTime += dt;
      this.squash += (1 - this.squash) * Math.min(1, dt * 14);
      if (this.reachTimer > 0) this.reachTimer = Math.max(0, this.reachTimer - dt);
      this.blinkTimer -= dt;
      if (this.blinkTimer <= 0) {
        this.blinking = !this.blinking;
        this.blinkTimer = this.blinking ? 0.11 : rand(2.2, 5.2);
      }
    }

    updateScarf(dt, wind) {
      this.scarf[0].x = this.rect.x + this.rect.w / 2 - this.facing * 4;
      this.scarf[0].y = this.rect.y + 22 + (this.crouching ? 8 : 0);
      const seg = 7;
      for (let i = 1; i < this.scarf.length; i++) {
        const p = this.scarf[i - 1];
        const c = this.scarf[i];
        c.x += (-this.facing * 26 + wind * 24 + Math.sin(this.animTime * 5 + i * 0.8) * 18) * dt;
        c.y += (48 - Math.abs(this.vx) * 0.14) * dt;
        const dx = c.x - p.x;
        const dy = c.y - p.y;
        const dist = Math.hypot(dx, dy) || 0.001;
        c.x = p.x + (dx / dist) * seg;
        c.y = p.y + (dy / dist) * seg;
      }
    }

    step(dt, moveX, moveY, holdPull, chapter, sound, shake) {
      if (!this.alive) return;
      this.updateTimers(dt);
      this.pushing = false;
      this.pulling = false;

      if (this.onGround) this.coyote = PHYSICS.COYOTE_TIME;
      else this.coyote = Math.max(0, this.coyote - dt);
      if (this.jumpBuf > 0) this.jumpBuf = Math.max(0, this.jumpBuf - dt);

      const pcx = this.rect.x + this.rect.w / 2;
      const pcy = this.rect.y + this.rect.h / 2;
      const nearLad = chapter.ladders.find(
        (l) => l.active && pointInRect(pcx, pcy, inflateRect(l.rect, 14, 8))
      );

      if (nearLad && Math.abs(moveY) > 0.1) {
        this.climbing = true;
        this.crouching = false;
      } else if (!nearLad) {
        this.climbing = false;
      }

      if (this.climbing && nearLad) {
        const tcx = nearLad.rect.x + nearLad.rect.w / 2;
        this.rect.x += (tcx - (this.rect.x + this.rect.w / 2)) * Math.min(1, dt * 10);
        this.vx = moveX * PHYSICS.PLAYER_SPEED * 0.45;
        this.vy = moveY * PHYSICS.PLAYER_CLIMB_SPEED;
        if (Math.abs(moveX) > 0.1) this.facing = moveX > 0 ? 1 : -1;
        if (this.jumpBuf > 0) {
          this.climbing = false;
          this.vy = PHYSICS.JUMP_VELOCITY * 0.88;
          this.vx = moveX * PHYSICS.PLAYER_SPEED * 1.05;
          this.jumpBuf = 0;
          this.squash = 1.24;
          sound.play("jump", 0.6);
        }
      } else {
        this.crouching = this.onGround && moveY > 0.5 && Math.abs(moveX) < 0.1;
        let speed = this.crouching ? PHYSICS.PLAYER_PUSH_SPEED : PHYSICS.PLAYER_SPEED;
        const waterSurf = chapter.water ? chapter.water.currentTop : null;
        this.inWater = waterSurf !== null && this.rect.y + this.rect.h > waterSurf + 12;
        if (this.inWater) speed *= 0.72;

        if (Math.abs(moveX) > 0.1 && !holdPull) this.facing = moveX > 0 ? 1 : -1;
        const accel = this.onGround ? 17 : 11;
        this.vx += (moveX * speed - this.vx) * Math.min(1, dt * accel);

        if (holdPull && this.onGround && Math.abs(moveX) > 0.1) {
          for (const c of chapter.crates) {
            if (rectsOverlap(this.rect, inflateRect(c.rect, 16, -6)) && Math.abs(c.rect.y + c.rect.h - (this.rect.y + this.rect.h)) < 20) {
              const pullDir = moveX < 0 ? -1 : 1;
              const ccx = c.rect.x + c.rect.w / 2;
              if ((pullDir < 0 && ccx > pcx) || (pullDir > 0 && ccx < pcx)) {
                this.pulling = true;
                this.vx = moveX * PHYSICS.PLAYER_PUSH_SPEED;
                this._moveCrateX(c, this.vx * dt, chapter);
                if (Math.floor(this.animTime * 5) !== Math.floor((this.animTime - dt) * 5)) sound.play("scrape", 0.45);
                break;
              }
            }
          }
        }

        if (this.jumpBuf > 0 && this.coyote > 0) {
          this.vy = PHYSICS.JUMP_VELOCITY * (this.inWater ? 0.9 : 1);
          this.onGround = false;
          this.coyote = 0;
          this.jumpBuf = 0;
          this.squash = 1.24;
          sound.play("jump", 0.6);
        }
        this.vy = Math.min(PHYSICS.MAX_FALL_SPEED, this.vy + PHYSICS.GRAVITY * (this.inWater ? 0.72 : 1) * dt);
      }

      const prevBottom = this.rect.y + this.rect.h;
      const dx = this.vx * dt;
      this.rect.x = clamp(this.rect.x + dx, 12, chapter.worldW - this.rect.w - 12);

      for (const plat of chapter.platforms) {
        if (!plat.solid || plat.oneWay) continue;
        if (rectsOverlap(this.rect, plat.rect)) {
          if (dx > 0) this.rect.x = plat.rect.x - this.rect.w;
          else if (dx < 0) this.rect.x = plat.rect.x + plat.rect.w;
          this.vx = 0;
        }
      }

      for (const c of chapter.crates) {
        if (rectsOverlap(this.rect, c.rect)) {
          if (prevBottom <= c.rect.y + 10) continue;
          if (this.onGround && !this.climbing && Math.abs(moveX) > 0.1) {
            const moved = this._moveCrateX(c, Math.sign(moveX) * PHYSICS.PLAYER_PUSH_SPEED * dt, chapter);
            this.pushing = true;
            if (moved !== 0 && Math.floor(this.animTime * 5) !== Math.floor((this.animTime - dt) * 5)) {
              sound.play("scrape", 0.45);
            }
          }
          if (dx > 0) this.rect.x = c.rect.x - this.rect.w;
          else if (dx < 0) this.rect.x = c.rect.x + c.rect.w;
        }
      }

      const wasGround = this.onGround;
      const preVy = this.vy;
      this.onGround = false;
      const dy = this.vy * dt;
      this.rect.y += dy;

      for (const plat of chapter.platforms) {
        if (!plat.solid) continue;
        if (plat.oneWay) {
          if (this.vy >= 0 && prevBottom <= plat.rect.y + 12 && rectsOverlap(this.rect, plat.rect)) {
            if (!(moveY > 0.6 && !this.climbing)) {
              this.rect.y = plat.rect.y - this.rect.h;
              this.vy = 0;
              this.onGround = true;
            }
          }
          continue;
        }
        if (rectsOverlap(this.rect, plat.rect)) {
          if (dy >= 0) { this.rect.y = plat.rect.y - this.rect.h; this.vy = 0; this.onGround = true; }
          else if (dy < 0) { this.rect.y = plat.rect.y + plat.rect.h; this.vy = 0; }
        }
      }

      for (const c of chapter.crates) {
        if (rectsOverlap(this.rect, c.rect)) {
          if (dy >= 0 && prevBottom <= c.rect.y + 18) { this.rect.y = c.rect.y - this.rect.h; this.vy = 0; this.onGround = true; }
          else if (dy < 0 && this.rect.y >= c.rect.y + c.rect.h - 18) { this.rect.y = c.rect.y + c.rect.h; this.vy = 0; }
        }
      }

      if (this.onGround && !wasGround && preVy > 190) {
        this.squash = Math.max(0.76, 1 - Math.min(0.24, preVy / 2600));
        sound.play("land", Math.min(0.85, preVy / 800));
        shake(0.1, Math.min(4.5, preVy / 210));
      }

      if (this.onGround && Math.abs(this.vx) > 30) {
        const iv = this.pushing || this.pulling || this.inWater ? 0.36 : 0.25;
        this.stepTimer += dt;
        if (this.stepTimer >= iv) {
          this.stepTimer = 0;
          sound.playStep(this.inWater ? "water" : chapter.palette.footstep);
        }
      } else {
        this.stepTimer = 0.14;
      }
    }

    _moveCrateX(crate, dx, chapter) {
      const old = crate.rect.x;
      crate.rect.x = clamp(crate.rect.x + dx, 16, chapter.worldW - crate.rect.w - 16);
      for (const p of chapter.platforms) {
        if (!p.solid || p.oneWay) continue;
        if (rectsOverlap(crate.rect, p.rect)) {
          crate.rect.x = dx > 0 ? p.rect.x - crate.rect.w : p.rect.x + p.rect.w;
        }
      }
      return crate.rect.x - old;
    }
  }

  class Game {
    constructor() {
      this.canvas = document.getElementById("game");
      this.ctx = this.canvas.getContext("2d");
      this.sound = new FLS.SoundEngine();
      this.renderer = new FLS.Renderer();
      this.keys = new Set();

      this.state = "TITLE"; // TITLE, PLAYING, OVERLAY, PAUSE, ENDING
      this.chapterIdx = 0;
      this.chapter = new FLS.CHAPTER_CLASSES[0](this);
      this.player = new Player(...this.chapter.spawn);
      this.inventory = [];
      this.overlay = null;

      this.camX = 0;
      this.shakeTimer = 0;
      this.shakeMag = 0;
      this.fadeAlpha = 0;
      this.fadeTarget = 0;
      this.fadeCb = null;

      this.titleTimer = 0;
      this.toastText = "";
      this.toastTimer = 0;
      this.frameIdx = 0;
      this.elapsed = 0;
      this.deaths = 0;
      this.respawnTimer = 0;
      this.mouse = { x: 0, y: 0 };

      this.titleBtns = [];
      this.pauseBtns = [];
      this.endBtns = [];

      this._bindEvents();
      this.lastTime = performance.now();
      requestAnimationFrame((t) => this._loop(t));
    }

    toast(txt, dur = 3.2) { this.toastText = txt; this.toastTimer = dur; }
    shake(dur, mag) { this.shakeTimer = Math.max(this.shakeTimer, dur); this.shakeMag = Math.max(this.shakeMag, mag); }
    addItem(item) { if (!this.inventory.some((i) => i.id === item.id)) this.inventory.push(item); }
    removeItem(id) { this.inventory = this.inventory.filter((i) => i.id !== id); }

    openOverlay(ov) {
      this.overlay = ov;
      this.state = "OVERLAY";
      this.player.vx = 0;
    }

    fadeTo(cb) {
      this.fadeTarget = 1;
      this.fadeCb = cb;
    }

    loadChapter(idx, resetRun = false) {
      this.chapterIdx = idx % FLS.CHAPTER_CLASSES.length;
      this.chapter = new FLS.CHAPTER_CLASSES[this.chapterIdx](this);
      this.player.reset(...this.chapter.spawn);
      this.inventory = [];
      this.overlay = null;
      this.camX = Math.max(0, this.player.rect.x - VIRTUAL_W * 0.35);
      this.titleTimer = 4.3;
      this.toastTimer = 0;
      this.respawnTimer = 0;
      if (resetRun) { this.elapsed = 0; this.deaths = 0; }
      this.sound.setAmbient(this.chapter.palette.ambient);
      this.state = "PLAYING";
      this.fadeTarget = 0;
    }

    startWithFade(idx, resetRun = false) {
      this.sound.unlock();
      this.sound.play("click", 0.55);
      this.fadeTo(() => this.loadChapter(idx, resetRun));
    }

    nextChapter() {
      if (this.chapterIdx + 1 < FLS.CHAPTER_CLASSES.length) {
        this.sound.play("door", 0.55);
        this.fadeTo(() => this.loadChapter(this.chapterIdx + 1));
      } else {
        this.winGame();
      }
    }

    winGame() {
      this.sound.play("solved", 0.9);
      this.fadeTo(() => {
        this.state = "ENDING";
        this.fadeTarget = 0;
      });
    }

    killPlayer(snd, msg) {
      if (!this.player.alive) return;
      this.player.alive = false;
      this.deaths += 1;
      this.sound.play(snd, 0.8);
      this.shake(0.35, 8.5);
      this.chapter.spawnBurst(this.player.rect.x + 13, this.player.rect.y + 33, 22, [238, 240, 244], 190);
      if (msg) this.toast(msg, 2.0);
      this.respawnTimer = 0.72;
    }

    _toVirtual(clientX, clientY) {
      const r = this.canvas.getBoundingClientRect();
      return {
        x: ((clientX - r.left) / r.width) * VIRTUAL_W,
        y: ((clientY - r.top) / r.height) * VIRTUAL_H,
      };
    }

    _nearestInteractable() {
      let best = null, bestD = 9999;
      const px = this.player.rect.x + this.player.rect.w / 2;
      const py = this.player.rect.y + this.player.rect.h / 2;
      for (const it of this.chapter.interactables) {
        if (!it.active) continue;
        if (pointInRect(px, py, inflateRect(it.rect, 44, 34))) {
          const d = Math.hypot(it.rect.x + it.rect.w / 2 - px, it.rect.y + it.rect.h / 2 - py);
          if (d < bestD) { best = it; bestD = d; }
        }
      }
      return best;
    }

    _tryInteract() {
      if (!this.player.alive) return;
      const it = this._nearestInteractable();
      if (it && it.onInteract) {
        this.player.reachTimer = 0.28;
        this.sound.play("click", 0.5);
        it.onInteract();
      }
    }

    _handleKeyDown(code) {
      this.sound.unlock();
      if (code === "KeyM") {
        const m = this.sound.toggleMute();
        this.toast(m ? "Sound muted" : "Sound enabled", 1.5);
        return;
      }
      if (code === "F11") {
        if (!document.fullscreenElement) document.documentElement.requestFullscreen?.().catch(() => {});
        else document.exitFullscreen?.().catch(() => {});
        return;
      }

      if (this.state === "TITLE") {
        if (code === "Enter" || code === "Space") this.startWithFade(0, true);
        else if (code === "Digit1") this.startWithFade(0, true);
        else if (code === "Digit2") this.startWithFade(1, true);
        else if (code === "Digit3") this.startWithFade(2, true);
        else if (code === "Digit4") this.startWithFade(3, true);
        return;
      }
      if (this.state === "PAUSE") {
        if (code === "Escape") { this.state = "PLAYING"; this.sound.play("click", 0.45); }
        return;
      }
      if (this.state === "ENDING") {
        if (code === "Enter" || code === "Space") this.startWithFade(0, true);
        return;
      }
      if (this.state === "OVERLAY" && this.overlay) {
        this.overlay.onKey(code, this.sound);
        if (this.overlay.done) { this.overlay = null; this.state = "PLAYING"; }
        return;
      }
      if (this.state === "PLAYING") {
        if (code === "Escape") { this.state = "PAUSE"; this.sound.play("click", 0.45); }
        else if (code === "KeyR") { this.sound.play("click", 0.5); this.loadChapter(this.chapterIdx); this.toast("Chapter reset", 1.5); }
        else if (code === "Space" || code === "KeyW" || code === "ArrowUp") {
          // Only jump immediately if NOT grabbing onto a ladder/rope with Up
          const pcx = this.player.rect.x + this.player.rect.w / 2;
          const pcy = this.player.rect.y + this.player.rect.h / 2;
          const onLadder = this.chapter.ladders.some((l) => l.active && pointInRect(pcx, pcy, inflateRect(l.rect, 14, 8)));
          if (code === "Space" || !onLadder) this.player.jumpBuf = PHYSICS.JUMP_BUFFER;
        }
        else if (code === "KeyE" || code === "Enter") this._tryInteract();
      }
    }

    _bindEvents() {
      const preventCodes = new Set(["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Space"]);
      window.addEventListener("keydown", (e) => {
        if (preventCodes.has(e.code)) e.preventDefault();
        const first = !this.keys.has(e.code);
        this.keys.add(e.code);
        if (first) this._handleKeyDown(e.code);
      });
      window.addEventListener("keyup", (e) => this.keys.delete(e.code));
      window.addEventListener("blur", () => this.keys.clear());

      this.canvas.addEventListener("pointermove", (e) => {
        this.mouse = this._toVirtual(e.clientX, e.clientY);
      });
      this.canvas.addEventListener("contextmenu", (e) => e.preventDefault());
      this.canvas.addEventListener("pointerdown", (e) => {
        e.preventDefault();
        this.sound.unlock();
        const p = this._toVirtual(e.clientX, e.clientY);
        this.mouse = p;
        // Top-right tap during gameplay opens Pause menu on mobile!
        if (this.state === "PLAYING" && p.x > VIRTUAL_W - 220 && p.y < 54) {
          this.state = "PAUSE";
          this.sound.play("click", 0.45);
          return;
        }
        const buttons =
          this.state === "TITLE" ? this.titleBtns :
          this.state === "PAUSE" ? this.pauseBtns :
          this.state === "ENDING" ? this.endBtns : null;
        if (buttons) {
          for (const b of buttons) {
            if (pointInRect(p.x, p.y, b.rect)) { b.action(); return; }
          }
          return;
        }
        if (this.state === "OVERLAY" && this.overlay) {
          if (this.overlay.handleCloseTap?.(p.x, p.y, this.sound)) {
            this.overlay = null;
            this.state = "PLAYING";
            return;
          }
          this.overlay.onClick(p.x, p.y, e.button || 0, this.sound);
          if (this.overlay.done) { this.overlay = null; this.state = "PLAYING"; }
        }
      });

      // Touch buttons for mobile (use pointer events so multi-touch + drag work cleanly)
      document.querySelectorAll("#touch-controls button").forEach((btn) => {
        const code = btn.dataset.key;
        const down = (ev) => {
          ev.preventDefault();
          ev.stopPropagation();
          btn.classList.add("active");
          try { btn.setPointerCapture?.(ev.pointerId); } catch (_) {}
          this.sound.unlock();
          this.keys.add(code);
          this._handleKeyDown(code);
        };
        const up = (ev) => {
          ev.preventDefault();
          ev.stopPropagation();
          btn.classList.remove("active");
          this.keys.delete(code);
        };
        btn.addEventListener("pointerdown", down, { passive: false });
        btn.addEventListener("pointerup", up, { passive: false });
        btn.addEventListener("pointercancel", up, { passive: false });
        btn.addEventListener("lostpointercapture", up, { passive: false });
      });
    }

    _loop(now) {
      const dt = Math.min(0.05, (now - this.lastTime) / 1000);
      this.lastTime = now;
      this.frameIdx += 1;
      this._update(dt);
      this._render();
      requestAnimationFrame((t) => this._loop(t));
    }

    _update(dt) {
      if (Math.abs(this.fadeAlpha - this.fadeTarget) > 0.01) {
        const step = 2.2 * dt;
        this.fadeAlpha = this.fadeAlpha < this.fadeTarget
          ? Math.min(this.fadeTarget, this.fadeAlpha + step)
          : Math.max(this.fadeTarget, this.fadeAlpha - step);
        if (this.fadeAlpha >= 0.99 && this.fadeCb) {
          const cb = this.fadeCb;
          this.fadeCb = null;
          cb();
        }
      }
      if (this.shakeTimer > 0) this.shakeTimer = Math.max(0, this.shakeTimer - dt);
      if (this.toastTimer > 0) this.toastTimer = Math.max(0, this.toastTimer - dt);
      if (this.titleTimer > 0 && this.state === "PLAYING") this.titleTimer = Math.max(0, this.titleTimer - dt);

      if (this.state === "TITLE") {
        this.chapter.update(dt);
        this.player.updateTimers(dt);
        this.player.updateScarf(dt, 0.55);
        this.camX = 120 + Math.sin(this.chapter.time * 0.22) * 85;
        return;
      }
      if (this.state === "OVERLAY" && this.overlay) {
        this.chapter.update(dt);
        this.overlay.update(dt);
        if (this.overlay.done) { this.overlay = null; this.state = "PLAYING"; }
        return;
      }
      if (this.state !== "PLAYING") return;

      this.elapsed += dt;
      this.chapter.update(dt);

      if (!this.player.alive) {
        this.respawnTimer -= dt;
        if (this.respawnTimer <= 0) {
          this.player.reset(...this.chapter.spawn);
          this.respawnTimer = 0;
          this.fadeAlpha = 0.85;
          this.fadeTarget = 0;
        }
        return;
      }

      const moveX = (this.keys.has("KeyD") || this.keys.has("ArrowRight") ? 1 : 0) -
                    (this.keys.has("KeyA") || this.keys.has("ArrowLeft") ? 1 : 0);
      const moveY = (this.keys.has("KeyS") || this.keys.has("ArrowDown") ? 1 : 0) -
                    (this.keys.has("KeyW") || this.keys.has("ArrowUp") ? 1 : 0);
      const holdPull = this.keys.has("ShiftLeft") || this.keys.has("ShiftRight");

      this.player.step(dt, moveX, moveY, holdPull, this.chapter, this.sound, (d, m) => this.shake(d, m));
      this.player.updateScarf(dt, this.chapter.wind);

      for (const hz of this.chapter.hazards) {
        if (hz.active && rectsOverlap(this.player.rect, inflateRect(hz.rect, -8, -4))) {
          hz.triggered = true;
          hz.active = false;
          this.killPlayer("death", "Caught in the iron snare.");
          return;
        }
      }
      for (const v of this.chapter.vents) {
        if (!v.blocked && this.chapter.ventPhase?.(v) === "blast") {
          const hb = { x: v.x - v.width / 2 + 10, y: v.y - v.height + 8, w: v.width - 20, h: v.height - 16 };
          if (rectsOverlap(this.player.rect, hb)) {
            this.killPlayer("steam", "Scalded by boiler steam.");
            return;
          }
        }
      }
      if (this.chapter.water && this.chapter.water.electrified && this.chapter.water.rect.h > 10) {
        const pcx = this.player.rect.x + this.player.rect.w / 2;
        if (this.player.rect.y + this.player.rect.h > this.chapter.water.currentTop + 10 &&
            pcx > this.chapter.water.rect.x && pcx < this.chapter.water.rect.x + this.chapter.water.rect.w) {
          this.killPlayer("zap", "The basin is live — cut the ARC COIL first.");
          return;
        }
      }

      if (this.chapter.doorUnlocked && this.chapter.doorOpen > 0.72 && this.fadeTarget === 0) {
        const pcx = this.player.rect.x + this.player.rect.w / 2;
        if (Math.abs(pcx - (this.chapter.doorX + 20)) < 30 &&
            Math.abs(this.player.rect.y + this.player.rect.h - this.chapter.doorFloorY) < 40) {
          this.nextChapter();
        }
      }

      const targetX = clamp(this.player.rect.x + 13 - VIRTUAL_W * 0.44, 0, Math.max(0, this.chapter.worldW - VIRTUAL_W));
      this.camX += (targetX - this.camX) * Math.min(1, dt * 6);
    }

    _drawBtn(ctx, rect, text) {
      const hover = pointInRect(this.mouse.x, this.mouse.y, rect);
      this.renderer.roundRect(
        ctx, rect.x, rect.y, rect.w, rect.h, 6,
        hover ? "rgba(42,46,50,0.88)" : "rgba(16,18,21,0.72)",
        hover ? "#f2f4f6" : "#969ca2", hover ? 2 : 1
      );
      ctx.font = this.renderer.fontUi;
      ctx.fillStyle = hover ? "#f6f8fa" : "#d8dce0";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(text, rect.x + rect.w / 2, rect.y + rect.h / 2 + 0.5);
    }

    _render() {
      document.body.classList.toggle("state-playing", this.state === "PLAYING");
      const ctx = this.ctx;
      if (this.state === "ENDING") {
        const grad = ctx.createLinearGradient(0, 0, 0, VIRTUAL_H);
        grad.addColorStop(0, "#f2eee2");
        grad.addColorStop(1, "#98968e");
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, VIRTUAL_W, VIRTUAL_H);
        ctx.fillStyle = "#2c2a28";
        ctx.fillRect(0, 560, VIRTUAL_W, 160);
        this.renderer.drawGlow(ctx, VIRTUAL_W / 2, 440, 260, [255, 250, 232], 0.72);

        const mins = Math.floor(this.elapsed / 60);
        const secs = Math.floor(this.elapsed % 60);
        ctx.textAlign = "center";
        ctx.textBaseline = "top";
        ctx.font = this.renderer.fontTitle;
        ctx.fillStyle = "#222224";
        ctx.fillText("DAYLIGHT", VIRTUAL_W / 2, 165);
        ctx.font = this.renderer.fontSub;
        ctx.fillStyle = "#42403e";
        ctx.fillText("Every locked room eventually remembers how to open.", VIRTUAL_W / 2, 262);
        ctx.font = this.renderer.fontUi;
        ctx.fillStyle = "#343230";
        ctx.fillText(`Time: ${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}    ·    Deaths: ${this.deaths}`, VIRTUAL_W / 2, 326);

        this.endBtns = [
          { rect: { x: VIRTUAL_W / 2 - 140, y: 398, w: 280, h: 46 }, label: "PLAY AGAIN", action: () => this.startWithFade(0, true) },
          { rect: { x: VIRTUAL_W / 2 - 140, y: 458, w: 280, h: 42 }, label: "TITLE SCREEN", action: () => this.fadeTo(() => this._goTitle()) },
        ];
        this.endBtns.forEach((b) => this._drawBtn(ctx, b.rect, b.label));
      } else {
        const sx = this.shakeTimer > 0 ? rand(-this.shakeMag, this.shakeMag) : 0;
        const sy = this.shakeTimer > 0 ? rand(-this.shakeMag, this.shakeMag) : 0;
        const cx = this.camX + sx;
        const cy = sy;

        this.chapter.drawBackground(ctx, this.renderer);
        this.chapter.drawMidground(ctx, this.renderer, cx, cy);
        this.chapter.drawWorld(ctx, this.renderer, cx, cy);
        this.renderer.drawPlayer(ctx, this.player, cx, cy, this.chapter.palette.light);
        this.chapter.drawForegroundFx(ctx, this.renderer, cx, cy);

        if (this.state === "PLAYING" && this.player.alive) {
          const it = this._nearestInteractable();
          if (it) this.renderer.drawPrompt(ctx, it.rect.x + it.rect.w / 2 - cx, it.rect.y - 26 - cy, it.prompt, this.chapter.time);
        }

        this.renderer.applyPostFx(ctx, this.frameIdx);

        if (this.state === "PLAYING") {
          this.renderer.drawHud(
            ctx, this.chapter.palette.name, this.chapter.palette.subtitle,
            this.titleTimer, this.inventory, this.toastText, this.toastTimer, this.sound.muted
          );
        } else if (this.state === "TITLE") {
          ctx.fillStyle = "rgba(8,10,12,0.4)";
          ctx.fillRect(0, 0, VIRTUAL_W, VIRTUAL_H);
          ctx.textAlign = "center";
          ctx.textBaseline = "top";
          ctx.font = this.renderer.fontTitle;
          ctx.fillStyle = "#f6f8f8";
          ctx.fillText("FOUR LOCKED SILENCES", VIRTUAL_W / 2, 160);
          ctx.strokeStyle = "#c4c8cc";
          ctx.lineWidth = 1;
          ctx.beginPath(); ctx.moveTo(VIRTUAL_W / 2 - 280, 248); ctx.lineTo(VIRTUAL_W / 2 + 280, 248); ctx.stroke();
          ctx.font = this.renderer.fontSub;
          ctx.fillStyle = "#ced2d6";
          ctx.fillText("Between shadow, iron, rain, and dawn", VIRTUAL_W / 2, 264);

          const play = { x: VIRTUAL_W / 2 - 130, y: 344, w: 260, h: 48 };
          this.titleBtns = [{ rect: play, label: "ENTER THE RUINS", action: () => this.startWithFade(0, true) }];
          const labels = ["I · RUINS", "II · FOUNDRY", "III · STUDY", "IV · BUNKER"];
          const bw = 138, gap = 14;
          const sxB = VIRTUAL_W / 2 - (labels.length * bw + (labels.length - 1) * gap) / 2;
          labels.forEach((lbl, i) => {
            this.titleBtns.push({ rect: { x: sxB + i * (bw + gap), y: 418, w: bw, h: 36 }, label: lbl, action: () => this.startWithFade(i, true) });
          });
          this.titleBtns.forEach((b) => this._drawBtn(ctx, b.rect, b.label));

          ctx.font = this.renderer.fontSmall;
          ctx.fillStyle = "rgba(206,210,216,0.72)";
          ctx.fillText("Move: A/D or Arrows   Jump: Space/W   Pull Crate: Shift   Interact: E   Fullscreen: F11", VIRTUAL_W / 2, VIRTUAL_H - 50);
        } else if (this.state === "OVERLAY" && this.overlay) {
          this.overlay.draw(ctx, this.renderer);
        } else if (this.state === "PAUSE") {
          ctx.fillStyle = "rgba(6,7,9,0.72)";
          ctx.fillRect(0, 0, VIRTUAL_W, VIRTUAL_H);
          ctx.textAlign = "center";
          ctx.textBaseline = "top";
          ctx.font = this.renderer.fontChapter;
          ctx.fillStyle = "#f4f6f8";
          ctx.fillText("PAUSED", VIRTUAL_W / 2, 146);
          const items = [
            ["RESUME", () => { this.state = "PLAYING"; }],
            ["RESTART CHAPTER", () => this.loadChapter(this.chapterIdx)],
            ["I · MISTY RUINS", () => this.startWithFade(0)],
            ["II · FORGOTTEN FOUNDRY", () => this.startWithFade(1)],
            ["III · MIDNIGHT STUDY", () => this.startWithFade(2)],
            ["IV · FLOODED BUNKER", () => this.startWithFade(3)],
            ["TITLE SCREEN", () => this.fadeTo(() => this._goTitle())],
          ];
          this.pauseBtns = items.map(([label, action], i) => ({
            rect: { x: VIRTUAL_W / 2 - 150, y: 214 + i * 50, w: 300, h: 40 },
            label,
            action,
          }));
          this.pauseBtns.forEach((b) => this._drawBtn(ctx, b.rect, b.label));
        }
      }

      if (this.fadeAlpha > 0.01) {
        ctx.fillStyle = `rgba(0,0,0,${Math.min(1, this.fadeAlpha)})`;
        ctx.fillRect(0, 0, VIRTUAL_W, VIRTUAL_H);
      }
    }

    _goTitle() {
      this.chapterIdx = 0;
      this.chapter = new FLS.CHAPTER_CLASSES[0](this);
      this.player.reset(...this.chapter.spawn);
      this.sound.setAmbient(this.chapter.palette.ambient);
      this.state = "TITLE";
      this.fadeTarget = 0;
    }
  }

  window.addEventListener("DOMContentLoaded", () => {
    window.__FLS_GAME__ = new Game();
  });
})();
