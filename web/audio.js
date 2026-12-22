// Procedural Web Audio API synthesizer — zero external audio files

(function () {
  const SAMPLE_RATE = 22050;

  function makeNoiseBuffer(ctx, duration, alpha = 0.0) {
    const len = Math.floor(SAMPLE_RATE * duration);
    const buf = ctx.createBuffer(1, len, SAMPLE_RATE);
    const data = buf.getChannelData(0);
    let acc = 0;
    for (let i = 0; i < len; i++) {
      const n = Math.random() * 2 - 1;
      if (alpha > 0) {
        acc = alpha * acc + (1 - alpha) * n;
        data[i] = acc;
      } else {
        data[i] = n;
      }
    }
    return buf;
  }

  class SoundEngine {
    constructor() {
      this.ctx = null;
      this.master = null;
      this.muted = false;
      this.currentAmbient = null;
      this.ambientGain = null;
      this.ambientTimer = null;
      this.ambientNodes = [];
      this.stepToggle = 0;
    }

    unlock() {
      if (!this.ctx) {
        const AC = window.AudioContext || window.webkitAudioContext;
        if (!AC) return;
        this.ctx = new AC();
        this.master = this.ctx.createGain();
        this.master.gain.value = this.muted ? 0 : 0.72;
        this.master.connect(this.ctx.destination);
      }
      if (this.ctx && this.ctx.state === "suspended") {
        this.ctx.resume().catch(() => {});
      }
      if (this.currentAmbient && !this.ambientGain) {
        this._startAmbient(this.currentAmbient);
      }
    }

    toggleMute() {
      this.muted = !this.muted;
      if (this.master && this.ctx) {
        this.master.gain.setTargetAtTime(this.muted ? 0 : 0.72, this.ctx.currentTime, 0.06);
      }
      return this.muted;
    }

    setAmbient(kind) {
      if (this.currentAmbient === kind && this.ambientGain) return;
      this.currentAmbient = kind;
      if (!this.ctx || this.ctx.state !== "running") return;
      this._startAmbient(kind);
    }

    _stopAmbient() {
      if (this.ambientTimer) {
        clearInterval(this.ambientTimer);
        this.ambientTimer = null;
      }
      for (const node of this.ambientNodes) {
        try {
          if (node.stop) node.stop();
          node.disconnect();
        } catch (_) {}
      }
      this.ambientNodes = [];
      this.ambientGain = null;
    }

    _startAmbient(kind) {
      this._stopAmbient();
      if (!this.ctx || !this.master) return;
      const now = this.ctx.currentTime;
      const g = this.ctx.createGain();
      g.gain.setValueAtTime(0.001, now);
      g.gain.linearRampToValueAtTime(1.0, now + 0.65);
      g.connect(this.master);
      this.ambientGain = g;
      this.ambientNodes.push(g);

      const addLoopNoise = (alpha, cutoff, gainVal) => {
        const src = this.ctx.createBufferSource();
        src.buffer = makeNoiseBuffer(this.ctx, 4.0, alpha);
        src.loop = true;
        const filt = this.ctx.createBiquadFilter();
        filt.type = "lowpass";
        filt.frequency.value = cutoff;
        const ng = this.ctx.createGain();
        ng.gain.value = gainVal;
        src.connect(filt).connect(ng).connect(g);
        src.start();
        this.ambientNodes.push(src, filt, ng);
        return ng;
      };

      const addTone = (freq, type, gainVal) => {
        const osc = this.ctx.createOscillator();
        osc.type = type;
        osc.frequency.value = freq;
        const og = this.ctx.createGain();
        og.gain.value = gainVal;
        osc.connect(og).connect(g);
        osc.start();
        this.ambientNodes.push(osc, og);
        return osc;
      };

      if (kind === "wind") {
        const ng = addLoopNoise(0.95, 380, 0.22);
        const lfo = this.ctx.createOscillator();
        lfo.frequency.value = 0.22;
        const lg = this.ctx.createGain();
        lg.gain.value = 0.08;
        lfo.connect(lg).connect(ng.gain);
        lfo.start();
        this.ambientNodes.push(lfo, lg);
        addTone(55, "sine", 0.032);
        addTone(82.41, "sine", 0.016);
      } else if (kind === "foundry") {
        addLoopNoise(0.94, 240, 0.22);
        addTone(48, "sine", 0.05);
        addTone(96, "triangle", 0.016);
        this.ambientTimer = setInterval(() => {
          if (this.muted || !this.ctx || this.ctx.state !== "running") return;
          this._playToneBurst(210, 0.28, "sine", 0.028, 10);
        }, 3900);
      } else if (kind === "study") {
        addLoopNoise(0.55, 1600, 0.065);
        addTone(65.41, "sine", 0.022);
        let tick = false;
        this.ambientTimer = setInterval(() => {
          if (this.muted || !this.ctx || this.ctx.state !== "running") return;
          tick = !tick;
          this._playToneBurst(tick ? 880 : 710, 0.035, "sine", 0.025, 42);
        }, 1000);
      } else if (kind === "bunker") {
        addLoopNoise(0.88, 520, 0.09);
        addTone(60, "sine", 0.032);
        addTone(120, "sine", 0.014);
        this.ambientTimer = setInterval(() => {
          if (this.muted || !this.ctx || this.ctx.state !== "running") return;
          this._playDrip();
        }, 2150);
      }
    }

    _playToneBurst(freq, dur, type, vol, decayRate = 14) {
      if (!this.ctx || !this.master) return;
      const now = this.ctx.currentTime;
      const osc = this.ctx.createOscillator();
      const g = this.ctx.createGain();
      osc.type = type;
      osc.frequency.setValueAtTime(freq, now);
      g.gain.setValueAtTime(vol, now);
      g.gain.exponentialRampToValueAtTime(0.0008, now + dur * (14 / Math.max(4, decayRate)));
      osc.connect(g).connect(this.master);
      osc.start(now);
      osc.stop(now + dur + 0.08);
    }

    _playDrip() {
      if (!this.ctx || !this.master) return;
      const now = this.ctx.currentTime;
      const osc = this.ctx.createOscillator();
      const g = this.ctx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(860, now);
      osc.frequency.exponentialRampToValueAtTime(1480, now + 0.085);
      g.gain.setValueAtTime(0.04, now);
      g.gain.exponentialRampToValueAtTime(0.0008, now + 0.12);
      osc.connect(g).connect(this.master);
      osc.start(now);
      osc.stop(now + 0.13);
    }

    _playNoiseBurst(dur, cutoff, vol) {
      if (!this.ctx || !this.master) return;
      const now = this.ctx.currentTime;
      const src = this.ctx.createBufferSource();
      src.buffer = makeNoiseBuffer(this.ctx, dur, 0.4);
      const f = this.ctx.createBiquadFilter();
      f.type = "lowpass";
      f.frequency.setValueAtTime(cutoff, now);
      const g = this.ctx.createGain();
      g.gain.setValueAtTime(vol, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + dur);
      src.connect(f).connect(g).connect(this.master);
      src.start(now);
      src.stop(now + dur + 0.02);
    }

    playStep(surface) {
      this.stepToggle ^= 1;
      const v = this.stepToggle ? 0.16 : 0.12;
      if (surface === "iron") {
        this._playToneBurst(370, 0.09, "triangle", v * 0.45, 22);
        this._playNoiseBurst(0.08, 1200, v * 0.7);
      } else if (surface === "wood") {
        this._playToneBurst(150, 0.08, "sine", v * 0.65, 20);
        this._playNoiseBurst(0.07, 720, v * 0.6);
      } else if (surface === "concrete") {
        this._playToneBurst(185, 0.07, "sine", v * 0.5, 24);
        this._playNoiseBurst(0.06, 950, v * 0.6);
      } else if (surface === "water") {
        this._playNoiseBurst(0.16, 1500, v * 0.9);
      } else {
        this._playToneBurst(112, 0.08, "sine", v * 0.6, 20);
        this._playNoiseBurst(0.075, 680, v * 0.65);
      }
    }

    play(name, volume = 1.0) {
      if (!this.ctx || !this.master || this.muted) return;
      const v = Math.max(0, Math.min(1, volume));
      switch (name) {
        case "jump":
          this._playToneBurst(150, 0.1, "sine", 0.08 * v, 16);
          this._playNoiseBurst(0.09, 900, 0.08 * v);
          break;
        case "land":
          this._playToneBurst(86, 0.15, "sine", 0.22 * v, 12);
          this._playNoiseBurst(0.13, 520, 0.18 * v);
          break;
        case "scrape":
          this._playNoiseBurst(0.16, 480, 0.14 * v);
          this._playToneBurst(70, 0.14, "sine", 0.04 * v, 10);
          break;
        case "click":
          this._playToneBurst(760, 0.05, "sine", 0.09 * v, 36);
          this._playNoiseBurst(0.04, 2200, 0.06 * v);
          break;
        case "dial":
          this._playToneBurst(195, 0.11, "triangle", 0.09 * v, 18);
          this._playToneBurst(412, 0.08, "sine", 0.05 * v, 24);
          this._playNoiseBurst(0.09, 900, 0.08 * v);
          break;
        case "lever":
          this._playToneBurst(130, 0.22, "triangle", 0.15 * v, 12);
          this._playToneBurst(310, 0.14, "sine", 0.08 * v, 16);
          this._playNoiseBurst(0.18, 700, 0.14 * v);
          break;
        case "pickup":
          [523.25, 622.25, 1046.5].forEach((f, i) =>
            this._playToneBurst(f, 0.62, "sine", (0.14 - i * 0.03) * v, 7)
          );
          break;
        case "bell":
          [164.81, 329.63, 493.88, 698.46].forEach((f, i) =>
            this._playToneBurst(f, 2.0, "sine", (0.22 / (i + 1)) * v, 4.5)
          );
          break;
        case "door":
          this._playNoiseBurst(1.1, 300, 0.26 * v);
          this._playToneBurst(52, 1.0, "sawtooth", 0.05 * v, 5);
          break;
        case "death":
          this._playNoiseBurst(0.32, 1800, 0.26 * v);
          this._playToneBurst(102, 0.45, "sine", 0.24 * v, 7);
          this._playToneBurst(910, 0.18, "triangle", 0.1 * v, 22);
          break;
        case "steam":
          this._playNoiseBurst(0.55, 2400, 0.1 * v);
          break;
        case "zap":
          this._playToneBurst(120, 0.2, "square", 0.09 * v, 16);
          this._playNoiseBurst(0.18, 3000, 0.18 * v);
          break;
        case "drain":
          this._playNoiseBurst(1.5, 680, 0.24 * v);
          this._playToneBurst(78, 1.4, "sine", 0.07 * v, 5);
          break;
        case "thunder":
          this._playNoiseBurst(2.0, 220, 0.28 * v);
          break;
        case "solved":
          [220, 329.63, 440, 554.37].forEach((f, i) =>
            this._playToneBurst(f, 1.45, "sine", (0.12 - i * 0.015) * v, 5)
          );
          break;
      }
    }
  }

  FLS.SoundEngine = SoundEngine;
})();
