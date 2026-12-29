// The bubbles: circles with weight that fall, pile up and can be thrown.
const Bubbles = (() => {
  const { canvas, context: x, size } = surface('bubbles');
  const rand = random(5), GRAVITY = 1700;
  const BLUE = '#0a72ee', GREEN = '#1b8a3c';
  let bodies = [], queue = [], sparks = [], wall = 0, held = null, popAt = 0, typing = null, drawn = false, active = false;

  const ball = (r, color, more) => ({ x: r + rand() * (WIDTH - 2 * r), y: -r - rand() * 60, vx: (rand() - .5) * 60, vy: 0, r, color, lean: 0, tail: rand() < .5 ? 1 : -1, ink: isLight(color) ? DARK : '#ffffff', ...more });
  const pour = (list, gap) => { const now = performance.now(); queue = list.map((b, i) => ({ b, at: now + 420 + i * gap })); };

  // Bubble areas in proportion to the numbers, filling a share of the screen.
  const sized = (items, share) => {
    const all = sum(items.map(b => b.n)) || 1, area = WIDTH * 470 * share * Math.min(1, .35 + items.length * .11);
    return items.map(b => ball(clamp(Math.sqrt(area * b.n / all / Math.PI), 27, 92), COLORS[b.color % 6], { label: b.label, note: b.note, value: b.value || fmt(b.n) }));
  };
  const starts = {
    bubbles(page) { pour(sized(page.bubbles, page.share || .52), 170); },
    colors(page) {
      const count = 78, green = clamp(Math.round(count * page.green / (page.green + page.blue)), 1, count - 1);
      const kinds = shuffle(Array.from({ length: count }, (_, i) => i < green), rand);
      wall = WIDTH / 2;
      // Smaller when nearly all of them land on one side, so that the pile stays under its number.
      const r = Math.min(17, Math.sqrt(170 * 390 * .8 / Math.max(green, count - green) / Math.PI));
      pour(kinds.map(g => { const size = r * (.9 + rand() * .2); return ball(size, g ? GREEN : BLUE, { side: g ? 1 : -1, x: (g ? wall + 25 : 25) + rand() * (wall - 50) }); }), 26);
    },
    unsent(page) {
      popAt = performance.now() + 3000;
      pour(shuffle([...Array.from({ length: Math.min(26, page.unsent) }, () => ball(25, BLUE, { doomed: true, lines: true })), ...Array.from({ length: Math.min(16, page.edited) }, () => ball(25, '#d3d9e8', { lines: true }))], rand), 50);
    },
    comeback(page) { typing = { mine: page.mine, at: performance.now() + 1500 }; },
  };

  const fitText = (text, width, most) => { let s = most; x.font = `900 ${s}px Gabarito`; const w = x.measureText(text).width; if (w > width) s *= width / w; x.font = `900 ${s}px Gabarito`; return s; };
  const lines = label => { // long names go on two lines
    if (label.length < 11 || !label.includes(' ')) return [label];
    const words = label.split(' ');
    let best = 1;
    for (let i = 1; i < words.length; i++) if (Math.abs(words.slice(0, i).join(' ').length - label.length / 2) < Math.abs(words.slice(0, best).join(' ').length - label.length / 2)) best = i;
    return [words.slice(0, best).join(' '), words.slice(best).join(' ')];
  };
  const draw = b => {
    x.save(); x.translate(b.x, b.y); x.fillStyle = b.color;
    x.beginPath(); x.arc(0, 0, b.r, 0, TAU); x.fill();
    x.save(); x.scale(b.tail, 1); x.beginPath(); x.moveTo(b.r * .35, b.r * .8); x.quadraticCurveTo(b.r * .75, b.r, b.r, b.r * .98); x.quadraticCurveTo(b.r * .8, b.r * .75, b.r * .9, b.r * .3); x.fill(); x.restore();
    x.rotate(clamp(b.lean, -.3, .3)); x.fillStyle = b.ink; x.textAlign = 'center'; x.textBaseline = 'middle';
    if (b.label) {
      const text = lines(b.label), roomy = b.r > 36, most = Math.min(b.r * .5, 30) * (text.length > 1 ? .8 : 1);
      const s = Math.min(...text.map(line => fitText(line, b.r * 1.62, most)));
      x.font = `900 ${s}px Gabarito`;
      const extra = roomy ? 1 : 0, small = clamp(s * .62, 13, 19), height = text.length * s + extra * small, top = -height / 2;
      text.forEach((line, i) => x.fillText(line, 0, top + s * (i + .5)));
      if (roomy) { x.font = `700 ${small}px Gabarito`; const under = b.note && b.r > 52 ? b.note : b.value; x.fillText(under, 0, top + text.length * s + small * .62); }
    }
    if (b.lines) { x.globalAlpha = .7; x.fillRect(-b.r * .5, -5, b.r, 4); x.fillRect(-b.r * .5, 4, b.r * .6, 4); }
    x.restore();
  };

  const step = dt => {
    for (const b of bodies) {
      if (held && b === held.b) continue;
      b.vy += GRAVITY * dt; b.vx *= .996; b.x += b.vx * dt; b.y += b.vy * dt; b.lean += b.vx * dt / b.r - b.lean * .02;
    }
    const live = bodies.filter(b => !b.gone);
    for (let pass = 0; pass < 5; pass++) {
      for (let i = 0; i < live.length; i++) for (let j = i + 1; j < live.length; j++) {
        const a = live[i], b = live[j], dx = b.x - a.x, dy = b.y - a.y, reach = a.r + b.r, q = dx * dx + dy * dy;
        if (q >= reach * reach || !q) continue;
        const d = Math.sqrt(q), nx = dx / d, ny = dy / d, over = (reach - d) * .8;
        const ma = held && a === held.b ? 0 : b.r * b.r, mb = held && b === held.b ? 0 : a.r * a.r, m = ma + mb || 1;
        a.x -= nx * over * ma / m; a.y -= ny * over * ma / m; b.x += nx * over * mb / m; b.y += ny * over * mb / m;
        const closing = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny;
        if (closing < 0) { const k = closing < -140 ? 1.25 : 1; a.vx += closing * nx * k * ma / m; a.vy += closing * ny * k * ma / m; b.vx -= closing * nx * k * mb / m; b.vy -= closing * ny * k * mb / m; }
      }
      for (const b of live) {
        const left = b.side === 1 ? wall + 2 : 0, right = b.side === -1 ? wall - 2 : WIDTH;
        if (b.x < left + b.r) { b.x = left + b.r; b.vx = Math.abs(b.vx) * .4; }
        if (b.x > right - b.r) { b.x = right - b.r; b.vx = -Math.abs(b.vx) * .4; }
        if (b.y > HEIGHT - b.r) { b.y = HEIGHT - b.r; b.vy = b.vy > 160 ? -b.vy * .32 : 0; b.vx *= .97; }
      }
    }
  };
  const pop = b => {
    b.dead = true;
    for (let i = 0; i < 9; i++) { const a = rand() * TAU, v = 80 + rand() * 180; sparks.push({ x: b.x + Math.cos(a) * b.r * .6, y: b.y + Math.sin(a) * b.r * .6, vx: Math.cos(a) * v, vy: Math.sin(a) * v, r: 3 + rand() * 5, age: 0, color: b.color }); }
  };
  const drawTyping = now => { // someone starts to type, then the message lands
    const t = (now - typing.at) / 1000, grow = t < 0 ? 0 : 1 - (1 - clamp(t / .4)) ** 3, landed = t > 1.9, w = landed ? 238 : 96;
    if (!grow) return;
    x.save();
    if (typing.mine) { x.translate(WIDTH, 0); x.scale(-1, 1); }
    x.translate(28, 498); x.scale(grow, grow); x.translate(0, -62);
    x.fillStyle = typing.mine ? BLUE : '#d3d9e8'; x.beginPath(); x.roundRect(0, 0, w, 62, 31); x.fill(); x.beginPath(); x.arc(4, 60, 8, 0, TAU); x.fill();
    x.fillStyle = typing.mine ? '#ffffff' : '#5b6b8c';
    if (landed) { x.fillRect(26, 20, 180, 7); x.fillRect(26, 36, 118, 7); }
    else for (let i = 0; i < 3; i++) { x.beginPath(); x.arc(28 + i * 20, 31 - Math.max(0, Math.sin(now / 160 - i * .9)) * 7, 6.5, 0, TAU); x.fill(); }
    x.restore();
  };

  const settle = () => { // straight to the end, for still images and reduced motion
    for (const q of queue) bodies.push(Object.assign(q.b, { y: -q.b.r - rand() * 500 }));
    queue = []; bodies = bodies.filter(b => !b.gone);
    if (popAt) { bodies = bodies.filter(b => !b.doomed || rand() < .3); popAt = 0; }
    sparks = []; if (typing) typing.at = -1e6;
    for (let i = 0; i < 700; i++) step(1 / 120);
  };
  return {
    canvas, size,
    has: kind => kind in starts,
    show(page) {
      active = true;
      for (const b of bodies) { b.gone = true; b.vy = -260 - rand() * 200; } // the floor drops out
      queue = []; wall = 0; held = null; popAt = 0; typing = null;
      starts[page.kind](page);
      if (calm.matches) { bodies = []; settle(); }
    },
    hide() { active = false; bodies = []; queue = []; sparks = []; typing = null; held = null; popAt = 0; wall = 0; },
    // Only skips ahead while bubbles are still arriving, so a pile you've rearranged stays put.
    settle() { if (queue.length || typing || popAt) settle(); },
    biggest() { return bodies.filter(b => !b.gone && !b.doomed).sort((a, b) => b.r - a.r)[0]; },
    grab(at) { const b = bodies.find(b => !b.gone && Math.hypot(b.x - at[0], b.y - at[1]) < b.r); held = b ? { b, x: at[0], y: at[1] } : null; return !!b; },
    drag(at) { if (held) { held.x = at[0]; held.y = at[1]; } },
    drop() { if (held) { held.b.vx = clamp(held.b.vx, -1400, 1400); held.b.vy = clamp(held.b.vy, -1400, 1400); held = null; } },
    frame(now, dt) {
      if (!active) { if (drawn) x.clearRect(0, 0, WIDTH, HEIGHT); drawn = false; return; }
      drawn = true;
      while (queue.length && queue[0].at < now) bodies.push(queue.shift().b);
      if (dt) { step(dt / 2); step(dt / 2); }
      bodies = bodies.filter(b => !b.dead && b.y < 1100);
      if (popAt && now > popAt) { const b = bodies.find(b => b.doomed && !b.gone); if (b) { pop(b); popAt = now + 105; } else if (!queue.length) popAt = 0; }
      if (held && dt) { const b = held.b; b.vx = (held.x - b.x) / Math.max(dt, .008) * .5; b.vy = (held.y - b.y) / Math.max(dt, .008) * .5; b.x = held.x; b.y = held.y; }
      x.clearRect(0, 0, WIDTH, HEIGHT);
      if (wall) { x.fillStyle = theme.ink; x.beginPath(); x.roundRect(wall - 2, 190, 4, 470, 2); x.fill(); }
      bodies.forEach(draw);
      sparks = sparks.filter(s => (s.age += dt) < .5);
      for (const s of sparks) { s.x += s.vx * dt; s.y += s.vy * dt; x.fillStyle = s.color; x.beginPath(); x.arc(s.x, s.y, s.r * (1 - s.age * 2), 0, TAU); x.fill(); }
      if (typing) drawTyping(now);
    },
  };
})();
