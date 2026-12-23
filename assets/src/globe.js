// Self-contained canvas globe that keeps revolving: live day/night side, highlighted States, launch sites, lifted arcs and a satellite on its orbit inclination.
import {geoOrthographic, geoAzimuthalEqualArea, geoArea, geoCentroid, geoPath, geoCircle, geoRotation, geoInterpolate, geoContains, geoDistance} from "d3-geo";
import {feature, mesh} from "topojson-client";
import world from "world-atlas/countries-110m.json";
const RAD = Math.PI / 180, DEG = 180 / Math.PI;
const countries = feature(world, world.objects.countries).features, borders = mesh(world, world.objects.countries);
// where the Sun is overhead right now (good to about one degree)
const sun = () => { const n = new Date(), day = (n - Date.UTC(n.getUTCFullYear(), 0, 1)) / 864e5, b = 2 * Math.PI * (day - 81) / 365;
  return [180 - (day % 1) * 360 - (9.87 * Math.sin(2 * b) - 7.53 * Math.cos(b) - 1.5 * Math.sin(b)) / 4, 23.44 * Math.sin(b)]; };
// outline of one country as an SVG path (main land only, so that France is not drawn with Guiana)
window.countryShape = (id, size) => { const f = countries.find(c => c.id === id); if (!f) return "";
  const parts = (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates).map(c => ({type: "Polygon", coordinates: c})).sort((a, b) => geoArea(b) - geoArea(a));
  const o = {type: "MultiPolygon", coordinates: parts.filter(p => geoArea(p) > .25 * geoArea(parts[0])).map(p => p.coordinates)}, c = geoCentroid(o);
  return geoPath(geoAzimuthalEqualArea().rotate([-c[0], -c[1]]).fitSize([size, size], o)).digits(1)(o); };
const HOLD = 2.5, SPIN = 8;                        // seconds on the launch site before revolving, then degrees per second
window.drawGlobe = (canvas, tip, d) => {
  const ctx = canvas.getContext("2d"), still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const hi = countries.filter(c => d.countries[c.id]).map(c => ({...c, ...d.countries[c.id]}));
  const proj = geoOrthographic().clipAngle(90), path = geoPath(proj, ctx);
  let W, H, R, rot = [-d.center[0] + (still ? 0 : 70), -d.center[1] * .7, 0], target = [-d.center[0], -d.center[1] * .7], drag = null, hover = false, t0 = performance.now(), last = t0, resume = t0 + HOLD * 1000, spun = false, seen = false;
  const size = () => { const k = devicePixelRatio || 1; W = canvas.clientWidth; H = canvas.clientHeight; canvas.width = W * k; canvas.height = H * k; ctx.setTransform(k, 0, 0, k, 0, 0); R = Math.min(W, H) / (d.orbit ? 2.45 : 2.3); proj.translate([W / 2, H / 2]).scale(R); };
  // point at height h above the surface -> screen position, and whether the globe hides it
  const lift = (p, h) => { const [l, f] = geoRotation(rot)(p), x = Math.cos(f * RAD) * Math.sin(l * RAD), y = Math.sin(f * RAD), z = Math.cos(f * RAD) * Math.cos(l * RAD);
    return {x: W / 2 + R * (1 + h) * x, y: H / 2 - R * (1 + h) * y, on: z > 0 || Math.hypot(x, y) * (1 + h) > 1}; };
  const line = (pts, color, w, dash = []) => { ctx.beginPath(); let pen = false; for (const p of pts) { if (p.on) pen ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y); pen = p.on; } ctx.setLineDash(dash); ctx.strokeStyle = color; ctx.lineWidth = w; ctx.stroke(); ctx.setLineDash([]); };
  const text = (s, x, y, color = "#eef2f8") => { ctx.font = "600 13px 'Source Sans', 'Segoe UI', sans-serif"; ctx.textAlign = "center"; ctx.lineWidth = 4; ctx.lineJoin = "round"; ctx.strokeStyle = "#0a1222"; ctx.strokeText(s, x, y); ctx.fillStyle = color; ctx.fillText(s, x, y); };
  let orbit = null;
  if (d.orbit) { // rotate the orbit so that it passes over the launch site where the inclination allows it
    const i = d.orbit.inc * RAD, s = Math.max(-1, Math.min(1, Math.sin(d.orbit.lat * RAD) / (Math.sin(i) || 1e-6))), u0 = Math.asin(s);
    const lon = u => Math.atan2(Math.cos(i) * Math.sin(u), Math.cos(u)) * DEG, node = d.orbit.lon - lon(u0);
    orbit = u => [lon(u0 + u) + node, Math.asin(Math.sin(i) * Math.sin(u0 + u)) * DEG];
  }
  const frame = now => {
    if (canvas.isConnected) seen = true; else if (seen) return;        // the page was left: stop drawing
    if (!W) return void requestAnimationFrame(frame);
    const t = (now - t0) / 1000, dt = Math.min(.1, (now - last) / 1000); last = now;
    if (still && !spun) { rot = [...target, 0]; spun = true; }
    else if (!drag && !still) {
      if (now > resume) { spun = true; if (!hover) rot[0] += SPIN * dt; rot[1] += (target[1] - rot[1]) * .01; }
      else if (!spun) for (const k of [0, 1]) rot[k] += (target[k] - rot[k]) * .06;
    }
    proj.rotate(rot); ctx.clearRect(0, 0, W, H);
    const fill = (o, c) => { ctx.beginPath(); path(o); ctx.fillStyle = c; ctx.fill(); }, stroke = (o, c, w) => { ctx.beginPath(); path(o); ctx.strokeStyle = c; ctx.lineWidth = w; ctx.stroke(); };
    const cx = W / 2, cy = H / 2, glow = ctx.createRadialGradient(cx, cy, R * .97, cx, cy, R * 1.13), sea = ctx.createRadialGradient(cx - R * .3, cy - R * .35, R * .1, cx, cy, R);
    glow.addColorStop(0, "rgba(96,176,255,.5)"); glow.addColorStop(1, "rgba(96,176,255,0)"); sea.addColorStop(0, "#2f7fb8"); sea.addColorStop(1, "#0f3a66");
    ctx.beginPath(); ctx.arc(cx, cy, R * 1.13, 0, 7); ctx.fillStyle = glow; ctx.fill();
    fill({type: "Sphere"}, sea);
    for (const c of countries) if (!d.countries[c.id]) fill(c, "#e3d5b3");
    const s = sun(), night = [s[0] + 180, -s[1]];
    for (let a = 92; a > 76; a -= 1.3) fill(geoCircle().center(night).radius(a)(), "rgba(6,12,34,.066)");
    for (const c of hi) fill(c, c.color);                    // after the night side, so result colours never change
    stroke(borders, "rgba(20,32,60,.55)", .7);
    d.arcs.forEach((a, n) => { const g = geoInterpolate(a.from, a.to), h = Math.min(.35, geoDistance(a.from, a.to) * .22), grow = still ? 1 : Math.max(0, Math.min(1, (t - .7 - n * .35) / .8)), pts = [];
      for (let i = 0; i <= 40 * grow; i++) pts.push(lift(g(i / 40), h * Math.sin(Math.PI * i / 40))); line(pts, "#0a1222", 5); line(pts, a.color, 2.5); });
    if (orbit) { const pts = []; for (let i = 0; i <= 180; i++) pts.push(lift(orbit(i * 2 * RAD), d.orbit.h)); line(pts, "rgba(255,255,255,.55)", 1.2, [2, 5]);
      const p = lift(orbit(still ? .6 : t * .45), d.orbit.h); if (p.on) { ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(-.5); ctx.fillStyle = "#8cc4ff"; ctx.fillRect(-13, -3, 8, 6); ctx.fillRect(5, -3, 8, 6); ctx.fillStyle = "#ffffff"; ctx.fillRect(-4, -4, 8, 8); ctx.restore(); } }
    for (const m of d.markers) { const p = lift(m.at, 0); m.p = p; if (!p.on) continue; ctx.beginPath(); ctx.arc(p.x, p.y, m.r, 0, 7); ctx.fillStyle = m.color; ctx.globalAlpha = m.alpha || 1; ctx.fill(); ctx.globalAlpha = 1; ctx.lineWidth = 2; ctx.strokeStyle = "#0a1222"; ctx.stroke(); }
    for (const c of hi) if (c.at) { const p = lift(c.at, 0); if (p.on) text(c.name, p.x, p.y + 4); }
    if (!still || drag || t < 1) requestAnimationFrame(frame);
  };
  const at = e => { const b = canvas.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
  canvas.onpointerdown = e => { drag = {p: at(e), rot: [...rot]}; spun = true; canvas.setPointerCapture(e.pointerId); tip.hidden = true; if (still) requestAnimationFrame(frame); };
  canvas.onpointerup = canvas.onpointercancel = () => { drag = null; resume = performance.now() + 1500; };
  canvas.onpointerleave = () => { hover = false; tip.hidden = true; };
  canvas.onpointermove = e => { const q = at(e);
    if (drag) { rot = [drag.rot[0] + (q[0] - drag.p[0]) * .35, Math.max(-85, Math.min(85, drag.rot[1] - (q[1] - drag.p[1]) * .35)), 0]; return; }
    const m = d.markers.find(m => m.p && m.p.on && Math.hypot(m.p.x - q[0], m.p.y - q[1]) < m.r + 6), inside = Math.hypot(q[0] - W / 2, q[1] - H / 2) < R;
    const c = !m && inside && hi.find(c => geoContains(c, proj.invert(q))), s = m ? m.tip : c ? c.tip : "";
    hover = !!s; tip.hidden = !s; if (s) { tip.textContent = s; tip.style.left = Math.min(q[0] + 14, W - 230) + "px"; tip.style.top = q[1] + 14 + "px"; } };
  new ResizeObserver(() => { size(); if (still) requestAnimationFrame(frame); }).observe(canvas); size(); requestAnimationFrame(frame);
};
