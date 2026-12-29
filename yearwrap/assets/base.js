// Shared helpers. The scripts in this folder run together, in the order render.py lists them.
'use strict';
const { story, theme } = JSON.parse(document.getElementById('data').textContent);
const WIDTH = 360, HEIGHT = 640;
const calm = matchMedia('(prefers-reduced-motion: reduce)');
const COLORS = [...theme.people, theme.others, theme.groups];
const DARK = '#1c0d22'; // text on the people's colors

const esc = value => String(value).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const sum = list => list.reduce((a, b) => a + b, 0);
const fmt = n => Math.round(n).toLocaleString('en-US');
const clamp = (x, low = 0, high = 1) => Math.min(high, Math.max(low, x));
const ease = t => t < .5 ? 4 * t * t * t : 1 - (2 - 2 * t) ** 3 / 2;
const easeOut = t => 1 - (1 - t) ** 4;
const TAU = Math.PI * 2;

// The same report always looks the same.
const random = seed => () => {
  seed = seed + 0x6d2b79f5 | 0;
  let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
  t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
  return ((t ^ t >>> 14) >>> 0) / 4294967296;
};
const shuffle = (list, rand) => {
  for (let i = list.length - 1; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [list[i], list[j]] = [list[j], list[i]]; }
  return list;
};
// Splits n into whole counts in proportion to the weights. They always add up to n.
const split = (n, weights) => {
  const all = sum(weights);
  let seen = 0, given = 0;
  return weights.map(w => { seen += w; const upTo = all ? Math.round(n * seen / all) : 0, count = upTo - given; given = upTo; return count; });
};
const isLight = hex => { const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16)); return r * .3 + g * .59 + b * .11 > 140; };
// Font size at which text fits a width.
const fit = (text, width, most, perLetter = .6) => Math.min(most, width / Math.max(1, sum([...String(text)].map(c => /[.,:' il]/.test(c) ? .3 : /[mwMW]/.test(c) ? .92 : perLetter))));

const sharpness = Math.min(2, window.devicePixelRatio || 1);
const surface = id => {
  const canvas = document.getElementById(id), context = canvas.getContext('2d');
  const size = scale => { canvas.width = WIDTH * scale; canvas.height = HEIGHT * scale; context.setTransform(scale, 0, 0, scale, 0, 0); };
  size(sharpness);
  return { canvas, context, size };
};
