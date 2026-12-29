// Save image: redraws the page on a 1080 by 1920 canvas from where the browser put things.
const Export = (() => {
  const SCALE = 3;
  const drawText = (context, node, place) => {
    const style = getComputedStyle(node.parentElement), range = document.createRange(), lines = [];
    context.font = `${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
    context.fillStyle = style.color; context.textAlign = 'left'; context.textBaseline = 'alphabetic';
    context.letterSpacing = style.letterSpacing === 'normal' ? '0px' : style.letterSpacing;
    let offset = 0;
    for (const word of node.data.split(/(?<=\s)/)) {
      range.setStart(node, offset); range.setEnd(node, offset += word.length);
      const box = range.getClientRects()[0];
      if (!box) continue;
      const line = lines[lines.length - 1];
      if (line && Math.abs(line.box.top - box.top) < 2) line.text += word; else lines.push({ text: word, box });
    }
    for (const { text, box } of lines) {
      const at = place(box), size = context.measureText(text), extra = at.height - size.fontBoundingBoxAscent - size.fontBoundingBoxDescent;
      context.fillText(text.replace(/\s+$/, ''), at.x, at.y + extra / 2 + size.fontBoundingBoxAscent);
    }
  };
  const drawSvg = (context, node) => new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => { context.drawImage(image, 0, 0, WIDTH, HEIGHT); resolve(); };
    image.onerror = reject;
    image.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(node));
  });
  return async (page, redraw) => {
    const canvas = document.createElement('canvas'), context = canvas.getContext('2d');
    canvas.width = WIDTH * SCALE; canvas.height = HEIGHT * SCALE; context.scale(SCALE, SCALE);
    context.fillStyle = page.bg; context.fillRect(0, 0, WIDTH, HEIGHT);
    if (page.surface) {
      page.surface.size(SCALE); redraw();
      context.drawImage(page.surface.canvas, 0, 0, WIDTH, HEIGHT);
      page.surface.size(sharpness); redraw();
    }
    // Measure tilted words upright, then draw them tilted.
    const tilted = [...page.el.querySelectorAll('[data-tilt]')];
    tilted.forEach(el => { el.style.rotate = 'none'; });
    const origin = page.el.getBoundingClientRect(), scale = origin.width / WIDTH;
    const place = box => ({ x: (box.left - origin.left) / scale, y: (box.top - origin.top) / scale, width: box.width / scale, height: box.height / scale });
    const visit = async node => {
      if (node.nodeType === Node.TEXT_NODE) { if (node.data.trim()) drawText(context, node, place); return; }
      if (node.nodeType !== Node.ELEMENT_NODE || node.tagName === 'CANVAS') return;
      if (node.tagName.toLowerCase() === 'svg') return drawSvg(context, node);
      const style = getComputedStyle(node), box = place(node.getBoundingClientRect()), tilt = node.dataset.tilt;
      context.save();
      if (tilt) { const x = box.x + box.width / 2, y = box.y + box.height / 2; context.translate(x, y); context.rotate(tilt * Math.PI / 180); context.translate(-x, -y); }
      if (node !== page.el && !/^(transparent|rgba\(.*, 0\))$/.test(style.backgroundColor)) {
        const corner = name => Math.min(parseFloat(style[name]) * (style[name].endsWith('%') ? box.width / 100 : 1) || 0, box.height / 2, box.width / 2);
        context.fillStyle = style.backgroundColor; context.beginPath();
        context.roundRect(box.x, box.y, box.width, box.height, ['borderTopLeftRadius', 'borderTopRightRadius', 'borderBottomRightRadius', 'borderBottomLeftRadius'].map(corner));
        context.fill();
      }
      for (const child of node.childNodes) await visit(child);
      context.restore();
    };
    try { await visit(page.el); } finally { tilted.forEach(el => { el.style.rotate = el.dataset.tilt + 'deg'; }); }
    return canvas;
  };
})();
