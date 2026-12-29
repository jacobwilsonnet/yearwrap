// How each kind of page looks and moves. A scene is a function of the page's
// data and a color field, and returns:
//   html     what's on the page, already in its final state
//   surface  Dots or Bubbles, if the page draws on one of those
//   enter    starts one-off animations with move()
//   frame    draws the page t seconds after it appeared; a large t is the end
//   cut      how to leave this page (see cuts.js), with focus as its center
//   hold     seconds to stay when playing by itself
const running = [];
const move = (el, frames, options) => {
  if (calm.matches) return;
  running.push(el.animate(frames, { fill: 'backwards', easing: 'cubic-bezier(.2,.9,.25,1)', duration: 600, ...options }));
};
const SPRING = 'cubic-bezier(.3,1.6,.5,1)';
const svg = inside => `<svg viewBox="0 0 360 640" width="360" height="640" xmlns="http://www.w3.org/2000/svg">${inside}</svg>`;
const table = rows => `<dl>${rows.map(([a, b, color]) => `<div><dt>${color == null ? '' : `<i class="swatch" style="background:${COLORS[color]}"></i>`}${esc(a)}</dt><dd>${esc(b)}</dd></div>`).join('')}</dl>`;
const title = text => `<p class="title">${esc(text)}</p>`;
const foot = inside => `<div class="stack" style="bottom:28px">${inside}</div>`;
const para = (text, kind = '') => text ? `<p class="${kind}">${esc(text)}</p>` : '';
const huge = (text, top, most, width = 306) => `<p class="huge" style="top:${top}px;font-size:${fit(text, width, most)}px">${esc(text)}</p>`;
const counter = (value, top, most) => `<p class="huge" style="top:${top}px;font-size:${fit(fmt(value), 306, most)}px" data-count="${value}">${fmt(value)}</p>`;
const label = (text, x, y, more = '') => `<p class="label" style="left:${x}px;top:${y}px;${more}">${esc(text)}</p>`;
const set = (el, value) => { if (el.textContent !== value) el.textContent = value; };
const pieces = (el, selector, frames, options) => el.querySelectorAll(selector).forEach((piece, i) => move(piece, frames(i), options(i)));
const NIGHT = { bg: theme.night, ink: theme.light, pop: theme.people[1], soft: theme.night };
const PAPER = { bg: theme.paper, ink: theme.ink, pop: theme.ink, soft: theme.paper };
const INITIALS = 'JFMAMJJASOND';
const perDot = () => Dots.per === 1 ? 'Each dot is one message.' : `Each dot is ${fmt(Dots.per)} messages.`;

const scenes = {
  cover(page, c, next) {
    const digits = String(story.year), at = [[12, 86], null, [12, 322], [186, 322]];
    return {
      cut: 'zoom', focus: [262, 196, 40], hold: 3.5,
      html: at.map((p, i) => p ? `<p class="digit" style="left:${p[0]}px;top:${p[1]}px">${digits[i]}</p>` : '').join('')
        + svg(`<circle cx="262" cy="196" r="88" fill="${c.ink}"/><circle class="hole" cx="262" cy="196" r="40" fill="${next}"/>`)
        + `<p class="foot strong">${esc(page.line)}</p>`,
      enter(el) {
        pieces(el, '.digit', i => [{ translate: `${i % 2 ? 0 : -260}px ${i ? 400 : -300}px`, rotate: '-40deg' }, { translate: '0 0', rotate: '0deg' }], i => ({ duration: 800, delay: i * 110, easing: SPRING }));
        const ring = el.querySelector('svg'); ring.style.transformOrigin = '262px 196px';
        move(ring, [{ scale: 0 }, { scale: 1 }], { duration: 900, delay: 260, easing: SPRING });
      },
    };
  },
  total: page => ({
    surface: Dots, hold: 6,
    html: `<p class="small">Messages this year</p>${counter(page.total, 68, 96)}<div class="stack" style="top:158px">${para(page.line)}</div>
      <p style="top:550px;right:auto;font-weight:700">Sent<br>${fmt(page.sent)}</p><p style="top:550px;left:196px;right:auto;font-weight:700">Received<br>${fmt(page.received)}</p>
      <p style="bottom:14px;font-size:14px">${perDot()}</p>`,
  }),
  days: page => ({
    surface: Dots, hold: 6.5,
    html: title('Every day of your year') + ['Jan', 'Apr', 'Jul', 'Oct'].map((m, i) => label(m, 180 + Math.sin(i * TAU / 4) * 44, 318 - Math.cos(i * TAU / 4) * 44)).join('') + foot(para(page.line) + para(page.more)),
  }),
  chapters: page => ({
    surface: Dots, hold: 7.5,
    html: title(page.title) + [...INITIALS].map((m, i) => label(m, 39.5 + i * 25.6, 484)).join('') + foot(table(page.rows.map(r => [r.who, r.span, r.color]))),
  }),
  times: page => ({
    surface: Dots, hold: 7.5,
    html: title('The cast of your day') + [['12 am', 0], ['6 am', 1], ['noon', 2], ['6 pm', 3]].map(([t, i]) => label(t, 180 + Math.sin(i * TAU / 4) * 29, 288 - Math.cos(i * TAU / 4) * 37, 'font-size:13px')).join('')
      + foot(table(page.rows.map(r => [r.when, r.who, r.color]))),
  }),
  orbit: page => ({
    surface: Dots, hold: 8,
    html: title('Your orbit') + svg(`<circle cx="180" cy="352" r="25" fill="${theme.light}"/>`) + label('You', 180, 352, `color:${theme.night}`)
      + page.people.map(p => `<p class="label planet" style="left:180px;top:352px">${esc(p.name)}<br><span style="font-weight:500">${esc(p.label)}</span></p>`).join('')
      + '<p class="foot">Closer in means faster replies.</p>',
    enter(el) { el.querySelectorAll('.planet').forEach(p => move(p, [{ opacity: 0 }, { opacity: 1 }], { delay: 1500 })); },
    frame(el, t, now) {
      const planets = Dots.planets();
      if (calm.matches) now = 0;
      el.querySelectorAll('.planet').forEach((tag, i) => {
        const p = planets[i]; if (!p) return;
        const [x, y] = Dots.planetAt(p, now), away = y < 352 ? -1 : 1;
        tag.side = tag.side === undefined || t > 1e5 ? away : tag.side + (away - tag.side) * .12;
        tag.style.left = clamp(x, 48, 312) + 'px'; tag.style.top = y + tag.side * (p.size + 23) + 'px';
      });
    },
  }),
  race(page) {
    const steps = page.months.length - 1, top = Math.max(...page.running.map(r => r[steps])), LANES = 176;
    return {
      night: true, cut: 'bar', focus: [0, LANES + 24, 250], pop: COLORS[0], hold: 2.5 + steps * .55,
      html: `<p class="small">The race for number one</p><p class="huge month" style="top:72px;font-size:88px">${page.months[steps]}</p>`
        + page.names.map((n, i) => `<div class="lane"><span>${esc(n)}</span><i style="background:${COLORS[i]}"></i><em></em></div>`).join('') + '<p class="foot strong lead"></p>',
      frame(el, t) {
        const m = clamp((t - .5) / .5, 0, steps), a = Math.floor(m), f = m - a, lanes = [...el.querySelectorAll('.lane')];
        const now = page.running.map(r => r[a] + ((r[a + 1] ?? r[a]) - r[a]) * f);
        const order = now.map((_, i) => i).sort((p, q) => now[q] - now[p] || p - q);
        lanes.forEach((lane, i) => {
          const goal = order.indexOf(i);
          lane.at = lane.at === undefined || t < .1 || t > 1e5 ? goal : lane.at + (goal - lane.at) * .14;
          const wide = 250 * now[i] / Math.max(top * .3, ...now);
          lane.style.top = LANES + lane.at * 70 + 'px'; lane.children[1].style.width = wide + 'px'; lane.children[2].style.left = Math.max(28, wide + 9) + 'px';
          set(lane.children[2], fmt(now[i]));
        });
        set(el.querySelector('.month'), page.months[Math.round(m)]);
        set(el.querySelector('.lead'), m >= steps ? page.line : `${page.names[order[0]]} in front`);
      },
    };
  },
  bubbles: page => ({ surface: Bubbles, hold: 7, html: title(page.title) + `<p style="top:${page.title.length > 21 ? 98 : 68}px">${esc(page.line)}</p>` }),
  colors: page => ({
    surface: Bubbles, hold: 6.5,
    html: title('Blue or green') + [[page.blue, 'iMessage', 28], [page.green, 'SMS and RCS', 200]].map(([n, name, x]) =>
      `<p class="huge" style="left:${x - 2}px;top:86px;font-size:${fit(fmt(n), 136, 50)}px">${fmt(n)}</p><p style="left:${x}px;right:auto;top:140px;font-weight:700">${name}</p>`).join(''),
  }),
  unsent: page => ({ surface: Bubbles, hold: 7, html: title('Second thoughts') + `<p style="top:68px">${esc(page.line)}</p>` }),
  comeback(page) {
    const s = Math.min(26, Math.sqrt(304 * 170 / page.days)), columns = Math.floor(304 / s);
    return {
      surface: Bubbles, hold: 7,
      html: `<p class="strong" style="top:30px">${esc(page.line)}</p>${huge(fmt(page.days) + ' days', 88, 100)}`
        + svg(Array.from({ length: page.days }, (_, i) => `<circle cx="${28 + s * (i % columns + .5)}" cy="${212 + s * (Math.floor(i / columns) + .5)}" r="${s * .32}" fill="${theme.ink}" opacity=".45"/>`).join(''))
        + `<p class="foot">${esc(page.end)}</p>`,
      frame(el, t) {
        const shown = Math.round(page.days * easeOut(clamp(t / 1.5)));
        set(el.querySelector('.huge'), fmt(shown) + ' days');
        el.querySelectorAll('circle').forEach((dot, i) => { const on = i < shown ? '' : 'none'; if (dot.style.display !== on) dot.style.display = on; });
      },
    };
  },
  typing(page, c) {
    const arc = part => { const a = part * TAU; return `M180 239A75 75 0 ${part > .5 ? 1 : 0} 1 ${180 + 75 * Math.sin(a)} ${314 - 75 * Math.cos(a)}`; };
    return {
      cut: 'hand', focus: [180, 314], hold: 6,
      html: title('You spent this long typing') + svg(`<circle cx="180" cy="314" r="150" fill="${c.soft}"/><path class="sweep" fill="none" stroke="${c.pop}" stroke-width="150"/><g class="hand"><rect x="173" y="176" width="14" height="150" rx="7" fill="${c.ink}"/></g><circle cx="180" cy="314" r="17" fill="${c.ink}"/>`)
        + `<p class="huge" style="bottom:90px;font-size:88px">${fmt(page.value)} ${page.unit}</p><p class="foot">${esc(page.line)}</p>`,
      frame(el, t) {
        const e = ease(clamp((t - .2) / 2.4)), laps = page.laps * e;
        el.querySelector('.sweep').setAttribute('d', laps > 0 ? arc(Math.min(laps, .9999)) : '');
        el.querySelector('.hand').setAttribute('transform', `rotate(${laps * 360 % 360} 180 314)`);
        set(el.querySelector('.huge'), `${fmt(page.value * e)} ${page.unit}`);
      },
    };
  },
  double(page, c) {
    const count = Math.min(14, page.run), tall = Math.min(43, 328 / count), rand = random(3);
    return {
      cut: 'slam', hold: 6,
      html: `<p class="small">Double texts</p>${counter(page.count, 66, 104)}<div class="stack" style="top:166px">${para(page.line)}${para(page.note, 'fine')}</div>`
        + Array.from({ length: count }, (_, i) => `<i class="slab" style="bottom:${28 + (count - 1 - i) * tall}px;height:${tall - 5}px;width:${Math.round(80 + rand() * 210)}px;border-radius:${Math.min(19, tall / 2 - 2)}px;background:${i === count - 1 ? c.ink : c.pop}"></i>`).join(''),
      enter(el) {
        pieces(el, '.slab', () => [{ translate: '0 -700px' }, { translate: '0 0', offset: .7 }, { translate: '0 -9px', offset: .84 }, { translate: '0 0' }],
          i => ({ duration: 520, delay: 450 + (count - 1 - i) * Math.min(150, 1400 / count), easing: 'ease-in' }));
      },
    };
  },
  laughs(page) {
    const most = page.kinds[0][1], rows = page.kinds.map(([word, n]) => ({ word, n, size: fit(word, 270, 24 + 92 * Math.sqrt(n / most)) }));
    const shrink = Math.min(1, (448 - rows.length * 42) / sum(rows.map(r => r.size * .86)));
    let top = 88;
    return {
      cut: 'hinge', focus: [18, 18], hold: 5.5,
      html: title('How you laughed') + rows.map((r, i) => {
        const size = r.size * shrink, free = Math.max(0, 296 - r.word.length * size * .6), html = `<div class="laugh" data-tilt="${[-4, 4, -2, 6, -5][i]}" style="font-size:${size}px;left:${28 + (i % 2 ? free : free * .1)}px;top:${top}px;rotate:${[-4, 4, -2, 6, -5][i]}deg">${esc(r.word)}<small>${fmt(r.n)}</small></div>`;
        top += size * .86 + 42; return html;
      }).join('') + `<p class="foot strong">${esc(page.line)}</p>`,
      enter(el) {
        pieces(el, '.laugh', () => [{ scale: 0 }, { scale: 1 }], i => ({ duration: 560, delay: i * 140, easing: SPRING }));
        pieces(el, '.laugh', () => [{ translate: '0 0' }, { translate: '-3px 5px' }, { translate: '3px -5px' }, { translate: '0 0' }], i => ({ duration: 190 + i * 35, delay: 700 + i * 140, iterations: 9, easing: 'ease-in-out', fill: 'none' }));
      },
    };
  },
  phrases(page, c) {
    const all = sum(page.rows.map(r => r.count)), paint = [[c.bg, c.ink], [c.soft, c.ink], [c.ink, c.bg]];
    let top = 0;
    return {
      hold: 5.5,
      html: page.rows.map((r, i) => {
        const height = 140 + (i ? 0 : 40) + 180 * r.count / all, size = Math.min(fit(r.word, 200, 72), height * .42);
        const html = `<div class="band" style="top:${top}px;height:${height + 1}px;background:${paint[i][0]};color:${paint[i][1]}"><b style="font-size:${size}px">${esc(r.word)}</b><em style="font-size:${fit(fmt(r.count), 84, 40)}px">${fmt(r.count)}</em><small>${esc(r.to)}</small></div>`;
        top += height; return html;
      }).join('') + title('Love, sorry and thanks'),
      enter(el) { pieces(el, '.band', i => [{ translate: `${i % 2 ? 380 : -380}px 0` }, { translate: '0 0' }], i => ({ duration: 750, delay: i * 130 })); },
    };
  },
  media(page, c) {
    const rand = random(8), low = page.sites.length ? 0 : 60, cards = Array.from({ length: Math.min(9, page.value) }, (_, i) => [75 + (i * 97) % 215, 268 + low + (i % 3) * 34 + rand() * 20, (rand() - .5) * 44]);
    return {
      hold: 6,
      html: `<p class="small">You shared</p>${counter(page.value, 66, 104)}<p class="strong" style="top:162px">${esc(page.unit)}</p>`
        + svg(cards.map(([x, y, a], i) => `<g transform="translate(${x} ${y}) rotate(${a.toFixed(1)})"><g class="card"><rect x="-52" y="-44" width="104" height="88" rx="12" fill="${c.ink}"/><rect x="-46" y="-38" width="92" height="76" rx="7" fill="${i % 2 ? c.soft : c.pop}"/><circle cx="22" cy="-16" r="10" fill="${i % 2 ? c.pop : c.soft}"/><path d="M-46 24L-16 -6L10 18L24 6L46 26V31a7 7 0 0 1-7 7H-39a7 7 0 0 1-7-7Z" fill="${c.ink}"/></g></g>`).join(''))
        + foot(para(page.line) + (page.sites.length ? table(page.sites.map(([s, n]) => [s, fmt(n)])) : '')),
      enter(el) { pieces(el, '.card', i => [{ transform: `translate(${i % 2 ? 420 : -420}px, -300px) rotate(${i % 2 ? 200 : -200}deg)` }, { transform: 'none' }], i => ({ duration: 700, delay: 250 + i * 110 })); },
    };
  },
  emoji: page => ({
    surface: Dots, hold: 6,
    html: title('Your emoji') + foot(para(page.line, 'strong') + para(page.rest.join(''), 'rest') + para(page.more)),
  }),
  streak(page, c) {
    const s = Math.min(36, Math.sqrt(304 * 200 / page.days)), columns = Math.floor(304 / s), at = i => { const row = Math.floor(i / columns), k = i % columns; return [28 + s * ((row % 2 ? columns - 1 - k : k) + .5), 284 + s * (row + .5)]; };
    const spots = Array.from({ length: page.days }, (_, i) => at(i)), path = 'M' + spots.map(p => p.map(n => n.toFixed(1)).join(' ')).join('L');
    return {
      hold: 6,
      html: `<p class="small">Longest streak</p>${counter(page.days, 62, 128)}<div class="stack" style="top:182px">${para(page.who, 'strong')}${para(page.span)}</div>`
        + svg(`<path class="snake" d="${path}" fill="none" stroke="${c.pop}" stroke-width="${s * .66}" stroke-linecap="round" stroke-linejoin="round"/>${spots.map(p => `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="${s * .13}" fill="${c.bg}"/>`).join('')}`)
        + `<p class="foot">${esc(page.line)}</p>`,
      frame(el, t) {
        const snake = el.querySelector('.snake'), length = s * (page.days - 1), e = easeOut(clamp((t - .2) / 2.2));
        snake.setAttribute('stroke-dasharray', `${length * e} ${length + s * 2}`);
      },
    };
  },
  calls(page, c) {
    const rand = random(6), bars = Array.from({ length: 21 }, (_, i) => ({ x: 28 + i * 14.6, tall: 22 + 110 * Math.sin((i + .5) / 21 * Math.PI) * (.45 + rand() * .55), beat: rand() * TAU }));
    return {
      hold: 6.5,
      html: counter(page.value, 32, 128) + `<div class="stack" style="top:146px">${para(page.unit, 'strong')}${para(page.line)}</div>`
        + svg(bars.map(() => `<rect class="bar" width="9" rx="4.5" fill="${c.pop}"/>`).join('')) + foot(para(page.note) + table(page.rows)),
      frame(el, t) {
        const live = t > 1e5 || calm.matches ? 0 : 1, grow = easeOut(clamp(t / .9));
        el.querySelectorAll('.bar').forEach((bar, i) => { const b = bars[i], h = Math.max(9, b.tall * grow * (1 - live * .35 * (1 + Math.sin(t * 5 + b.beat)) / 2)); bar.setAttribute('x', b.x); bar.setAttribute('y', 330 - h / 2); bar.setAttribute('height', h); });
      },
    };
  },
  when(page, c) {
    const most = Math.max(...page.grid.flat()), x = day => 86 + day * 39, y = hour => 124 + hour * 17.2;
    return {
      cut: 'zoom', focus: [x(page.day), y(page.hour), 8.2], hold: 5.5,
      html: title('When you call') + [...'MTWTFSS'].map((d, i) => label(d, x(i), 98)).join('') + [[0, '12 am'], [6, '6 am'], [12, 'noon'], [18, '6 pm']].map(([h, t]) => label(t, 42, y(h), 'font-size:14px')).join('')
        + svg(page.grid.map((row, d) => row.map((n, h) => { const best = d === page.day && h === page.hour; return `<circle class="${best ? 'hole' : 'cell'}" cx="${x(d)}" cy="${y(h).toFixed(1)}" r="${(n ? 2.4 + 5.8 * Math.sqrt(n / most) : 1.3).toFixed(1)}" fill="${n ? c.pop : c.ink}"/>${best ? `<circle cx="${x(d)}" cy="${y(h).toFixed(1)}" r="12" fill="none" stroke="${c.ink}" stroke-width="2.5"/>` : ''}`; }).join('')).join(''))
        + `<p class="foot strong">${esc(page.line)}</p>`,
      enter(el) { pieces(el, 'circle', () => [{ opacity: 0 }, { opacity: 1 }], i => ({ duration: 250, delay: 150 + (i % 24) * 30 + Math.floor(i / 24) * 50 })); },
    };
  },
  tag(page, c) {
    const LEFT = 76, RIGHT = 284, FLOOR = 440;
    return {
      hold: 3 + page.calls * .42,
      html: `<p class="small">Phone tag</p><p class="huge" style="top:62px;font-size:150px">${page.calls}</p><p style="top:200px" class="strong">${esc(page.line)}</p>`
        + svg(`<path d="M${LEFT} ${FLOOR}Q180 ${FLOOR - 220} ${RIGHT} ${FLOOR}" fill="none" stroke="${c.soft}" stroke-width="7" stroke-dasharray="1 15" stroke-linecap="round"/>${[LEFT, RIGHT].map(x => `<g class="phone"><rect x="${x - 34}" y="${FLOOR}" width="68" height="112" rx="16" fill="${c.ink}"/><rect x="${x - 27}" y="${FLOOR + 8}" width="54" height="96" rx="9" fill="${c.soft}"/></g>`).join('')}<circle class="ball" r="17" cx="${RIGHT}" cy="${FLOOR - 17}" fill="${c.pop}"/>`)
        + label('You', LEFT, 578) + label(page.name, RIGHT, 578),
      frame(el, t) {
        const hop = clamp((t - .5) / .42, 0, page.calls - 1), n = Math.floor(hop), f = hop - n, going = n % 2 ? 1 - f : f, ball = el.querySelector('.ball');
        ball.setAttribute('cx', LEFT + (RIGHT - LEFT) * going); ball.setAttribute('cy', FLOOR - 17 - Math.sin(f * Math.PI) * 105);
        set(el.querySelector('.huge'), String(n + 1));
      },
    };
  },
  reach(page, c) {
    const gap = Math.min(100, 414 / page.rows.length), y = i => 150 + i * gap;
    return {
      hold: 6.5,
      html: title('Texters and callers') + '<p style="top:80px;right:auto;font-weight:700">Texts</p><p style="top:80px;left:auto;font-weight:700">Calls</p>'
        + svg(page.rows.map((r, i) => `<rect x="28" y="${y(i) + 22}" width="304" height="8" rx="4" fill="${c.soft}"/><circle class="bead" cx="${42 + 276 * r.at}" cy="${y(i) + 26}" r="14" fill="${c.pop}"/>`).join(''))
        + page.rows.map((r, i) => `<p style="top:${y(i) - 17}px;font-weight:700">${esc(r.name)}</p>`).join('') + '<p class="foot">Their share of your texts against their share of your call time.</p>',
      frame(el, t) { el.querySelectorAll('.bead').forEach((bead, i) => bead.setAttribute('cx', 180 + (page.rows[i].at - .5) * 276 * ease(clamp((t - .3 - i * .1) / 1)))); },
    };
  },
  years(page, c) {
    const most = Math.max(...page.years.map(y => y[1])), wide = 304 / page.years.length, last = page.years.length - 1;
    return {
      hold: 5,
      html: title('Year by year') + svg(page.years.map((_, i) => `<rect class="bar" x="${28 + i * wide + 5}" width="${wide - 10}" rx="10" fill="${i === last ? c.pop : c.ink}"/>`).join(''))
        + page.years.map(([year, n], i) => { const x = 28 + (i + .5) * wide; return label(fmt(n), x, 528 - 390 * n / most, 'font-size:16px') + label(year, x, 558, 'font-size:18px'); }).join('') + `<p class="foot">Messages sent and received${page.so_far ? ', so far' : ''}.</p>`,
      frame(el, t) { el.querySelectorAll('.bar').forEach((bar, i) => { const h = Math.max(6, 390 * page.years[i][1] / most * easeOut(clamp((t - .1 - i * .12) / .9))); bar.setAttribute('y', 540 - h); bar.setAttribute('height', h); }); },
      enter(el) { pieces(el, '.label', () => [{ opacity: 0 }, { opacity: 1 }], i => ({ delay: 700 + i * 60 })); },
    };
  },
  type(page, c) {
    const ray = i => { const a = i * TAU / 16, p = (r, b) => `${(180 + Math.sin(b) * r).toFixed(1)} ${(236 + -Math.cos(b) * r).toFixed(1)}`; return `M180 236L${p(150, a - .1)}L${p(150, a + .1)}Z`; };
    return {
      hold: 5, focus: [180, 236],
      html: '<p class="small">Your texting type</p>' + svg(`<g class="sun"><path d="${Array.from({ length: 16 }, (_, i) => ray(i)).join('')}" fill="${c.ink}"/><circle cx="180" cy="236" r="92" fill="${c.pop}"/></g>`)
        + foot(page.name.split(' ').map(w => `<p style="font-weight:900;line-height:.92;margin:0;font-size:${fit(w, 300, 78)}px">${esc(w)}</p>`).join('') + para(page.why)),
      frame(el, t) { const e = easeOut(clamp(t / 1)); el.querySelector('.sun').setAttribute('transform', `translate(180 236) scale(${.2 + .8 * e}) rotate(${t > 1e5 || calm.matches ? 0 : t * 9 - 90 * (1 - e)}) translate(-180 -236)`); },
    };
  },
  summary: (page, c) => ({
    hold: 9,
    html: svg(`<circle class="bit" cx="322" cy="52" r="66" fill="${c.pop}"/><circle class="bit" cx="322" cy="52" r="26" fill="${c.bg}"/><rect class="bit" x="-30" y="176" width="236" height="44" rx="22" fill="${c.ink}"/><path class="bit" d="M360 164A56 56 0 0 0 360 276Z" fill="${c.soft}"/><circle class="bit" cx="250" cy="198" r="22" fill="${c.pop}"/>`)
      + huge(String(story.year), 62, 112, 260) + '<p style="top:187px;font-weight:700;right:auto;color:' + c.bg + '">That was your year</p>' + `<div class="stack big" style="bottom:28px">${table(page.rows)}</div>`,
    enter(el) { pieces(el, '.bit', i => [{ transform: `translate(${[220, 220, -320, 200, 0][i]}px, 0)` }, { transform: 'none' }], i => ({ duration: 850, delay: 100 + i * 80 })); },
  }),
};
