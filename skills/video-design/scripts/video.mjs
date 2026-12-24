#!/usr/bin/env node
// Turns a storyboard.json into a designed HyperFrames composition, checks it, and renders it.
//
// The point is that the design does not depend on the model. A model writes words into a
// storyboard; type sizes, colour, spacing, layout and motion are decided here, so a small local
// model and a frontier one start from the same floor. A stronger model can edit index.html on top.
//
//   node video.mjs new    <dir>   start a project with an example storyboard
//   node video.mjs build  <dir>   storyboard.json -> index.html
//   node video.mjs check  <dir>   build, then run the HyperFrames checks (must pass before render)
//   node video.mjs stills <dir>   save one picture per scene, to look at
//   node video.mjs render <dir>   video.mp4, refused until check has passed on this exact version
//
// No dependencies: Node 22+, and npx fetches HyperFrames. ffmpeg and Chrome are needed to render.
import { createHash } from "node:crypto";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

export const HYPERFRAMES = "hyperframes@0.10.67";
const GSAP = "https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js";
const STATE = ".video-design.json";
const EXIT = 0.28; // seconds a scene takes to leave; the next one starts the moment it is gone

// ── design decisions ─────────────────────────────────────────────────────────
export const FORMATS = {
  // Portrait keeps every word clear of the caption bar and the button column that TikTok, Reels and
  // Shorts draw over the video, which is why the right and bottom margins are so deep.
  portrait: { w: 1080, h: 1920, box: { l: 134, r: 286, t: 310, b: 710 }, hero: 150, head: 84, body: 42, small: 34 },
  square: { w: 1080, h: 1080, box: { l: 84, r: 84, t: 92, b: 92 }, hero: 128, head: 70, body: 36, small: 29 },
  landscape: { w: 1920, h: 1080, box: { l: 140, r: 140, t: 110, b: 110 }, hero: 168, head: 92, body: 42, small: 32 },
};

export const THEMES = {
  midnight: { bg: "#070B13", lift: "#0E1728", card: ["#16233D", "#0C1424"], line: "#2A3B5E", ink: "#F1F5F9", dim: "#A3B3CC", accent: "#22D3EE", glow: "#1D4ED8" },
  glacier: { bg: "#06110F", lift: "#0B1F1C", card: ["#123430", "#0A1D1A"], line: "#23524A", ink: "#EEFBF7", dim: "#9CC2B8", accent: "#5EEAD4", glow: "#0F766E" },
  ember: { bg: "#120A08", lift: "#22120D", card: ["#3A1D14", "#1E100B"], line: "#613425", ink: "#FFF5EF", dim: "#D3AE9E", accent: "#FDBA74", glow: "#C2410C" },
  paper: { bg: "#F4F6F8", lift: "#FFFFFF", card: ["#FFFFFF", "#EDF1F6"], line: "#C6D0DC", ink: "#101826", dim: "#4A596E", accent: "#1D4ED8", glow: "#BFD3FF" },
};

const channel = (v) => (v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const luminance = (hex) => rgb(hex).map(channel).reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
export function contrast(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}
const alpha = (hex, a) => `rgba(${rgb(hex).join(",")},${a})`;

// Rough advance widths for Inter, in em. Deliberately a little wide: text that is slightly smaller
// than it could be looks fine, text that wraps one line too far does not.
const wide = (c) => /[MW@%]/.test(c) ? 0.92 : /[A-Z0-9#&+=<>]/.test(c) ? 0.69 : /[ilj.,:;'’|!()\[\]]/.test(c) ? 0.32
  : c === " " ? 0.28 : /[ftr\-"“”]/.test(c) ? 0.42 : c.charCodeAt(0) > 0x2e80 ? 1.02 : 0.6;
const widthOf = (text, mono) => mono ? [...text].length * 0.602 : [...text].reduce((s, c) => s + wide(c), 0);

export function lineCount(text, size, boxWidth, mono = false) {
  let lines = 1, x = 0;
  for (const word of text.split(/\s+/)) {
    const w = widthOf(word, mono) * size;
    if (w > boxWidth) return Infinity;
    const gap = x ? widthOf(" ", mono) * size : 0;
    if (x + gap + w > boxWidth) { lines += 1; x = w; } else x += gap + w;
  }
  return lines;
}

/** The largest size, between min and max, at which the text fits in `lines` lines. 0 when none does. */
export function fit(text, boxWidth, lines, max, min, mono = false) {
  for (let size = max; size >= min; size -= 2) if (lineCount(text, size, boxWidth, mono) <= lines) return size;
  return 0;
}

// ── the storyboard ───────────────────────────────────────────────────────────
// Each scene type: the fields it takes, with the most characters each may hold.
const POINT = { title: 26, note: 64 };
export const SCENES = {
  hook: { need: { line: 60 }, may: { kicker: 28, emphasis: 24 } },
  steps: { need: { headline: 48 }, may: {}, items: ["items", 2, 4, POINT] },
  features: { need: { headline: 48 }, may: {}, items: ["items", 3, 4, POINT] },
  compare: { need: { headline: 48 }, may: {}, sides: true },
  stat: { need: { value: 9, label: 70, source: 60 }, may: {} },
  terminal: { need: { command: 60 }, may: { headline: 48 }, lines: ["output", 1, 5, 32] },
  image: { need: { src: 200, headline: 48 }, may: { focus: 6 } },
  quote: { need: { text: 130, by: 48 }, may: {} },
  end: { need: { line: 40 }, may: { command: 44, url: 40 } },
};
const PLACEHOLDER = /lorem ipsum|\bTODO\b|\bTBD\b|\bXXX\b|your (headline|text|product|brand|company) here|\[[a-z ]+\]/i;
const TOP = new Set(["title", "format", "theme", "accent", "brand", "music", "scenes"]);

const words = (t) => String(t).split(/\s+/).filter(Boolean).length;
function strings(value) {
  if (typeof value === "string") return [value];
  if (value && typeof value === "object") return Object.values(value).flatMap(strings);
  return [];
}

function sceneWords(s) {
  const { type, src, seconds, ...rest } = s;
  return words(strings(rest).join(" "));
}

/** Long enough to read once at an easy pace, plus the time the entrance takes. */
export function secondsFor(s) {
  if (s.seconds) return s.seconds;
  const floor = { hook: 2.8, end: 3.4, stat: 3.6, image: 3.8 }[s.type] ?? 4.2;
  return Math.round(Math.min(8, Math.max(floor, 1.5 + sceneWords(s) * 0.27)) * 10) / 10;
}

/** Everything wrong with a storyboard, as sentences a model can act on. Empty means it is ready. */
export function problems(board, dir = ".") {
  const out = [];
  if (!board || typeof board !== "object" || Array.isArray(board)) return ["storyboard.json must be one JSON object"];
  const text = (where, value, limit) => {
    if (typeof value !== "string" || !value.trim()) { out.push(`${where} is missing: write it as text`); return; }
    const n = [...value.trim()].length;
    if (n > limit) out.push(`${where} is ${n} characters and the limit is ${limit}: shorten it by ${n - limit}`);
    if (PLACEHOLDER.test(value)) out.push(`${where} still holds placeholder text: ${JSON.stringify(value.slice(0, 40))}`);
  };
  const asset = (where, value) => {
    if (typeof value !== "string" || !value) return;
    if (/^[a-z]+:|^[\\/]/i.test(value) || value.split(/[\\/]/).includes("..")) {
      out.push(`${where} must be a file inside the project, like "assets/screen.png"`);
    } else if (!fs.existsSync(path.join(dir, value))) out.push(`${where}: there is no file at ${value}. Copy it into the project first`);
  };
  for (const key of Object.keys(board)) if (!TOP.has(key)) out.push(`"${key}" is not a storyboard field. Use: ${[...TOP].join(", ")}`);
  text("title", board.title, 80);
  if (!FORMATS[board.format]) out.push(`format must be one of: ${Object.keys(FORMATS).join(", ")}`);
  if (!THEMES[board.theme]) out.push(`theme must be one of: ${Object.keys(THEMES).join(", ")}`);
  if (board.brand !== undefined) text("brand", board.brand, 24);
  if (board.music !== undefined) asset("music", board.music);
  if (board.accent !== undefined) {
    if (!/^#[0-9a-f]{6}$/i.test(board.accent)) out.push('accent must be a colour like "#22D3EE"');
    else if (THEMES[board.theme]) {
      const t = THEMES[board.theme];
      const worst = Math.min(...[t.bg, t.lift, ...t.card].map((c) => contrast(board.accent, c)));
      if (worst < 4.5) out.push(`accent ${board.accent} is too close to the ${board.theme} background to read (${worst.toFixed(1)}:1, needs 4.5:1). Pick a ${luminance(t.bg) > 0.5 ? "darker" : "lighter"} colour or leave accent out`);
    }
  }
  const scenes = board.scenes;
  if (!Array.isArray(scenes) || scenes.length < 3) return [...out, "scenes must be a list of at least 3 scenes"];
  if (scenes.length > 9) out.push(`there are ${scenes.length} scenes and the limit is 9: cut the weakest ones`);
  scenes.forEach((s, i) => {
    const at = `scene ${i + 1}`;
    const spec = s && SCENES[s.type];
    if (!spec) { out.push(`${at}: type must be one of ${Object.keys(SCENES).join(", ")}`); return; }
    const where = `${at} (${s.type})`;
    const allowed = new Set(["type", "seconds", ...Object.keys(spec.need), ...Object.keys(spec.may)]);
    if (spec.items) allowed.add(spec.items[0]);
    if (spec.lines) allowed.add(spec.lines[0]);
    if (spec.sides) { allowed.add("before"); allowed.add("after"); }
    for (const key of Object.keys(s)) if (!allowed.has(key)) out.push(`${where}: "${key}" is not a field here. Use: ${[...allowed].join(", ")}`);
    for (const [key, limit] of Object.entries(spec.need)) text(`${where} ${key}`, s[key], limit);
    for (const [key, limit] of Object.entries(spec.may)) if (s[key] !== undefined) text(`${where} ${key}`, s[key], limit);
    if (spec.items) {
      const [key, lo, hi, point] = spec.items;
      const list = Array.isArray(s[key]) ? s[key] : [];
      if (list.length < lo || list.length > hi) out.push(`${where} needs ${lo} to ${hi} ${key}, it has ${list.length}`);
      list.forEach((item, n) => {
        text(`${where} item ${n + 1} title`, item?.title, point.title);
        if (item?.note !== undefined) text(`${where} item ${n + 1} note`, item.note, point.note);
      });
    }
    if (spec.lines) {
      const [key, lo, hi, limit] = spec.lines;
      const list = Array.isArray(s[key]) ? s[key] : [];
      if (list.length < lo || list.length > hi) out.push(`${where} needs ${lo} to ${hi} lines of ${key}, it has ${list.length}`);
      list.forEach((line, n) => text(`${where} ${key} line ${n + 1}`, line, limit));
    }
    if (spec.sides) for (const side of ["before", "after"]) {
      text(`${where} ${side}.label`, s[side]?.label, 18);
      const list = Array.isArray(s[side]?.points) ? s[side].points : [];
      if (list.length < 1 || list.length > 3) out.push(`${where} ${side}.points needs 1 to 3 lines, it has ${list.length}`);
      list.forEach((line, n) => text(`${where} ${side} point ${n + 1}`, line, 38));
    }
    if (s.seconds !== undefined && !(typeof s.seconds === "number" && s.seconds >= 2 && s.seconds <= 12)) out.push(`${where}: seconds must be a number from 2 to 12, or left out`);
    if (s.type === "image") {
      asset(`${where} src`, s.src);
      if (s.focus !== undefined && !["left", "center", "right"].includes(s.focus)) out.push(`${where} focus must be left, center or right`);
    }
    if (s.type === "hook" && s.emphasis && !String(s.line).includes(s.emphasis)) out.push(`${where}: emphasis must be words copied exactly from line`);
    if (s.type === "stat" && typeof s.value === "string" && !/\d/.test(s.value)) out.push(`${where} value must contain a number`);
    if (s.type === "end" && s.command && s.url) out.push(`${where}: give one next step, either command or url`);
    if (i && s.type === scenes[i - 1]?.type) out.push(`${at} repeats the ${s.type} layout from scene ${i}: use a different type or merge them`);
  });
  if (scenes[0]?.type !== "hook") out.push("scene 1 must be a hook");
  if (scenes.at(-1)?.type !== "end") out.push("the last scene must be an end scene");
  if (!out.length) {
    const total = scenes.reduce((t, s) => t + secondsFor(s), 0);
    if (total > 60) out.push(`the video is ${total.toFixed(0)} seconds and the limit is 60: cut a scene`);
    try { compose(board, dir); } catch (e) { out.push(e.message); }
  }
  return out;
}

/** [width, height] of a PNG or JPEG, or null when it is some other format. */
export function imageSize(file) {
  let b;
  try { b = fs.readFileSync(file); } catch { return null; }
  if (b.length > 24 && b.readUInt32BE(0) === 0x89504e47) return [b.readUInt32BE(16), b.readUInt32BE(20)];
  if (b.length > 4 && b.readUInt16BE(0) === 0xffd8) {
    for (let i = 2; i + 9 < b.length && b[i] === 0xff; i += 2 + b.readUInt16BE(i + 2)) {
      const kind = b[i + 1];
      if (kind >= 0xc0 && kind <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(kind)) return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)];
    }
  }
  return null;
}

// ── scenes ───────────────────────────────────────────────────────────────────
const esc = (t) => String(t).trim().replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const split = (t) => esc(t).split(/\s+/).map((w) => `<span class="w" data-layout-allow-overflow><span class="wi">${w}</span></span>`).join(" ");

function sized(where, text, width, lines, max, min, mono) {
  const size = fit(String(text).trim(), width, lines, max, min, mono);
  if (!size) throw new Error(`${where} does not fit on screen: use shorter words or fewer of them`);
  return size;
}

// Each builder returns the markup, the motion (as lines of GSAP; `t` is when the scene starts) and
// where the ring behind it should settle, as a fraction of the frame. Every scene type moves in its
// own way, because the same fade on every scene is what makes a video look generated.
const BUILD = {
  hook(s, c) {
    const size = sized(`${c.at} line`, s.line, c.width - 40, c.tall ? 6 : 3, c.f.hero, 64);
    const [pre, post] = s.emphasis ? [s.line.slice(0, s.line.indexOf(s.emphasis)), s.line.slice(s.line.indexOf(s.emphasis) + s.emphasis.length)] : [s.line, ""];
    const line = [pre.trim() && split(pre), s.emphasis && `<span class="em">${split(s.emphasis)}</span>`, post.trim() && (/^\s/.test(post) || !s.emphasis ? "" : "\u2060") + split(post)].filter(Boolean).join(" ").replace(" \u2060", "");
    return {
      align: "flex-end", ring: [0.82, 0.2, 1],
      html: `${s.kicker ? `<div class="pill"><i></i>${esc(s.kicker)}</div>` : ""}<h1 class="hero" style="font-size:${size}px">${line}</h1>`,
      // The first frame is the thumbnail, so the words are already on screen in it.
      js: `tl.fromTo(q(".wi"), {yPercent: 14}, {yPercent: 0, duration: .7, stagger: .035, ease: "power3.out"}, t);
${s.kicker ? `tl.fromTo(q(".pill"), {x: -24}, {x: 0, duration: .6, ease: "power3.out"}, t);` : ""}
tl.fromTo(q(".hero"), {scale: 1}, {scale: 1.035, duration: d, ease: "none", transformOrigin: "0% 100%"}, t);`,
    };
  },
  steps(s, c) {
    const row = c.wideFrame;
    return {
      align: "center", ring: [0.08, 0.72, 0.8],
      html: `${c.headline(s)}<ol class="steps ${row ? "row" : ""}" style="--n:${s.items.length}"><b class="rail"></b>${s.items.map((p, i) =>
        `<li><span class="num">${i + 1}</span><div><h3>${esc(p.title)}</h3>${p.note ? `<p>${esc(p.note)}</p>` : ""}</div></li>`).join("")}</ol>`,
      js: `tl.fromTo(q(".rail"), {${row ? "scaleX" : "scaleY"}: 0}, {${row ? "scaleX" : "scaleY"}: 1, duration: Math.min(2.4, d * .5), ease: "power1.inOut"}, t + .5);
q("li").forEach((li, i, all) => {
  const at = t + .45 + i * Math.min(2.4, d * .5) / all.length;
  tl.fromTo(li.querySelector(".num"), {scale: 0}, {scale: 1, duration: .45, ease: "back.out(2)"}, at);
  tl.fromTo(li.querySelector("div"), {opacity: 0, ${row ? "y: 36" : "x: 48"}}, {opacity: 1, ${row ? "y" : "x"}: 0, duration: .5, ease: "power3.out"}, at + .08);
});`,
    };
  },
  features(s, c) {
    return {
      align: "center", ring: [0.9, 0.55, 0.9],
      html: `${c.headline(s)}<div class="bento n${s.items.length}">${s.items.map((p) => `<div class="card"><i class="dot"></i><div><h3>${esc(p.title)}</h3>${p.note ? `<p>${esc(p.note)}</p>` : ""}</div></div>`).join("")}</div>`,
      js: `q(".card").forEach((el, i) => tl.fromTo(el, {opacity: 0, scale: .82, y: 40}, {opacity: 1, scale: 1, y: 0, duration: .6, ease: "back.out(1.3)"}, t + .4 + i * .22));
q(".dot").forEach((el, i) => tl.fromTo(el, {scale: 0}, {scale: 1, duration: .4, ease: "back.out(3)"}, t + .75 + i * .22));`,
    };
  },
  compare(s, c) {
    const side = (k, o) => `<div class="side ${k}"><h3><i></i>${esc(o.label)}</h3><ul>${o.points.map((p) => `<li>${esc(p)}</li>`).join("")}</ul></div>`;
    const axis = c.wideFrame ? "x" : "y";
    return {
      align: "center", ring: c.wideFrame ? [0.75, 0.6, 0.8] : [0.6, 0.72, 0.8],
      html: `${c.headline(s)}<div class="versus">${side("before", s.before)}${side("after", s.after)}</div>`,
      js: `tl.fromTo(q(".before"), {opacity: 0, ${axis}: -50}, {opacity: 1, ${axis}: 0, duration: .55, ease: "power3.out"}, t + .35);
tl.fromTo(q(".after"), {clipPath: "inset(${c.wideFrame ? "0% 100% 0% 0%" : "0% 0% 100% 0%"} round 32px)"}, {clipPath: "inset(0% 0% 0% 0% round 32px)", duration: .8, ease: "power3.inOut"}, t + d * .32);
tl.fromTo(q(".after li"), {x: 30}, {x: 0, duration: .5, stagger: .12, ease: "power3.out"}, t + d * .32 + .35);`,
    };
  },
  stat(s, c) {
    const size = sized(`${c.at} value`, s.value, c.width, 1, c.tall ? 330 : 360, 120);
    const [, pre, num, post] = s.value.trim().match(/^(\D*)([\d.,]*\d)(.*)$/);
    const plain = num.replace(/,/g, "");
    const countable = /^\d+(\.\d+)?$/.test(plain) && Number(plain) > 0;
    const places = (plain.split(".")[1] || "").length;
    return {
      align: "center", ring: [0.5, 0.45, 1.25],
      html: `<div class="value" style="font-size:${size}px" aria-label="${esc(s.value)}">${esc(pre)}<span class="n">${esc(num)}</span>${esc(post)}</div><div class="bar"></div><p class="label">${esc(s.label)}</p><p class="source">Source: ${esc(s.source)}</p>`,
      js: `${countable ? `{ const el = q(".n")[0], o = {v: 0};
  const show = () => { el.textContent = o.v >= ${plain} ? ${JSON.stringify(num)} : o.v.toLocaleString("en-US", {minimumFractionDigits: ${places}, maximumFractionDigits: ${places}, useGrouping: ${num.includes(",")}}); };
  tl.to(o, {v: ${plain}, duration: 1.3, ease: "power3.out", onUpdate: show}, t + .15); }` : `tl.fromTo(q(".n"), {scale: .8}, {scale: 1, duration: .7, ease: "back.out(1.6)"}, t + .1);`}
tl.fromTo(q(".bar"), {scaleX: 0}, {scaleX: 1, duration: 1.3, ease: "power3.out"}, t + .15);
tl.fromTo(q(".label"), {opacity: 0, y: 28}, {opacity: 1, y: 0, duration: .5, ease: "power3.out"}, t + .8);
tl.fromTo(q(".source"), {opacity: 0}, {opacity: 1, duration: .5}, t + 1.2);`,
    };
  },
  terminal(s, c) {
    const inner = c.width - (c.tall ? 36 : 52) * 2 - 4;
    const size = sized(`${c.at} command`, `$ ${s.command}`, inner, 2, c.f.body + 2, 28, true);
    const small = sized(`${c.at} output`, s.output.reduce((a, b) => ([...b].length > [...a].length ? b : a)), inner - 34, 1, c.f.small + 2, 28, true);
    return {
      align: "center", ring: [0.2, 0.3, 0.9],
      html: `${s.headline ? c.headline(s) : ""}<div class="term"><div class="chrome"><i></i><i></i><i></i></div><pre class="cmd" style="font-size:${size}px"><b>$</b> ${[...s.command.trim()].map((ch) => `<span class="ch">${esc(ch) || " "}</span>`).join("")}</pre>${s.output.map((l) => `<pre class="out" style="font-size:${small}px"><i></i>${esc(l)}</pre>`).join("")}</div>`,
      js: `tl.fromTo(q(".term"), {y: 70, opacity: 0}, {y: 0, opacity: 1, duration: .55, ease: "power3.out"}, t + .1);
const typed = Math.min(1.5, d * .32);
q(".ch").forEach((el, i, all) => tl.set(el, {visibility: "visible"}, t + .55 + i * typed / all.length));
q(".out").forEach((el, i) => tl.fromTo(el, {opacity: 0, x: -14}, {opacity: 1, x: 0, duration: .3, ease: "power2.out"}, t + .75 + typed + i * .24));`,
    };
  },
  image(s, c) {
    // A wide screenshot shrunk to fit a tall frame is unreadable, so it fills the width and is
    // cropped at the sides instead; `focus` picks the part to keep. A tall one is shown whole.
    const [w, h] = imageSize(path.join(c.dir, s.src)) ?? [16, 9];
    const room = c.f.h - c.f.box.t - c.f.box.b - (c.tall ? 330 : 230);
    const least = c.tall ? 520 : c.wideFrame ? 480 : 440;
    const high = Math.round(Math.max(least, Math.min(room, c.width * h / w)));
    const look = h / w > room / c.width * 1.15 ? `height:${room}px;width:auto` : `width:100%;height:${high}px;object-fit:cover;object-position:${s.focus ?? "center"} top;transform-origin:${s.focus ?? "center"} top`;
    return {
      align: "center", ring: [0.5, 0.6, 1.1],
      html: `${c.headline(s)}<div class="stage"><div class="shot"><img src="${esc(s.src)}" alt="" style="${look}"></div></div>`,
      js: `tl.fromTo(q(".shot"), {opacity: 0, y: 120, rotationX: 24}, {opacity: 1, y: 0, rotationX: 0, duration: 1, ease: "power3.out"}, t + .2);
tl.fromTo(q(".shot img"), {scale: 1}, {scale: 1.06, duration: d - .2, ease: "none"}, t + .2);`,
    };
  },
  quote(s, c) {
    const size = sized(`${c.at} text`, s.text, c.width - 84, c.tall ? 8 : 5, c.f.head + 8, 40);
    return {
      align: "center", ring: [0.15, 0.2, 0.7],
      html: `<blockquote><b></b><p style="font-size:${size}px">${split(s.text)}</p><footer>${esc(s.by)}</footer></blockquote>`,
      js: `tl.fromTo(q("blockquote > b"), {scaleY: 0}, {scaleY: 1, duration: .9, ease: "power3.inOut"}, t + .1);
tl.fromTo(q(".wi"), {opacity: 0}, {opacity: 1, duration: .3, stagger: Math.min(.09, d * .4 / q(".wi").length), ease: "none"}, t + .3);
tl.fromTo(q("footer"), {opacity: 0, x: -20}, {opacity: 1, x: 0, duration: .5, ease: "power3.out"}, t + d * .5);`,
    };
  },
  end(s, c) {
    const size = sized(`${c.at} line`, s.line, c.width - 40, c.tall ? 4 : 2, c.f.hero, 60);
    const next = s.command || s.url;
    const nextSize = next ? sized(`${c.at} ${s.command ? "command" : "url"}`, next, c.width - 110, 1, c.f.body + 4, 24, true) : 0;
    return {
      align: "center", ring: [0.5, 0.5, 1.5],
      html: `${c.brand ? `<div class="sign">${esc(c.brand)}</div>` : ""}<h2 class="hero" style="font-size:${size}px">${split(s.line)}</h2>${next ? `<div class="next" style="font-size:${nextSize}px">${s.command ? "<b>$</b> " : ""}${esc(next)}</div>` : ""}`,
      js: `tl.fromTo(q(".wi"), {yPercent: 110}, {yPercent: 0, duration: .7, stagger: .06, ease: "power4.out"}, t + .1);
${c.brand ? `tl.fromTo(q(".sign"), {opacity: 0}, {opacity: 1, duration: .5}, t + .2);` : ""}
${next ? `tl.fromTo(q(".next"), {opacity: 0, scale: .9}, {opacity: 1, scale: 1, duration: .6, ease: "back.out(1.5)"}, t + .7);` : ""}`,
    };
  },
};

const css = (f, t, box) => `
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:${f.w}px;height:${f.h}px;overflow:hidden;background:${t.bg}}
#root{position:relative;width:${f.w}px;height:${f.h}px;overflow:hidden;color:${t.ink};font-family:Inter,sans-serif;-webkit-font-smoothing:antialiased}
#ground{position:absolute;inset:0;background:linear-gradient(165deg,${t.lift},${t.bg} 62%)}
#light{position:absolute;left:0;top:0;width:1500px;height:1500px;margin:-750px 0 0 -750px;background:radial-gradient(circle,${alpha(t.glow, 0.42)},${alpha(t.glow, 0.12)} 42%,${alpha(t.glow, 0)} 68%)}
#ring{position:absolute;left:0;top:0;width:900px;height:900px;margin:-450px 0 0 -450px;border-radius:50%;border:2px solid ${alpha(t.accent, 0.34)}}
#ring::before,#ring::after{content:"";position:absolute;border-radius:50%;inset:-96px;border:2px solid ${alpha(t.accent, 0.16)}}
#ring::after{inset:-230px;border-color:${alpha(t.accent, 0.08)}}
.scene{position:absolute;inset:0;padding:${box.t}px ${box.r}px ${box.b}px ${box.l}px;display:flex;flex-direction:column}
h1,h2,h3{font-weight:700;text-wrap:balance}
.hero{max-width:${f.w - box.l - box.r - 40}px;line-height:1.06;letter-spacing:-.035em}
.w{display:inline-block;vertical-align:top;overflow:hidden;padding:.06em .04em .2em;margin:-.06em -.04em -.2em}
.wi{display:inline-block}
.em{color:${t.accent}}
.pill{align-self:flex-start;display:flex;align-items:center;gap:16px;padding:14px 26px 14px 22px;margin-bottom:40px;border-radius:99px;border:2px solid ${t.line};background:${t.lift};font:500 ${f.small}px/1.2 Inter,sans-serif;color:${t.ink}}
.pill i,.side h3 i{flex:none;width:14px;height:14px;border-radius:50%;background:${t.accent}}
.headline{line-height:1.1;letter-spacing:-.028em;margin-bottom:${f.h > f.w ? 56 : 52}px}
h3{font-size:${f.body + 4}px;line-height:1.2;letter-spacing:-.012em}
p{font-size:${f.small + 2}px;line-height:1.4;color:${t.dim};margin-top:10px;text-wrap:pretty}
.steps{position:relative;list-style:none;display:flex;flex-direction:column;gap:${f.h > f.w ? 64 : 34}px}
.steps li{position:relative;display:flex;gap:36px;align-items:flex-start}
.steps li>div{padding-top:12px}
.num{flex:none;width:76px;height:76px;border-radius:50%;display:grid;place-items:center;background:${t.accent};color:${contrast(t.accent, "#FFFFFF") > contrast(t.accent, "#07101D") ? "#FFFFFF" : "#07101D"};font:700 34px/1 "JetBrains Mono",monospace}
.rail{position:absolute;left:36px;top:38px;bottom:90px;width:4px;background:${t.line};transform-origin:0 0}
.steps.row{flex-direction:row;gap:48px}
.steps.row li{flex:1 1 0;flex-direction:column}
.steps.row .rail{left:38px;top:36px;bottom:auto;height:4px;width:calc(100% * (var(--n) - 1) / var(--n))}
.bento{display:grid;gap:24px;grid-template-columns:repeat(2,1fr)}
.card{min-height:${f.h > f.w ? 200 : 220}px;padding:${f.h > f.w ? 28 : 34}px;display:flex;flex-direction:column;justify-content:space-between;gap:24px;border-radius:32px;border:2px solid ${t.line};background:linear-gradient(155deg,${t.card[0]},${t.card[1]})}
.bento.n3 .card:first-child,.bento.n4 .card:nth-child(1){border-color:${alpha(t.accent, 0.55)}}
.bento.n3 .card:first-child{grid-column:1/-1}
${f.w > f.h ? `.bento.n3{grid-template-columns:1.35fr 1fr;grid-auto-rows:1fr}.bento.n3 .card:first-child{grid-column:1;grid-row:1/3}.bento.n4{grid-template-columns:1.35fr 1fr}` : ""}
.card:first-child h3{font-size:${Math.round(f.body * (f.w > f.h ? 1.45 : 1.2))}px}
.dot{width:20px;height:20px;border-radius:50%;background:${t.accent}}
.versus{display:grid;gap:28px;${f.w > f.h ? "grid-template-columns:1fr 1.15fr" : ""}}
.side{padding:${f.h > f.w ? "30px 38px" : "40px 44px"};border-radius:32px;border:2px solid ${t.line};background:${t.lift}}
.side h3{display:flex;align-items:center;gap:18px;margin-bottom:${f.h > f.w ? 16 : 24}px}
.side ul{list-style:none;display:grid;gap:${f.h > f.w ? 8 : 14}px;font-size:${f.small + 4}px;line-height:1.35}
.before,.before h3{color:${t.dim}}
.before h3 i{background:${t.dim}}
.after{border-color:${alpha(t.accent, 0.6)};background:linear-gradient(155deg,${t.card[0]},${t.card[1]})}
/* a scene that carries a lot of words gets smaller type instead of running past its box */
.dense h3,.dense .card:first-child h3{font-size:${f.small}px}
.dense p,.dense .side ul{font-size:28px;line-height:1.3}
.dense p{margin-top:6px}
.dense .side ul{gap:8px}
.dense .side{padding:26px 34px}
.dense .side h3{margin-bottom:14px}
.dense .versus,.dense .bento{gap:16px}
.dense .card{padding:24px;min-height:0;gap:14px}
.dense .steps{gap:20px}
.dense .headline{margin-bottom:36px}
.value{font-weight:700;line-height:1;letter-spacing:-.055em;white-space:nowrap;font-variant-numeric:tabular-nums}
.bar{height:8px;width:100%;margin:36px 0 40px;border-radius:9px;background:${t.accent};transform-origin:0 0}
.label{font-size:${f.body + 14}px;line-height:1.25;color:${t.ink};margin:0;font-weight:500}
.source{font-size:${Math.max(28, f.small - 4)}px;margin-top:26px}
.term{border-radius:28px;border:2px solid ${t.line};background:${luminance(t.bg) > 0.5 ? "#101826" : t.bg};color:#F1F5F9;padding:0 ${f.h > f.w ? 36 : 52}px 46px}
.chrome{display:flex;gap:12px;padding:28px 0 34px;margin-left:${f.h > f.w ? 0 : -18}px}
.chrome i{width:18px;height:18px;border-radius:50%;background:#3B4A63}
pre{font-family:"JetBrains Mono",monospace;line-height:1.5;white-space:pre-wrap;text-wrap:balance}
pre b{color:${luminance(t.bg) > 0.5 ? "#7DD3FC" : t.accent}}
.cmd{font-weight:500}
.ch{visibility:hidden}
.out{margin-top:18px;color:#B6C4DA;display:flex;align-items:center;gap:22px}
.out i{flex:none;width:12px;height:12px;border-radius:50%;background:${luminance(t.bg) > 0.5 ? "#7DD3FC" : t.accent}}
.stage{perspective:1600px;display:flex;justify-content:center;min-height:0}
.shot{overflow:hidden;transform-origin:50% 100%;border-radius:28px;border:2px solid ${t.line};background:${t.lift};max-width:100%}
.shot img{display:block;transform-origin:center top}
blockquote{position:relative;padding-left:48px}
blockquote>b{position:absolute;left:0;top:10px;bottom:6px;width:8px;border-radius:9px;background:${t.accent};transform-origin:0 0}
blockquote p{color:${t.ink};line-height:1.2;letter-spacing:-.022em;font-weight:500;margin:0}
footer{margin-top:40px;font-size:${f.body}px;color:${t.dim}}
.sign{font:700 ${f.body + 6}px/1.2 Inter,sans-serif;color:${t.accent};margin-bottom:32px}
.next{align-self:flex-start;margin-top:52px;padding:28px 44px;border-radius:24px;border:2px solid ${alpha(t.accent, 0.6)};background:linear-gradient(155deg,${t.card[0]},${t.card[1]});font-family:"JetBrains Mono",monospace;font-weight:500;white-space:nowrap}
.next b{color:${t.accent}}
`;

/** The whole composition as one HTML string. Same storyboard in, same bytes out. */
export function compose(board, dir = ".") {
  const f = FORMATS[board.format];
  const t = { ...THEMES[board.theme], ...(board.accent ? { accent: board.accent } : {}) };
  const width = f.w - f.box.l - f.box.r;
  let at = 0;
  const scenes = board.scenes.map((s, i) => {
    const c = {
      dir, f, width, at: `scene ${i + 1} (${s.type})`, brand: board.brand, tall: f.h > f.w, wideFrame: f.w > f.h,
      dense: (x) => f.h > f.w && Boolean(SCENES[x.type].items || SCENES[x.type].sides) && sceneWords(x) > (x.type === "features" ? 34 : 40),
      headline: (x) => `<h2 class="headline" style="font-size:${sized(`scene ${i + 1} (${s.type}) headline`, x.headline, width, f.h > f.w ? 3 : 2, c.dense(x) ? 64 : c.tall && SCENES[x.type].sides ? 76 : f.head, 44)}px">${split(x.headline)}</h2>`,
    };
    const last = i === board.scenes.length - 1;
    const d = secondsFor(s);
    const made = { ...BUILD[s.type](s, c), id: `s${i + 1}`, type: s.type, start: at, d, last, dense: c.dense(s), head: Boolean(s.headline) };
    at = Math.round((at + d) * 100) / 100;
    return made;
  });
  const total = at;
  const spot = (r) => `x: ${Math.round(r[0] * f.w)}, y: ${Math.round(r[1] * f.h)}`;
  const html = scenes.map((s, i) => {
    return `      <section id="${s.id}" class="scene clip${s.dense ? " dense" : ""}" data-start="${s.start}" data-duration="${s.d}" data-track-index="${3 + (i % 2)}" style="justify-content:${s.align}">${s.html}</section>`;
  }).join("\n");
  const js = scenes.map((s, i) => `
      // scene ${i + 1}: ${s.type}
      { const t = ${s.start}, d = ${s.d}, q = (sel) => gsap.utils.toArray("#${s.id} " + sel);
${s.head ? `tl.fromTo(q(".headline .wi"), {yPercent: 110}, {yPercent: 0, duration: .55, stagger: .03, ease: "power4.out"}, t + .05);\n` : ""}${s.js}
${i ? `tl.to("#ring", {${spot(s.ring)}, scale: ${s.ring[2]}, duration: 1.1, ease: "power3.inOut"}, t - .25);
tl.to("#light", {${spot([s.ring[0] * 0.8 + 0.1, s.ring[1]])}, duration: 1.4, ease: "power2.inOut"}, t - .25);` : ""}
tl.to("#ring", {x: "${i % 2 ? "-" : "+"}=46", scale: "+=.09", duration: Math.max(.5, d - 1.2), ease: "none"}, t + .9);
${s.last ? "" : `tl.to("#${s.id}", {${i % 2 ? "x: -40" : "y: -40"}, opacity: 0, duration: ${EXIT}, ease: "power2.in"}, t + d - ${EXIT});`}
      }`).join("\n");
  const music = board.music ? `\n      <audio id="music" src="${esc(board.music)}" data-start="0" data-duration="${total}" data-track-index="9" data-volume="0.5" data-fade-in="0.4" data-fade-out="1.2"></audio>` : "";
  return `<!doctype html>
<html lang="en" data-resolution="${board.format}">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=${f.w}, height=${f.h}" />
    <title>${esc(board.title)}</title>
    <script src="${GSAP}"></script>
    <style>${css(f, t, f.box)}</style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="${total}" data-width="${f.w}" data-height="${f.h}">
      <div id="ground"></div>
      <div id="light" data-layout-ignore></div>
      <div id="ring" data-layout-ignore></div>
${html}${music}
    </div>
    <script>
      window.__timelines = window.__timelines || {};
      const tl = gsap.timeline({ paused: true });
      gsap.set("#ring", {${spot(scenes[0].ring)}, scale: ${scenes[0].ring[2]}});
      gsap.set("#light", {${spot([scenes[0].ring[0] * 0.8 + 0.1, scenes[0].ring[1]])}});
      tl.to("#ring", {rotation: 40, duration: ${total}, ease: "none"}, 0);
${js}
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
`;
}

// ── commands ─────────────────────────────────────────────────────────────────
const EXAMPLE = {
  title: "Example: replace every line with your own", format: "portrait", theme: "midnight", brand: "Bot Forge",
  scenes: [
    { type: "hook", kicker: "Hermes Agent", line: "One sentence. One working Bot.", emphasis: "working Bot." },
    { type: "terminal", headline: "Ask for a teammate", command: "make me a bot that writes X posts", output: ["name and face", "memory and tools", "its own chat"] },
    { type: "steps", headline: "What happens next", items: [
      { title: "It checks the roster", note: "No second Bot for the same job" },
      { title: "It writes the role", note: "One clear job, in plain words" },
      { title: "It says hello", note: "The new Bot introduces itself" }] },
    { type: "end", line: "Build your first Bot", command: "hermes plugins install bot-forge" },
  ],
};

const hash = (text) => createHash("sha256").update(text).digest("hex").slice(0, 24);
const read = (file) => fs.existsSync(file) ? fs.readFileSync(file, "utf8") : null;
class Stop extends Error {}

function state(dir, changes) {
  const file = path.join(dir, STATE);
  let now = {};
  try { now = JSON.parse(read(file) ?? "{}"); } catch { /* a damaged state file only means checking again */ }
  if (changes) fs.writeFileSync(file, JSON.stringify(now = { ...now, ...changes }, null, 2) + "\n");
  return now;
}

/** Everything a render depends on: the page and the files in assets/. */
function fingerprint(dir) {
  const parts = [read(path.join(dir, "index.html")) ?? ""];
  const walk = (folder) => {
    if (!fs.existsSync(folder)) return;
    for (const e of fs.readdirSync(folder, { withFileTypes: true }).sort((a, b) => (a.name < b.name ? -1 : 1))) {
      const full = path.join(folder, e.name);
      if (e.isDirectory()) walk(full);
      else if (e.isFile()) parts.push(e.name, createHash("sha256").update(fs.readFileSync(full)).digest("hex"));
    }
  };
  walk(path.join(dir, "assets"));
  return hash(parts.join("\n"));
}

function build(dir, force) {
  const raw = read(path.join(dir, "storyboard.json"));
  if (raw === null) throw new Stop(`there is no storyboard.json in ${dir}. Run: node video.mjs new ${dir}`);
  const page = path.join(dir, "index.html");
  const html = read(page), before = state(dir);
  const edited = html !== null && hash(html) !== before.page;
  if (edited && !force) {
    if (before.storyboard === hash(raw)) return "index.html was edited by hand, so it is used as it is";
    throw new Stop("index.html was edited by hand and storyboard.json changed too. Building would throw away the edits. "
      + "Either make the change in index.html and undo the storyboard change, or run build with --force to start again from the storyboard");
  }
  let board;
  try { board = JSON.parse(raw); } catch (e) { throw new Stop(`storyboard.json is not valid JSON: ${e.message}`); }
  const wrong = problems(board, dir);
  if (wrong.length) throw new Stop(`fix these in storyboard.json, then run this again:\n${wrong.map((w) => `  - ${w}`).join("\n")}`);
  const made = compose(board, dir);
  fs.writeFileSync(page, made);
  if (!fs.existsSync(path.join(dir, "hyperframes.json"))) fs.writeFileSync(path.join(dir, "hyperframes.json"), '{\n  "paths": { "assets": "assets" }\n}\n');
  state(dir, { page: hash(made), storyboard: hash(raw) });
  const total = board.scenes.reduce((t, s) => t + secondsFor(s), 0);
  return `built index.html: ${board.scenes.length} scenes, ${total.toFixed(1)} seconds, ${board.format}`;
}

function hyperframes(dir, args, inherit) {
  // Fixed arguments and cwd only, never a path or storyboard text: npx is a .cmd on Windows and needs a shell.
  const done = spawnSync("npx", ["--yes", HYPERFRAMES, ...args], {
    cwd: dir, encoding: "utf8", shell: process.platform === "win32", maxBuffer: 64 << 20,
    stdio: inherit ? "inherit" : "pipe", env: { HYPERFRAMES_NO_TELEMETRY: "1", ...process.env },
  });
  if (done.error) throw new Stop(`could not start npx (${done.error.code}). Install Node.js 22 or newer`);
  return done;
}

// Advice about how the project looks inside the HyperFrames editor, or that a silent film is silent.
// None of it is about the picture, and a small model will burn its turns trying to satisfy it.
const NOT_ABOUT_THE_PICTURE = new Set(["timeline_track_too_dense", "nested_structure_needs_subcomposition", "film_silent"]);

/** Pull the findings out of `hyperframes check --json`, whatever section they are in. */
export function findings(report) {
  const found = [];
  const walk = (v) => {
    if (Array.isArray(v)) v.forEach(walk);
    else if (v && typeof v === "object") {
      if (typeof v.severity === "string" && typeof v.message === "string") found.push(v);
      else Object.values(v).forEach(walk);
    }
  };
  walk(report);
  return found.filter((f) => !(f.severity !== "error" && NOT_ABOUT_THE_PICTURE.has(f.code)));
}

function check(dir, force) {
  console.log(build(dir, force));
  const seen = fingerprint(dir);
  const done = hyperframes(dir, ["check", "--json", "--at-transitions"]);
  let report;
  try { report = JSON.parse(done.stdout.slice(done.stdout.indexOf("{"))); } catch {
    throw new Stop(`HyperFrames could not run its check:\n${(done.stderr || done.stdout).trim().slice(-1200)}`);
  }
  const list = findings(report);
  const say = (f) => `  - ${f.time !== undefined ? `${f.time}s ` : ""}${f.selector ? `${f.selector}: ` : ""}${f.message}`;
  const warnings = [...new Set(list.filter((f) => f.severity === "warning").map(say))];
  if (warnings.length) console.log(`worth a look:\n${warnings.slice(0, 12).join("\n")}`);
  if (done.status !== 0 || report.ok === false) {
    const errors = [...new Set(list.filter((f) => f.severity === "error").map(say))];
    throw new Stop(`CHECK FAILED\n${errors.slice(0, 12).join("\n") || (done.stderr || "no details were given").trim().slice(-800)}`);
  }
  state(dir, { checked: seen });
  console.log("CHECK PASSED");
}

function starts(dir) {
  // From the page, not the storyboard, so hand-edited timings are the ones looked at.
  const scenes = [...(read(path.join(dir, "index.html")) ?? "").matchAll(/class="scene clip[^"]*" data-start="([\d.]+)" data-duration="([\d.]+)"/g)];
  return scenes.map(([, s, d]) => Math.round((Number(s) + Number(d) * 0.72) * 100) / 100);
}

function main([command, target, ...flags]) {
  const usage = "usage: node video.mjs new|build|check|stills|render <dir> [--force]";
  if (!target || !["new", "build", "check", "stills", "render"].includes(command)) throw new Stop(usage);
  const dir = path.resolve(target), force = flags.includes("--force");
  if (command === "new") {
    fs.mkdirSync(path.join(dir, "assets"), { recursive: true });
    const file = path.join(dir, "storyboard.json");
    if (fs.existsSync(file)) throw new Stop(`${file} already exists, so nothing was changed`);
    fs.writeFileSync(file, JSON.stringify(EXAMPLE, null, 2) + "\n");
    console.log(`wrote ${file}. Replace every line of the example, then run: node video.mjs check ${target}`);
  } else if (command === "build") console.log(build(dir, force));
  else if (command === "check") check(dir, force);
  else if (command === "stills") {
    console.log(build(dir, force));
    const at = starts(dir);
    const done = hyperframes(dir, ["snapshot", "--output", "stills", "--no-end", ...(at.length ? ["--at", at.join(",")] : [])]);
    if (done.status !== 0) throw new Stop(`could not take stills:\n${(done.stderr || done.stdout).trim().slice(-1200)}`);
    console.log(`stills are in ${path.join(dir, "stills")}: one per scene, at ${at.join(", ")} seconds`);
  } else {
    build(dir, force);
    if (state(dir).checked !== fingerprint(dir)) throw new Stop(`this version has not passed the check. Run: node video.mjs check ${target}`);
    const done = hyperframes(dir, ["render", "--quality", "high", "--output", "video.mp4"], true);
    if (done.status !== 0) throw new Stop("the render failed; the reason is above");
    console.log(`RENDERED ${path.join(dir, "video.mp4")}`);
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(fs.realpathSync(process.argv[1])).href) {
  try { main(process.argv.slice(2)); } catch (e) {
    if (!(e instanceof Stop)) throw e;
    console.error(e.message);
    process.exit(1);
  }
}
