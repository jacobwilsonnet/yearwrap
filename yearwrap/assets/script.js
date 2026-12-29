{
  const WIDTH = 400, HEIGHT = 711, EXPORT = 2.7; // 1080 by 1920
  const stage = document.getElementById('stage');
  const slides = [...stage.querySelectorAll('.slide')];
  const back = document.getElementById('back');
  const next = document.getElementById('next');
  const save = document.getElementById('save');
  const progress = document.getElementById('progress');
  const marks = slides.map(() => progress.appendChild(document.createElement('i')));
  let current = 0, scale = 1;

  const show = index => {
    current = Math.max(0, Math.min(slides.length - 1, index));
    slides.forEach((slide, i) => { slide.hidden = i !== current; });
    marks.forEach((mark, i) => mark.classList.toggle('on', i <= current));
    const style = getComputedStyle(slides[current]);
    document.body.style.background = style.backgroundColor;
    document.body.style.color = style.color;
    document.querySelector('meta[name=theme-color]').content = slides[current].dataset.bg;
    back.disabled = current === 0;
    next.disabled = current === slides.length - 1;
    history.replaceState(null, '', '#' + (current + 1));
  };

  const fit = () => {
    const top = 24, bottom = 60;
    const room = innerHeight - top - bottom;
    scale = Math.min(innerWidth / WIDTH, room / HEIGHT);
    stage.style.transform = `scale(${scale}) translateX(-50%)`;
    stage.style.top = top + Math.max(0, (room - HEIGHT * scale) / 2) + 'px';
  };

  back.onclick = () => show(current - 1);
  next.onclick = () => show(current + 1);
  stage.onclick = event => {
    if (String(getSelection())) return;
    show(current + (event.clientX < innerWidth / 3 ? -1 : 1));
  };
  addEventListener('keydown', event => {
    if (event.metaKey || event.ctrlKey || event.altKey) return;
    if (event.key === 'ArrowRight' || (event.key === ' ' && event.target.tagName !== 'BUTTON')) show(current + 1);
    else if (event.key === 'ArrowLeft') show(current - 1);
    else if (event.key === 'Home') show(0);
    else if (event.key === 'End') show(slides.length - 1);
    else return;
    event.preventDefault();
  });
  addEventListener('resize', fit);

  // Image export: redraw the slide on a canvas from where the browser put things.
  const drawText = (context, node, place) => {
    const style = getComputedStyle(node.parentElement);
    context.font = `${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
    context.fillStyle = style.color;
    context.textBaseline = 'alphabetic';
    const range = document.createRange();
    const lines = [];
    let offset = 0;
    for (const word of node.data.split(/(?<=\s)/)) {
      range.setStart(node, offset);
      range.setEnd(node, offset += word.length);
      // A single long word can itself be split over lines.
      const parts = range.getClientRects().length > 1 ? [...word] : [word];
      let at = offset - word.length;
      for (const part of parts) {
        range.setStart(node, at);
        range.setEnd(node, at += part.length);
        const box = range.getClientRects()[0];
        if (!box) continue;
        const line = lines[lines.length - 1];
        if (line && Math.abs(line.box.top - box.top) < 2) line.text += part;
        else lines.push({ text: part, box });
      }
    }
    for (const { text, box } of lines) {
      const at = place(box);
      const size = context.measureText(text);
      const extra = at.height - size.fontBoundingBoxAscent - size.fontBoundingBoxDescent;
      context.fillText(text.replace(/\s+$/, ''), at.x, at.y + extra / 2 + size.fontBoundingBoxAscent);
    }
  };

  const drawShapes = (context, svg) => new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => { context.drawImage(image, 0, 0, WIDTH, HEIGHT); resolve(); };
    image.onerror = reject;
    image.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(svg));
  });

  const draw = async slide => {
    await document.fonts.ready;
    const canvas = document.createElement('canvas');
    canvas.width = Math.round(WIDTH * EXPORT);
    canvas.height = Math.round(HEIGHT * EXPORT);
    const context = canvas.getContext('2d');
    context.scale(EXPORT, EXPORT);
    const origin = slide.getBoundingClientRect();
    const place = box => ({
      x: (box.left - origin.left) / scale, y: (box.top - origin.top) / scale,
      width: box.width / scale, height: box.height / scale,
    });
    context.fillStyle = slide.dataset.bg;
    context.fillRect(0, 0, WIDTH, HEIGHT + 1);
    const svg = slide.querySelector('.art svg');
    if (svg) await drawShapes(context, svg);
    const walker = document.createTreeWalker(slide.querySelector('.body').parentElement, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT,
      node => node.nodeName.toLowerCase() === 'svg' ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT);
    while (walker.nextNode()) {
      const node = walker.currentNode;
      if (node.nodeType === Node.TEXT_NODE) {
        if (node.data.trim()) drawText(context, node, place);
        continue;
      }
      const style = getComputedStyle(node);
      if (/^(transparent|rgba\(.*, 0\))$/.test(style.backgroundColor)) continue;
      const box = place(node.getBoundingClientRect());
      context.fillStyle = style.backgroundColor;
      context.beginPath();
      const radius = Math.min(parseFloat(style.borderTopLeftRadius) || 0, box.height / 2, box.width / 2);
      if (context.roundRect) context.roundRect(box.x, box.y, box.width, box.height, radius);
      else context.rect(box.x, box.y, box.width, box.height);
      context.fill();
    }
    return canvas;
  };

  save.onclick = async () => {
    const slide = slides[current];
    save.disabled = true;
    slide.classList.add('still');
    try {
      const canvas = await draw(slide);
      const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
      const link = document.createElement('a');
      link.href = URL.createObjectURL(blob);
      link.download = `${document.title.toLowerCase().replace(' ', '-')}-${slide.dataset.name}.png`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 60000);
      save.textContent = 'Saved';
    } catch (error) {
      console.error(error);
      save.textContent = "Couldn't save";
    }
    setTimeout(() => { save.textContent = 'Save image'; save.disabled = false; }, 1600);
  };

  fit();
  show((parseInt(location.hash.slice(1), 10) || 1) - 1);
}
