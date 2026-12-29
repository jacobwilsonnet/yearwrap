// The dots: every one stands for the same number of messages, and all of them
// play every dot page. Changing page only changes where each dot is heading.
const Dots = (() => {
  const { canvas, context: x, size } = surface('dots');
  const rand = random(11), LIMIT = 2200;
  const total = sum(story.cast.map(row => row.total));
  let per = 1;
  for (const step of [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000]) { per = step; if (total / step <= LIMIT) break; }

  const dots = [];
  split(Math.round(total / per), story.cast.map(row => row.total)).forEach((count, who) => {
    const hours = [];
    split(count, story.cast[who].hours).forEach((n, hour) => { for (let i = 0; i < n; i++) hours.push(hour); });
    shuffle(hours, rand);
    let k = 0;
    split(count, story.cast[who].months).forEach((n, month) => {
      for (let i = 0; i < n; i++, k++) dots.push({ who, month, hour: hours[k], k, color: COLORS[who], x: 180, y: 320, r: 0, dx: 0, dy: 0, wait: rand(), bend: rand() - .5, seed: rand() * TAU });
    });
  });
  const N = dots.length, order = shuffle(dots.map((_, i) => i), rand);

  // Spreads the dots evenly over whatever paint() draws.
  const trace = (paint, colored) => {
    const sheet = document.createElement('canvas'); sheet.width = WIDTH; sheet.height = HEIGHT;
    const g = sheet.getContext('2d', { willReadFrequently: true });
    paint(g);
    const pixels = g.getImageData(0, 0, WIDTH, HEIGHT).data;
    let points = [], step = 9;
    for (; step > 1.6; step -= .05) {
      points = [];
      for (let y = 0, row = 0; y < HEIGHT; y += step * .87, row++) for (let q = row % 2 ? step / 2 : 0; q < WIDTH; q += step) {
        const at = 4 * (Math.floor(y) * WIDTH + Math.floor(q));
        if (pixels[at + 3] > 130) points.push([q, y, `rgb(${pixels[at]},${pixels[at + 1]},${pixels[at + 2]})`]);
      }
      if (points.length >= N) break;
    }
    if (!points.length) points = [[180, 320, theme.light]];
    order.forEach((d, i) => { const p = points[Math.floor(i * points.length / N)]; dots[d].to = [p[0], p[1], step * .43, colored ? p[2] : null]; });
  };

  const ORBIT = { x: 180, y: 352, turn: 9000 };
  let planets = [];
  const planetAt = (planet, now) => { const a = planet.start + now / ORBIT.turn; return [ORBIT.x + Math.cos(a) * planet.r, ORBIT.y + Math.sin(a) * planet.r * 1.1]; };

  const places = {
    // Two piles, sent and received
    total(page) {
      const mine = new Set(order.slice(0, Math.round(page.sent / page.total * N))), columns = 22;
      const s = Math.min(6, 316 / Math.ceil(Math.max(mine.size, N - mine.size) / columns)), filled = [0, 0];
      dots.forEach((d, i) => { const pile = mine.has(i) ? 0 : 1, k = filled[pile]++; d.to = [31 + pile * 168 + (k % columns) * 6, 536 - Math.floor(k / columns) * s, Math.min(2.5, s * .43)]; });
    },
    // Around the year, one ray for each day
    days(page) {
      const start = Date.UTC(story.year, 0, 1), length = Math.round((Date.UTC(story.year + 1, 0, 1) - start) / 864e5);
      const daily = Array(12).fill(0).map(() => []);
      for (let i = 0; i < length; i++) { const iso = new Date(start + i * 864e5).toISOString().slice(0, 10); daily[+iso.slice(5, 7) - 1].push([i, page.daily[iso] || 0]); }
      const byMonth = daily.map(() => []);
      order.forEach(i => byMonth[dots[i].month].push(dots[i]));
      const placed = [];
      byMonth.forEach((list, m) => { let at = 0; split(list.length, daily[m].map(d => d[1])).forEach((n, k) => { for (let i = 0; i < n; i++) placed.push([list[at++], daily[m][k][0], i]); }); });
      const tallest = Math.max(1, ...placed.map(p => p[2])), gap = Math.min(4.2, 110 / tallest);
      dots.forEach(d => { d.to = [180, 318, 0]; });
      for (const [d, day, level] of placed) { const a = (day + .5) / length * TAU - Math.PI / 2, r = 62 + level * gap; d.to = [180 + Math.cos(a) * r, 318 + Math.sin(a) * r, Math.min(1.9, Math.max(1.2, gap * .46))]; }
    },
    // A column for each month
    chapters() {
      const filled = Array(12).fill(0), count = Array(12).fill(0);
      dots.forEach(d => count[d.month]++);
      const s = Math.min(5.6, 310 / Math.ceil(Math.max(...count) / 4));
      dots.forEach(d => { const k = filled[d.month]++; d.to = [31 + d.month * 25.6 + (k % 4) * 5.7, 466 - Math.floor(k / 4) * s, Math.min(2.4, s * .43)]; });
    },
    // Around the clock
    times() {
      const filled = Array(24).fill(0), count = Array(24).fill(0);
      dots.forEach(d => count[d.hour]++);
      const gap = Math.min(3.8, 112 / Math.ceil(Math.max(...count) / 5));
      dots.forEach(d => { const k = filled[d.hour]++, a = (d.hour + .12 + (k % 5) * .19) / 24 * TAU - Math.PI / 2, r = 54 + Math.floor(k / 5) * gap; d.to = [180 + Math.cos(a) * r, 288 + Math.sin(a) * r, Math.min(1.9, Math.max(1.2, gap * .5))]; });
    },
    // People circle you. Groups and everyone else drift outside.
    orbit(page) {
      const ranked = [...page.people].sort((a, b) => a.reply - b.reply);
      planets = page.people.map((person, i) => ({ ...person, start: i * TAU / page.people.length, r: 74 + ranked.indexOf(person) * 18 }));
      const biggest = Math.max(...planets.map(p => story.cast[p.color].total / per), 1), spread = Math.min(1.6, 29 / Math.sqrt(biggest));
      planets.forEach(p => { p.spread = spread; p.size = Math.sqrt(story.cast[p.color].total / per) * spread; });
    },
    emoji(page) {
      trace(g => { g.font = '236px "Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = theme.light; g.fillText(page.emoji, 180, 316); }, true);
    },
  };

  let page = null, began = 0, gathering = 0, pointer = null, drawn = false;
  const goal = (d, now) => {
    if (gathering) return [180 + d.bend * 30, 320 + Math.sin(d.seed) * 15, 1.5];
    if (page.kind !== 'orbit') return d.to;
    const planet = planets.find(p => p.color === d.who);
    if (planet) { const c = planetAt(planet, now), a = d.k * 2.39996, r = Math.sqrt(d.k) * planet.spread; return [c[0] + Math.cos(a) * r, c[1] + Math.sin(a) * r, planet.spread * .9]; }
    const a = d.seed + d.k * .01 + now / 30000, r = 204 + d.bend * 34; return [ORBIT.x + Math.cos(a) * r, ORBIT.y + Math.sin(a) * r, 1.2];
  };
  const depart = () => { dots.forEach(d => { d.fx = d.x; d.fy = d.y; d.fr = d.r; }); began = performance.now(); };

  return {
    per, count: N, canvas, size,
    planets: () => planets, planetAt,
    has: kind => kind in places && N > 0,
    show(next, fromMiddle) {
      if (fromMiddle || !page) dots.forEach(d => { d.x = 180 + d.bend * 30; d.y = 320 + Math.sin(d.seed) * 15; d.r = 0; });
      page = next; gathering = 0; places[page.kind](page);
      dots.forEach(d => { d.next = (page.kind !== 'orbit' && d.to[3]) || COLORS[d.who]; });
      depart();
    },
    gather() { gathering = 1; depart(); },
    hide() { page = null; gathering = 0; },
    settle() { began = -1e6; },
    point(at) { pointer = at; },
    frame(now) {
      if (!page) { if (drawn) x.clearRect(0, 0, WIDTH, HEIGHT); drawn = false; return; }
      drawn = true;
      if (calm.matches) { now = 0; began = -1e6; }
      x.clearRect(0, 0, WIDTH, HEIGHT);
      if (page.kind === 'orbit' && !gathering) {
        x.strokeStyle = theme.light; x.globalAlpha = .22; x.lineWidth = 1;
        for (const p of planets) { x.beginPath(); x.ellipse(ORBIT.x, ORBIT.y, p.r, p.r * 1.1, 0, 0, TAU); x.stroke(); }
        x.globalAlpha = 1;
      }
      const t = (now - began) / 1000 * (gathering ? 2.2 : 1), paths = new Map();
      for (const d of dots) {
        const g = goal(d, now), e = ease(clamp((t - d.wait * .75) / 1.05));
        const dx = g[0] - d.fx, dy = g[1] - d.fy, length = Math.hypot(dx, dy) || 1, swerve = Math.sin(e * Math.PI) * d.bend * 190;
        d.x = d.fx + dx * e - dy / length * swerve; d.y = d.fy + dy * e + dx / length * swerve; d.r = d.fr + (g[2] - d.fr) * e;
        if (e > .5) d.color = d.next;
        if (pointer) { const ax = d.x - pointer[0], ay = d.y - pointer[1], q = Math.hypot(ax, ay); if (q < 46) { const push = (46 - q) / (q || 1) * .55; d.dx += (ax * push - d.dx) * .3; d.dy += (ay * push - d.dy) * .3; } }
        d.dx *= .9; d.dy *= .9;
        if (d.r < .05) continue;
        const X = d.x + d.dx, Y = d.y + d.dy + (calm.matches ? 0 : Math.sin(now / 700 + d.seed) * .4);
        if (!paths.has(d.color)) paths.set(d.color, new Path2D());
        const path = paths.get(d.color); path.moveTo(X + d.r, Y); path.arc(X, Y, d.r, 0, TAU);
      }
      for (const [color, path] of paths) { x.fillStyle = color; x.fill(path); }
    },
  };
})();
