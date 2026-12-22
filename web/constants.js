// Core constants & monochrome chapter palettes for FOUR LOCKED SILENCES (Web)

window.FLS = window.FLS || {};

FLS.VIRTUAL_W = 1280;
FLS.VIRTUAL_H = 720;

FLS.PHYSICS = {
  GRAVITY: 1580,
  PLAYER_W: 26,
  PLAYER_H: 66,
  PLAYER_SPEED: 245,
  PLAYER_PUSH_SPEED: 122,
  PLAYER_CLIMB_SPEED: 165,
  JUMP_VELOCITY: -575,
  COYOTE_TIME: 0.11,
  JUMP_BUFFER: 0.11,
  MAX_FALL_SPEED: 920,
};

FLS.CHAPTER_PALETTES = [
  {
    name: "I · MISTY RUINS",
    subtitle: "Where fog keeps old oaths",
    bgTop: [196, 200, 202],
    bgMid: [132, 137, 140],
    bgBot: [54, 58, 61],
    fog: [210, 214, 216],
    farSil: [96, 100, 103],
    midSil: [50, 53, 56],
    fg: [14, 15, 17],
    fgEdge: [74, 78, 82],
    light: [244, 246, 242],
    accent: [235, 240, 232],
    footstep: "stone",
    ambient: "wind",
  },
  {
    name: "II · FORGOTTEN FOUNDRY",
    subtitle: "Iron remembers its own rhythm",
    bgTop: [76, 72, 68],
    bgMid: [122, 114, 105],
    bgBot: [36, 33, 30],
    fog: [182, 170, 154],
    farSil: [58, 53, 49],
    midSil: [36, 32, 29],
    fg: [13, 12, 11],
    fgEdge: [96, 86, 74],
    light: [250, 224, 180],
    accent: [242, 204, 146],
    footstep: "iron",
    ambient: "foundry",
  },
  {
    name: "III · MIDNIGHT STUDY",
    subtitle: "Every clock keeps a secret",
    bgTop: [48, 54, 64],
    bgMid: [92, 98, 108],
    bgBot: [28, 30, 35],
    fog: [162, 172, 186],
    farSil: [44, 49, 57],
    midSil: [28, 31, 37],
    fg: [12, 12, 15],
    fgEdge: [90, 96, 108],
    light: [226, 234, 246],
    accent: [240, 214, 174],
    footstep: "wood",
    ambient: "study",
  },
  {
    name: "IV · FLOODED BUNKER",
    subtitle: "Hold your breath beneath the hum",
    bgTop: [62, 74, 82],
    bgMid: [118, 134, 142],
    bgBot: [22, 30, 36],
    fog: [176, 194, 204],
    farSil: [52, 62, 69],
    midSil: [32, 40, 46],
    fg: [11, 14, 17],
    fgEdge: [94, 114, 124],
    light: [220, 244, 252],
    accent: [196, 236, 248],
    footstep: "concrete",
    ambient: "bunker",
  },
];

FLS.RUNE_SYMBOLS = ["CRESCENT", "EYE", "TREE", "KEY", "SPIRAL", "DIAMOND"];

FLS.rgb = (c, a = 1) =>
  a >= 1 ? `rgb(${c[0]},${c[1]},${c[2]})` : `rgba(${c[0]},${c[1]},${c[2]},${a})`;

FLS.rectsOverlap = (a, b) =>
  a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;

FLS.inflateRect = (r, dx, dy) => ({
  x: r.x - dx,
  y: r.y - dy,
  w: r.w + dx * 2,
  h: r.h + dy * 2,
});

FLS.pointInRect = (px, py, r) =>
  px >= r.x && px <= r.x + r.w && py >= r.y && py <= r.y + r.h;

FLS.clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

FLS.rand = (a, b) => a + Math.random() * (b - a);

FLS.seededRandom = (seed) => {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
};
