// Self-contained canvas globe: highlighted States, launch-site markers, lifted arcs and a satellite on its orbit inclination.
import {geoOrthographic, geoPath, geoGraticule10, geoRotation, geoInterpolate, geoContains, geoDistance} from "d3-geo";
import {feature, mesh} from "topojson-client";
import world from "world-atlas/countries-110m.json";
const RAD = Math.PI / 180, DEG = 180 / Math.PI;
const countries = feature(world, world.objects.countries).features, borders = mesh(world, world.objects.countries);
window.drawGlobe = (canvas, tip, d) => {
  const ctx = canvas.getContext("2d"), still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const hi = countries.filter(c => d.countries[c.id]).map(c => ({...c, ...d.countries[c.id]}));
  const proj = geoOrthographic().clipAngle(90), path = geoPath(proj, ctx);
  let W, H, R, rot = [-d.center[0] + (still ? 0 : 70), -d.center[1] * .7, 0], target = [-d.center[0], -d.center[1] * .7], drag = null, t0 = performance.now(), touched = false;
  const size = () => { const k = devicePixelRatio || 1; W = canvas.clientWidth; H = canvas.clientHeight; canvas.width = W * k; canvas.height = H * k; ctx.setTransform(k, 0, 0, k, 0, 0); R = Math.min(W, H) / (d.orbit ? 2.45 : 2.15); proj.translate([W / 2, H / 2]).scale(R); };
  // point at height h above the surface -> screen position, and whether the globe hides it
  const lift = (p, h) => { const [l, f] = geoRotation(rot)(p), x = Math.cos(f * RAD) * Math.sin(l * RAD), y = Math.sin(f * RAD), z = Math.cos(f * RAD) * Math.cos(l * RAD);
    return {x: W / 2 + R * (1 + h) * x, y: H / 2 - R * (1 + h) * y, on: z > 0 || Math.hypot(x, y) * (1 + h) > 1}; };
  const line = (pts, color, w, dash = []) => { ctx.beginPath(); let pen = false; for (const p of pts) { if (p.on) pen ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y); pen = p.on; } ctx.setLineDash(dash); ctx.strokeStyle = color; ctx.lineWidth = w; ctx.stroke(); ctx.setLineDash([]); };
  const text = (s, x, y, color = "#eef2f8") => { ctx.font = "600 13px 'Source Sans', 'Segoe UI', sans-serif"; ctx.textAlign = "center"; ctx.lineWidth = 4; ctx.lineJoin = "round"; ctx.strokeStyle = "#0e1420"; ctx.strokeText(s, x, y); ctx.fillStyle = color; ctx.fillText(s, x, y); };
  let orbit = null;
  if (d.orbit) { // rotate the orbit so that it passes over the launch site where the inclination allows it
    const i = d.orbit.inc * RAD, s = Math.max(-1, Math.min(1, Math.sin(d.orbit.lat * RAD) / (Math.sin(i) || 1e-6))), u0 = Math.asin(s);
    const lon = u => Math.atan2(Math.cos(i) * Math.sin(u), Math.cos(u)) * DEG, node = d.orbit.lon - lon(u0);
    orbit = u => [lon(u0 + u) + node, Math.asin(Math.sin(i) * Math.sin(u0 + u)) * DEG];
  }
  const frame = now => {
    const t = (now - t0) / 1000;
    if (!drag && !touched) for (const k of [0, 1]) rot[k] += (target[k] - rot[k]) * (still ? 1 : .045);
    proj.rotate(rot); ctx.clearRect(0, 0, W, H);
    const fill = (o, c) => { ctx.beginPath(); path(o); ctx.fillStyle = c; ctx.fill(); }, stroke = (o, c, w) => { ctx.beginPath(); path(o); ctx.strokeStyle = c; ctx.lineWidth = w; ctx.stroke(); };
    fill({type: "Sphere"}, "#18263c"); stroke(geoGraticule10(), "#22334d", .6);
    for (const c of countries) if (!d.countries[c.id]) fill(c, "#33455f");
    for (const c of hi) fill(c, c.color);
    stroke(borders, "#0e1420", .7); stroke({type: "Sphere"}, "#4a6080", 1.2);
    d.arcs.forEach((a, n) => { const g = geoInterpolate(a.from, a.to), h = Math.min(.35, geoDistance(a.from, a.to) * .22), grow = still ? 1 : Math.max(0, Math.min(1, (t - .7 - n * .35) / .8)), pts = [];
      for (let i = 0; i <= 40 * grow; i++) pts.push(lift(g(i / 40), h * Math.sin(Math.PI * i / 40))); line(pts, "#0e1420", 5); line(pts, a.color, 2.5); });
    if (orbit) { const pts = []; for (let i = 0; i <= 180; i++) pts.push(lift(orbit(i * 2 * RAD), d.orbit.h)); line(pts, "#9fb2cf", 1.2, [3, 5]);
      const p = lift(orbit(still ? .6 : t * .45), d.orbit.h); if (p.on) { ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(-.5); ctx.fillStyle = "#6f9be0"; ctx.fillRect(-13, -3, 8, 6); ctx.fillRect(5, -3, 8, 6); ctx.fillStyle = "#ffffff"; ctx.fillRect(-4, -4, 8, 8); ctx.restore(); text(d.orbit.name, p.x, p.y - 12); } }
    for (const m of d.markers) { const p = lift(m.at, 0); m.p = p; if (!p.on) continue; ctx.beginPath(); ctx.arc(p.x, p.y, m.r, 0, 7); ctx.fillStyle = m.color; ctx.globalAlpha = m.alpha || 1; ctx.fill(); ctx.globalAlpha = 1; ctx.lineWidth = 2; ctx.strokeStyle = "#0e1420"; ctx.stroke(); }
    for (const c of hi) if (c.at) { const p = lift(c.at, 0); if (p.on) text(c.name, p.x, p.y + 4); }
    for (const m of d.markers) if (m.label && m.p.on) text(m.label, m.p.x, m.p.y + m.r + 14, "#c6d2e6");
    if (!still || drag || t < 1) requestAnimationFrame(frame);
  };
  const at = e => { const b = canvas.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
  canvas.onpointerdown = e => { drag = {p: at(e), rot: [...rot]}; touched = true; canvas.setPointerCapture(e.pointerId); tip.hidden = true; if (still) requestAnimationFrame(frame); };
  canvas.onpointerup = canvas.onpointercancel = () => { drag = null; };
  canvas.onpointerleave = () => { tip.hidden = true; };
  canvas.onpointermove = e => { const q = at(e);
    if (drag) { rot = [drag.rot[0] + (q[0] - drag.p[0]) * .35, Math.max(-85, Math.min(85, drag.rot[1] - (q[1] - drag.p[1]) * .35)), 0]; return; }
    const m = d.markers.find(m => m.p && m.p.on && Math.hypot(m.p.x - q[0], m.p.y - q[1]) < m.r + 6), inside = Math.hypot(q[0] - W / 2, q[1] - H / 2) < R;
    const c = !m && inside && hi.find(c => geoContains(c, proj.invert(q))), s = m ? m.tip : c ? c.tip : "";
    tip.hidden = !s; if (s) { tip.textContent = s; tip.style.left = Math.min(q[0] + 14, W - 230) + "px"; tip.style.top = q[1] + 14 + "px"; } };
  addEventListener("resize", () => { size(); if (still) requestAnimationFrame(frame); }); size(); requestAnimationFrame(frame);
};
