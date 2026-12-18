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
  const limits = JSON.parse(main.dataset.limits);
  const defaultDistance = Number(main.dataset.defaultDistance);
  const distanceStep = Number(main.dataset.distanceStep);
  const seatLayers = [...main.querySelectorAll(".seat-plane")].map((plane) => {
    const section = plane.closest("section");
    return {
      plane,
      section,
      hint: plane.parentElement.previousElementSibling,
      heading: section.querySelector('small[data-output="' + plane.dataset.output + '"]'),
      notes: section.querySelector(".live-notes"),
      words: [...plane.querySelectorAll(".readability")].map((node) => ({
        node,
        text: node.dataset.word,
        box: node.dataset.box,
        run: node.dataset.run,
        h: Number(node.dataset.ink),
        c: Number(node.dataset.contrast),
        tone: node.dataset.tone,
        detail: Number(node.dataset.detail),
        x: (Number(node.getAttribute("x")) + Number(node.getAttribute("width")) / 2) / 1000,
      })),
    };
  });
  const strictCheck = document.querySelector("#strict-check");

  const toggle = document.querySelector("#show-highlights");
  const tip = document.querySelector("#word-tip");
  const tipName = tip.querySelector("strong");
  const tipScore = tip.querySelector("b");
  const tipReason = tip.querySelector(".tip-reason");
  const tipFix = tip.querySelector(".tip-fix");
  const wordMap = new WeakMap();
  let activeWord = null;
  let pinned = false;
  for (const layer of seatLayers) {
    for (const word of layer.words) {
      word.layer = layer;
      wordMap.set(word.node, word);
    }
  }

  // The weakest of size, contrast, and resolved detail determines the score.
  function rating(value, floor, hard, clear, top) {
    if (value <= hard) return 3 * clamp((value - floor) / (hard - floor), 0, 1);
    if (value <= clear) return 3 + 4 * (value - hard) / (clear - hard);
    return 8 + 2 * clamp((value - clear) / (top - clear), 0, 1);
  }
  function wordRating(effective, contrast, detail, limits, strict) {
    const [hard, clear, lowContrast, marginalContrast] = limits;
    const detailClear = strict ? 3.7 : 3.0;
    const detailLow = strict ? 1.9 : 1.65;
    const small = effective < clear;
    const weak = contrast > 0 && contrast < marginalContrast;
    const blurry = detail !== null && detail < detailClear;
    // A mild failure on one signal merits a closer look, not a red verdict.
    const nearlyGone = detail !== null && detail <= 1.18;
    const trulyTiny = effective < hard * 0.58;
    const corroborated = detail !== null && detail < detailLow
      && (effective < hard || (contrast > 0 && contrast < lowContrast));
    const level = nearlyGone || trulyTiny || corroborated ? "red"
      : small || weak || blurry ? "amber" : contrast > 0 && detail !== null ? "green" : "unknown";
    const sizeRating = rating(effective, 0, hard, clear, clear * 1.7);
    const contrastRating = contrast > 0
      ? rating(contrast, 1, lowContrast, marginalContrast, marginalContrast + 1.7)
      : null;
    const detailRating = detail === null ? null : rating(detail, 1, detailLow, detailClear, detailClear + 2);
    const raw = Math.round(Math.min(sizeRating, contrastRating ?? 10, detailRating ?? 10));
    const score = level === "unknown" ? NaN : level === "red" ? Math.min(raw, 3)
      : level === "amber" ? clamp(raw, 4, 7) : Math.max(raw, 8);
    return { level, score, small, weak, blurry, sizeRating, contrastRating };
  }
  function scoreColor(score) {
    const colors = [[188,37,42],[173,47,48],[179,101,17],[164,112,22],[35,121,69],[25,98,53]];
    const stops = [0,3,4,7,8,10];
    const i = stops.findIndex((end, index) => index > 0 && score <= end) - 1;
    const mix = (score - stops[i]) / (stops[i + 1] - stops[i]);
    return "rgb(" + colors[i].map((v, j) => Math.round(v + mix * (colors[i + 1][j] - v))).join(",") + ")";
  }
  function positionTip() {
    if (!activeWord || tip.hidden) return;
    const box = activeWord.node.getBoundingClientRect();
    if (!box.width || box.bottom <= 0 || box.top >= window.innerHeight) {
      tip.style.visibility = "hidden";
      return;
    }
    tip.style.visibility = "";
    const gap = 8;
    const { width, height } = tip.getBoundingClientRect();
    const maxLeft = Math.max(gap, window.innerWidth - width - gap);
    const maxTop = Math.max(gap, window.innerHeight - height - gap);
    const bar = toolbar.getBoundingClientRect();
    const minTop = bar.top <= 1 ? Math.min(maxTop, Math.max(gap, bar.bottom + gap)) : gap;
    const above = box.top - height - gap;
    tip.style.left = clamp((box.left + box.right - width) / 2, gap, maxLeft) + "px";
    tip.style.top = clamp(above >= minTop ? above : box.bottom + gap, minTop, maxTop) + "px";
  }
  function dismissTip() {
    if (activeWord) {
      activeWord.node.removeAttribute("data-tip-open");
      activeWord.node.removeAttribute("aria-describedby");
    }
    activeWord = null;
    pinned = false;
    tip.hidden = true;
  }
  function showTip(word, lock = false) {
    if (!word || !toggle.checked || !Number.isFinite(word.score)) return;
    if (activeWord && activeWord !== word) dismissTip();
    activeWord = word;
    pinned = lock;
    word.node.setAttribute("data-tip-open", "");
    word.node.setAttribute("aria-describedby", tip.id);
    tipName.textContent = word.text;
    tipScore.textContent = word.score + "/10";
    tipReason.textContent = word.reason;
    tipFix.textContent = word.fix;
    tip.style.setProperty("--word-color", word.color);
    tip.hidden = false;
    positionTip();
  }
  main.addEventListener("pointerover", (ev) => {
    if (ev.pointerType === "mouse" && !pinned) showTip(wordMap.get(ev.target));
  });
  main.addEventListener("pointerout", (ev) => {
    if (activeWord && wordMap.get(ev.target) === activeWord && !pinned
        && ev.pointerType === "mouse" && document.activeElement !== ev.target) dismissTip();
  });
  main.addEventListener("focusin", (ev) => {
    const word = wordMap.get(ev.target);
    if (word) showTip(word, activeWord === word && pinned);
  });
  main.addEventListener("focusout", (ev) => {
    if (!pinned && activeWord && wordMap.get(ev.target) === activeWord) dismissTip();
  });
  main.addEventListener("click", (ev) => {
    const word = wordMap.get(ev.target);
    if (word && word === activeWord && pinned) dismissTip();
    else if (word) showTip(word, true);
    else if (pinned) dismissTip();
  });
  main.addEventListener("keydown", (ev) => {
    const word = wordMap.get(ev.target);
    if (!word) return;
    if (ev.key === "Enter" || ev.key === " ") {
      ev.preventDefault();
      if (activeWord === word && pinned) dismissTip();
      else showTip(word, true);
      return;
    }
    const step = { ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1 }[ev.key];
    if (!step) return;
    ev.preventDefault();
    const words = word.layer.words;
    for (let i = words.indexOf(word) + step; i >= 0 && i < words.length; i += step) {
      const next = words[i];
      if (!Number.isFinite(next.score)) continue;
      word.node.setAttribute("tabindex", "-1");
      next.node.setAttribute("tabindex", "0");
      dismissTip();
      next.node.focus();
      break;
    }
  });
  toggle.addEventListener("change", dismissTip);
  window.addEventListener("scroll", positionTip, { passive: true });
  window.addEventListener("resize", positionTip);

  function fixFor(words, reason, sizeTarget) {
    if (reason === "contrast") {
      const tone = words[0].tone;
      if (tone === "darker") return "Darken the text or lighten its background.";
      if (tone === "lighter") return "Lighten the text or darken its background.";
      return "Give the text a solid, contrasting background.";
    }
    if (reason === "detail")
      return "Use larger or heavier text. For screenshots, replace blurry text with editable text.";
    const height = Math.min(...words.map((w) => w.effective));
    const percent = Math.ceil((sizeTarget / Math.max(height, 0.1) - 1) * 10) * 10;
    if (percent > 70) return "Shorten the line so the text can be much larger.";
    return "Increase the text size by about " + Math.max(10, percent) + "% for this seat.";
  }

  function updateNotes(panel, groups, sizeTarget, display) {
    const entries = [...groups.values()].map(({ words, reason }) => ({
      text: words.map((w) => w.text).join(" "),
      boxes: words.map((w) => w.box).join(";"),
      fix: fixFor(words, reason, sizeTarget),
    }));
    const signature = JSON.stringify([display, entries]);
    if (panel.dataset.signature === signature) return;
    if (located && panel.contains(located)) clearLocation();
    panel.dataset.signature = signature;
    panel.hidden = entries.length === 0;
    panel.querySelector(".notes-label span").textContent = entries.length;
    const list = panel.querySelector(".lines");
    const fragment = document.createDocumentFragment();
    for (const entry of entries) {
      const item = document.createElement("li");
      const button = document.createElement("button");
      const label = document.createElement("span");
      const suggestion = document.createElement("p");
      button.type = "button";
      button.className = "note-jump";
      button.dataset.boxes = entry.boxes;
      button.title = entry.text;
      button.setAttribute("aria-label", "Locate " + entry.text + " on the slide");
      label.textContent = entry.text.length <= 84 ? entry.text : entry.text.slice(0, 81).trimEnd() + "...";
      button.append(label);
      suggestion.className = "suggestion";
      suggestion.textContent = entry.fix;
      item.append(button, suggestion);
      fragment.append(item);
    }
    list.replaceChildren(fragment);
  }

  function highlightSeat(angle, scale) {
    const selectedLimits = limits[strictCheck.checked ? "strict" : "normal"];
    const clear = selectedLimits[1];
    const rad = (angle * Math.PI) / 180;
    const angleFactor = 0.65 + 0.35 * Math.cos(rad);
    const skew = Math.sin(rad);
    const display = main.dataset.display;
    let slidesToCheck = 0;
    for (const layer of seatLayers) {
      if (layer.plane.dataset.output !== display) continue;
      const counts = { green: 0, amber: 0, red: 0, unknown: 0 };
      const groups = new Map();
      for (const word of layer.words) {
        const depthFactor = 1 / (1 + (word.x - 0.5) * skew * 0.65);
        const effective = word.h * scale * depthFactor * angleFactor;
        const detail = word.detail > 0 ? 1 + (word.detail - 1) * scale * Math.min(depthFactor * angleFactor, 1.12) : null;
        const { level, score: valueScore, small, weak, blurry, sizeRating, contrastRating } =
          wordRating(effective, word.c, detail, selectedLimits, strictCheck.checked);
        word.score = valueScore;
        word.color = Number.isFinite(word.score) ? scoreColor(word.score) : "";
        word.effective = effective;
        word.reason = blurry ? "Letter detail is lost in this preview."
          : small && weak ? "Small type and weak contrast."
          : small ? "Small type at this seat." + (contrastRating === null ? " Contrast not measured." : "")
          : weak ? "Weak contrast at this seat." : "Likely readable from this seat.";
        word.fix = small || weak || blurry ? [
          blurry ? fixFor([word], "detail", clear) : "",
          small ? fixFor([word], "size", clear) : "",
          weak ? fixFor([word], "contrast", clear) : "",
        ].filter(Boolean).join(" ")
          : word.score === 10 ? "No change needed." : contrastRating < sizeRating
            ? "For more margin, make the text stand out more."
            : "For more margin, make the text a little larger.";
        const score = Number.isFinite(word.score) ? String(word.score) : "";
        if (word.node.dataset.score !== score) {
          word.node.dataset.score = score;
          word.node.style.setProperty("--word-color", word.color);
          if (score) {
            word.node.setAttribute("aria-label", word.text + ": " + score + " out of 10");
            word.node.removeAttribute("aria-hidden");
          } else {
            word.node.setAttribute("aria-hidden", "true");
            word.node.removeAttribute("aria-label");
            word.node.setAttribute("tabindex", "-1");
          }
        }
        counts[level]++;
        if (word.node.dataset.level !== level) word.node.dataset.level = level;
        for (const [reason, applies] of [["size", small], ["contrast", weak], ["detail", blurry && !small && !weak]]) {
          if (!applies) continue;
          const key = word.run + ":" + reason + ":" + (reason === "contrast" ? word.tone : "");
          if (!groups.has(key)) groups.set(key, { words: [], reason });
          groups.get(key).words.push({ ...word, effective });
        }
      }
      if (!layer.words.some((word) => word.node.getAttribute("tabindex") === "0")) {
        layer.words.find((word) => Number.isFinite(word.score))?.node.setAttribute("tabindex", "0");
      }
      const flagged = counts.red + counts.amber;
      if (flagged) slidesToCheck++;
      const label = flagged ? flagged + (flagged === 1 ? " word to check" : " words to check")
        : !layer.words.length ? "No text identified" : !counts.green ? "Contrast not scored" : "No issues found";
      layer.heading.textContent = label;
      layer.heading.dataset.flagged = flagged ? "yes" : "no";
      layer.section.classList.toggle("flagged", Boolean(flagged));
      const option = jump.querySelector('option[value="' + layer.section.id + '"]');
      if (option) option.textContent = "Slide " + layer.section.dataset.page + (flagged ? " - check" : "");
      layer.hint.textContent = ([
        counts.red ? counts.red + " likely hard to read" : "",
        counts.amber ? counts.amber + " worth checking" : "",
        counts.unknown ? counts.unknown + " not scored for contrast" : "",
      ].filter(Boolean).join(" / ")) || (layer.words.length ? "Checked text is likely clear" : "");
      updateNotes(layer.notes, groups, clear, display);
    }
    if (activeWord) {
      if (Number.isFinite(activeWord.score)) showTip(activeWord, pinned);
      else dismissTip();
    }
    const summary = main.querySelector('.summary [data-output="' + display + '"]');
    const caption = slidesToCheck + " of " + jump.querySelectorAll("option[value^=slide-]").length + " slides to check";
    if (summary && summary.textContent !== caption) summary.textContent = caption;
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
    const scale = (1 - depth * distanceStep) * (1 - Math.abs(angle) * 0.0024);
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
    dismissTip();
    main.dataset.display = kind;
    clearLocation();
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
    if (ev.key === "Escape") {
      dismissTip();
      if (located) clearLocation();
    }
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
    distance.value = defaultDistance;
    update();
  });
  syncDisplay();
})();
