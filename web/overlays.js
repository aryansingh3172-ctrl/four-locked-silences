// Tactile interactive puzzle overlays (mouse/touch + keyboard)

(function () {
  const { VIRTUAL_W, VIRTUAL_H, RUNE_SYMBOLS, pointInRect, drawRuneSymbol } = FLS;

  class BaseOverlay {
    constructor(title, subtitle = "") {
      this.title = title;
      this.subtitle = subtitle;
      this.done = false;
      this.feedback = "";
      this.feedbackTimer = 0;
      this.time = 0;
    }

    update(dt) {
      this.time += dt;
      if (this.feedbackTimer > 0) this.feedbackTimer = Math.max(0, this.feedbackTimer - dt);
    }

    showFeedback(msg, dur = 2.1) {
      this.feedback = msg;
      this.feedbackTimer = dur;
    }

    onKey(code, sound) {
      if (code === "Escape" || code === "KeyE") this.done = true;
    }

    onClick(vx, vy, button, sound) {}

    drawFrame(ctx, renderer, w, h) {
      ctx.fillStyle = "rgba(6,7,9,0.78)";
      ctx.fillRect(0, 0, VIRTUAL_W, VIRTUAL_H);
      const r = { x: (VIRTUAL_W - w) / 2, y: (VIRTUAL_H - h) / 2, w, h };
      this.closeRect = { x: r.x + r.w - 132, y: r.y + r.h - 48, w: 118, h: 36 };
      renderer.roundRect(ctx, r.x, r.y, r.w, r.h, 10, "#121417", "#b0b4ba", 2);
      renderer.roundRect(ctx, r.x + 8, r.y + 8, r.w - 16, r.h - 16, 6, null, "#4e5258", 1);

      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      ctx.fillStyle = "#f0f2f6";
      ctx.font = renderer.fontChapter;
      ctx.fillText(this.title, r.x + r.w / 2, r.y + 28);

      if (this.subtitle) {
        ctx.fillStyle = "#b6bcc4";
        ctx.font = renderer.fontSub;
        ctx.fillText(this.subtitle, r.x + r.w / 2, r.y + 70);
      }

      ctx.font = renderer.fontSmall;
      ctx.fillStyle = "#b4bac2";
      ctx.textAlign = "right";
      ctx.fillText("CLOSE [ESC]", r.x + r.w - 24, r.y + r.h - 32);

      if (this.feedbackTimer > 0 && this.feedback) {
        ctx.textAlign = "center";
        ctx.font = renderer.fontUi;
        ctx.fillStyle = "#f4e0b8";
        ctx.fillText(this.feedback, r.x + r.w / 2, r.y + r.h - 62);
      }
      return r;
    }

    handleCloseTap(vx, vy, sound) {
      if (this.closeRect && pointInRect(vx, vy, this.closeRect)) {
        sound.play("click", 0.45);
        this.done = true;
        return true;
      }
      return false;
    }
  }

  class NoteOverlay extends BaseOverlay {
    constructor(title, lines, subtitle = "", runes = null, highlight = "") {
      super(title, subtitle);
      this.lines = lines;
      this.runes = runes || [];
      this.highlight = highlight;
    }

    onKey(code, sound) {
      if (["Escape", "KeyE", "Enter", "Space"].includes(code)) {
        sound.play("click", 0.5);
        this.done = true;
      }
    }

    onClick(vx, vy, button, sound) {
      sound.play("click", 0.5);
      this.done = true;
    }

    draw(ctx, renderer) {
      const r = this.drawFrame(ctx, renderer, 680, 430);
      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      ctx.font = renderer.fontUi;
      ctx.fillStyle = "#e2e6ea";
      let y = r.y + 118;
      for (const line of this.lines) {
        ctx.fillText(line, r.x + r.w / 2, y);
        y += 30;
      }
      if (this.runes.length) {
        y += 26;
        const gap = 128;
        const sx = r.x + r.w / 2 - ((this.runes.length - 1) * gap) / 2;
        this.runes.forEach((rn, i) => {
          const rx = sx + i * gap;
          ctx.fillStyle = "#1c1f23";
          ctx.beginPath();
          ctx.arc(rx, y + 32, 44, 0, Math.PI * 2);
          ctx.fill();
          ctx.strokeStyle = "#989ea6";
          ctx.lineWidth = 1;
          ctx.stroke();
          drawRuneSymbol(ctx, rn, rx, y + 32, 23, "#eef2ee", 3, "#1c1f23");
          ctx.font = renderer.fontSmall;
          ctx.fillStyle = "#b0b6bc";
          ctx.fillText(rn, rx, y + 86);
        });
      } else if (this.highlight) {
        y += 30;
        const bx = r.x + r.w / 2 - 160;
        renderer.roundRect(ctx, bx, y, 320, 68, 6, "#1c1f24", "#d8dce0", 1);
        ctx.font = renderer.fontChapter;
        ctx.fillStyle = "#f6f2e6";
        ctx.textBaseline = "middle";
        ctx.fillText(this.highlight, r.x + r.w / 2, y + 34);
      }
    }
  }

  class RuneDialOverlay extends BaseOverlay {
    constructor(target, onSolve) {
      super("MONOLITH SEAL", "Align the three carved glyphs, then press the seal");
      this.target = target;
      this.values = [0, 3, 5];
      this.cursor = 0;
      this.onSolve = onSolve;
      this.rings = [];
      this.btn = { x: 0, y: 0, w: 220, h: 44 };
    }

    onKey(code, sound) {
      if (code === "Escape") this.done = true;
      else if (code === "ArrowLeft" || code === "KeyA") {
        this.cursor = (this.cursor + 2) % 3;
        sound.play("click", 0.5);
      } else if (code === "ArrowRight" || code === "KeyD") {
        this.cursor = (this.cursor + 1) % 3;
        sound.play("click", 0.5);
      } else if (code === "ArrowUp" || code === "KeyW") {
        this.values[this.cursor] = (this.values[this.cursor] + 1) % RUNE_SYMBOLS.length;
        sound.play("dial", 0.7);
      } else if (code === "ArrowDown" || code === "KeyS") {
        this.values[this.cursor] = (this.values[this.cursor] + RUNE_SYMBOLS.length - 1) % RUNE_SYMBOLS.length;
        sound.play("dial", 0.7);
      } else if (code === "Enter" || code === "Space" || code === "KeyE") {
        this._tryUnlock(sound);
      }
    }

    onClick(vx, vy, button, sound) {
      for (let i = 0; i < this.rings.length; i++) {
        if (pointInRect(vx, vy, this.rings[i])) {
          this.cursor = i;
          const d = button === 2 ? -1 : 1;
          this.values[i] = (this.values[i] + d + RUNE_SYMBOLS.length) % RUNE_SYMBOLS.length;
          sound.play("dial", 0.7);
          return;
        }
      }
      if (pointInRect(vx, vy, this.btn)) this._tryUnlock(sound);
    }

    _tryUnlock(sound) {
      if (this.values.every((v, i) => v === this.target[i])) {
        sound.play("solved", 0.9);
        this.done = true;
        this.onSolve();
      } else {
        sound.play("lever", 0.6);
        this.showFeedback("The monolith shudders... one or more glyphs ring hollow.");
      }
    }

    draw(ctx, renderer) {
      const r = this.drawFrame(ctx, renderer, 700, 450);
      this.rings = [];
      const cy = r.y + r.h / 2 + 4;
      for (let i = 0; i < 3; i++) {
        const cx = r.x + r.w / 2 + (i - 1) * 186;
        const rad = 68;
        this.rings.push({ x: cx - rad, y: cy - rad, w: rad * 2, h: rad * 2 });
        const sel = i === this.cursor;
        ctx.fillStyle = "#181b1e";
        ctx.beginPath();
        ctx.arc(cx, cy, rad, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = sel ? "#eef2ee" : "#82888e";
        ctx.lineWidth = sel ? 3 : 2;
        ctx.stroke();
        ctx.strokeStyle = "#42464c";
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.arc(cx, cy, rad - 10, 0, Math.PI * 2);
        ctx.stroke();

        const sym = RUNE_SYMBOLS[this.values[i]];
        drawRuneSymbol(ctx, sym, cx, cy, 34, "#f4f8f4", 3, "#181b1e");
        ctx.textAlign = "center";
        ctx.textBaseline = "top";
        ctx.font = renderer.fontSmall;
        ctx.fillStyle = "#bec4ca";
        ctx.fillText(sym, cx, cy + rad + 12);
        ctx.fillStyle = sel ? "#c8ccd0" : "#696e74";
        ctx.beginPath();
        ctx.moveTo(cx, cy - rad - 22);
        ctx.lineTo(cx - 9, cy - rad - 10);
        ctx.lineTo(cx + 9, cy - rad - 10);
        ctx.closePath();
        ctx.fill();
      }
      this.btn = { x: r.x + r.w / 2 - 110, y: r.y + r.h - 114, w: 220, h: 44 };
      renderer.roundRect(ctx, this.btn.x, this.btn.y, this.btn.w, this.btn.h, 6, "#262a2e", "#e2e6ea", 2);
      ctx.font = renderer.fontUiBold;
      ctx.fillStyle = "#f4f6f8";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("PRESS SEAL", this.btn.x + this.btn.w / 2, this.btn.y + this.btn.h / 2 + 0.5);
    }
  }

  class ValveGearOverlay extends BaseOverlay {
    constructor(hasCog, cogInstalled, target, onInstallCog, onSolve) {
      super("FURNACE REGULATOR", "Fit the brass cog & tune pressure valves (click or arrows)");
      this.hasCog = hasCog;
      this.cogInstalled = cogInstalled;
      this.target = target;
      this.values = [1, 1, 1];
      this.cursor = 0;
      this.onInstallCog = onInstallCog;
      this.onSolve = onSolve;
      this.angle = 0;
      this.cogRect = { x: 0, y: 0, w: 110, h: 110 };
      this.dials = [];
      this.btn = { x: 0, y: 0, w: 230, h: 44 };
    }

    update(dt) {
      super.update(dt);
      if (this.cogInstalled) this.angle += dt * 1.15;
    }

    onKey(code, sound) {
      if (code === "Escape") this.done = true;
      else if (code === "ArrowLeft" || code === "KeyA") {
        this.cursor = (this.cursor + 2) % 3;
        sound.play("click", 0.5);
      } else if (code === "ArrowRight" || code === "KeyD") {
        this.cursor = (this.cursor + 1) % 3;
        sound.play("click", 0.5);
      } else if (code === "ArrowUp" || code === "KeyW") {
        this.values[this.cursor] = (this.values[this.cursor] % 9) + 1;
        sound.play("dial", 0.65);
      } else if (code === "ArrowDown" || code === "KeyS") {
        this.values[this.cursor] = ((this.values[this.cursor] + 7) % 9) + 1;
        sound.play("dial", 0.65);
      } else if (code === "Enter" || code === "Space" || code === "KeyE") {
        if (!this.cogInstalled && this.hasCog) this._installCog(sound);
        else this._tryUnlock(sound);
      }
    }

    onClick(vx, vy, button, sound) {
      if (pointInRect(vx, vy, this.cogRect) && !this.cogInstalled) {
        this._installCog(sound);
        return;
      }
      for (let i = 0; i < this.dials.length; i++) {
        if (pointInRect(vx, vy, this.dials[i])) {
          this.cursor = i;
          this.values[i] = button === 2 ? ((this.values[i] + 7) % 9) + 1 : (this.values[i] % 9) + 1;
          sound.play("dial", 0.65);
          return;
        }
      }
      if (pointInRect(vx, vy, this.btn)) this._tryUnlock(sound);
    }

    _installCog(sound) {
      if (!this.hasCog) {
        sound.play("click", 0.45);
        this.showFeedback("Missing a Brass Cog. Check the upper catwalk crane.");
        return;
      }
      this.cogInstalled = true;
      sound.play("lever", 0.8);
      this.onInstallCog();
      this.showFeedback("The Brass Cog locks in. The drive train begins to turn.");
    }

    _tryUnlock(sound) {
      if (!this.cogInstalled) {
        sound.play("click", 0.45);
        this.showFeedback("Install the missing Brass Cog first.");
        return;
      }
      if (this.values.every((v, i) => v === this.target[i])) {
        sound.play("solved", 0.9);
        this.done = true;
        this.onSolve();
      } else {
        sound.play("steam", 0.7);
        this.showFeedback("Steam hisses back — recheck the boiler blueprint values.");
      }
    }

    draw(ctx, renderer) {
      const r = this.drawFrame(ctx, renderer, 760, 470);
      const hx = r.x + 44, hy = r.y + 118, hw = 224, hh = 210;
      renderer.roundRect(ctx, hx, hy, hw, hh, 8, "#0d0c0b", "#7c7266", 1);
      renderer.drawGear(ctx, hx + 72, hy + 78, 42, 10, this.angle, "#a8987e", "#0d0c0b");

      this.cogRect = { x: hx + 100, y: hy + 88, w: 106, h: 106 };
      const ccx = this.cogRect.x + 53, ccy = this.cogRect.y + 53;
      if (this.cogInstalled) {
        renderer.drawGear(ctx, ccx, ccy, 36, 9, -this.angle * 1.11 + 0.25, "#eec886", "#0d0c0b");
      } else {
        ctx.strokeStyle = "#5a5046";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(ccx, ccy, 34, 0, Math.PI * 2);
        ctx.stroke();
        ctx.strokeStyle = "#a09280";
        ctx.beginPath();
        ctx.arc(ccx, ccy, 8, 0, Math.PI * 2);
        ctx.stroke();
        ctx.font = renderer.fontSmall;
        ctx.textAlign = "center";
        ctx.textBaseline = "bottom";
        ctx.fillStyle = this.hasCog ? "#ecd0a0" : "#968e86";
        ctx.fillText(this.hasCog ? "CLICK TO FIT COG" : "MISSING COG", hx + hw / 2, hy + hh - 10);
      }

      this.dials = [];
      for (let i = 0; i < 3; i++) {
        const gx = r.x + 356 + i * 144;
        const gy = r.y + 220;
        const rad = 56;
        this.dials.push({ x: gx - rad, y: gy - rad, w: rad * 2, h: rad * 2 });
        const sel = i === this.cursor;
        ctx.fillStyle = "#181614";
        ctx.beginPath();
        ctx.arc(gx, gy, rad, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = sel ? "#f4d6a0" : "#847c72";
        ctx.lineWidth = sel ? 3 : 2;
        ctx.stroke();

        ctx.strokeStyle = "#bab2a6";
        ctx.lineWidth = 2;
        for (let v = 1; v <= 9; v++) {
          const ang = ((140 + (v - 1) * (260 / 8)) * Math.PI) / 180;
          ctx.beginPath();
          ctx.moveTo(gx + Math.cos(ang) * (rad - 12), gy + Math.sin(ang) * (rad - 12));
          ctx.lineTo(gx + Math.cos(ang) * (rad - 5), gy + Math.sin(ang) * (rad - 5));
          ctx.stroke();
        }
        const nAng = ((140 + (this.values[i] - 1) * (260 / 8)) * Math.PI) / 180;
        ctx.strokeStyle = "#f8deac";
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(gx, gy);
        ctx.lineTo(gx + Math.cos(nAng) * (rad - 16), gy + Math.sin(nAng) * (rad - 16));
        ctx.stroke();
        ctx.fillStyle = "#e2caa2";
        ctx.beginPath();
        ctx.arc(gx, gy, 5, 0, Math.PI * 2);
        ctx.fill();

        ctx.textAlign = "center";
        ctx.textBaseline = "top";
        ctx.font = renderer.fontUiBold;
        ctx.fillStyle = "#f4eee4";
        ctx.fillText(String(this.values[i]), gx, gy + rad + 10);
        ctx.font = renderer.fontSmall;
        ctx.fillStyle = "#b0a89e";
        ctx.textBaseline = "bottom";
        ctx.fillText(`VALVE ${i + 1}`, gx, gy - rad - 10);
      }

      this.btn = { x: r.x + r.w / 2 - 115, y: r.y + r.h - 114, w: 230, h: 44 };
      renderer.roundRect(ctx, this.btn.x, this.btn.y, this.btn.w, this.btn.h, 6, "#2c2620", "#eed2a0", 2);
      ctx.font = renderer.fontUiBold;
      ctx.fillStyle = "#f8ecd6";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("OPEN BULKHEAD", this.btn.x + this.btn.w / 2, this.btn.y + this.btn.h / 2 + 0.5);
    }
  }

  class ClockOverlay extends BaseOverlay {
    constructor(targetH, targetM, onSolve) {
      super("GRANDFATHER CLOCK", "Click arrows or use [A/D] Hour · [W/S] Minutes · [ENTER] Chime");
      this.targetH = targetH;
      this.targetM = targetM;
      this.hour = 12;
      this.minute = 0;
      this.onSolve = onSolve;
      this.btns = {};
    }

    onKey(code, sound) {
      if (code === "Escape") this.done = true;
      else if (code === "ArrowRight" || code === "KeyD") {
        this.hour = (this.hour % 12) + 1;
        sound.play("dial", 0.5);
      } else if (code === "ArrowLeft" || code === "KeyA") {
        this.hour = ((this.hour + 10) % 12) + 1;
        sound.play("dial", 0.5);
      } else if (code === "ArrowUp" || code === "KeyW") {
        this.minute = (this.minute + 15) % 60;
        sound.play("click", 0.5);
      } else if (code === "ArrowDown" || code === "KeyS") {
        this.minute = (this.minute + 45) % 60;
        sound.play("click", 0.5);
      } else if (code === "Enter" || code === "Space" || code === "KeyE") {
        this._tryChime(sound);
      }
    }

    onClick(vx, vy, button, sound) {
      if (this.btns.hm && pointInRect(vx, vy, this.btns.hm)) {
        this.hour = ((this.hour + 10) % 12) + 1;
        sound.play("dial", 0.5);
      } else if (this.btns.hp && pointInRect(vx, vy, this.btns.hp)) {
        this.hour = (this.hour % 12) + 1;
        sound.play("dial", 0.5);
      } else if (this.btns.mm && pointInRect(vx, vy, this.btns.mm)) {
        this.minute = (this.minute + 45) % 60;
        sound.play("click", 0.5);
      } else if (this.btns.mp && pointInRect(vx, vy, this.btns.mp)) {
        this.minute = (this.minute + 15) % 60;
        sound.play("click", 0.5);
      } else if (this.btns.go && pointInRect(vx, vy, this.btns.go)) {
        this._tryChime(sound);
      }
    }

    _tryChime(sound) {
      if (this.hour === this.targetH && this.minute === this.targetM) {
        sound.play("bell", 0.9);
        this.done = true;
        this.onSolve();
      } else {
        sound.play("click", 0.5);
        this.showFeedback("Only silence answers from the hearth.");
      }
    }

    draw(ctx, renderer) {
      const r = this.drawFrame(ctx, renderer, 640, 490);
      const cx = r.x + r.w / 2 - 92;
      const cy = r.y + r.h / 2 + 10;
      const rad = 122;

      ctx.fillStyle = "#e8e8e0";
      ctx.beginPath();
      ctx.arc(cx, cy, rad, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "#2c2a28";
      ctx.lineWidth = 6;
      ctx.stroke();
      ctx.strokeStyle = "#6c6862";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.arc(cx, cy, rad - 12, 0, Math.PI * 2);
      ctx.stroke();

      const romans = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"];
      ctx.font = renderer.fontSmall;
      ctx.fillStyle = "#18181c";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      romans.forEach((rn, i) => {
        const ang = ((i * 30 - 90) * Math.PI) / 180;
        ctx.fillText(rn, cx + Math.cos(ang) * (rad - 28), cy + Math.sin(ang) * (rad - 28));
      });

      const hAng = ((((this.hour % 12) + this.minute / 60) * 30 - 90) * Math.PI) / 180;
      const mAng = ((this.minute * 6 - 90) * Math.PI) / 180;
      ctx.strokeStyle = "#121216";
      ctx.lineCap = "round";
      ctx.lineWidth = 7;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(cx + Math.cos(hAng) * 62, cy + Math.sin(hAng) * 62);
      ctx.stroke();
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(cx + Math.cos(mAng) * 90, cy + Math.sin(mAng) * 90);
      ctx.stroke();
      ctx.fillStyle = "#121216";
      ctx.beginPath();
      ctx.arc(cx, cy, 8, 0, Math.PI * 2);
      ctx.fill();

      const rx = r.x + 448;
      ctx.font = renderer.fontChapter;
      ctx.fillStyle = "#f4f2ec";
      ctx.textAlign = "center";
      ctx.fillText(`${this.hour}:${String(this.minute).padStart(2, "0")}`, rx, r.y + 148);

      ctx.font = renderer.fontSmall;
      ctx.fillStyle = "#b0b6be";
      ctx.fillText("HOUR", rx, r.y + 196);
      ctx.fillText("MINUTE", rx, r.y + 272);

      this.btns = {
        hm: { x: rx - 62, y: r.y + 214, w: 48, h: 36 },
        hp: { x: rx + 14, y: r.y + 214, w: 48, h: 36 },
        mm: { x: rx - 62, y: r.y + 290, w: 48, h: 36 },
        mp: { x: rx + 14, y: r.y + 290, w: 48, h: 36 },
        go: { x: rx - 95, y: r.y + r.h - 122, w: 190, h: 44 },
      };

      for (const [b, txt] of [
        [this.btns.hm, "-"],
        [this.btns.hp, "+"],
        [this.btns.mm, "-"],
        [this.btns.mp, "+"],
      ]) {
        renderer.roundRect(ctx, b.x, b.y, b.w, b.h, 4, "#22262c", "#c4c8d0", 1);
        ctx.font = renderer.fontUiBold;
        ctx.fillStyle = "#f2f4f6";
        ctx.fillText(txt, b.x + b.w / 2, b.y + b.h / 2 + 0.5);
      }

      const g = this.btns.go;
      renderer.roundRect(ctx, g.x, g.y, g.w, g.h, 6, "#262a30", "#ecdaB4", 2);
      ctx.font = renderer.fontUiBold;
      ctx.fillStyle = "#f8f0e0";
      ctx.fillText("STRIKE CHIME", g.x + g.w / 2, g.y + g.h / 2 + 0.5);
    }
  }

  class SafeOverlay extends BaseOverlay {
    constructor(target, onSolve) {
      super("BRASS STUDY SAFE", "Enter the three-digit code from the mezzanine tome");
      this.target = target;
      this.values = [0, 0, 0];
      this.cursor = 0;
      this.onSolve = onSolve;
      this.digits = [];
      this.btn = { x: 0, y: 0, w: 210, h: 44 };
    }

    onKey(code, sound) {
      if (code === "Escape") this.done = true;
      else if (code === "ArrowLeft" || code === "KeyA") {
        this.cursor = (this.cursor + 2) % 3;
        sound.play("click", 0.5);
      } else if (code === "ArrowRight" || code === "KeyD") {
        this.cursor = (this.cursor + 1) % 3;
        sound.play("click", 0.5);
      } else if (code === "ArrowUp" || code === "KeyW") {
        this.values[this.cursor] = (this.values[this.cursor] + 1) % 10;
        sound.play("dial", 0.55);
      } else if (code === "ArrowDown" || code === "KeyS") {
        this.values[this.cursor] = (this.values[this.cursor] + 9) % 10;
        sound.play("dial", 0.55);
      } else if (code.startsWith("Digit")) {
        this.values[this.cursor] = parseInt(code.slice(5), 10);
        this.cursor = (this.cursor + 1) % 3;
        sound.play("dial", 0.55);
      } else if (code === "Enter" || code === "Space" || code === "KeyE") {
        this._tryOpen(sound);
      }
    }

    onClick(vx, vy, button, sound) {
      for (let i = 0; i < this.digits.length; i++) {
        if (pointInRect(vx, vy, this.digits[i])) {
          this.cursor = i;
          this.values[i] = (this.values[i] + (button === 2 ? 9 : 1)) % 10;
          sound.play("dial", 0.55);
          return;
        }
      }
      if (pointInRect(vx, vy, this.btn)) this._tryOpen(sound);
    }

    _tryOpen(sound) {
      if (this.values.every((v, i) => v === this.target[i])) {
        sound.play("solved", 0.9);
        this.done = true;
        this.onSolve();
      } else {
        sound.play("lever", 0.5);
        this.showFeedback("The bolt refuses to turn.");
      }
    }

    draw(ctx, renderer) {
      const r = this.drawFrame(ctx, renderer, 600, 410);
      this.digits = [];
      const cy = r.y + r.h / 2 + 4;
      for (let i = 0; i < 3; i++) {
        const cx = r.x + r.w / 2 + (i - 1) * 136;
        const dr = { x: cx - 46, y: cy - 60, w: 92, h: 120 };
        this.digits.push(dr);
        const sel = i === this.cursor;
        renderer.roundRect(ctx, dr.x, dr.y, dr.w, dr.h, 8, "#1c1e22", sel ? "#f0daae" : "#82868c", sel ? 3 : 2);
        ctx.font = renderer.fontTitle;
        ctx.fillStyle = "#f6f4ee";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(String(this.values[i]), cx, cy + 2);
      }
      this.btn = { x: r.x + r.w / 2 - 105, y: r.y + r.h - 108, w: 210, h: 44 };
      renderer.roundRect(ctx, this.btn.x, this.btn.y, this.btn.w, this.btn.h, 6, "#26282e", "#eed8ae", 2);
      ctx.font = renderer.fontUiBold;
      ctx.fillStyle = "#f8f2e2";
      ctx.fillText("UNLOCK SAFE", this.btn.x + this.btn.w / 2, this.btn.y + this.btn.h / 2 + 0.5);
    }
  }

  class BreakerOverlay extends BaseOverlay {
    constructor(state, maxLoad, onChange) {
      super("JUNCTION BREAKER", `Max safe load: ${maxLoad} units — click or press [1-4]`);
      this.state = state;
      this.maxLoad = maxLoad;
      this.onChange = onChange;
      this.costs = { lights: 1, pump: 2, arc: 2, airlock: 2 };
      this.labels = {
        lights: "OVERHEAD LAMPS",
        pump: "BASIN SUMP PUMP",
        arc: "EXPOSED ARC COIL",
        airlock: "SURFACE AIRLOCK",
      };
      this.keys = ["lights", "pump", "arc", "airlock"];
      this.rows = [];
    }

    currentLoad() {
      return this.keys.reduce((s, k) => s + (this.state[k] ? this.costs[k] : 0), 0);
    }

    onKey(code, sound) {
      if (code === "Escape" || code === "KeyE") this.done = true;
      else if (code === "Digit1") this._toggle("lights", sound);
      else if (code === "Digit2") this._toggle("pump", sound);
      else if (code === "Digit3") this._toggle("arc", sound);
      else if (code === "Digit4") this._toggle("airlock", sound);
    }

    onClick(vx, vy, button, sound) {
      for (let i = 0; i < this.rows.length; i++) {
        if (pointInRect(vx, vy, this.rows[i])) {
          this._toggle(this.keys[i], sound);
          return;
        }
      }
    }

    _toggle(key, sound) {
      if (this.state[key]) {
        this.state[key] = false;
        sound.play("lever", 0.55);
        this.onChange();
      } else {
        if (this.currentLoad() + this.costs[key] > this.maxLoad) {
          sound.play("zap", 0.5);
          this.showFeedback("OVERLOAD — shut down another circuit first.");
          return;
        }
        this.state[key] = true;
        sound.play("lever", 0.72);
        this.onChange();
      }
    }

    draw(ctx, renderer) {
      const r = this.drawFrame(ctx, renderer, 680, 470);
      const load = this.currentLoad();
      const barW = 420;
      const bx = r.x + r.w / 2 - barW / 2;
      const by = r.y + 110;
      for (let i = 0; i < this.maxLoad; i++) {
        const sw = barW / this.maxLoad;
        renderer.roundRect(ctx, bx + i * sw + 4, by, sw - 8, 18, 3, i < load ? "#d6eef8" : "#262e34", "#8498a4", 1);
      }
      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      ctx.font = renderer.fontSmall;
      ctx.fillStyle = "#cee0e8";
      ctx.fillText(`LOAD  ${load} / ${this.maxLoad}`, r.x + r.w / 2, by + 26);

      this.rows = [];
      let ry = by + 62;
      this.keys.forEach((key, i) => {
        const row = { x: r.x + 72, y: ry, w: r.w - 144, h: 48 };
        this.rows.push(row);
        const on = this.state[key];
        renderer.roundRect(ctx, row.x, row.y, row.w, row.h, 6, on ? "#1c262c" : "#14161a", on ? "#d4eef8" : "#626c74", on ? 2 : 1);
        ctx.textBaseline = "middle";
        ctx.textAlign = "left";
        ctx.font = renderer.fontUi;
        ctx.fillStyle = on ? "#eef6fa" : "#a4acb2";
        ctx.fillText(`[${i + 1}]  ${this.labels[key]}`, row.x + 18, row.y + row.h / 2 + 0.5);
        ctx.textAlign = "right";
        ctx.font = renderer.fontSmall;
        ctx.fillStyle = "#b0c2cc";
        ctx.fillText(`LOAD ${this.costs[key]}`, row.x + row.w - 86, row.y + row.h / 2 + 0.5);
        ctx.font = renderer.fontUiBold;
        ctx.fillStyle = on ? "#e2f8ff" : "#707880";
        ctx.fillText(on ? "ON" : "OFF", row.x + row.w - 22, row.y + row.h / 2 + 0.5);
        ry += 60;
      });
    }
  }

  FLS.NoteOverlay = NoteOverlay;
  FLS.RuneDialOverlay = RuneDialOverlay;
  FLS.ValveGearOverlay = ValveGearOverlay;
  FLS.ClockOverlay = ClockOverlay;
  FLS.SafeOverlay = SafeOverlay;
  FLS.BreakerOverlay = BreakerOverlay;
})();
