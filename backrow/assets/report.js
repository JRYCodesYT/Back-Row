(() => {
  const main = document.querySelector("main"),
    canvas = document.querySelector("#room-scene");
  const slider = document.querySelector("#seat-slider"),
    position = document.querySelector("#room-position");
  const distance = document.querySelector("#seat-distance");
  const reset = document.querySelector("#seat-reset"),
    displaySelector = document.querySelector("#display-type");
  const toolbar = document.querySelector("#review-tools"),
    jump = document.querySelector("#jump-slide");
  if (!main || !canvas || !slider || !position || !reset || !displaySelector)
    return;
  const ctx = canvas.getContext("2d");
  const clamp = (n, lo, hi) => Math.min(hi, Math.max(lo, n));
  const view = [0, 0.49, 0.87];
  const dot = (p, q) => p[0] * q[0] + p[1] * q[1] + p[2] * q[2];
  function project([x, y, z]) {
    return [
      280 + 96 * x,
      214 - 102 * (0.89 * y - 0.46 * z),
      0.46 * y + 0.89 * z,
    ];
  }
  function polygon(points, fill, stroke) {
    const projected = points.map(project);
    ctx.beginPath();
    for (let i = 0; i < projected.length; i++) {
      const q = projected[i];
      if (i === 0) ctx.moveTo(q[0], q[1]);
      else ctx.lineTo(q[0], q[1]);
    }
    ctx.closePath();
    if (fill) {
      ctx.fillStyle = fill;
      ctx.fill();
    }
    if (stroke) {
      ctx.strokeStyle = stroke;
      ctx.lineWidth = 0.7;
      ctx.stroke();
    }
  }
  function panel(x1, y1, x2, y2, z, color) {
    polygon(
      [
        [x1, y1, z],
        [x2, y1, z],
        [x2, y2, z],
        [x1, y2, z],
      ],
      color,
    );
  }
  function box(x1, x2, y1, y2, z1, z2, colors) {
    polygon(
      [
        [x1, y1, z1],
        [x1, y1, z2],
        [x1, y2, z2],
        [x1, y2, z1],
      ],
      colors[1],
    );
    polygon(
      [
        [x2, y1, z1],
        [x2, y1, z2],
        [x2, y2, z2],
        [x2, y2, z1],
      ],
      colors[1],
    );
    polygon(
      [
        [x1, y2, z1],
        [x2, y2, z1],
        [x2, y2, z2],
        [x1, y2, z2],
      ],
      colors[2],
    );
    panel(x1, y1, x2, y2, z2, colors[0]);
  }
  function ray(p, q) {
    const a = project(p),
      b = project(q);
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(a[0], a[1]);
    ctx.lineTo(b[0], b[1]);
    ctx.setLineDash([4, 5]);
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = "#526e89";
    ctx.stroke();
    ctx.restore();
  }
  function monitor(kind) {
    if (kind === "projector") {
      box(-1.14, 1.14, 0.36, 1.59, -1.44, -1.31, [
        "#344a5d",
        "#233a4d",
        "#668197",
      ]);
      panel(-1.07, 0.42, 1.07, 1.535, -1.304, "#eef2f5");
      box(-1.17, 1.17, 0.34, 0.4, -1.45, -1.3, [
        "#617789",
        "#314963",
        "#859bae",
      ]);
    } else {
      if (kind === "monitor") {
        box(-0.45, 0.45, 0.015, 0.055, -1.49, -1.03, [
          "#4b5b69",
          "#334555",
          "#8594a0",
        ]);
        box(-0.105, 0.105, 0.055, 0.4, -1.34, -1.21, [
          "#354756",
          "#223746",
          "#6e7d8d",
        ]);
      } else {
        box(-0.79, -0.6, 0.025, 0.46, -1.46, -1.16, [
          "#4b5b69",
          "#334555",
          "#8594a0",
        ]);
        box(0.6, 0.79, 0.025, 0.46, -1.46, -1.16, [
          "#4b5b69",
          "#334555",
          "#8594a0",
        ]);
      }
      box(-1.14, 1.14, 0.39, 1.56, -1.45, -1.31, [
        "#203345",
        "#122533",
        "#566b7f",
      ]);
      panel(-1.068, 0.45, 1.068, 1.5, -1.304, "#d8e9f9");
    }
    const dark = kind === "projector" ? "#7890a1" : "#52779e";
    panel(-0.86, 1.245, 0.45, 1.313, -1.295, dark);
    panel(-0.86, 1.04, 0.66, 1.095, -1.295, "#8fa8bd");
    panel(-0.86, 0.87, 0.3, 0.924, -1.295, "#a3b8c9");
    panel(-0.86, 0.7, 0.52, 0.754, -1.295, "#a9bfd0");
  }
  function shadow(x, z) {
    const pts = [];
    for (let i = 0; i < 24; i++) {
      const a = (i * Math.PI) / 12;
      pts.push([x + 0.41 * Math.cos(a), 0.008, z + 0.26 * Math.sin(a)]);
    }
    polygon(pts, "rgba(29,52,75,.10)");
  }
  function head(x, z) {
    const yaw = Math.atan2(x, z + 1.31),
      c = Math.cos(yaw),
      s = Math.sin(yaw);
    function rotate(a, b, d) {
      return [a * c + d * s, b, -a * s + d * c];
    }
    function unit(lat, lon) {
      return [
        Math.cos(lat) * Math.sin(lon),
        Math.sin(lat),
        Math.cos(lat) * Math.cos(lon),
      ];
    }
    function coords(lat, lon) {
      const u = unit(lat, lon),
        taper = 0.93 + 0.12 * u[1];
      const q = rotate(u[0] * 0.32 * taper, u[1] * 0.39, u[2] * 0.32);
      return [x + q[0], 0.54 + q[1], z + q[2]];
    }
    const neck = project([x, 0.19, z]);
    ctx.beginPath();
    ctx.ellipse(neck[0], neck[1], 11, 14, 0, 0, Math.PI * 2);
    ctx.fillStyle = "#bd8d70";
    ctx.fill();
    for (const sign of [-1, 1]) {
      const q = rotate(sign * 0.275, -0.04, 0.055),
        ear = project([x + q[0], 0.54 + q[1], z + q[2]]);
      ctx.beginPath();
      ctx.ellipse(ear[0], ear[1], 5.2, 8, -sign * 0.18, 0, Math.PI * 2);
      ctx.fillStyle = "#b88669";
      ctx.fill();
    }
    const faces = [],
      rings = 22,
      slices = 44;
    for (let i = 0; i < rings; i++)
      for (let j = 0; j < slices; j++) {
        const a = -Math.PI / 2 + (i * Math.PI) / rings,
          b = a + Math.PI / rings;
        const k = (j * 2 * Math.PI) / slices,
          l = k + (2 * Math.PI) / slices;
        const u = unit((a + b) / 2, (k + l) / 2),
          normal = rotate(...u);
        if (dot(normal, view) < -0.095) continue;
        const points = [coords(a, k), coords(a, l), coords(b, l), coords(b, k)];
        const d = points.reduce((n, p) => n + project(p)[2], 0) / 4;
        const hair = u[1] > (u[2] > 0.25 ? -0.24 + 0.2 * Math.abs(u[0]) : 0.29);
        const base = hair ? [56, 45, 42] : [202, 150, 119];
        const shade =
          0.77 + 0.27 * Math.max(0, dot(normal, [-0.38, 0.68, 0.61]));
        const rgb = base.map((v) => Math.round(v * shade));
        const color = "rgb(" + rgb.join(",") + ")";
        faces.push({ points, d, color });
      }
    faces.sort((a, b) => a.d - b.d);
    for (const face of faces) polygon(face.points, face.color, face.color);
  }
  function draw(x, z) {
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    polygon(
      [
        [-2.57, 0, -1.68],
        [2.57, 0, -1.68],
        [2.57, 0, 1.94],
        [-2.57, 0, 1.94],
      ],
      "#d7dfea",
      "#a9b8cb",
    );
    ray([x, 0.012, z], [0, 0.012, -1.15]);
    monitor(displaySelector.value);
    shadow(x, z);
    head(x, z);
  }
  const seatLayers = [...main.querySelectorAll(".seat-plane")].map((plane) => ({
    plane,
    hint: plane.parentElement.previousElementSibling,
    lines: [...plane.querySelectorAll(".readability")].map((node) => ({
      node,
      h: Number(node.dataset.ink),
      c: Number(node.dataset.contrast),
      r: node.dataset.raster === "1",
      p: Number(node.dataset.proof),
      x:
        (Number(node.getAttribute("x")) +
          Number(node.getAttribute("width")) / 2) /
        1000,
      level: "",
    })),
  }));
  const strictCheck = document.querySelector("#strict-check");
  function highlightSeat(angle, scale) {
    const strict = strictCheck.checked;
    const hard = strict ? 3.25 : 2.65,
      clear = strict ? 5.05 : 3.65;
    const lowContrast = strict ? 1.65 : 1.45,
      marginalContrast = strict ? 2.8 : 2.15;
    const rad = (angle * Math.PI) / 180,
      angleFactor = 0.65 + 0.35 * Math.cos(rad),
      skew = Math.sin(rad);
    for (const layer of seatLayers) {
      if (layer.plane.dataset.output !== main.dataset.display) continue;
      const counts = { green: 0, amber: 0, red: 0 };
      for (const line of layer.lines) {
        const depthFactor = 1 / (1 + (line.x - 0.5) * skew * 0.65);
        const ink = line.h * scale * depthFactor * angleFactor;
        const boost =
          line.c > 0 ? clamp(0.84 + 0.13 * Math.log2(line.c), 0.84, 1.2) : 1;
        const effective = ink * boost;
        let level =
          effective < hard || (line.c > 0 && line.c < lowContrast)
            ? "red"
            : effective < clear || (line.c > 0 && line.c < marginalContrast)
              ? "amber"
              : "green";
        if (line.r) {
          if (effective < 3.15 || line.c < 1.7) level = "red";
          else if (
            level === "green" &&
            (effective < (strict ? 6.8 : 5.8) ||
              line.c < (strict ? 3.8 : 3.05) ||
              line.p < 0.85)
          )
            level = "amber";
        }
        counts[level]++;
        if (level !== line.level) {
          line.level = level;
          line.node.dataset.level = level;
        }
      }
      const n = layer.lines.length;
      const msg = !n
        ? "No text detected"
        : counts.red + counts.amber === 0
          ? "All detected lines likely readable"
          : [
              counts.red ? counts.red + " very hard to read" : "",
              counts.amber ? counts.amber + " borderline" : "",
            ]
              .filter(Boolean)
              .join(" / ");
      if (layer.hint.textContent !== msg) layer.hint.textContent = msg;
    }
  }
  function update() {
    const value = Number(slider.value),
      x = value * 0.0215;
    const depth = Number(distance.value),
      z = 0.08 + depth * 0.015;
    const angle = (Math.atan2(x, z + 1.31) * 180) / Math.PI;
    const reach =
      depth < 15 ? "Near" : depth > 85 ? "Far" : "Distance " + depth + "%";
    distance.setAttribute("aria-valuetext", reach);
    main.style.setProperty("--seat-angle", (-angle).toFixed(2) + "deg");
    const scale = (1 - depth * 0.0052) * (1 - Math.abs(angle) * 0.0024);
    main.style.setProperty("--seat-scale", scale.toFixed(3));
    highlightSeat(angle, scale);
    const side = value === 0 ? "Center" : value < 0 ? "Left" : "Right";
    const text =
      value === 0
        ? "Center seat"
        : side + " seat, " + Math.round(Math.abs(angle)) + "°";
    slider.setAttribute("aria-valuetext", text);
    position.textContent = text;
    draw(x, z);
  }
  function syncDisplay(holdPage = false) {
    const line = toolbar.getBoundingClientRect().bottom + 10;
    const pinned = holdPage && toolbar.getBoundingClientRect().top <= 1;
    const anchor = pinned
      ? [...main.querySelectorAll("section[id]")].find(
          (s) => s.getBoundingClientRect().bottom > line,
        )
      : null;
    const prior = anchor?.getBoundingClientRect().top;
    const kind = displaySelector.value;
    main.dataset.display = kind;
    for (const section of main.querySelectorAll("section[data-variants]")) {
      const variant = section.querySelector('[data-output="' + kind + '"]');
      const flagged = variant && variant.dataset.flagged === "yes";
      section.classList.toggle("flagged", !!flagged);
      const option = jump.querySelector('option[value="' + section.id + '"]');
      if (option)
        option.textContent =
          "Slide " + section.dataset.page + (flagged ? " · check" : "");
    }
    update();
    if (anchor) {
      const offset = anchor.getBoundingClientRect().top - prior;
      if (Math.abs(offset) > 1) window.scrollBy(0, offset);
    }
  }
  let located = null;
  function clearLocation() {
    main.querySelectorAll(".locator").forEach((node) => node.remove());
    if (located) located.removeAttribute("aria-current");
    located = null;
  }
  main.addEventListener("click", (ev) => {
    const note = ev.target.closest(".note-jump");
    if (!note) return;
    const section = note.closest("section");
    const comparison = section.querySelector("details");
    if (!comparison) return;
    comparison.open = true;
    clearLocation();
    located = note;
    note.setAttribute("aria-current", "location");
    const ns = "http://www.w3.org/2000/svg";
    let first = null;
    for (const figure of comparison.querySelectorAll(".pair figure")) {
      const svg = document.createElementNS(ns, "svg");
      svg.classList.add("locator");
      svg.setAttribute("viewBox", "0 0 1000 1000");
      svg.setAttribute("preserveAspectRatio", "none");
      svg.setAttribute("aria-hidden", "true");
      for (const dims of note.dataset.boxes.split(";")) {
        const [l, t, r, b] = dims.split(",").map(Number);
        if (![l, t, r, b].every(Number.isFinite) || r <= l || b <= t) continue;
        const mark = document.createElementNS(ns, "rect");
        const x = Math.max(0, l - 2),
          y = Math.max(0, t - 2);
        mark.setAttribute("x", x);
        mark.setAttribute("y", y);
        mark.setAttribute("width", Math.min(1000 - x, r - l + 4));
        mark.setAttribute("height", Math.min(1000 - y, b - t + 4));
        svg.append(mark);
        if (!first) first = mark;
      }
      figure.append(svg);
    }
    if (first) {
      const box = first.getBoundingClientRect();
      const top =
        toolbar.getBoundingClientRect().top <= 1
          ? toolbar.getBoundingClientRect().bottom
          : toolbar.offsetHeight;
      const center = top + (window.innerHeight - top) * 0.42;
      window.scrollBy({
        top: box.top + box.height / 2 - center,
        behavior: "instant",
      });
    }
  });
  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape" && located) clearLocation();
  });
  slider.addEventListener("input", update);
  distance.addEventListener("input", update);
  strictCheck.addEventListener("change", update);
  displaySelector.addEventListener("change", () => syncDisplay(true));
  jump.addEventListener("change", () => {
    const section = document.getElementById(jump.value);
    if (section) {
      const details = section.querySelector("details");
      if (details) details.open = true;
      section.scrollIntoView({ block: "start", behavior: "instant" });
    }
    jump.value = "";
  });
  const setOffset = () =>
    main.style.setProperty("--toolbar-height", toolbar.offsetHeight + "px");
  if ("ResizeObserver" in window)
    new ResizeObserver(setOffset).observe(toolbar);
  setOffset();
  reset.addEventListener("click", () => {
    slider.value = 0;
    distance.value = 40;
    update();
  });
  syncDisplay();
})();
