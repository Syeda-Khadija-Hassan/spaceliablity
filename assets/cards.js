// Sliding cards for the quiz and "Ask the graph" pages. Loaded after globe.js, which provides drawGlobe and countryShape.
// Text always goes in through textContent, so data can never become HTML.
const h = (tag, props = {}, ...kids) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) k === "style" ? e.style.cssText = v : k.startsWith("on") ? e[k] = v : v === false || v == null ? 0 : e.setAttribute(k, v);
  e.append(...kids.flat().filter(k => k != null && k !== false)); return e;
};
const shape = (id, size) => {
  const d = id && countryShape(id, size); if (!d) return null;
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"), p = document.createElementNS("http://www.w3.org/2000/svg", "path");
  s.setAttribute("width", size); s.setAttribute("height", size); s.setAttribute("class", "shape"); s.setAttribute("aria-hidden", "true"); p.setAttribute("d", d); s.append(p); return s;
};
const pic = (id, icon, size) => h("div", {class: "pic", "aria-hidden": "true"}, shape(id, size) || icon);
const globeBox = (data, legend, height) => {
  const c = h("canvas", {class: "globe", style: height ? `height:${height}px` : "", role: "img", "aria-label": "Globe with the launch site and the States involved"}), t = h("div", {class: "tip", hidden: ""});
  drawGlobe(c, t, data);
  return h("div", {class: "gl"}, c, t, h("div", {class: "legend"}, legend.map(([color, text]) => h("span", {}, h("i", {style: `background:${color}`}), text))));
};
const rootOf = parent => { let r = parent.querySelector(".sl"); if (!r) { r = h("div", {class: "sl"}); parent.append(r); } return r; };
const swap = (root, next) => { const old = root.firstElementChild; if (!old) return root.replaceChildren(next); old.classList.add("leave"); setTimeout(() => root.replaceChildren(next), 200); };

// ---------- globe on its own (Investigate and Explore) ----------
function mountGlobe({data, parentElement}) {
  const root = rootOf(parentElement), sig = JSON.stringify(data);
  if (root.sig !== sig) { root.sig = sig; root.replaceChildren(globeBox(data.globe, [], data.height)); }
}

// ---------- verdict (Investigate) ----------
function mountVerdict({data, parentElement}) {
  const root = rootOf(parentElement), sig = JSON.stringify(data); if (root.sig === sig) return; root.sig = sig;
  const tray = h("div", {class: "tray"}, h("div"));
  const cards = data.cards.map((o, i) => { const b = h("button", {class: "v slide" + (o.liable ? " hot" : ""), "aria-pressed": "false", style: `--c:${o.color};animation-delay:${.1 + i * .14}s`, onclick: () => {
      const on = b.getAttribute("aria-pressed") === "true"; cards.forEach(x => x.setAttribute("aria-pressed", "false")); tray.classList.toggle("open", !on); if (on) return; b.setAttribute("aria-pressed", "true");
      tray.firstChild.replaceChildren(h("div", {class: "note", style: `--c:${o.color}`}, h("b", {}, `Why ${o.name}?`), h("span", {}, o.why))); }},
    h("div", {class: "map"}, shape(o.id, 118) || o.icon), h("div", {class: "info"}, h("b", {}, o.name), h("div", {class: "stamp", style: `animation-delay:${.5 + i * .14}s`}, `${o.icon} ${o.short}`),
      h("div", {class: "links"}, o.links.map(([e, t]) => h("span", {}, `${e} ${t}`))), h("small", {}, "Tap to see why"))); return b; });
  root.replaceChildren(h("div", {class: "big-head slide", role: "status"}, data.head), data.note ? h("p", {class: "lead"}, data.note) : "", h("div", {class: "tags"}, data.tags.map(([e, t], i) => h("span", {class: "slide", style: `animation-delay:${.1 + i * .1}s`}, `${e} ${t}`))), h("div", {class: "vs"}, cards), tray);
}

// ---------- quiz ----------
const LIME = "#8ee000", PINK = "#ff5fa2";
const rules = () => h("div", {class: "rules"}, [
  ["🚀", "Who counts?", "Whoever launched it, ordered it, or lent the land or launch pad.", LIME],
  ["🏠", "Ground or air", "Liable. No fault needed.", "#e5484d"],
  ["🛰️", "In space", "Liable only if at fault.", "#e0a800"],
  ["🚫", "Off the hook", "Own citizens, invited guests, and States outside the treaty: Nepal, Bangladesh, Bhutan.", "#9aa6bd"]
].map(([i, b, t, c], n) => h("div", {class: "rule slide", style: `--c:${c};animation-delay:${n * .12}s`}, h("div", {"aria-hidden": "true"}, i), h("b", {}, b), h("span", {}, t))));

function mountQuiz({data, parentElement, setTriggerValue}) {
  const root = rootOf(parentElement), old = window.slQuiz;
  // progress lives in the page, so it survives a visit to another tab; a new deck starts a new game
  const s = old && old.id === data.id ? old : window.slQuiz = {id: data.id, n: old ? 0 : -1, score: 0, log: [], picked: [], done: false};
  if (root.dataset.id === data.id) return; root.dataset.id = data.id;

  const show = () => swap(root, s.n < 0 ? intro() : s.n >= data.cases.length ? finish() : play());
  const intro = () => h("div", {}, rules(), h("div", {class: "row", style: "margin-top:26px"}, h("button", {class: "go", onclick: () => { s.n = 0; show(); }}, "Start judging"), h("span", {style: "color:#b4c1d6"}, `${data.cases.length} real satellites`)));
  const finish = () => h("div", {class: "end"}, h("div", {class: "big"}, `${s.score}/${data.cases.length}`),
    h("p", {}, s.score === data.cases.length ? "Perfect. Take your seat on the Claims Commission." : s.score >= 3 ? "Good judgement." : "Space law is tricky. Try again."),
    h("div", {class: "row"}, h("button", {class: "go", onclick: e => { e.target.textContent = "Dealing new cases…"; setTriggerValue("again", true); }}, "Play again")));

  const play = () => {
    const c = data.cases[s.n], side = h("div"), foot = h("div"), tray = h("div", {class: "tray"}, h("div")), help = h("div", {class: "tray"}, h("div", {}, h("div", {style: "padding-top:16px"}, rules())));
    const key = [["#ffffff", "Launch site"], ["#8b6cf0", "Victim"]];
    const dots = h("div", {class: "dots", role: "img", "aria-label": `Case ${s.n + 1} of ${data.cases.length}`}), score = h("div", {class: "score"});
    const head = () => { dots.replaceChildren(...data.cases.map((_, i) => h("i", {class: s.log[i] === true ? "ok" : s.log[i] === false ? "no" : i === s.n ? "now" : ""}))); score.replaceChildren(String(s.score), h("small", {}, " points")); };
    const tile = (p, b, t, color) => h("div", {class: "tile", style: color ? `--t:${color}` : ""}, p, h("b", {}, b), h("span", {}, t));
    const story = h("div", {class: "story"}, tile(pic(c.owner.id, "🛰️", 46), c.owner.name, "owns it"), tile(pic(0, "🚀"), c.rocket, `${c.place}, ${c.year}`), tile(pic(0, c.harm.icon), c.harm.title, c.harm.where),
      tile(pic(c.victim.id, "🧍", 46), c.victim.name, c.invited ? "victim, invited to the launch" : "the victim", "#a78cff"));

    const cards = c.options.map((o, i) => {
      const dark = o.color === "#e0a800" || o.color === "#9aa6bd";
      const b = h("button", {class: "opt", "aria-pressed": String(s.picked.includes(o.iso)), onclick: () => s.done ? open(i) : toggle(o, b)},
        h("div", {class: "face front"}, shape(o.id, 62), h("span", {}, o.name)), h("div", {class: "face back" + (dark ? " dark" : ""), style: `--c:${o.color}`, "aria-hidden": "true"}, h("span", {}, o.name), h("span", {style: "font-size:1.7rem"}, o.icon), h("small", {}, o.short)));
      return b;
    });
    const toggle = (o, b) => { const on = !s.picked.includes(o.iso); s.picked = on ? [...s.picked, o.iso] : s.picked.filter(x => x !== o.iso); b.setAttribute("aria-pressed", on); ask(); };
    const open = i => { const o = c.options[i], was = cards[i].classList.contains("sel"); cards.forEach(b => b.classList.remove("sel")); tray.classList.toggle("open", !was); if (was) return;
      cards[i].classList.add("sel"); tray.firstChild.replaceChildren(h("div", {class: "note", style: `--c:${o.color}`}, h("b", {}, `${o.name}: ${o.short.toLowerCase()}`), h("span", {}, o.why))); };
    const ask = () => foot.replaceChildren(h("div", {class: "result"}, h("button", {class: "go", onclick: judge}, s.picked.length ? "Lock in my verdict" : "Nobody is liable"), h("button", {class: "ghost", onclick: () => help.classList.toggle("open")}, "Rules")));
    const reveal = quick => {
      cards.forEach((b, i) => { const o = c.options[i], ok = s.picked.includes(o.iso) === o.liable; b.setAttribute("aria-label", `${o.name}: ${o.short}. Your call was ${ok ? "right" : "wrong"}. Show why`);
        setTimeout(() => { b.classList.add("flip"); setTimeout(() => b.parentNode.append(h("div", {class: "mark", style: `--m:${ok ? LIME : PINK}`, "aria-hidden": "true"}, ok ? "✓" : "✗")), quick ? 0 : 450); }, quick ? 0 : i * 260); });
      side.replaceChildren(globeBox(c.after, [...key, ...c.key])); const ok = s.log[s.n];
      setTimeout(() => foot.replaceChildren(h("div", {class: "result up", role: "status", style: `--c:${ok ? LIME : PINK}`}, h("strong", {}, ok ? "Correct!" : "Not quite"), h("button", {class: "go", onclick: () => { s.n++; s.picked = []; s.done = false; show(); }}, s.n + 1 < data.cases.length ? "Next case" : "See my score"), h("span", {style: "color:#b4c1d6"}, "Tap a card to see why"))), quick ? 0 : c.options.length * 260 + 400);
    };
    const judge = () => { if (s.done) return; s.done = true; const ok = c.options.every(o => s.picked.includes(o.iso) === o.liable); s.log[s.n] = ok; if (ok) s.score++; help.classList.remove("open"); foot.replaceChildren(); head(); reveal(false); };

    head(); side.append(globeBox(c.before, key)); s.done ? reveal(true) : ask();
    return h("div", {class: "slide"}, h("div", {class: "top"}, dots, score), h("div", {class: "play"}, h("div", {}, h("h2", {}, `${c.name} is out of control`), story, h("h3", {}, c.space ? "Who pays, if fault is proved?" : "Who pays? Tap the cards."),
      h("div", {class: "opts"}, cards.map(b => h("div", {style: "position:relative"}, b))), foot, tray, help), side));
  };
  show();
}

// ---------- ask the graph ----------
function mountAsk({data, parentElement, setStateValue}) {
  const root = rootOf(parentElement);
  let rail = root.querySelector(".rail"), box = root.querySelector(".box");
  if (!rail) {
    rail = h("div", {class: "rail"}); box = h("div", {class: "box"});
    const move = d => rail.scrollBy({left: d * 520, behavior: "smooth"});
    root.append(h("div", {class: "nav"}, h("button", {"aria-label": "Earlier questions", onclick: () => move(-1)}, "←"), h("button", {"aria-label": "More questions", onclick: () => move(1)}, "→")), rail, box);
  }
  if (!rail.childElementCount) data.cards.forEach((q, i) => rail.append(h("button", {class: "q slide", style: `animation-delay:${Math.min(i, 8) * .05}s`, "data-k": q.key}, h("i", {"aria-hidden": "true"}, q.icon), h("b", {}, q.title), h("small", {}, q.key.split("_")[0] + (q.live ? " · live" : "")))));
  const mark = k => [...rail.children].forEach(b => b.setAttribute("aria-pressed", b.dataset.k === k));
  for (const b of rail.children) b.onclick = () => { if (b.getAttribute("aria-pressed") === "true") return; mark(b.dataset.k); b.scrollIntoView({behavior: "smooth", inline: "center", block: "nearest"}); box.classList.add("wait"); setStateValue("pick", b.dataset.k); };
  mark(data.pick); box.classList.remove("wait");
  if (!box.sig) { const b = [...rail.children].find(x => x.dataset.k === data.pick); if (b) rail.scrollLeft = b.offsetLeft - rail.offsetLeft - (rail.clientWidth - b.offsetWidth) / 2; }
  const sig = JSON.stringify([data.pick, data.answer]); if (box.sig === sig) return; box.sig = sig;

  const a = data.answer, num = h("div", {class: "n"}, "0"), hero = h("div", {class: "hero"}, a.message ? h("div", {class: "n", "aria-hidden": "true"}, a.icon) : num, h("b", {}, a.unit), h("p", {}, a.question));
  if (!a.message) { const t0 = performance.now(), calm = matchMedia("(prefers-reduced-motion: reduce)").matches, tick = t => { const k = calm ? 1 : Math.max(0, Math.min(1, (t - t0) / 700)); num.textContent = Math.round(a.count * (1 - (1 - k) ** 3)); if (k < 1) requestAnimationFrame(tick); }; requestAnimationFrame(tick); }
  const chips = list => { const w = h("div", {class: "chips"}), add = l => l.map(([t, x]) => h("span", {class: "chip"}, t, x ? h("em", {}, x) : null)); w.append(...add(list.slice(0, 30)));
    if (list.length > 30) { const m = h("button", {class: "ghost", onclick: () => m.replaceWith(...add(list.slice(30)))}, `Show ${list.length - 30} more`); w.append(m); } return w; };
  const tray = h("div", {class: "tray"}, h("div")), top = Math.max(1, ...a.groups.map(g => g.value || 0));
  const cards = a.groups.map((g, i) => { const inner = [pic(g.id, g.icon, 60), h("b", {}, g.name), g.label ? h("div", {class: "count"}, g.label) : null, g.value ? h("div", {class: "bar"}, h("i", {style: `width:${Math.max(3, 100 * g.value / top)}%`})) : null, g.note ? h("small", {}, g.note) : null], style = `animation-delay:${Math.min(i, 10) * .07}s`;
    if (!g.items.length) return h("div", {class: "g slide", style}, inner);
    const b = h("button", {class: "g slide", style, "aria-pressed": "false", onclick: () => { const on = b.getAttribute("aria-pressed") === "true"; cards.forEach(x => x.setAttribute("aria-pressed", "false")); tray.classList.toggle("open", !on); if (!on) { b.setAttribute("aria-pressed", "true"); tray.firstChild.replaceChildren(chips(g.items)); } }}, inner); return b; });
  const body = h("div", {}, a.message ? h("div", {class: "note"}, h("b", {}, a.message), h("span", {}, a.hint)) : null, a.globe ? globeBox(a.globe, [[LIME, "Launch site"]]) : null, cards.length ? h("div", {class: "groups"}, cards) : null, tray, a.items.length ? chips(a.items) : null);
  box.replaceChildren(h("div", {class: "ans slide"}, hero, body));
  const first = cards.find(b => b.tagName === "BUTTON"); if (first) first.click();
}

// ---------- the table and the query behind a question ----------
const TOKENS = /(<[^>\s]*>)|("[^"]*")|(#.*)|([?$]\w+)|\b(SELECT|DISTINCT|WHERE|FILTER|NOT|EXISTS|OPTIONAL|UNION|BIND|AS|GROUP|ORDER|BY|HAVING|COUNT|GROUP_CONCAT|SAMPLE|SEPARATOR|STR|STRAFTER|STRSTARTS|LANG|IN|SERVICE|LIMIT|DESC|ASC|VALUES|PREFIX|ASK|MINUS|IF|CONTAINS|REPLACE|COALESCE|BOUND)\b|(\w*:[\w-]+)/gi;
const colour = text => { const out = []; let at = 0;
  for (const m of text.matchAll(TOKENS)) { out.push(text.slice(at, m.index)); const kind = ["", "uri", "str", "com", "var", "key", "term"][m.slice(1).findIndex(Boolean) + 1]; out.push(h("span", {class: "t-" + kind}, m[0])); at = m.index + m[0].length; }
  out.push(text.slice(at) + "\n"); return out; };

function mountCode({data, parentElement, setTriggerValue}) {
  const root = rootOf(parentElement), sig = JSON.stringify(data); if (root.sig === sig) return; root.sig = sig;
  const view = h("pre", {"aria-hidden": "true"}), edit = h("textarea", {"aria-label": "SPARQL query", spellcheck: "false", autocapitalize: "off", autocomplete: "off"});
  const go = h("button", {class: "go", onclick: () => run()}, "▶ Run"), reset = h("button", {class: "ghost", onclick: () => { edit.value = data.original; paint(); run(); }}, "Back to the original");
  const run = () => { go.textContent = "Running…"; setTriggerValue("run", edit.value); };
  const paint = () => { view.replaceChildren(...colour(edit.value)); reset.hidden = edit.value.trim() === data.original; };
  edit.value = data.query; edit.oninput = paint; edit.onkeydown = e => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); run(); } }; paint();
  const copy = h("button", {class: "ghost", onclick: async () => { const all = data.prefixes.map(([n, u]) => `PREFIX ${n} ${u}\n`).join("") + edit.value; try { await navigator.clipboard.writeText(all); copy.textContent = "Copied"; } catch { copy.textContent = "Copy not allowed"; } setTimeout(() => copy.textContent = "Copy", 1500); }}, "Copy");
  const pre = h("div", {class: "tray"}, h("div", {}, h("div", {class: "pfx"}, data.prefixes.map(([n, u]) => h("div", {}, h("b", {}, n), h("span", {}, u))))));
  const pbtn = h("button", {class: "ghost", "aria-expanded": "false", onclick: () => pbtn.setAttribute("aria-expanded", pre.classList.toggle("open"))}, `${data.prefixes.length} prefixes`);
  const query = h("div", {class: "ide"}, h("div", {class: "idebar"}, h("i"), h("i"), h("i"), h("span", {}, data.key + ".rq"), pbtn, copy), pre, h("div", {class: "ed"}, view, edit),
    data.error ? h("div", {class: "err", role: "alert"}, data.error) : null,
    h("div", {class: "idefoot"}, go, reset, h("span", {class: "keyline"}, h("span", {class: "t-var"}, "?blank to fill"), h("span", {class: "t-term"}, "vocabulary term"), h("span", {class: "t-key"}, "command"))));
  const save = () => { const q = v => `"${v.replaceAll('"', '""')}"`, a = h("a", {href: URL.createObjectURL(new Blob(["\ufeff" + [data.columns, ...data.rows].map(r => r.map(q).join(",")).join("\r\n")], {type: "text/csv"})), download: data.key + ".csv"}); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000); };
  const table = data.rows.length ? h("div", {}, h("div", {class: "tw", tabindex: "0"}, h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "#"), data.columns.map(c => h("th", {}, c)))), h("tbody", {}, data.rows.map((r, i) => h("tr", {}, h("td", {}, String(i + 1)), r.map(v => h("td", {}, v))))))), h("div", {class: "idefoot"}, h("button", {class: "ghost", onclick: save}, "Download CSV"))) : h("div", {class: "note"}, "No rows to show.");
  const panes = {query, table}, tray = h("div", {class: "tray"}, h("div")), tabs = [["query", "🧠", "See the query"], ["table", "📋", `See the table (${data.rows.length})`]].map(([k, e, t]) => h("button", {class: "tab", "data-k": k, onclick: () => pick(window.slCodeTab === k ? "" : k)}, h("span", {"aria-hidden": "true"}, e), t));
  const pick = k => { window.slCodeTab = k; tabs.forEach(b => b.setAttribute("aria-expanded", b.dataset.k === k)); tray.classList.toggle("open", !!k); if (k) { panes[k].classList.add("slide"); tray.firstChild.replaceChildren(panes[k]); } };
  root.replaceChildren(h("div", {class: "tabs"}, tabs), tray); pick(window.slCodeTab || "");
}
