// Puts the pages on the stage and moves between them.
(() => {
  const find = id => document.getElementById(id), stage = find('stage'), holder = find('pages');
  const back = find('back'), next = find('next'), save = find('save'), play = find('play');
  let field = 0, current = -1, cut = null, entered = 0, playing = false, last = 0, scale = 1, saving = false;

  const surfaceFor = kind => Dots.has(kind) ? Dots : Bubbles.has(kind) ? Bubbles : null;
  const colors = story.pages.map(({ kind }) => surfaceFor(kind) === Dots || kind === 'race' ? NIGHT : surfaceFor(kind) === Bubbles ? PAPER : theme.fields[field++ % theme.fields.length]);
  const pages = story.pages.map((data, i) => {
    const c = colors[i], scene = scenes[data.kind](data, c, (colors[i + 1] || c).bg), el = document.createElement('section');
    el.className = 'page'; el.style.background = c.bg; el.style.color = c.ink; el.innerHTML = scene.html; holder.append(el);
    return { pop: c.pop, bg: c.bg, ...scene, el, data, text: el.innerText || el.textContent };
  });
  const marks = pages.map(() => find('progress').appendChild(document.createElement('i')));

  const seconds = now => (now - entered) / 1000;
  const enter = (page, fromMiddle) => {
    page.el.classList.remove('wait'); entered = performance.now();
    if (page.surface) { page.el.prepend(page.surface.canvas); page.surface.show(page.data, fromMiddle); }
    if (page.surface !== Dots && cut?.name !== 'gather') Dots.hide();
    if (page.surface !== Bubbles && cut?.name !== 'inflate') Bubbles.hide();
    page.el.querySelectorAll(':scope > p:not(.digit):not(.label):not(.lead), .stack > *').forEach((el, i) => move(el, [{ opacity: 0, translate: '0 26px' }, { opacity: 1, translate: '0 0' }], { delay: 60 + i * 80 }));
    page.enter?.(page.el);
    if (calm.matches) { entered = -1e9; Dots.settle(); }
    update(page, performance.now());
  };
  const update = (page, now) => {
    const t = seconds(now);
    page.el.querySelectorAll('[data-count]').forEach(el => set(el, fmt(el.dataset.count * easeOut(clamp(t / 1.3)))));
    page.frame?.(page.el, t, now);
  };
  const clean = page => {
    for (const name of ['transform', 'transformOrigin', 'clipPath', 'zIndex', 'visibility']) page.el.style[name] = '';
    page.el.querySelectorAll('p,.stack,svg').forEach(el => { el.style.opacity = ''; });
    page.el.classList.remove('wait');
  };
  const finish = () => {
    if (!cut) return;
    const done = cut; cut = null;
    done.extra?.remove(); clean(done.a); clean(done.b); done.a.el.classList.remove('show');
    if (!done.entered) enter(done.b, true);
    if (done.b.surface !== Dots) Dots.hide();
    if (done.b.surface !== Bubbles) Bubbles.hide();
  };

  const show = index => {
    index = clamp(index, 0, pages.length - 1);
    if (index === current || saving) return;
    finish();
    running.splice(0).forEach(a => a.cancel());
    const a = pages[current], b = pages[index], forward = index === current + 1;
    const name = a && forward && !calm.matches ? chooseCut(a, b, index) : 'swap';
    current = index;
    if (name === 'swap') {
      pages.forEach(p => p.el.classList.toggle('show', p === b));
      enter(b, !a || a.surface !== Dots);
    } else {
      if (a.frame) update(a, performance.now() + 1e9); // leave from the finished picture
      cut = { name, a, b, began: performance.now(), entered: false, ...cuts[name](a, b) };
      const top = cut.top === 'a' ? a : b;
      top.el.style.zIndex = 2; b.el.classList.add('show', 'wait');
      cut.step(0);
    }
    marks.forEach((mark, i) => mark.classList.toggle('on', i <= index));
    back.disabled = index === 0; next.disabled = index === pages.length - 1;
    if (next.disabled && playing) setPlaying(false);
    find('say').textContent = b.text;
    history.replaceState(null, '', '#' + (index + 1));
  };

  const draw = (now, dt) => {
    if (cut) {
      const t = clamp((now - cut.began) / cut.ms); cut.step(t);
      if (!cut.entered && t >= cut.enterAt) { cut.entered = true; enter(cut.b, true); }
      if (t >= 1) finish();
    }
    Dots.frame(now); Bubbles.frame(now, dt);
    if (!cut || cut.entered) update(pages[current], now);
  };
  const loop = now => {
    const dt = Math.min(.033, (now - last) / 1000 || 0); last = now;
    if (!saving) draw(now, calm.matches ? 0 : dt);
    if (playing && !cut && !saving && now - turned > pages[current].hold * 1000) { turned = now; show(current + 1); }
    requestAnimationFrame(loop);
  };
  let turned = 0;
  const setPlaying = on => { playing = on; turned = performance.now(); play.textContent = on ? 'Pause' : 'Play'; play.setAttribute('aria-pressed', on); };
  const go = by => { turned = performance.now(); show(current + by); };

  const layout = () => {
    const top = 22, bottom = 54, room = innerHeight - top - bottom;
    scale = Math.min(innerWidth / WIDTH, room / HEIGHT);
    stage.style.transform = `scale(${scale}) translateX(-50%)`;
    stage.style.top = top + Math.max(0, (room - HEIGHT * scale) / 2) + 'px';
    stage.classList.toggle('edge', innerWidth <= WIDTH * scale + 1);
  };

  // Tap to move on. On bubble pages, drag to throw. On dot pages, push the dots around.
  const spot = event => { const box = stage.getBoundingClientRect(); return [(event.clientX - box.left) / scale, (event.clientY - box.top) / scale]; };
  let press = null;
  stage.onpointerdown = event => {
    if (event.button) return;
    const at = spot(event), page = pages[current];
    press = { at, moved: false, bubble: !cut && page.surface === Bubbles && !calm.matches && Bubbles.grab(at) };
    stage.setPointerCapture(event.pointerId);
  };
  stage.onpointermove = event => {
    const at = spot(event);
    Dots.point(at);
    if (!press) return;
    if (Math.hypot(at[0] - press.at[0], at[1] - press.at[1]) > 8) press.moved = true;
    if (press.bubble && press.moved) { turned = performance.now(); Bubbles.drag(at); }
  };
  stage.onpointerup = event => {
    if (!press) return;
    const { at, moved, bubble } = press, end = spot(event); press = null;
    Bubbles.drop(); if (event.pointerType !== 'mouse') Dots.point(null);
    if (!moved) go(at[0] < WIDTH / 3 ? -1 : 1);
    else if (!bubble && Math.abs(end[0] - at[0]) > 50) go(end[0] < at[0] ? 1 : -1);
  };
  stage.onpointercancel = () => { press = null; Bubbles.drop(); Dots.point(null); };
  stage.onpointerleave = () => Dots.point(null);

  back.onclick = () => go(-1); next.onclick = () => go(1); play.onclick = () => setPlaying(!playing);
  addEventListener('keydown', event => {
    if (event.metaKey || event.ctrlKey || event.altKey) return;
    if (event.key === 'ArrowRight' || (event.key === ' ' && event.target.tagName !== 'BUTTON')) go(1);
    else if (event.key === 'ArrowLeft') go(-1);
    else if (event.key === 'Home') show(0);
    else if (event.key === 'End') show(pages.length - 1);
    else return;
    event.preventDefault();
  });
  addEventListener('resize', layout);

  // Jumps to the finished picture, for saving.
  const settle = () => {
    finish();
    running.splice(0).forEach(a => a.cancel());
    Dots.settle(); Bubbles.settle(); entered = -1e9;
    draw(performance.now(), 0);
  };
  const picture = async () => {
    settle(); saving = true;
    try { return await Export(pages[current], () => { const now = performance.now(); Dots.frame(now); Bubbles.frame(now, 0); }); } finally { saving = false; }
  };
  save.onclick = async () => {
    save.disabled = true;
    try {
      const canvas = await picture(), blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
      if (!blob) throw new Error('The browser returned no image');
      const link = document.createElement('a');
      link.href = URL.createObjectURL(blob); link.download = `yearwrap-${story.year}-${current + 1}-${pages[current].data.kind}.png`; link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 60000);
      save.textContent = 'Saved';
    } catch (error) { console.error(error); save.textContent = "Couldn't save"; }
    setTimeout(() => { save.textContent = 'Save image'; save.disabled = false; }, 1600);
  };

  layout();
  document.fonts.load('900 40px Gabarito').catch(() => {}).then(() => {
    show((parseInt(location.hash.slice(1), 10) || 1) - 1);
    requestAnimationFrame(loop);
  });
})();
