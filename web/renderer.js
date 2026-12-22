// Monochrome atmospheric HTML5 Canvas renderer

(function () {
  const { VIRTUAL_W, VIRTUAL_H, rgb } = FLS;

  FLS.drawRuneSymbol = function (ctx, symbol, cx, cy, r, color, width = 3, bgColor = "#121416") {
    ctx.save();
    ctx.strokeStyle = color;
    ctx.fillStyle = color;
    ctx.lineWidth = width;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    if (symbol === "CRESCENT") {
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = bgColor;
      ctx.beginPath();
      ctx.arc(cx + r * 0.42, cy - r * 0.12, r * 0.86, 0, Math.PI * 2);
      ctx.fill();
    } else if (symbol === "EYE") {
      ctx.beginPath();
      for (let i = 0; i <= 16; i++) {
        const t = i / 16;
        const x = cx - r + 2 * r * t;
        const dy = Math.sin(t * Math.PI) * r * 0.58;
        if (i === 0) ctx.moveTo(x, cy - dy);
        else ctx.lineTo(x, cy - dy);
      }
      for (let i = 16; i >= 0; i--) {
        const t = i / 16;
        const x = cx - r + 2 * r * t;
        const dy = Math.sin(t * Math.PI) * r * 0.58;
        ctx.lineTo(x, cy + dy);
      }
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(cx, cy, Math.max(3, r * 0.3), 0, Math.PI * 2);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(cx, cy, Math.max(2, r * 0.12), 0, Math.PI * 2);
      ctx.fill();
    } else if (symbol === "TREE") {
      ctx.beginPath();
      ctx.moveTo(cx, cy + r);
      ctx.lineTo(cx, cy - r * 0.9);
      ctx.moveTo(cx, cy - r * 0.1);
      ctx.lineTo(cx - r * 0.65, cy - r * 0.55);
      ctx.moveTo(cx, cy - r * 0.1);
      ctx.lineTo(cx + r * 0.65, cy - r * 0.55);
      ctx.moveTo(cx, cy + r * 0.42);
      ctx.lineTo(cx - r * 0.55, cy + r * 0.05);
      ctx.moveTo(cx, cy + r * 0.42);
      ctx.lineTo(cx + r * 0.55, cy + r * 0.05);
      ctx.moveTo(cx - r * 0.5, cy + r);
      ctx.lineTo(cx + r * 0.5, cy + r);
      ctx.stroke();
    } else if (symbol === "KEY") {
      ctx.beginPath();
      ctx.arc(cx, cy - r * 0.46, r * 0.34, 0, Math.PI * 2);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(cx, cy - r * 0.12);
      ctx.lineTo(cx, cy + r * 0.88);
      ctx.moveTo(cx, cy + r * 0.52);
      ctx.lineTo(cx + r * 0.42, cy + r * 0.52);
      ctx.moveTo(cx, cy + r * 0.82);
      ctx.lineTo(cx + r * 0.3, cy + r * 0.82);
      ctx.stroke();
    } else if (symbol === "SPIRAL") {
      ctx.lineWidth = Math.max(2, width - 1);
      ctx.beginPath();
      const steps = 42;
      for (let i = 0; i < steps; i++) {
        const t = i / (steps - 1);
        const ang = t * Math.PI * 4.2;
        const rad = r * (0.12 + 0.82 * t);
        const x = cx + Math.cos(ang) * rad;
        const y = cy + Math.sin(ang) * rad;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();
    } else if (symbol === "DIAMOND") {
      ctx.beginPath();
      ctx.moveTo(cx, cy - r * 0.92);
      ctx.lineTo(cx + r * 0.72, cy);
      ctx.lineTo(cx, cy + r * 0.92);
      ctx.lineTo(cx - r * 0.72, cy);
      ctx.closePath();
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(cx, cy, Math.max(2.5, r * 0.18), 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  };

  class Renderer {
    constructor() {
      this._grainFrames = [];
      this._initGrain();
      this._vignette = this._buildVignette();

      this.fontTitle = "74px Georgia, 'Times New Roman', serif";
      this.fontChapter = "34px Georgia, 'Times New Roman', serif";
      this.fontSub = "italic 19px Georgia, 'Times New Roman', serif";
      this.fontUi = "16px Consolas, 'Segoe UI', Arial, sans-serif";
      this.fontUiBold = "bold 17px Consolas, 'Segoe UI', Arial, sans-serif";
      this.fontPrompt = "bold 14px Consolas, 'Segoe UI', Arial, sans-serif";
      this.fontSmall = "14px Georgia, 'Segoe UI', Arial, sans-serif";
    }

    _buildVignette() {
      const c = document.createElement("canvas");
      c.width = VIRTUAL_W;
      c.height = VIRTUAL_H;
      const g = c.getContext("2d");
      const grad = g.createRadialGradient(
        VIRTUAL_W / 2,
        VIRTUAL_H / 2,
        VIRTUAL_W * 0.25,
        VIRTUAL_W / 2,
        VIRTUAL_H / 2,
        VIRTUAL_W * 0.68
      );
      grad.addColorStop(0, "rgba(0,0,0,0)");
      grad.addColorStop(0.65, "rgba(0,0,0,0.34)");
      grad.addColorStop(1, "rgba(0,0,0,0.88)");
      g.fillStyle = grad;
      g.fillRect(0, 0, VIRTUAL_W, VIRTUAL_H);
      return c;
    }

    _initGrain() {
      const gw = 320;
      const gh = 180;
      for (let f = 0; f < 4; f++) {
        const c = document.createElement("canvas");
        c.width = gw;
        c.height = gh;
        const g = c.getContext("2d");
        const img = g.createImageData(gw, gh);
        for (let i = 0; i < img.data.length; i += 4) {
          const n = (Math.random() * 255) | 0;
          img.data[i] = n;
          img.data[i + 1] = n;
          img.data[i + 2] = n;
          img.data[i + 3] = 10;
        }
        g.putImageData(img, 0, 0);
        this._grainFrames.push(c);
      }
    }

    drawBgGradient(ctx, pal) {
      const grad = ctx.createLinearGradient(0, 0, 0, VIRTUAL_H);
      grad.addColorStop(0, rgb(pal.bgTop));
      grad.addColorStop(0.54, rgb(pal.bgMid));
      grad.addColorStop(1, rgb(pal.bgBot));
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, VIRTUAL_W, VIRTUAL_H);
    }

    drawGlow(ctx, x, y, radius, color, strength = 0.5) {
      const g = ctx.createRadialGradient(x, y, 0, x, y, radius);
      g.addColorStop(0, rgb(color, Math.max(0, Math.min(1, strength))));
      g.addColorStop(0.5, rgb(color, Math.max(0, Math.min(1, strength * 0.35))));
      g.addColorStop(1, rgb(color, 0));
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(x, y, radius, 0, Math.PI * 2);
      ctx.fill();
    }

    drawLightCone(ctx, topX, topY, botX, botY, topW, botW, color, alpha = 0.14) {
      ctx.save();
      ctx.fillStyle = rgb(color, alpha);
      ctx.beginPath();
      ctx.moveTo(topX - topW * 0.5, topY);
      ctx.lineTo(topX + topW * 0.5, topY);
      ctx.lineTo(botX + botW * 0.5, botY);
      ctx.lineTo(botX - botW * 0.5, botY);
      ctx.closePath();
      ctx.fill();

      ctx.fillStyle = rgb(color, alpha * 0.52);
      ctx.beginPath();
      ctx.moveTo(topX - topW * 0.25, topY);
      ctx.lineTo(topX + topW * 0.25, topY);
      ctx.lineTo(botX + botW * 0.24, botY);
      ctx.lineTo(botX - botW * 0.24, botY);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    }

    drawGear(ctx, cx, cy, radius, teeth, angle, color, holeColor) {
      const outer = radius + Math.max(5, radius * 0.14);
      const inner = radius * 0.88;
      const step = (Math.PI * 2) / teeth;
      ctx.save();
      ctx.fillStyle = color;
      ctx.beginPath();
      for (let i = 0; i < teeth; i++) {
        const a0 = angle + i * step;
        const pts = [
          [a0, inner],
          [a0 + step * 0.18, outer],
          [a0 + step * 0.5, outer],
          [a0 + step * 0.68, inner],
        ];
        for (let k = 0; k < pts.length; k++) {
          const x = cx + Math.cos(pts[k][0]) * pts[k][1];
          const y = cy + Math.sin(pts[k][0]) * pts[k][1];
          if (i === 0 && k === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
      }
      ctx.closePath();
      ctx.fill();

      if (holeColor) {
        ctx.fillStyle = holeColor;
        ctx.beginPath();
        ctx.arc(cx, cy, Math.max(4, radius * 0.54), 0, Math.PI * 2);
        ctx.fill();

        ctx.strokeStyle = color;
        ctx.lineWidth = Math.max(3, radius * 0.11);
        for (let s = 0; s < 4; s++) {
          const sa = angle + s * (Math.PI * 0.5);
          ctx.beginPath();
          ctx.moveTo(cx + Math.cos(sa) * radius * 0.18, cy + Math.sin(sa) * radius * 0.18);
          ctx.lineTo(cx + Math.cos(sa) * radius * 0.58, cy + Math.sin(sa) * radius * 0.58);
          ctx.stroke();
        }
        ctx.fillStyle = color;
        ctx.beginPath();
        ctx.arc(cx, cy, Math.max(4, radius * 0.22), 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = holeColor;
        ctx.beginPath();
        ctx.arc(cx, cy, Math.max(2, radius * 0.09), 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }

    drawPlayer(ctx, p, camX, camY, eyeColor = [255, 255, 255]) {
      if (!p.alive) return;
      const cx = p.rect.x + p.rect.w * 0.5 - camX;
      const botY = p.rect.y + p.rect.h - camY;
      const sy = p.squash;
      const sx = 1 / Math.max(0.75, Math.sqrt(sy));

      // Scarf trail
      ctx.save();
      ctx.lineCap = "round";
      for (let i = 0; i < p.scarf.length - 1; i++) {
        ctx.strokeStyle = "#121316";
        ctx.lineWidth = Math.max(2, 6 - i * 0.7);
        ctx.beginPath();
        ctx.moveTo(p.scarf[i].x - camX, p.scarf[i].y - camY);
        ctx.lineTo(p.scarf[i + 1].x - camX, p.scarf[i + 1].y - camY);
        ctx.stroke();
      }
      ctx.strokeStyle = "rgba(110,116,124,0.65)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      for (let i = 0; i < Math.min(5, p.scarf.length); i++) {
        const px = p.scarf[i].x - camX;
        const py = p.scarf[i].y - camY;
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.stroke();

      const crouchDrop = p.crouching ? 12 : 0;
      const speedRatio = Math.min(1, Math.abs(p.vx) / 230);
      const lean =
        p.facing * (speedRatio * 4.5 + (p.pushing ? 6.5 : 0) - (p.pulling ? 4.5 : 0));

      const hipX = cx + lean * 0.35;
      const hipY = botY - 24 * sy + crouchDrop;
      let shX = cx + lean * 0.85;
      let shY = hipY - 21 * sy + crouchDrop * 0.3;
      let headX = shX + p.facing * 2 + lean * 0.3;
      let headY = shY - 13 * sy;

      let lKnee, lFoot, rKnee, rFoot;
      if (p.climbing) {
        const cyc = Math.sin(p.animTime * 10);
        lFoot = [hipX - 6, botY - 2 + cyc * 9];
        rFoot = [hipX + 6, botY - 2 - cyc * 9];
        lKnee = [hipX - 9, (hipY + lFoot[1]) * 0.5];
        rKnee = [hipX + 9, (hipY + rFoot[1]) * 0.5];
      } else if (!p.onGround) {
        const tuck = p.vy < 0 ? 1 : 0.35;
        lKnee = [hipX + p.facing * 7, hipY + 10];
        lFoot = [hipX - p.facing * 4, botY - 7 * tuck];
        rKnee = [hipX - p.facing * 6, hipY + 12];
        rFoot = [hipX - p.facing * 11, botY - 3];
      } else if (speedRatio > 0.08) {
        const phase = p.animTime * (p.pushing || p.pulling ? 8.5 : 12);
        const stride = 12 * speedRatio;
        const ls = Math.sin(phase);
        const rs = Math.sin(phase + Math.PI);
        lFoot = [hipX + ls * stride, botY - Math.max(0, Math.cos(phase)) * 6];
        rFoot = [hipX + rs * stride, botY - Math.max(0, Math.cos(phase + Math.PI)) * 6];
        lKnee = [(hipX + lFoot[0]) * 0.5 + p.facing * 3, (hipY + lFoot[1]) * 0.5 - 2];
        rKnee = [(hipX + rFoot[0]) * 0.5 + p.facing * 3, (hipY + rFoot[1]) * 0.5 - 2];
      } else {
        const breath = Math.sin(p.animTime * 2.2) * 0.8;
        shY += breath;
        headY += breath;
        lKnee = [hipX - 4, hipY + 12];
        rKnee = [hipX + 4, hipY + 12];
        lFoot = [hipX - 5, botY];
        rFoot = [hipX + 5, botY];
      }

      ctx.strokeStyle = "#08090b";
      for (const [k, f] of [[lKnee, lFoot], [rKnee, rFoot]]) {
        ctx.lineWidth = Math.max(4, 5 * sx);
        ctx.beginPath();
        ctx.moveTo(hipX, hipY);
        ctx.lineTo(k[0], k[1]);
        ctx.lineTo(f[0], f[1]);
        ctx.stroke();
      }

      // Coat torso
      const hemW = 11.5 * sx;
      const shW = 7.5 * sx;
      ctx.fillStyle = "#08090b";
      ctx.beginPath();
      ctx.moveTo(shX - shW, shY);
      ctx.lineTo(shX + shW, shY);
      ctx.lineTo(hipX + hemW, hipY + 5);
      ctx.lineTo(hipX - hemW, hipY + 5);
      ctx.closePath();
      ctx.fill();

      // Rim highlight
      ctx.strokeStyle = "#565c62";
      ctx.lineWidth = 1;
      ctx.beginPath();
      if (p.facing > 0) {
        ctx.moveTo(shX - shW, shY);
        ctx.lineTo(hipX - hemW, hipY + 5);
      } else {
        ctx.moveTo(shX + shW, shY);
        ctx.lineTo(hipX + hemW, hipY + 5);
      }
      ctx.stroke();

      // Arms
      ctx.strokeStyle = "#08090b";
      ctx.lineWidth = 4;
      if (p.pushing || p.pulling || p.reachTimer > 0) {
        ctx.beginPath();
        ctx.moveTo(shX, shY + 3);
        ctx.lineTo(shX + p.facing * 19, shY + 8);
        ctx.stroke();
      } else if (p.climbing) {
        const c = Math.sin(p.animTime * 10);
        ctx.beginPath();
        ctx.moveTo(shX, shY + 2);
        ctx.lineTo(shX - 6, shY - 14 - c * 8);
        ctx.moveTo(shX, shY + 2);
        ctx.lineTo(shX + 6, shY - 14 + c * 8);
        ctx.stroke();
      } else {
        const armSw = -Math.sin(p.animTime * 12) * 9 * speedRatio;
        ctx.beginPath();
        ctx.moveTo(shX, shY + 3);
        ctx.lineTo(shX + armSw, hipY + 3);
        ctx.stroke();
      }

      // Expressive silhouette head
      const headR = Math.max(9, 11 * sx);
      ctx.fillStyle = "#08090b";
      ctx.beginPath();
      ctx.arc(headX, headY, headR, 0, Math.PI * 2);
      ctx.fill();

      // Rim arc
      ctx.strokeStyle = "#5a6066";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.arc(
        headX,
        headY,
        headR,
        p.facing > 0 ? Math.PI * 0.65 : -Math.PI * 0.15,
        p.facing > 0 ? Math.PI * 1.15 : Math.PI * 0.35
      );
      ctx.stroke();

      // Glowing eyes
      if (!p.blinking) {
        const ex = headX + p.facing * 4.5;
        const ey = headY - 1;
        this.drawGlow(ctx, ex + p.facing * 1.5, ey, 16, eyeColor, 0.22);
        ctx.fillStyle = rgb(eyeColor);
        ctx.beginPath();
        ctx.arc(ex - 1.5, ey, 2, 0, Math.PI * 2);
        ctx.arc(ex + 3.0, ey, 2, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }

    drawPrompt(ctx, x, y, text, pulse) {
      ctx.save();
      ctx.font = this.fontPrompt;
      const w = ctx.measureText(text).width + 22;
      const h = 28;
      const a = 0.72 + 0.22 * Math.sin(pulse * 4);
      const bx = x - w / 2;
      const by = y - h / 2 + Math.sin(pulse * 3) * 3;
      this.roundRect(ctx, bx, by, w, h, 5, `rgba(10,12,14,${a})`, `rgba(224,228,232,${a})`, 1);
      ctx.fillStyle = "#f2f4f6";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(text, x, by + h / 2 + 0.5);
      ctx.restore();
    }

    drawHud(ctx, name, sub, titleTimer, inventory, toastText, toastTimer, muted) {
      ctx.save();
      if (titleTimer > 0) {
        let a = 1;
        if (titleTimer > 3.6) a = Math.max(0, (4.3 - titleTimer) / 0.7);
        else if (titleTimer < 1.1) a = Math.max(0, titleTimer / 1.1);
        ctx.globalAlpha = a;
        ctx.fillStyle = "#f0f2f4";
        ctx.font = this.fontChapter;
        ctx.textAlign = "center";
        ctx.textBaseline = "top";
        ctx.fillText(name, VIRTUAL_W / 2, 74);
        if (a > 0.42) {
          ctx.strokeStyle = "#bfc4ca";
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(VIRTUAL_W / 2 - 90, 118);
          ctx.lineTo(VIRTUAL_W / 2 + 90, 118);
          ctx.stroke();
        }
        ctx.fillStyle = "#c4c8ce";
        ctx.font = this.fontSub;
        ctx.fillText(sub, VIRTUAL_W / 2, 128);
        ctx.globalAlpha = 1;
      }

      if (toastTimer > 0 && toastText) {
        const a = Math.min(1, toastTimer * 1.4);
        ctx.font = this.fontUi;
        const pw = ctx.measureText(toastText).width + 30;
        const ph = 34;
        const bx = VIRTUAL_W / 2 - pw / 2;
        const by = VIRTUAL_H - 94;
        ctx.globalAlpha = a;
        this.roundRect(ctx, bx, by, pw, ph, 5, "rgba(10,12,15,0.82)", "rgba(190,194,200,0.75)", 1);
        ctx.fillStyle = "#f0f2f6";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(toastText, VIRTUAL_W / 2, by + ph / 2 + 0.5);
        ctx.globalAlpha = 1;
      }

      ctx.font = this.fontSmall;
      ctx.fillStyle = "rgba(210,214,218,0.62)";
      ctx.textAlign = "right";
      ctx.textBaseline = "top";
      ctx.fillText(`[ESC] Menu   [R] Reset   [M] ${muted ? "Muted" : "Sound"}`, VIRTUAL_W - 22, 16);

      if (titleTimer < 1.2) {
        ctx.textAlign = "left";
        ctx.fillStyle = "rgba(210,214,218,0.58)";
        ctx.fillText(name, 22, 16);
      }

      if (inventory.length > 0) {
        const slot = 48;
        const gap = 10;
        const totalW = inventory.length * slot + (inventory.length - 1) * gap;
        const startX = VIRTUAL_W / 2 - totalW / 2;
        const y = VIRTUAL_H - 58;
        inventory.forEach((item, i) => {
          const sx = startX + i * (slot + gap);
          this.roundRect(ctx, sx, y, slot, slot, 6, "rgba(12,14,16,0.85)", "rgba(196,200,206,0.75)", 1);
          this._drawItemIcon(ctx, item.icon, sx + slot / 2, y + slot / 2);
        });
      }
      ctx.restore();
    }

    _drawItemIcon(ctx, icon, cx, cy) {
      ctx.save();
      if (icon === "cog") {
        this.drawGear(ctx, cx, cy, 11, 8, 0.25, "#eef0f4", "#0c0e10");
      } else if (icon === "key" || icon === "brass_key") {
        const c = icon === "brass_key" ? "#f2d698" : "#eef0f4";
        ctx.strokeStyle = c;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(cx - 7, cy, 6, 0, Math.PI * 2);
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(cx - 1, cy);
        ctx.lineTo(cx + 12, cy);
        ctx.moveTo(cx + 7, cy);
        ctx.lineTo(cx + 7, cy + 5);
        ctx.moveTo(cx + 11, cy);
        ctx.lineTo(cx + 11, cy + 4);
        ctx.stroke();
      } else if (icon === "card") {
        ctx.strokeStyle = "#d4eef6";
        ctx.fillStyle = "#d4eef6";
        ctx.lineWidth = 2;
        ctx.strokeRect(cx - 13, cy - 9, 26, 18);
        ctx.fillRect(cx - 9, cy - 4, 7, 5);
        ctx.beginPath();
        ctx.moveTo(cx + 1, cy - 3);
        ctx.lineTo(cx + 9, cy - 3);
        ctx.moveTo(cx + 1, cy + 2);
        ctx.lineTo(cx + 7, cy + 2);
        ctx.stroke();
      }
      ctx.restore();
    }

    roundRect(ctx, x, y, w, h, r, fill, stroke, lineWidth = 1) {
      ctx.beginPath();
      ctx.moveTo(x + r, y);
      ctx.arcTo(x + w, y, x + w, y + h, r);
      ctx.arcTo(x + w, y + h, x, y + h, r);
      ctx.arcTo(x, y + h, x, y, r);
      ctx.arcTo(x, y, x + w, y, r);
      ctx.closePath();
      if (fill) {
        ctx.fillStyle = fill;
        ctx.fill();
      }
      if (stroke) {
        ctx.strokeStyle = stroke;
        ctx.lineWidth = lineWidth;
        ctx.stroke();
      }
    }

    applyPostFx(ctx, frameIdx) {
      const grain = this._grainFrames[Math.floor(frameIdx / 3) % this._grainFrames.length];
      ctx.drawImage(grain, 0, 0, VIRTUAL_W, VIRTUAL_H);
      ctx.drawImage(this._vignette, 0, 0, VIRTUAL_W, VIRTUAL_H);
    }
  }

  FLS.Renderer = Renderer;
})();
