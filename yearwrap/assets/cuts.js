// Transitions. Each one gets the page being left (a) and the next page (b), and
// returns how long it takes in ms, which page is on top, when b's contents
// start (0 to 1) and step(t), called with t going from 0 to 1.
const circle = (r, x, y) => `circle(${Math.max(0, r)}px at ${x}px ${y}px)`;
const curtain = (a, count, vertical) => { // solid strips that close over a, then open on b
  const strips = Array.from({ length: count }, (_, k) => {
    const strip = document.createElement('i'), size = (vertical ? WIDTH : HEIGHT) / count;
    strip.style.cssText = `position:absolute;background:${a.pop};` + (vertical ? `left:${k * size}px;width:${size + 1}px;top:0;height:100%` : `top:${k * size}px;height:${size + 1}px;left:0;width:100%`);
    return strip;
  });
  const box = document.createElement('div'); box.className = 'cover'; box.append(...strips); document.getElementById('pages').append(box);
  return {
    ms: 950, top: 'a', enterAt: .55, extra: box,
    step(t) {
      const opening = t > .5;
      a.el.style.visibility = opening ? 'hidden' : '';
      strips.forEach((strip, k) => {
        const part = opening ? 1 - ease(clamp((t - .5) * 2.8 - k * .4 / count)) : easeOut(clamp(t * 2.8 - k * .4 / count));
        const from = (k % 2 === 0) === opening ? '100%' : '0%';
        strip.style.transformOrigin = vertical ? `0 ${from}` : `${from} 0`;
        strip.style.transform = vertical ? `scaleY(${part})` : `scaleX(${part})`;
      });
    },
  };
};

const cuts = {
  // Same dots or same bubbles: they rearrange themselves, so the page just changes.
  swap: () => ({ ms: 1, top: 'b', enterAt: 0, step() {} }),
  // Fly through a round shape until it fills the screen.
  zoom(a, b) {
    const [x, y, r] = a.focus; a.el.querySelector('.hole').setAttribute('fill', b.bg); a.el.style.transformOrigin = `${x}px ${y}px`;
    return { ms: 760, top: 'a', enterAt: .7, step(t) { a.el.style.transform = `scale(${1 + 760 / r * t ** 3.4}) rotate(${t * t * 12}deg)`; } };
  },
  // The clock hand wipes the screen.
  hand(a, b) {
    const [x, y] = a.focus, hand = a.el.querySelector('.hand');
    return { ms: 850, top: 'b', enterAt: .35, step(t) {
      const e = ease(t), points = [`${x}px ${y}px`, `${x}px -400px`];
      for (let k = 1; k <= 24; k++) { const g = Math.min(e, k / 24) * TAU; points.push(`${x + Math.sin(g) * 900}px ${y - Math.cos(g) * 900}px`); }
      b.el.style.clipPath = `polygon(${points.join()})`; hand.setAttribute('transform', `rotate(${e * 360} ${x} ${y})`);
    } };
  },
  slam: a => curtain(a, 8),
  drapes: a => curtain(a, 6, true),
  // The page swings off its hinge and falls.
  hinge(a) {
    a.el.style.transformOrigin = '18px 18px';
    return { ms: 1150, top: 'a', enterAt: .3, step(t) { a.el.style.transform = t < .55 ? `rotate(${28 * (1 - Math.cos(t / .55 * 7.2) * Math.exp(-t * 4))}deg)` : `translateY(${((t - .55) / .45) ** 2 * 1000}px) rotate(${28 + (t - .55) * 50}deg)`; } };
  },
  // The winning bar takes over, then shrinks to a ball.
  bar(a) {
    const [, y, w] = a.focus, box = document.createElement('i');
    box.className = 'cover'; document.getElementById('pages').append(box);
    return { ms: 1150, top: 'a', enterAt: .55, extra: box, step(t) {
      const e = ease(clamp(t * 2)), f = ease(clamp(t * 2 - 1));
      a.el.style.visibility = f > 0 ? 'hidden' : '';
      box.style.cssText = `background:${a.pop};top:${y * (1 - e)}px;width:${w + (WIDTH + 20 - w) * e}px;height:${28 + (HEIGHT - 28) * e}px;right:auto;bottom:auto;border-radius:0 ${14 * (1 - e)}px ${14 * (1 - e)}px 0;` + (f > 0 ? `clip-path:${circle(390 * (1 - f), 180, 320)}` : '');
    } };
  },
  // The dots rush to the middle, and the next page opens from there.
  gather(a, b) {
    Dots.gather();
    return { ms: 1250, top: 'b', enterAt: .72, step(t) { a.el.querySelectorAll('p,.stack,svg').forEach(p => { p.style.opacity = 1 - clamp(t * 4); }); b.el.style.clipPath = circle(ease(clamp((t - .55) / .45)) * 380, 180, 320); } };
  },
  // The page closes to a point, which bursts into dots.
  shut: a => ({ ms: 620, top: 'a', enterAt: .8, step(t) { a.el.style.clipPath = circle((1 - ease(t)) * 380, 180, 320); } }),
  // The biggest bubble swells until it is the next page.
  inflate(a, b) {
    const ball = Bubbles.biggest(), x = ball ? ball.x : 150, y = ball ? ball.y : 467, r = ball ? ball.r : 10;
    return { ms: 700, top: 'b', enterAt: .4, step(t) { b.el.style.clipPath = circle(r * Math.min(1, t * 8) + ease(t) * 740, x, y); } };
  },
  // The page drops away.
  drop: a => ({ ms: 700, top: 'a', enterAt: .15, step(t) { a.el.style.transform = `translateY(${t < .25 ? -26 * Math.sin(t / .25 * Math.PI / 2) : -26 + ((t - .25) / .75) ** 2 * 760}px) rotate(${t * t * 9}deg)`; } }),
  // The next page shoves this one out.
  push(a, b) {
    return { ms: 700, top: 'b', enterAt: .3, step(t) { const e = 1 - (1 - t) ** 3 * (1 - 1.1 * t); a.el.style.transform = `translateY(${-HEIGHT * e}px)`; b.el.style.transform = `translateY(${HEIGHT * (1 - e)}px)`; } };
  },
  iris: (a, b) => ({ ms: 700, top: 'b', enterAt: .35, step(t) { const [x, y] = a.focus || [180, 640]; b.el.style.clipPath = circle(ease(t) * 760, x, y); } }),
};
const PLAIN = ['push', 'iris', 'drapes'];

const chooseCut = (a, b, index) => {
  if (a.surface && a.surface === b.surface) return 'swap';
  if (a.cut) return a.cut;
  if (a.surface === Dots) return 'gather';
  if (a.surface === Bubbles) return 'inflate';
  if (b.surface === Dots) return 'shut';
  if (b.surface === Bubbles) return 'drop';
  return PLAIN[index % PLAIN.length];
};
