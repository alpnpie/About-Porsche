(() => {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');

  // Foto belum ada: pakai siluet
  for (const img of document.images) {
    const swap = () => {
      if (img.src.endsWith('placeholder.svg')) return;
      img.src = 'assets/placeholder.svg';
      const note = img.parentElement.querySelector('.note');
      if (note) note.textContent = note.textContent.replace(/Gambar:.*$/, 'Gambar: siluet sementara.');
    };
    img.addEventListener('error', swap);
    if (img.complete && !img.naturalWidth) swap();
  }

  // Tahun besar mengikuti momen yang sedang dibaca
  const yearNow = document.querySelector('.year-now');
  const moments = [...document.querySelectorAll('.moments li')];
  let swapTimer = 0;
  function showYear(y) {
    clearTimeout(swapTimer);
    if (reduce.matches) { yearNow.textContent = y; return; }
    yearNow.classList.add('is-exit');
    swapTimer = setTimeout(() => {
      yearNow.textContent = y;
      yearNow.classList.replace('is-exit', 'is-enter-start');
      void yearNow.offsetHeight;
      yearNow.classList.remove('is-enter-start');
    }, 150);
  }
  const seen = new IntersectionObserver(entries => {
    for (const e of entries) if (e.isIntersecting) showYear(e.target.dataset.year);
  }, { rootMargin: '-45% 0px -54% 0px' });
  moments.forEach(li => seen.observe(li));

  // Carousel tanpa ujung
  const root = document.querySelector('.carousel');
  const slides = [...root.querySelectorAll('.slide')];
  const lines = [...root.querySelectorAll('.lines button')];
  const live = root.querySelector('[aria-live]');
  const n = slides.length;
  const mod = i => ((i % n) + n) % n;
  let pos = 0, target = 0, speed = 0, active = 0, frame = 0, last = 0;

  // Putaran mobil. Sudut: 0 = samping menghadap kiri, 90 = depan, 180 = samping menghadap kanan, 270 = belakang.
  // Gambar hanya ada untuk 90 sampai -90 derajat; sisi satunya dicerminkan.
  const STEP = 3, rest = slides.map(s => +s.dataset.rest);
  // SWING[i] = putaran selama pindah dari mobil i ke mobil berikutnya. Plus = ke kanan, minus = ke kiri.
  const SWING = [138, 180, -120, -150, 210];
  const cars = slides.map(s => ({ el: s.querySelector('.car'), name: s.dataset.car, yaw: 0, v: 0, shown: null, blobs: null, frames: null, box: null, sharp: 0 }));
  const ease = f => f * f * (3 - 2 * f);
  const swing = (i, o) => o < 0 ? SWING[i] * ease(Math.min(1, -o)) : -SWING[mod(i - 1)] * ease(Math.min(1, o));
  const canSpin = c => c.frames || !c.name;

  function pose(i, o) {
    const c = cars[i], d = Math.min(1, Math.abs(o));
    if (d === 1) c.yaw = c.v = 0;
    const own = c.yaw * (1 - ease(d)), move = swing(i, o);
    if (!c.name) {   // hanya ada satu foto: dimiringkan dengan perspektif
      const tilt = 34 * Math.tanh((own + move * .6) / 60);
      c.el.style.setProperty('--tilt', `${tilt.toFixed(2)}deg`);
      return;
    }
    if (!c.frames) return;
    let a = ((rest[i] + move + own + 90) % 360 + 360) % 360 - 90;   // -90..270
    const flip = a > 90;
    if (flip) a = 180 - a;
    const k = Math.round((a + 90) / STEP), id = flip ? -k - 1 : k;
    if (id === c.shown) return;
    c.shown = id;
    paint(c, c.frames[k], k, flip);
    // Setelah berhenti, gambar yang sama diganti versi tajam
    clearTimeout(c.sharp);
    if (Math.abs(o) < .5) c.sharp = setTimeout(async () => {
      const full = await createImageBitmap(c.blobs[k]);
      if (c.shown === id) paint(c, full, k, flip);
      full.close();
    }, 90);
  }
  function paint(c, img, k, flip) {
    const [x, y, w, h] = c.box[k], g = c.ctx;
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.clearRect(0, 0, 1400, 700);
    if (flip) g.setTransform(-1, 0, 0, 1, 1400, 0);
    g.drawImage(img, x, y, w, h);
  }
  async function loadCar(i, boxes) {
    const c = cars[i], box = boxes[c.name];
    if (!box) return;
    const scale = innerWidth < 800 ? .36 : .55;
    // Paling banyak 6 unduhan sekaligus, dan tiap gambar dicoba sampai 3 kali
    const blobs = [];
    let next = 0;
    await Promise.all(Array.from({ length: 6 }, async () => {
      while (next < box.length) {
        const k = next++;
        for (let tries = 1; ; tries++) {
          try {
            const r = await fetch(`assets/spin/${c.name}/${k}.webp`);
            if (!r.ok) throw new Error(r.status);
            blobs[k] = await r.blob();
            break;
          } catch (err) {
            if (tries === 3) throw err;
            await new Promise(r => setTimeout(r, 400 * tries));
          }
        }
      }
    }));
    // Gambar gerak cukup kecil supaya hemat memori
    const frames = await Promise.all(blobs.map((b, k) => createImageBitmap(b, { resizeWidth: Math.max(1, Math.round(box[k][2] * scale)), resizeQuality: 'high' })));
    const cv = document.createElement('canvas');
    cv.className = c.el.className; cv.width = 1400; cv.height = 700;
    cv.setAttribute('role', 'img'); cv.setAttribute('aria-label', c.el.alt);
    Object.assign(c, { blobs, frames, box, ctx: cv.getContext('2d') });
    const img = c.el; c.el = cv; draw();
    img.replaceWith(cv);
  }

  function draw() {
    slides.forEach((s, i) => {
      const o = mod(i - pos + n / 2) - n / 2;
      s.style.setProperty('--o', o.toFixed(4));
      s.style.setProperty('--d', Math.min(1, Math.abs(o)).toFixed(4));
      pose(i, o);
    });
  }
  function mark(announce) {
    const i = mod(Math.round(target));
    if (i === active) return;
    active = i;
    slides.forEach((s, k) => s.classList.toggle('is-active', k === i));
    lines.forEach((b, k) => k === i ? b.setAttribute('aria-current', 'true') : b.removeAttribute('aria-current'));
    if (announce) live.textContent = `${slides[i].dataset.name}, ${i + 1} dari ${n}`;
  }
  function tick(now) {
    const dt = Math.min(.032, (now - last) / 1000 || .016);
    last = now;
    // pegas teredam kritis
    const k = 42, c = 2 * Math.sqrt(k);
    speed += (k * (target - pos) - c * speed) * dt;
    pos += speed * dt;
    if (Math.abs(target - pos) < .0005 && Math.abs(speed) < .005) { pos = target = mod(target); speed = 0; frame = 0; draw(); return; }
    draw();
    frame = requestAnimationFrame(tick);
  }
  function stop() { cancelAnimationFrame(frame); frame = 0; }
  function go(to) {
    stopSpin();
    for (const c of cars) c.yaw -= 360 * Math.round(c.yaw / 360);
    target = to;
    mark(true);
    if (reduce.matches) { stop(); pos = target = mod(target); speed = 0; draw(); return; }
    if (!frame) { last = performance.now(); frame = requestAnimationFrame(tick); }
  }
  const step = d => go(Math.round(target) + d);

  root.querySelector('.prev').addEventListener('click', () => step(-1));
  root.querySelector('.next').addEventListener('click', () => step(1));
  lines.forEach((b, i) => b.addEventListener('click', () => {
    let d = mod(i - Math.round(target));
    if (d > n / 2) d -= n;
    step(d);
  }));
  root.addEventListener('keydown', e => {
    const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
    if (!d) return;
    e.preventDefault();
    if (e.shiftKey) { if (Math.abs(target - pos) < .15) { stopSpin(); cars[active].yaw += d * 15; draw(); } } else step(d);
  });

  // Putar mobil yang sedang tampil: klik kanan lalu geser, dua jari di layar sentuh, tombol putar, atau Shift + panah
  let spinFrame = 0;
  function stopSpin() { cancelAnimationFrame(spinFrame); spinFrame = 0; }
  function coast() {   // setelah dilepas, putaran melambat sendiri
    stopSpin();
    const c = cars[active]; let t = performance.now();
    if (reduce.matches) { c.v = 0; if (!c.name) { c.yaw = 0; draw(); } return; }
    const run = now => {
      const dt = Math.min(.032, (now - t) / 1000 || .016); t = now;
      if (c.name) c.v *= Math.exp(-3.2 * dt);
      else c.v += (-70 * c.yaw - 15 * c.v) * dt;   // foto kembali ke posisi semula
      c.yaw += c.v * dt; draw();
      spinFrame = Math.abs(c.v) > 3 || (!c.name && Math.abs(c.yaw) > .3) ? requestAnimationFrame(run) : 0;
      if (!spinFrame && !c.name) { c.yaw = c.v = 0; draw(); }
    };
    spinFrame = requestAnimationFrame(run);
  }
  root.querySelector('.spin').addEventListener('click', () => {
    if (Math.abs(target - pos) > .15 || !canSpin(cars[active])) return;
    if (frame) { stop(); pos = target = mod(target); speed = 0; }
    stopSpin();
    const c = cars[active], from = c.yaw;
    if (reduce.matches) { c.yaw = c.name ? from + 45 : 0; draw(); return; }
    const t0 = performance.now(), time = c.name ? 3200 : 2200;
    const run = now => {
      const p = Math.min(1, Math.max(0, now - t0) / time);
      c.yaw = c.name ? from + 360 * (p < .5 ? 2 * p * p : 1 - 2 * (1 - p) ** 2) : 60 * Math.sin(2 * Math.PI * p);
      draw();
      spinFrame = p < 1 ? requestAnimationFrame(run) : 0;
    };
    spinFrame = requestAnimationFrame(run);
  });

  // Klik kiri tahan lalu geser = pindah mobil. Klik kanan (atau Control + klik) tahan lalu geser = putar mobil.
  let drag = null;
  // Jarak antarmobil dibaca dari layout, jadi selalu cocok dengan CSS
  const stepPx = () => {
    const [a, b] = slides.map(x => [parseFloat(x.style.getPropertyValue('--o')), x.querySelector('.car').getBoundingClientRect().left]);
    return Math.abs((b[1] - a[1]) / (b[0] - a[0]));
  };
  const turnPerPx = () => 230 / cars[active].el.offsetWidth;   // selebar mobil = 230 derajat
  root.addEventListener('pointerdown', e => {
    if (e.target.closest('a,button') || e.button === 1 || e.button > 2) return;
    // jari kedua di layar sentuh mengubah geseran menjadi putaran
    const second = drag && !drag.spin && e.pointerType === 'touch' && e.pointerId !== drag.id;
    if (drag && !second) return;
    const spin = second || e.button === 2 || (e.button === 0 && e.ctrlKey);
    if (spin && (!canSpin(cars[active]) || (!second && Math.abs(target - pos) > .15))) return;
    if (spin && (second || frame)) { pos = target = mod(target); speed = 0; draw(); }
    stopSpin(); stop();
    if (!spin) for (const c of cars) c.yaw -= 360 * Math.round(c.yaw / 360);
    drag = { spin, c: cars[active], yaw: cars[active].yaw, id: e.pointerId, x: e.clientX, from: pos, size: stepPx(), v: 0, lx: e.clientX, lt: e.timeStamp };
    root.setPointerCapture(e.pointerId);
    root.classList.add('is-dragging');
  });
  root.addEventListener('pointermove', e => {
    if (!drag || e.pointerId !== drag.id) return;
    const dt = e.timeStamp - drag.lt;
    if (dt > 0) { drag.v = .6 * (e.clientX - drag.lx) / dt + .4 * drag.v; drag.lx = e.clientX; drag.lt = e.timeStamp; }
    if (drag.spin) drag.c.yaw = drag.yaw + (e.clientX - drag.x) * turnPerPx();
    else pos = drag.from - (e.clientX - drag.x) / drag.size;
    draw();
  });
  function release(e) {
    if (!drag || e.pointerId !== drag.id) return;
    const { v, from, size, lt, spin, c } = drag;
    drag = null;
    root.classList.remove('is-dragging');
    if (spin) {
      c.v = e.type === 'pointerup' && e.timeStamp - lt < 80 ? Math.max(-720, Math.min(720, v * 1000 * turnPerPx())) : 0;
      coast();
      return;
    }
    const flick = e.type === 'pointerup' && e.timeStamp - lt < 80 ? -v * 1000 / size : 0;
    const home = Math.round(from);
    speed = flick;
    go(Math.max(home - 1, Math.min(home + 1, Math.round(pos + flick * .25))));
  }
  root.addEventListener('pointerup', release);
  root.addEventListener('pointercancel', release);
  root.addEventListener('contextmenu', e => { if (!e.target.closest('a')) e.preventDefault(); });

  // Trackpad: geser dua jari ke samping = pindah satu mobil per gerakan
  let swipe = 0, swiped = false, swipeEnd = 0;
  root.addEventListener('wheel', e => {
    if (e.ctrlKey || Math.abs(e.deltaX) <= Math.abs(e.deltaY)) return;
    e.preventDefault();
    clearTimeout(swipeEnd);
    swipeEnd = setTimeout(() => { swipe = 0; swiped = false; }, 140);
    if (swiped || drag) return;
    swipe += e.deltaX * (e.deltaMode ? 16 : 1);
    if (Math.abs(swipe) > 40) { swiped = true; step(Math.sign(swipe)); }
  }, { passive: false });

  // iOS Safari baru menerapkan :active kalau ada pendengar sentuhan
  document.addEventListener('touchstart', () => {}, { passive: true });
  draw();
  new IntersectionObserver(async ([e], o) => {
    if (!e.isIntersecting) return;
    o.disconnect();
    try {
      const boxes = await (await fetch('assets/spin/frames.json')).json();
      for (const i of new Set([active, 1, n - 1, ...slides.keys()])) if (cars[i].name) await loadCar(i, boxes).catch(() => { /* gambar diam mobil ini tetap dipakai */ });
    } catch { /* gambar diam tetap dipakai */ }
  }, { rootMargin: '100% 0px' }).observe(root);
})();
