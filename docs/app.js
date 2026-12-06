/* Filament-Manager – Handy-App. Gleiche Daten & Sync-Regeln wie filament_manager.py (merge_docs). */
"use strict";
{
const $ = (s) => document.querySelector(s);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const LS = {
  get(k, d) { try { const v = localStorage.getItem("fm_" + k); return v === null ? d : JSON.parse(v); } catch { return d; } },
  set(k, v) { try { localStorage.setItem("fm_" + k, JSON.stringify(v)); } catch {} },
  del(k) { try { localStorage.removeItem("fm_" + k); } catch {} },
};

const MATERIALS = ["PLA", "PLA+", "PLA Matte", "PLA Silk", "PLA High Speed", "PLA-CF", "PLA Holz", "PLA Glow", "PLA Marmor",
  "PETG", "PETG HF", "PETG-CF", "ABS", "ASA", "TPU", "TPU 95A", "PC", "Nylon", "PA-CF", "HIPS", "PVA", "PP", "Sonstiges"];
const BRANDS = ["3DJake", "3D-Fuel", "Amazon Basics", "Amolen", "Anycubic", "Atomic Filament", "Azurefilm", "Bambu Lab",
  "BASF Forward AM", "ColorFabb", "Creality", "Das Filament", "Devil Design", "Duramic", "Elegoo", "Eryone", "eSun", "Extrudr",
  "Fiberlogy", "Filamentive", "Fillamentum", "Flashforge", "Formfutura", "Geeetech", "Giantarm", "Hatchbox", "iSANMATE", "Inland",
  "Jayo", "Kexcelled", "Kingroon", "MatterHackers", "Overture", "Paramount 3D", "Polymaker", "Prusament", "Protopasta", "Qidi",
  "R3D", "Raise3D", "Recreus", "Snapmaker", "Sovol", "Spectrum", "Sunlu", "Tinmorry", "TreeD", "Ultimaker", "Voxelab", "Ziro", "Sonstige"];
const SENSITIVE = ["PETG", "TPU", "NYLON", "PA", "PC", "ASA"];

// ------------------------------------------------------------------ Daten & Merge (wie Python)
const nowMs = () => Date.now();
const newUid = () => (crypto.randomUUID ? crypto.randomUUID().replace(/-/g, "") : Math.random().toString(16).slice(2) + Date.now().toString(16)).slice(0, 16);
const clone = (o) => JSON.parse(JSON.stringify(o));
function stable(v) {
  if (Array.isArray(v)) return "[" + v.map(stable).join(",") + "]";
  if (v && typeof v === "object") return "{" + Object.keys(v).sort().map((k) => JSON.stringify(k) + ":" + stable(v[k])).join(",") + "}";
  return JSON.stringify(v);
}
const recHash = (r) => { const c = { ...r }; delete c.mtime; delete c.remaining_g; return stable(c); };

function mergeDocs(a, b) {
  if (!b) return clone(a);
  if (!a) return clone(b);
  const deleted = { ...(a.deleted || {}) };
  for (const [k, v] of Object.entries(b.deleted || {})) deleted[k] = Math.max(deleted[k] || 0, v);
  const mergeList = (la, lb) => {
    const m = new Map();
    for (const r of [...(la || []), ...(lb || [])]) {
      const u = r.uid;
      if (u && (!m.has(u) || (r.mtime || 0) > (m.get(u).mtime || 0))) m.set(u, r);
    }
    return [...m.values()].filter((r) => (deleted[r.uid] || 0) < (r.mtime || 0)).map(clone);
  };
  const spools = mergeList(a.spools, b.spools);
  const history = mergeList(a.history, b.history);
  const queue = mergeList(a.queue, b.queue);
  const orders = mergeList(a.orders, b.orders);
  orders.sort((x, y) => ((x.t || 0) - (y.t || 0)) || ((x.uid || "") < (y.uid || "") ? -1 : (x.uid || "") > (y.uid || "") ? 1 : 0));
  queue.sort((x, y) => ((x.t || 0) - (y.t || 0)) || ((x.uid || "") < (y.uid || "") ? -1 : (x.uid || "") > (y.uid || "") ? 1 : 0));
  const newer = (a.extra_mtime || 0) >= (b.extra_mtime || 0) ? a : b;
  const cmp = (x, y) => (x < y ? -1 : x > y ? 1 : 0);
  spools.sort((x, y) => cmp(x.id || 0, y.id || 0) || cmp(x.uid || "", y.uid || ""));
  const used = new Set();
  let top = Math.max(0, ...spools.map((r) => r.id || 0));
  for (const r of spools) {
    if (used.has(r.id)) {
      top += 1; r.id = top;
      for (const h of history) if (h.spool_uid === r.uid) h.spool_id = top;
    }
    used.add(r.id);
  }
  spools.sort((x, y) => cmp(x.id || 0, y.id || 0) || cmp(x.uid || "", y.uid || ""));
  history.sort((x, y) => cmp(-(x.t || 0), -(y.t || 0)) || cmp(x.uid || "", y.uid || ""));
  return { v: 1, spools, history, queue, orders, deleted, memory: clone(newer.memory || {}), custom_brands: [...(newer.custom_brands || [])],
    min_stock: clone(newer.min_stock || []), fach_off: [...(newer.fach_off || (newer === a ? b : a).fach_off || ["A3", "B3", "C3", "D3"])],
    kallax_layout: newer.kallax_layout || (newer === a ? b : a).kallax_layout || "quer",
    extra_mtime: Math.max(a.extra_mtime || 0, b.extra_mtime || 0), next_id: Math.max(a.next_id || 1, b.next_id || 1, top + 1) };
}

function recompute(d) {
  for (const s of d.spools) {
    const used = d.history.filter((h) => h.spool_uid === s.uid && (h.t || 0) > (s.base_time || 0)).reduce((a, h) => a + (h.grams || 0), 0);
    s.remaining_g = Math.max((s.base_g || 0) - used, 0);
  }
}

const APP_VERSION = "4.15";

// ------------------------------------------------------------------ Zustand
let doc = LS.get("doc", { v: 1, spools: [], history: [], queue: [], min_stock: [], fach_off: ["A3", "B3", "C3", "D3"], deleted: {}, memory: {}, custom_brands: [], extra_mtime: 0, next_id: 1 });
if (!doc.fach_off) doc.fach_off = ["A3", "B3", "C3", "D3"];   // untere Reihe nicht als Lager
let snap = LS.get("snap", {});
let snapExtra = LS.get("snapExtra", "");
const settings = Object.assign({ watts: 120, kwh: 0.35, low: 150, cap: 6 }, LS.get("settings", {}));
let auth = LS.get("auth", null);       // {url,key,email,access,refresh,exp,uid}
let ui = { view: "lager", filter: "alle", q: "", rq: "", fach: null };

const extraHash = () => stable([doc.memory || {}, doc.custom_brands || [], doc.min_stock || [], doc.fach_off || [], doc.kallax_layout || "quer"]);
function takeSnap() {
  snap = {};
  for (const r of [...doc.spools, ...doc.history, ...(doc.queue || []), ...(doc.orders || [])]) snap[r.uid] = recHash(r);
  snapExtra = extraHash();
}
function commit() {           // nach jeder Änderung: Zeitstempel setzen, speichern, syncen
  recompute(doc);
  const t = nowMs(), seen = new Set();
  for (const r of [...doc.spools, ...doc.history, ...(doc.queue || []), ...(doc.orders || [])]) {
    if (!r.uid) r.uid = newUid();
    seen.add(r.uid);
    if (snap[r.uid] !== recHash(r)) r.mtime = t;
  }
  for (const u of Object.keys(snap)) if (!seen.has(u)) doc.deleted[u] = t;
  if (extraHash() !== snapExtra) doc.extra_mtime = t;
  takeSnap(); persist(); render(); scheduleSync(600);
}
function persist() { LS.set("doc", doc); LS.set("snap", snap); LS.set("snapExtra", snapExtra); }

// ------------------------------------------------------------------ Helfer
const num = (v, d = null) => { const n = parseFloat(String(v ?? "").replace(",", ".")); return Number.isFinite(n) ? n : d; };
const fmtG = (g) => Math.round(g).toLocaleString("de-DE") + " g";
const fmtEur = (v) => v.toLocaleString("de-DE", { style: "currency", currency: "EUR" });
const fmtH = (h) => { const m = Math.round(h * 60); return m >= 60 ? `${Math.floor(m / 60)} h ${String(m % 60).padStart(2, "0")} min` : `${m} min`; };
const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
const label = (s) => [`#${s.id}`, s.brand, s.material, s.color_name].filter(Boolean).join(" ");
const ppg = (s) => (s.net_g ? (s.price || 0) / s.net_g : 0);
const sensitive = (m) => SENSITIVE.some((x) => (m || "").toUpperCase().startsWith(x));
function dry(s) {
  if (s.sealed) return [0, false];
  const ref = s.dried || s.opened || s.added || today();
  const days = Math.max(0, Math.floor((new Date(today()) - new Date(ref)) / 864e5)) || 0;
  const lim = sensitive(s.material) ? 30 : 90;
  return [days, days > lim && s.remaining_g > 0];
}
const byId = (id) => doc.spools.find((s) => s.id === id);
function toast(t) { const el = $("#toast"); el.textContent = t; el.classList.add("on"); clearTimeout(toast.h); toast.h = setTimeout(() => el.classList.remove("on"), 2600); }

// Gedächtnis (gleich wie PC): was oft benutzt wird
function remember(sp) {
  const mem = (doc.memory ||= {});
  const inc = (g, k, v) => {
    if (k === "" || k == null) return;
    const grp = (mem[g] ||= {});
    if (v === undefined) grp[k] = (grp[k] || 0) + 1;
    else { const sub = (grp[k] ||= {}); sub[v] = (sub[v] || 0) + 1; }
  };
  const b = sp.brand || "", m = sp.material || "";
  const f = (x) => String(+x);
  inc("brand", b); inc("material", m); inc("location", sp.location || "");
  if (sp.price) { inc("price", `${b}|${m}`, f(sp.price)); inc("price", b, f(sp.price)); inc("price", "*", f(sp.price)); }
  for (const [g, k] of [["empty", "empty_g"], ["net", "net_g"], ["diameter", "diameter"]])
    if (sp[k]) { inc(g, b, f(sp[k])); inc(g, "*", f(sp[k])); }
  if (sp.color_name && sp.color) (mem.color ||= {})[sp.color_name.trim().toLowerCase()] = sp.color;
  for (const [g, k] of [["tn", "temp_nozzle"], ["tb", "temp_bed"]]) if (sp[k]) { inc(g, `${b}|${m}`, f(sp[k])); inc(g, m, f(sp[k])); }
}
function top(group, key) {
  let g = (doc.memory || {})[group] || {};
  if (key !== undefined) g = g[key] || {};
  const ks = Object.keys(g);
  return ks.length ? ks.reduce((a, b) => (g[b] > g[a] ? b : a)) : null;
}
const byUsage = (vals, group) => { const c = (doc.memory || {})[group] || {}; return [...vals].sort((a, b) => (c[b] || 0) - (c[a] || 0)); };
const allBrands = () => byUsage([...new Set([...BRANDS, ...(doc.custom_brands || []), ...doc.spools.map((s) => s.brand).filter(Boolean)])].sort((a, b) => a.localeCompare(b, "de", { sensitivity: "base" })), "brand");
const locations = () => byUsage([...new Set(["im Drucker", ...doc.spools.map((s) => s.location).filter(Boolean)])], "location");

// ------------------------------------------------------------------ Kallax-Regal, Einkauf, Erfolge (wie PC)
// Regal steht quer (4 breit × 3 hoch) oder hochkant (3 breit × 4 hoch) – kommt per Sync vom PC
let KCOLS = "ABCD", KROWS = 3;
const FAECHER = [];
function setKallax() {
  [KCOLS, KROWS] = doc.kallax_layout === "hoch" ? ["ABC", 4] : ["ABCD", 3];
  FAECHER.length = 0; for (let r = 1; r <= KROWS; r++) for (const c of KCOLS) FAECHER.push(c + r);
  const g = document.getElementById("kgrid"); if (g) g.style.gridTemplateColumns = `repeat(${KCOLS.length},minmax(0,1fr))`;
}
setKallax();
const PRINTER_SLOTS = ["ACE 1", "ACE 2", "ACE 3", "ACE 4", "Halter"];
const isSlot = (f) => PRINTER_SLOTS.includes(f);
const slotTitle = (f) => f === "Halter" ? "Spulenhalter am Drucker" : isSlot(f) ? `ACE Pro – Fach ${f.slice(-1)}` : `Fach ${f}`;
function toShelf(s) {
  const p = s.fach_prev;
  s.fach = p && FAECHER.includes(p) && !fachOff(p) && fachSpools(p).length < settings.cap ? p : (suggestFach(s.material, s) || "");
  return s.fach;
}
function placeSpool(s, place) {               // am Drucker passt nur eine Spule – die alte kommt zurück ins Regal
  const old = s.fach || "";
  if (place === old) return null;
  if (isSlot(place) && old && !isSlot(old)) s.fach_prev = old;
  s.fach = place;
  if (!isSlot(place)) return null;
  const back = doc.spools.find((o) => o !== s && o.fach === place && o.remaining_g > 0);
  if (back) toShelf(back);
  return back || null;
}
const fachOff = (f) => (doc.fach_off || []).includes(f);
const activeFaecher = () => FAECHER.filter((f) => !fachOff(f));
const fachSpools = (f) => doc.spools.filter((s) => s.fach === f && s.remaining_g > 0);
function suggestFach(material, exclude) {
  const mat = (material || "").toUpperCase().split(" ")[0];
  let best = null, bs = null;
  for (const f of activeFaecher()) {
    const inside = fachSpools(f).filter((s) => s !== exclude);
    if (inside.length >= settings.cap) continue;
    const same = inside.filter((s) => mat && (s.material || "").toUpperCase().startsWith(mat)).length;
    const sc = [same ? -same : 1, inside.length, FAECHER.indexOf(f)];
    if (!bs || sc[0] < bs[0] || (sc[0] === bs[0] && (sc[1] < bs[1] || (sc[1] === bs[1] && sc[2] < bs[2])))) { best = f; bs = sc; }
  }
  return best;
}
const ruleName = (r) => [r.brand, r.material, r.color].filter(Boolean).join(" ");
const ruleMatch = (r, s) => (s.material || "").toLowerCase() === (r.material || "").toLowerCase() &&
  (s.color_name || "").trim().toLowerCase() === (r.color || "").trim().toLowerCase() && (!r.brand || (s.brand || "").toLowerCase() === r.brand.toLowerCase());
const minStatus = () => (doc.min_stock || []).map((r) => { const have = doc.spools.filter((s) => ruleMatch(r, s) && s.remaining_g > settings.low).length; return [r, have, Math.max(0, (r.count || 1) - have)]; });
function shoppingList() {
  const need = {}, groups = new Map();
  for (const q of doc.queue || []) need[q.spool_uid] = (need[q.spool_uid] || 0) + q.grams;
  for (const s of doc.spools) {
    const k = [s.brand || "", s.material || "", s.color_name || s.color || ""].join("|");
    const g = groups.get(k) || { name: [s.brand, s.material, s.color_name].filter(Boolean).join(" "), rest: 0, need: 0, price: s.price || 0 };
    g.rest += s.remaining_g; g.need += need[s.uid] || 0; groups.set(k, g);
  }
  const out = [], seen = new Set();
  for (const [r, have, miss] of minStatus()) if (miss) {
    const last = [...doc.spools].reverse().find((s) => ruleMatch(r, s));
    out.push({ name: ruleName(r), why: `Mindestbestand ${r.count} Spulen, da sind ${have} – ${miss}× nachkaufen`, price: last ? last.price : 0 });
    seen.add((r.material + "|" + r.color).toLowerCase());
  }
  for (const [k, g] of groups) {
    const [, m, c] = k.split("|");
    if (g.rest - g.need < settings.low && !seen.has((m + "|" + c).toLowerCase()))
      out.push({ name: g.name, why: `nur noch ${fmtG(Math.max(g.rest, 0))}${g.need ? ", Warteschlange braucht " + fmtG(g.need) : ""}`, price: g.price });
  }
  return out.sort((a, b) => a.name.localeCompare(b.name));
}
function achievements() {
  const h = doc.history, sp = doc.spools, n = h.length, g = h.reduce((a, x) => a + (x.grams || 0), 0);
  const mats = new Set(h.map((x) => (x.material || "").toUpperCase().split(" ")[0]).filter(Boolean));
  const cols = new Set(h.map((x) => ((doc.spools.find((s) => s.uid === x.spool_uid) || {}).color_name || "").toLowerCase()).filter(Boolean));
  const longest = Math.max(0, ...h.map((x) => x.hours || 0));
  const alive = sp.filter((s) => s.remaining_g > 0);
  const cost = h.reduce((a, x) => a + (x.cost_material || 0) + (x.cost_power || 0), 0);
  return [
    ["Erster Druck", "Einen Druck gebucht", n >= 1, `${n}/1`], ["Fleißige Ente", "10 Drucke", n >= 10, `${n}/10`],
    ["Druck-Maschine", "100 Drucke", n >= 100, `${n}/100`], ["Erstes Kilo", "1 kg verdruckt", g >= 1000, fmtG(g)],
    ["Fünf Kilo", "5 kg verdruckt", g >= 5000, fmtG(g)], ["Zehn Kilo verdruckt", "10 kg verdruckt", g >= 10000, fmtG(g)],
    ["Regenbogen", "5 verschiedene Farben", cols.size >= 5, `${cols.size}/5`], ["Materialprofi", "3 Materialien", mats.size >= 3, `${mats.size}/3`],
    ["Nachtschicht", "Druck über 10 Stunden", longest >= 10, ""], ["Sammler", "10 Spulen im Lager", alive.length >= 10, `${alive.length}/10`],
    ["Ordnung muss sein", "Alle Spulen im Regal", alive.length >= 3 && alive.every((s) => s.fach), ""],
    ["Spar-Ente", "Ø unter 1 € pro Druck", n >= 10 && cost / n < 1, ""], ["Pechvogel", "Ersten Fehldruck erfasst", h.some((x) => x.failed), ""],
    ["Trockenmeister", "Eine Spule getrocknet", sp.some((s) => s.dried), ""],
  ];
}
const byUid = (u) => doc.spools.find((s) => s.uid === u);

// ------------------------------------------------------------------ Cloud (Supabase REST)
async function api(method, path, body, useAuth = true, extra = {}) {
  const h = { apikey: auth.key, "Content-Type": "application/json", ...extra };
  if (useAuth) h.Authorization = "Bearer " + auth.access;
  const r = await fetch(auth.url.replace(/\/$/, "") + path, { method, headers: h, body: body ? JSON.stringify(body) : undefined });
  const txt = await r.text();
  let j = null; try { j = txt ? JSON.parse(txt) : null; } catch {}
  if (!r.ok) {
    if (path.startsWith("/auth") && (r.status === 400 || r.status === 401)) throw new Error("E-Mail oder Passwort falsch – oder E-Mail noch nicht bestätigt.");
    throw new Error(`Cloud-Fehler ${r.status}${j && (j.message || j.msg) ? ": " + (j.message || j.msg) : ""}`);
  }
  return j;
}
function takeTokens(r) {
  auth.access = r.access_token; auth.refresh = r.refresh_token;
  auth.exp = Math.floor(Date.now() / 1000) + (r.expires_in || 3600);
  if (r.user && r.user.id) auth.uid = r.user.id;
  LS.set("auth", auth);
}
async function ensure() {
  if (Date.now() / 1000 > (auth.exp || 0) - 60) takeTokens(await api("POST", "/auth/v1/token?grant_type=refresh_token", { refresh_token: auth.refresh }, false));
}

let syncTimer = null, syncing = false;
function scheduleSync(ms = 600) { clearTimeout(syncTimer); syncTimer = setTimeout(sync, ms); }
async function sync() {
  if (!auth || !auth.refresh || syncing) return;
  if (!navigator.onLine) { setSync("offline", "⚠ Offline"); return; }
  syncing = true; setSync("busy", "⟳ Sync …");
  try {
    await ensure();
    const rows = await api("GET", "/rest/v1/filament_sync?select=data");
    const remote = rows && rows[0] ? rows[0].data : null;
    const local = clone(doc);
    const merged = mergeDocs(local, remote);
    if (!remote || stable(merged) !== stable(remote))
      await api("POST", "/rest/v1/filament_sync?on_conflict=user_id", { user_id: auth.uid, data: merged }, true, { Prefer: "resolution=merge-duplicates,return=minimal" });
    const final = mergeDocs(doc, merged);        // Änderungen während des Syncs behalten
    const changed = stable(final) !== stable(doc);
    doc = final; recompute(doc); takeSnap(); persist();
    if (changed) render();
    if (stable(final) !== stable(merged)) scheduleSync(800);
    const t = new Date(); setSync("ok", `✓ ${String(t.getHours()).padStart(2, "0")}:${String(t.getMinutes()).padStart(2, "0")}`);
  } catch (e) {
    setSync("err", "✗ Sync"); toast(e.message);
  } finally { syncing = false; }
}
function setSync(state, text) { const b = $("#sync"); if (b) { b.textContent = text; b.dataset.s = state; } }

// ------------------------------------------------------------------ Anmeldung
// Projekt-Adresse + öffentlicher (publishable) Key – geschützt wird über Login + Row Level Security.
const DEFAULT_CFG = { url: "https://vxiboujtydcdlitdypvz.supabase.co", key: "sb_publishable_2t_bC99B0kcV-GrAY7rloQ_wI76sPmC" };
function showLogin() {
  $("#app").hidden = true; $("#login").hidden = false;
  const cfg = Object.assign({}, DEFAULT_CFG, LS.get("cfg", {}));
  $("#lUrl").value = cfg.url || ""; $("#lKey").value = cfg.key || ""; $("#lMail").value = cfg.email || "";
  $("#cfgFields").hidden = !!(cfg.url && cfg.key);
}
$("#loginForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const cfg = { url: $("#lUrl").value.trim(), key: $("#lKey").value.trim(), email: $("#lMail").value.trim() };
  $("#lErr").textContent = "";
  if (!cfg.url || !cfg.key) { $("#cfgFields").hidden = false; $("#lErr").textContent = "Bitte Supabase-URL und Anon-Key eintragen (oder den Handy-Link aus dem PC-Programm öffnen)."; return; }
  LS.set("cfg", cfg);
  auth = { url: cfg.url, key: cfg.key, email: cfg.email };
  try {
    takeTokens(await api("POST", "/auth/v1/token?grant_type=password", { email: cfg.email, password: $("#lPw").value }, false));
    $("#lPw").value = "";
    startApp(); sync().then(() => { openFromHash(); openImport(); });
  } catch (err) { auth = null; LS.del("auth"); $("#lErr").textContent = err.message; }
});
function logout() {
  if (!confirm("Abmelden? Die Daten auf diesem Handy werden gelöscht (in der Cloud bleiben sie).")) return;
  auth = null; LS.del("auth"); LS.del("doc"); LS.del("snap"); LS.del("snapExtra");
  doc = { v: 1, spools: [], history: [], deleted: {}, memory: {}, custom_brands: [], extra_mtime: 0, next_id: 1 }; snap = {};
  showLogin();
}

// ------------------------------------------------------------------ Darstellung
function render() {
  setKallax();
  const sp = doc.spools;
  const total = sp.reduce((a, s) => a + s.remaining_g, 0);
  const sealed = sp.filter((s) => s.sealed && s.remaining_g > 0).length;
  const low = sp.filter((s) => s.remaining_g > 0 && s.remaining_g < settings.low).length;
  $("#hTotal").textContent = fmtG(total);
  $("#hSub").textContent = `${sp.length} Spulen` + (sealed ? ` · ${sealed} eingeschweißt` : "") + (low ? ` · ${low} fast leer` : "");
  renderList(); renderRegal(); renderPlan(); renderHist(); renderStats(); renderMore();
}

function renderList() {
  const chips = [["alle", "Alle"], ["offen", "Offen"], ["seal", "Eingeschweißt"], ["low", "Fast leer"], ["dry", "Trocknen fällig"]];
  $("#chips").innerHTML = chips.map(([k, t]) => `<button class="chip${ui.filter === k ? " on" : ""}" data-f="${k}">${t}</button>`).join("");
  const q = ui.q.toLowerCase();
  let rows = [...doc.spools].sort((a, b) => (a.remaining_g <= 0) - (b.remaining_g <= 0) || !!a.sealed - !!b.sealed || a.id - b.id);
  rows = rows.filter((s) => {
    if (q && !`${label(s)} ${s.location || ""} ${s.fach || ""} ${s.note || ""}`.toLowerCase().includes(q)) return false;
    if (ui.filter === "offen") return !s.sealed && s.remaining_g > 0;
    if (ui.filter === "seal") return s.sealed;
    if (ui.filter === "low") return s.remaining_g > 0 && s.remaining_g < settings.low;
    if (ui.filter === "dry") return dry(s)[1];
    return true;
  });
  if (!rows.length) {
    $("#list").innerHTML = `<div class="emptyhint"><img src="logo.png" alt="">${doc.spools.length ? "Keine Spule passt zum Filter." : "Noch keine Spulen – tippe auf + oder synchronisiere mit dem PC."}</div>`;
    return;
  }
  $("#list").innerHTML = rows.map((s) => {
    const pct = Math.max(0, Math.min(100, (100 * s.remaining_g) / (s.net_g || 1)));
    const [days, over] = dry(s);
    const cls = ["spool", s.remaining_g <= 0 ? "empty" : s.remaining_g < settings.low ? "low" : "", s.sealed ? "sealed" : ""].join(" ");
    const badges = (s.sealed ? `<span class="badge b-seal">eingeschweißt</span>` : "") + (over ? `<span class="badge b-dry">trocknen · ${days} Tg.</span>` : "");
    return `<button class="${cls}" data-id="${s.id}">
      <span class="dot" style="background:${esc(s.color || "#888")}"></span>
      <span class="t">${esc(s.color_name || "Spule")} · ${esc(s.material || "")}${badges}</span>
      <span class="g">${fmtG(s.remaining_g)}</span>
      <span class="m">#${s.id} ${esc(s.brand || "")}${s.fach ? " · Fach " + esc(s.fach) : ""}${s.location ? " · " + esc(s.location) : ""}</span>
      <span class="m" style="text-align:right">${Math.round(pct)} %</span>
      <span class="bar"><i style="width:${pct}%"></i></span></button>`;
  }).join("");
}

function renderRegal() {
  const q = ui.rq.trim().toLowerCase();
  const match = (s) => q && `${label(s)} ${s.note || ""}`.toLowerCase().includes(q);
  const hits = new Set(doc.spools.filter((s) => s.remaining_g > 0 && match(s)).map((s) => s.fach));
  setKallax();
  $("#kgrid").innerHTML = FAECHER.map((f) => {
    const inside = fachSpools(f), n = inside.length, full = n >= settings.cap;
    if (fachOff(f)) return `<button class="kcell off${ui.fach === f ? " sel" : ""}" data-fach="${f}"><span class="kh">${f}</span>
      <span class="koff">nicht genutzt${n ? `<br><b class="bad">⚠ ${n} Spule(n) drin</b>` : ""}</span></button>`;
    return `<button class="kcell${hits.has(f) ? " hit" : ""}${ui.fach === f ? " sel" : ""}" data-fach="${f}">
      <span class="kh">${f}<span>${n}/${settings.cap}</span></span>
      <span class="kdots">${inside.map((s) => `<i style="background:${esc(s.color)}"${q && !match(s) ? ' class="dim"' : ""}></i>`).join("")}</span>
      <span class="kbar"><b class="${full ? "full" : ""}" style="width:${Math.min(100, (100 * n) / settings.cap)}%"></b></span></button>`;
  }).join("");
  $("#kprint").innerHTML = `<div class="ptitle">Am Drucker · ACE Pro & Halter</div>` + PRINTER_SLOTS.map((f) => {
    const sp = fachSpools(f)[0];
    return `<button class="kcell${sp ? "" : " empty"}${hits.has(f) ? " hit" : ""}${ui.fach === f ? " sel" : ""}" data-fach="${f}">
      <span class="kh">${f === "Halter" ? "Halter" : f.slice(-1)}</span>
      <span class="kdots">${sp ? `<i style="background:${esc(sp.color)}"${q && !match(sp) ? ' class="dim"' : ""}></i>` : '<small class="m">frei</small>'}</span></button>`;
  }).join("");
  const loose = doc.spools.filter((s) => s.remaining_g > 0 && !FAECHER.includes(s.fach) && !isSlot(s.fach)).length;
  const found = [...hits].filter(Boolean).sort();
  $("#kinfo").textContent = (q ? (found.length ? `Gefunden in: ${found.join(", ")} · ` : "Nicht im Regal gefunden · ") : "") + (loose ? `${loose} Spule(n) ohne Fach` : "Alle Spulen haben ein Fach") + ` · ${activeFaecher().length} von ${FAECHER.length} Fächern genutzt`;
  const d = $("#kdetail");
  if (!ui.fach) { d.hidden = true; return; }
  d.hidden = false;
  if (isSlot(ui.fach)) {
    const sp = fachSpools(ui.fach)[0];
    d.innerHTML = `<h2>${esc(slotTitle(ui.fach))}</h2><div class="m">${sp ? "Steckt gerade drin" + (sp.fach_prev ? ` · kam aus Fach ${esc(sp.fach_prev)}` : "") : "Frei"}</div>` +
      (sp ? `<div class="row" data-id="${sp.id}"><span class="dot" style="width:26px;height:26px;border-width:2px;background:${esc(sp.color)}"></span><div>${esc(label(sp))}</div><div class="x">${fmtG(sp.remaining_g)}</div></div>` : "") +
      `<div class="acts"><button class="btn wide" data-move="${ui.fach}">${sp ? "Andere Spule einlegen …" : "Spule einlegen …"}</button>${sp ? `<button class="btn wide" data-back="${sp.id}">Zurück ins Regal</button>` : ""}</div>`;
    return;
  }
  const inside = fachSpools(ui.fach), free = settings.cap - inside.length;
  const off = fachOff(ui.fach);
  d.innerHTML = `<h2>Fach ${ui.fach}</h2><div class="m">${off ? "Nicht als Lager genutzt (ausgegraut)." + (inside.length ? " Spulen darin bitte umlegen." : "") : `${inside.length} von ${settings.cap} belegt · ${free > 0 ? free + " frei" : "voll"}`}</div>` +
    (inside.map((s) => `<div class="row" data-id="${s.id}"><span class="dot" style="width:26px;height:26px;border-width:2px;background:${esc(s.color)}"></span><div>${esc(label(s))}</div><div class="x">${fmtG(s.remaining_g)}</div></div>`).join("") || `<div class="m" style="margin-top:8px">Leer.</div>`) +
    `<div class="acts">${off ? "" : `<button class="btn wide" data-move="${ui.fach}">Spule hierher legen …</button>`}<button class="btn wide" data-ftog="${ui.fach}">${off ? "Fach wieder nutzen" : "Fach abschalten"}</button></div>`;
}

function renderPlan() {
  const left = Object.fromEntries(doc.spools.map((s) => [s.uid, s.remaining_g]));
  const q = doc.queue || [];
  $("#queue").innerHTML = q.length ? q.map((x) => {
    const s = byUid(x.spool_uid); left[x.spool_uid] = (left[x.spool_uid] || 0) - x.grams;
    const ok = left[x.spool_uid] >= 0;
    return `<div class="row"><span class="dot" style="width:26px;height:26px;border-width:2px;background:${esc(s ? s.color : "#888")}"></span>
      <div><b>${esc(x.name)}</b><br><small class="m">${esc(s ? label(s) : "(gelöscht)")} · ${fmtG(x.grams)}${x.hours ? " · " + fmtH(x.hours) : ""}</small><br>
      <small class="${ok ? "good" : "bad"}">${ok ? "✓ reicht" : "⚠ fehlen " + fmtG(-left[x.spool_uid])}</small></div>
      <div class="x"><button class="btn pri mini" data-qdone="${esc(x.uid)}">Gedruckt</button><br><button class="btn mini del" style="margin-top:4px" data-qdel="${esc(x.uid)}">✕</button></div></div>`;
  }).join("") : `<div class="m" style="margin-top:8px">Keine geplanten Drucke. Mit „+ Planen“ eintragen – die App prüft, ob das Filament reicht.</div>`;
  const items = shoppingList();
  $("#shop").innerHTML = items.length ? items.map((g) => `<div class="row"><div>☐ <b>${esc(g.name)}</b><br><small class="m">${esc(g.why)}${g.price ? " · zuletzt " + fmtEur(g.price) : ""}</small></div></div>`).join("")
    : `<div class="m" style="margin-top:8px">Alles da – nichts zu kaufen. 🎉</div>`;
  const ms = minStatus();
  $("#minstock").innerHTML = (ms.length ? ms.map(([r, have], i) => `<div class="row"><div><b>${esc(ruleName(r))}</b><br><small class="${have >= r.count ? "good" : "bad"}">${have} von ${r.count} Spulen ${have >= r.count ? "✓" : "⚠"}</small></div><div class="x"><button class="btn mini del" data-msdel="${i}">✕</button></div></div>`).join("")
    : `<div class="m" style="margin-top:8px">Noch keine Regeln. Beispiel: „Sunlu PETG Schwarz – immer 2 Spulen“.</div>`);
}
function minSheet(pre) {
  const colors = [...new Set(doc.spools.map((s) => s.color_name).filter(Boolean))].sort();
  const dl = (id, vals) => `<datalist id="${id}">${vals.map((v) => `<option value="${esc(v)}">`).join("")}</datalist>`;
  openSheet(`<h3>Mindestbestand</h3><div class="m">Wie viele Spulen dieser Sorte sollen immer da sein?</div>
    <label class="f">Marke (leer = egal)<input id="msB" list="msdB" value="${esc(pre ? pre.brand : "")}"></label>${dl("msdB", allBrands())}
    <div class="row2"><label class="f">Material<input id="msM" list="msdM" value="${esc(pre ? pre.material : "PETG")}"></label>${dl("msdM", byUsage(MATERIALS, "material"))}
    <label class="f">Farbe<input id="msC" list="msdC" value="${esc(pre ? pre.color_name : "")}"></label>${dl("msdC", colors)}</div>
    <label class="f">Anzahl Spulen<input id="msN" inputmode="numeric" value="2"></label>
    <div class="acts"><button class="btn" data-a="x">Abbrechen</button><button class="btn pri" data-a="ok">Speichern</button></div>`);
  $("#sheet").onclick = (e) => {
    const a = e.target.closest("[data-a]")?.dataset.a; if (!a) return;
    if (a === "x") return closeSheet();
    const r = { brand: $("#msB").value.trim(), material: $("#msM").value.trim(), color: $("#msC").value.trim(), count: Math.max(1, Math.round(num($("#msN").value, 1))) };
    if (!r.material || !r.color) return toast("Bitte Material und Farbe angeben");
    const list = (doc.min_stock ||= []);
    const i = list.findIndex((x) => (x.brand || "") === r.brand && x.material.toLowerCase() === r.material.toLowerCase() && x.color.toLowerCase() === r.color.toLowerCase());
    if (i >= 0) list[i] = r; else list.push(r);
    closeSheet(); commit(); toast("Mindestbestand gespeichert");
  };
}

function renderHist() {
  const h = doc.history;
  const g = h.reduce((a, x) => a + x.grams, 0), c = h.reduce((a, x) => a + (x.cost_material || 0) + (x.cost_power || 0), 0);
  $("#histHead").textContent = `${h.length} Drucke · ${fmtG(g)} · ${fmtEur(c)}`;
  $("#hist").innerHTML = h.length ? h.slice(0, 200).map((x) => `<div class="hist">
      <div><b>${x.failed ? '<span class="bad">✗ Fehldruck:</span> ' : ""}${esc(x.name || "Druck")}</b><br><small>${esc(x.date || "")} · ${esc(x.spool || "")}${x.hours ? " · " + fmtH(x.hours) : ""}</small></div>
      <div class="x"><b>${fmtG(x.grams)}</b><br><button class="btn" style="padding:4px 10px;min-height:0;font-size:13px" data-undo="${esc(x.uid)}">Rückgängig</button></div></div>`).join("")
    : `<div class="emptyhint">Noch keine Drucke gebucht.</div>`;
}

function renderStats() {
  const h = doc.history, n = h.length;
  const g = h.reduce((a, x) => a + x.grams, 0), c = h.reduce((a, x) => a + (x.cost_material || 0) + (x.cost_power || 0), 0);
  $("#kpis").innerHTML = [["Verbraucht", (g / 1000).toLocaleString("de-DE", { maximumFractionDigits: 2 }) + " kg"], ["Kosten", fmtEur(c)],
    ["Drucke", n], ["Ø pro Druck", n ? fmtG(g / n) : "–"]].map(([k, v]) => `<div class="kpi"><span>${k}</span><b>${v}</b></div>`).join("");
  const names = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"], months = [];
  const d = new Date(); d.setDate(1);
  for (let i = 11; i >= 0; i--) { const x = new Date(d.getFullYear(), d.getMonth() - i, 1); months.push([`${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, "0")}`, names[x.getMonth()]]); }
  const per = Object.fromEntries(months.map(([k]) => [k, 0]));
  const mats = {};
  for (const x of h) {
    const k = (x.date || "").slice(0, 7); if (k in per) per[k] += x.grams;
    const m = x.material || (doc.spools.find((s) => s.uid === x.spool_uid) || {}).material || "?"; mats[m] = (mats[m] || 0) + x.grams;
  }
  const mx = Math.max(1, ...Object.values(per));
  $("#mbar").innerHTML = months.map(([k]) => `<div style="height:${(100 * per[k]) / mx}%" title="${fmtG(per[k])}"></div>`).join("");
  $("#mlab").innerHTML = months.map(([, l]) => `<span>${l}</span>`).join("");
  const items = Object.entries(mats).sort((a, b) => b[1] - a[1]).slice(0, 8), mm = Math.max(1, ...items.map((i) => i[1]));
  const cols = new Map();
  for (const x of h) { const s = byUid(x.spool_uid) || {}; const k = (s.color_name || "?") + "|" + (s.color || "#888"); cols.set(k, (cols.get(k) || 0) + x.grams); }
  const ci = [...cols.entries()].sort((a, b) => b[1] - a[1]).slice(0, 6), cm = Math.max(1, ...ci.map((i) => i[1]));
  $("#cols").innerHTML = ci.length ? ci.map(([k, v]) => { const [n, c] = k.split("|"); return `<div style="margin:8px 0"><div style="display:flex;align-items:center;gap:8px"><span class="dot" style="width:18px;height:18px;border-width:1px;background:${esc(c)}"></span><span>${esc(n)}</span><span style="margin-left:auto;color:var(--muted)">${fmtG(v)}</span></div><div class="bar" style="margin-top:4px"><i style="width:${(100 * v) / cm}%;background:${esc(c)}"></i></div></div>`; }).join("") : `<div class="m">–</div>`;
  const ach = achievements();
  $("#achHead").textContent = `Erfolge ${ach.filter((a) => a[2]).length}/${ach.length}`;
  $("#ach").innerHTML = ach.map(([t, d, ok, p]) => `<div class="${ok ? "" : "off"}"><span class="st">${ok ? "★" : "☆"}</span><b>${esc(t)}</b>${esc(d)}${!ok && p ? ` (${esc(p)})` : ""}</div>`).join("");
  $("#mats").innerHTML = items.length ? items.map(([m, v]) => `<div style="margin:8px 0"><div style="display:flex"><span>${esc(m)}</span><span style="margin-left:auto;color:var(--muted)">${fmtG(v)}</span></div><div class="bar" style="margin-top:4px"><i style="width:${(100 * v) / mm}%"></i></div></div>`).join("") : `<div class="m">–</div>`;
}

function renderMore() {
  $("#acct").innerHTML = auth ? `Angemeldet als <b>${esc(auth.email || "")}</b>` : "";
  $("#sKallax").value = doc.kallax_layout === "hoch" ? "hoch" : "quer";
  $("#appVer").textContent = `Filament-Manager ${APP_VERSION} 🦆`;
  $("#sCap").value = settings.cap; $("#sW").value = settings.watts; $("#sKwh").value = String(settings.kwh).replace(".", ","); $("#sLow").value = settings.low;
}

// ------------------------------------------------------------------ Bottom-Sheets
function openSheet(html) { $("#sheet").innerHTML = `<div class="grab"></div>` + html; $("#sheetBg").style.display = "block"; requestAnimationFrame(() => $("#sheet").classList.add("on")); }
function closeSheet() { $("#sheet").classList.remove("on"); $("#sheetBg").style.display = "none"; }
$("#sheetBg").addEventListener("click", closeSheet);

function spoolSheet(s) {
  const [days, over] = dry(s);
  openSheet(`<h3><span class="dot" style="display:inline-block;width:22px;height:22px;vertical-align:-4px;background:${esc(s.color)};border-width:2px"></span> ${esc(label(s))}</h3>
    <div class="m">${fmtG(s.remaining_g)} von ${fmtG(s.net_g)} · ${s.sealed ? "eingeschweißt" : `offen seit ${days} Tg.${over ? " – trocknen fällig" : ""}`}${s.location ? " · " + esc(s.location) : ""}${s.fach ? " · Fach " + esc(s.fach) : ""}${s.temp_nozzle ? ` · ${s.temp_nozzle} °C / ${s.temp_bed || 0} °C` : ""}</div>
    <div class="acts">
      <button class="btn pri wide" data-a="use">Verbrauch buchen</button>
      <button class="btn" data-a="weigh">Nachwiegen</button>
      <button class="btn" data-a="dried">Getrocknet ✓</button>
      <button class="btn" data-a="seal">${s.sealed ? "Als geöffnet markieren" : "Als eingeschweißt markieren"}</button>
      <button class="btn" data-a="edit">Bearbeiten</button>
      <button class="btn" data-a="dup">Duplizieren</button>
      <button class="btn" data-a="regal">Im Regal zeigen</button>
      <button class="btn" data-a="plan">Druck planen</button>
      <button class="btn" data-a="min">Mindestbestand</button>
      <button class="btn del wide" data-a="del">Löschen</button>
    </div>
    <h3 style="font-size:16px;margin-top:16px">Letzte Drucke</h3>
    ${doc.history.filter((x) => x.spool_uid === s.uid).slice(0, 5).map((x) => `<div class="row"><div>${x.failed ? '<span class="bad">✗</span> ' : ""}${esc(x.name)}<br><small class="m">${esc(x.date || "")}</small></div><div class="x">${fmtG(x.grams)}</div></div>`).join("") || '<div class="m">Noch keine Drucke mit dieser Spule.</div>'}`);
  $("#sheet").onclick = (e) => {
    const a = e.target.closest("[data-a]")?.dataset.a; if (!a) return;
    if (a === "use") useSheet(s);
    else if (a === "plan") useSheet(s, { plan: true });
    else if (a === "min") minSheet(s);
    else if (a === "regal") { closeSheet(); ui.fach = s.fach || null; ui.rq = s.color_name || ""; $("#rq").value = ui.rq; go("regal"); renderRegal(); }
    else if (a === "weigh") weighSheet(s);
    else if (a === "edit") editSheet(s);
    else if (a === "dried") { s.dried = today(); if (s.sealed) { s.sealed = false; s.opened = today(); } closeSheet(); commit(); toast("Als heute getrocknet markiert"); }
    else if (a === "seal") { if (s.sealed) { s.sealed = false; s.opened = today(); } else s.sealed = true; closeSheet(); commit(); }
    else if (a === "dup") {
      const c = { ...clone(s), id: nextId(), uid: newUid(), added: today(), dried: "", location: "", sealed: true, opened: "" };
      setRest(c, s.net_g); doc.spools.push(c); remember(c); closeSheet(); commit(); toast(`Neue volle Spule #${c.id} angelegt`);
    } else if (a === "del") { if (confirm(`Spule ${label(s)} löschen?`)) { doc.spools = doc.spools.filter((x) => x !== s); closeSheet(); commit(); } }
  };
}
const nextId = () => { const i = Math.max(doc.next_id || 1, Math.max(0, ...doc.spools.map((s) => s.id)) + 1); doc.next_id = i + 1; return i; };
const setRest = (s, g) => { s.base_g = g; s.base_time = nowMs(); s.remaining_g = g; };

function useSheet(pre, opt = {}) {
  const avail = doc.spools.filter((s) => s.remaining_g > 0 || s === pre);
  const plan = !!opt.plan, info = opt.info || {};
  openSheet(`<h3>${plan ? "Druck planen" : "Verbrauch buchen"}</h3>
    <label class="f">Spule<select id="uS">${avail.map((s) => `<option value="${s.id}"${s === pre ? " selected" : ""}>${esc(label(s))} (${fmtG(s.remaining_g)}${s.sealed ? " · eingeschweißt" : ""})</option>`).join("")}</select></label>
    <label class="f">Druck / Modell<input id="uN" placeholder="z. B. Nest-Hub-Halter"></label>
    <label class="f">Verbrauch (g)<input id="uG" inputmode="decimal" placeholder="aus dem Slicer"></label>
    <div class="row2"><label class="f">Stunden<input id="uH" inputmode="numeric" placeholder="0"></label><label class="f">Minuten<input id="uM" inputmode="numeric" placeholder="0"></label></div>
    ${plan ? "" : `<label class="check"><input type="checkbox" id="uF"> Fehldruck / abgebrochen bei <input id="uP" inputmode="numeric" value="50" style="width:64px;padding:6px;border:1px solid var(--line);border-radius:8px;background:var(--field)"> %</label>`}
    <div class="info" id="uI"></div>
    <div class="acts"><button class="btn" data-a="x">Abbrechen</button><button class="btn pri" data-a="ok">${plan ? "In Warteschlange" : "Buchen"}</button></div>`);
  if (info.name) $("#uN").value = info.name;
  if (info.grams) $("#uG").value = String(+info.grams.toFixed(1)).replace(".", ",");
  if (info.hours) { const m = Math.round(info.hours * 60); $("#uH").value = Math.floor(m / 60); $("#uM").value = m % 60; }
  const vals = () => {
    let g = num($("#uG").value, 0), h = num($("#uH").value, 0) + num($("#uM").value, 0) / 60;
    const failed = !plan && $("#uF").checked, pct = Math.max(0, Math.min(100, num($("#uP") ? $("#uP").value : 100, 100)));
    if (failed) { g = (g * pct) / 100; h = (h * pct) / 100; }
    return { g, h, failed, pct };
  };
  const upd = () => {
    const s = byId(+$("#uS").value), { g, h, failed } = vals();
    const mat = g * ppg(s), pow = (h * settings.watts / 1000) * settings.kwh, rest = s.remaining_g - g;
    $("#uI").innerHTML = (failed ? `Fehldruck – es werden nur <b>${fmtG(g)}</b> abgezogen.<br>` : "") + `Material ${fmtEur(mat)} + Strom ${fmtEur(pow)} = <b>${fmtEur(mat + pow)}</b><br>Danach Rest: ${fmtG(Math.max(rest, 0))}${rest < 0 ? " ⚠ reicht nicht!" : ""}${s.sealed ? "<br>Spule wird als geöffnet markiert." : ""}`;
  };
  ["#uS", "#uG", "#uH", "#uM", "#uF", "#uP"].forEach((k) => $(k) && $(k).addEventListener("input", upd)); upd();
  $("#sheet").onclick = (e) => {
    const a = e.target.closest("[data-a]")?.dataset.a; if (!a) return;
    if (a === "x") return closeSheet();
    const s = byId(+$("#uS").value), { g, h, failed, pct } = vals();
    if (g <= 0 && !failed) return toast("Bitte Gramm eingeben");
    if (plan) {
      (doc.queue ||= []).push({ uid: newUid(), t: nowMs(), name: $("#uN").value.trim() || "Druck", grams: g, hours: h, spool_uid: s.uid });
      closeSheet(); commit(); return toast("In die Warteschlange eingetragen");
    }
    if (opt.queueUid) doc.queue = (doc.queue || []).filter((x) => x.uid !== opt.queueUid);
    if (s.sealed) { s.sealed = false; s.opened = today(); }
    const d = new Date();
    doc.history.unshift({ uid: newUid(), t: nowMs(), name: $("#uN").value.trim() || "Druck", grams: g, hours: h,
      cost_material: +(g * ppg(s)).toFixed(4), cost_power: +((h * settings.watts / 1000) * settings.kwh).toFixed(4), file: "",
      failed, pct: failed ? pct : 100,
      spool_id: s.id, spool_uid: s.uid, spool: label(s), material: s.material || "",
      date: `${today()} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}` });
    closeSheet(); commit();
    toast(`${fmtG(g)} gebucht · Rest ${fmtG(s.remaining_g)}`);
  };
}

function weighSheet(s) {
  openSheet(`<h3>Nachwiegen</h3><div class="m">${esc(label(s))}</div>
    <div class="row2"><label class="f">Waage zeigt (g)<input id="wS" inputmode="decimal"></label><label class="f">Leerspule (g)<input id="wE" inputmode="decimal" value="${esc(s.empty_g ?? 150)}"></label></div>
    <div class="info" id="wI">Gewicht mit Spule eingeben.</div>
    <div class="acts"><button class="btn" data-a="x">Abbrechen</button><button class="btn pri" data-a="ok">Übernehmen</button></div>`);
  const upd = () => { const v = num($("#wS").value); $("#wI").textContent = v == null ? "Gewicht mit Spule eingeben." : `Neue Restmenge: ${fmtG(Math.max(v - num($("#wE").value, 0), 0))} (bisher ${fmtG(s.remaining_g)})`; };
  $("#wS").addEventListener("input", upd); $("#wE").addEventListener("input", upd);
  $("#sheet").onclick = (e) => {
    const a = e.target.closest("[data-a]")?.dataset.a; if (!a) return;
    if (a === "x") return closeSheet();
    const v = num($("#wS").value); if (v == null) return toast("Bitte Gewicht eingeben");
    s.empty_g = num($("#wE").value, 0); setRest(s, Math.max(v - s.empty_g, 0)); closeSheet(); commit();
  };
}

function editSheet(s) {
  const isNew = !s;
  if (isNew) {
    const b = top("brand") || "Anycubic", m = top("material") || "PLA";
    s = { brand: b, material: m, color_name: "", color: "#888888", location: top("location") || "",
      net_g: num(top("net", b) || top("net", "*"), 1000), empty_g: num(top("empty", b) || top("empty", "*"), 150),
      price: num(top("price", `${b}|${m}`) || top("price", b) || top("price", "*"), 18.99),
      diameter: num(top("diameter", b) || top("diameter", "*"), 1.75), sealed: true, note: "", dried: "" };
    s.remaining_g = s.net_g;
  }
  const dl = (id, vals) => `<datalist id="${id}">${vals.map((v) => `<option value="${esc(v)}">`).join("")}</datalist>`;
  const de = (v) => String(v ?? "").replace(".", ",");
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  openSheet(`<h3>${isNew ? "Neue Spule" : "Spule bearbeiten"}</h3>${isNew && SR ? `<button type="button" class="btn wide" id="eVoice" style="width:100%;margin:6px 0 2px">🎤 Per Sprache: „Neue Sunlu PETG in Schwarz“</button>` : ""}
    <label class="f">Marke / Hersteller<input id="eB" list="dlB" value="${esc(s.brand)}"></label>${dl("dlB", allBrands())}
    <label class="f">Material<input id="eM" list="dlM" value="${esc(s.material)}"></label>${dl("dlM", byUsage(MATERIALS, "material"))}
    <div class="row2"><label class="f">Farbe (Name)<input id="eC" value="${esc(s.color_name)}"></label><label class="f">Farbmuster<input id="eX" type="color" value="${esc(s.color || "#888888")}"></label></div>
    <div class="row2"><label class="f">Fach<select id="eF"><option value="">–</option>${FAECHER.filter((f) => !fachOff(f) || s.fach === f).map((f) => `<option${s.fach === f ? " selected" : ""}>${f}</option>`).join("")}<optgroup label="Am Drucker">${PRINTER_SLOTS.map((f) => `<option${s.fach === f ? " selected" : ""}>${f}</option>`).join("")}</optgroup></select></label>
      <label class="f">&nbsp;<button type="button" class="btn" id="eFs" style="width:100%;margin-top:4px">Fach vorschlagen</button></label></div>
    <label class="f">Lagerort<input id="eL" list="dlL" value="${esc(s.location)}"></label>${dl("dlL", locations())}
    <div class="row2"><label class="f">Düse (°C)<input id="eTn" inputmode="numeric" value="${esc(s.temp_nozzle || "")}"></label><label class="f">Bett (°C)<input id="eTb" inputmode="numeric" value="${esc(s.temp_bed || "")}"></label></div>
    <div class="row2"><label class="f">Netto neu (g)<input id="eN" inputmode="decimal" value="${de(s.net_g)}"></label><label class="f">Restmenge (g)<input id="eR" inputmode="decimal" value="${de(Math.round(s.remaining_g))}"></label></div>
    <div class="row2"><label class="f">Leerspule (g)<input id="eE" inputmode="decimal" value="${de(s.empty_g)}"></label><label class="f">Preis (€)<input id="eP" inputmode="decimal" value="${de(s.price)}"></label></div>
    <label class="f">Notiz<input id="eO" value="${esc(s.note)}"></label>
    <label class="check"><input type="checkbox" id="eS"${s.sealed ? " checked" : ""}> Noch eingeschweißt (ungeöffnet)</label>
    <div class="acts"><button class="btn" data-a="x">Abbrechen</button><button class="btn pri" data-a="ok">Speichern</button></div>`);
  const auto = { eP: $("#eP").value, eE: $("#eE").value, eN: $("#eN").value };
  let autoColor = $("#eX").value;
  const applyMem = () => {
    const b = $("#eB").value.trim(), m = $("#eM").value.trim();
    for (const [id, v] of [["eP", top("price", `${b}|${m}`) || top("price", b)], ["eE", top("empty", b)], ["eN", top("net", b)]]) {
      const val = v ? de(v) : null;
      if (val && $("#" + id).value === auto[id] && val !== auto[id]) { $("#" + id).value = val; auto[id] = val; if (id === "eN" && isNew) $("#eR").value = val; }
    }
  };
  $("#eB").addEventListener("change", applyMem); $("#eM").addEventListener("change", applyMem);
  $("#eC").addEventListener("input", () => {
    const c = ((doc.memory || {}).color || {})[$("#eC").value.trim().toLowerCase()];
    if (c && $("#eX").value === autoColor) { $("#eX").value = c; autoColor = c; }
  });
  if (isNew) $("#eN").addEventListener("input", () => { $("#eR").value = $("#eN").value; });
  const tempMem = () => {
    const b = $("#eB").value.trim(), m = $("#eM").value.trim();
    const tn = top("tn", `${b}|${m}`) || top("tn", m), tb = top("tb", `${b}|${m}`) || top("tb", m);
    if (tn && !$("#eTn").value) $("#eTn").value = tn;
    if (tb && !$("#eTb").value) $("#eTb").value = tb;
  };
  const sugg = () => { const f = suggestFach($("#eM").value, isNew ? null : s); $("#eF").value = f || ""; toast(f ? `Vorschlag: Fach ${f}` : "Alle Fächer voll"); };
  $("#eFs").addEventListener("click", sugg);
  $("#eB").addEventListener("change", tempMem); $("#eM").addEventListener("change", tempMem);
  if (isNew) { tempMem(); if (!s.fach) { const f = suggestFach(s.material, null); if (f) $("#eF").value = f; } }
  if ($("#eVoice")) $("#eVoice").addEventListener("click", () => {
    const r = new SR(); r.lang = "de-DE"; r.interimResults = false;
    $("#eVoice").textContent = "🎤 Ich höre zu …";
    r.onresult = (ev) => { applyVoice(ev.results[0][0].transcript); };
    r.onerror = () => toast("Spracheingabe nicht möglich");
    r.onend = () => { $("#eVoice").textContent = "🎤 Nochmal sprechen"; };
    r.start();
  });
  const applyVoice = (text) => {
    let t = " " + text.toLowerCase().replace(/[.,!?]/g, " ") + " ";
    const brand = allBrands().filter((b) => t.includes(" " + b.toLowerCase() + " ")).sort((a, b) => b.length - a.length)[0];
    const norm = t.replace(/ p l a /g, " pla ").replace(/ pla plus /g, " pla+ ").replace(/ pe tg | pe t g | petg /g, " petg ");
    const mat = MATERIALS.filter((m) => norm.includes(" " + m.toLowerCase() + " ")).sort((a, b) => b.length - a.length)[0];
    let rest = norm;
    for (const w of [brand, mat].filter(Boolean)) rest = rest.replace(" " + w.toLowerCase() + " ", " ");
    rest = rest.replace(/ (neue|neuer|neu|spule|filament|in|der|die|das|farbe|eine|ein) /g, " ").replace(/ (neue|neuer|neu|spule|filament|in|der|die|das|farbe|eine|ein) /g, " ").trim();
    if (brand) { $("#eB").value = brand; }
    if (mat) { $("#eM").value = mat; }
    if (rest) { const c = rest.split(/\s+/).map((w) => w[0].toUpperCase() + w.slice(1)).join(" "); $("#eC").value = c; $("#eC").dispatchEvent(new Event("input")); }
    applyMem(); tempMem(); sugg();
    toast(`Erkannt: ${[brand, mat, rest].filter(Boolean).join(" · ") || text}`);
  };
  $("#sheet").onclick = (e) => {
    const a = e.target.closest("[data-a]")?.dataset.a; if (!a) return;
    if (a === "x") return closeSheet();
    const net = num($("#eN").value), rest = num($("#eR").value);
    if (!net || rest == null || rest < 0) return toast("Bitte gültige Gewichte eingeben");
    const brand = $("#eB").value.trim();
    if (brand && !BRANDS.concat(doc.custom_brands || []).some((x) => x.toLowerCase() === brand.toLowerCase())) (doc.custom_brands ||= []).push(brand);
    const wasSealed = !!s.sealed;
    Object.assign(s, { brand, material: $("#eM").value.trim(), color_name: $("#eC").value.trim(), color: $("#eX").value,
      location: $("#eL").value.trim(), net_g: net, empty_g: num($("#eE").value, 0), price: num($("#eP").value, 0),
      note: $("#eO").value.trim(), sealed: $("#eS").checked,
      temp_nozzle: num($("#eTn").value, 0), temp_bed: num($("#eTb").value, 0) });
    if (wasSealed && !s.sealed) s.opened = today();
    if (isNew) { Object.assign(s, { id: nextId(), uid: newUid(), added: today(), opened: "", diameter: s.diameter || 1.75 }); setRest(s, rest); doc.spools.push(s); }
    const back = placeSpool(s, $("#eF").value);
    if (back) toast(`${label(back)} liegt wieder in ${back.fach || "keinem Fach"}`);
    else if (Math.abs(rest - s.remaining_g) > 0.05) setRest(s, rest);
    remember(s); closeSheet(); commit(); toast(isNew ? `Spule #${s.id} angelegt` : "Gespeichert");
  };
}

function scanSheet() {
  if (!("BarcodeDetector" in window) || !navigator.mediaDevices) {
    return toast("Scannen hier nicht möglich – einfach mit der Kamera-App den QR-Code scannen.");
  }
  openSheet(`<h3>QR-Code scannen</h3><div class="m">Halte die Kamera auf das Etikett der Spule.</div><video id="scanVideo" playsinline muted></video>
    <div class="acts"><button class="btn wide" data-a="x">Abbrechen</button></div>`);
  let stream = null, timer = null;
  const stop = () => { clearInterval(timer); if (stream) stream.getTracks().forEach((t) => t.stop()); };
  $("#sheet").onclick = (e) => { if (e.target.closest("[data-a='x']")) { stop(); closeSheet(); } };
  $("#sheetBg").addEventListener("click", stop, { once: true });
  const det = new BarcodeDetector({ formats: ["qr_code"] });
  navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } }).then((st) => {
    stream = st; const v = $("#scanVideo"); v.srcObject = st; v.play();
    timer = setInterval(async () => {
      try {
        const codes = await det.detect(v);
        const m = codes.map((c) => c.rawValue.match(/#s=([0-9a-f]+)/)).find(Boolean);
        if (m) { stop(); const sp = byUid(m[1]); closeSheet(); if (sp) spoolSheet(sp); else toast("Spule nicht gefunden"); }
      } catch {}
    }, 350);
  }).catch(() => { closeSheet(); toast("Kein Kamera-Zugriff"); });
}
function go(view) {
  ui.view = view;
  document.querySelectorAll("nav button").forEach((x) => x.classList.toggle("on", x.dataset.v === view));
  document.querySelectorAll(".view").forEach((v) => v.classList.toggle("on", v.id === "v-" + view));
  $("#fab").style.display = view === "lager" ? "" : "none";
  window.scrollTo(0, 0);
}
let pendingImport = null;         // aus Eintrage-Link (#import=…)
function importSheet(list) {
  openSheet(`<h3>${list.length} Spulen eintragen?</h3><div class="m">Aus deinem Eintrage-Link – kurz prüfen und bestätigen.</div>
    ${list.map((x) => `<div class="row"><span class="dot" style="width:26px;height:26px;border-width:2px;background:${esc(x.color)}"></span><div>${esc([x.brand, x.material, x.color_name].join(" "))}<br><small class="m">${fmtG(x.net_g)} · ${fmtEur(x.price || 0)}${x.temp_nozzle ? ` · ${x.temp_nozzle}/${x.temp_bed} °C` : ""}${x.sealed ? " · eingeschweißt" : ""}</small></div></div>`).join("")}
    <div class="acts"><button class="btn" data-a="x">Abbrechen</button><button class="btn pri" data-a="ok">Alle eintragen</button></div>`);
  $("#sheet").onclick = (e) => {
    const a = e.target.closest("[data-a]")?.dataset.a; if (!a) return;
    if (a === "x") return closeSheet();
    for (const x of list) {
      const sp = Object.assign({ diameter: 1.75, location: "", note: "", dried: "", opened: "", added: today(), empty_g: 150 }, x,
        { id: nextId(), uid: newUid() });
      if (!sp.fach) sp.fach = suggestFach(sp.material, null) || "";
      setRest(sp, sp.net_g); doc.spools.push(sp); remember(sp);
    }
    closeSheet(); commit(); go("lager"); toast(`${list.length} Spulen eingetragen`);
  };
}
function openImport() {
  const m = location.hash.match(/import=([A-Za-z0-9_-]+)/);
  if (m) {
    try {
      const raw = JSON.parse(decodeURIComponent(escape(atob(m[1].replace(/-/g, "+").replace(/_/g, "/")))));
      pendingImport = raw.map((r) => ({ brand: r[0], material: r[1], color_name: r[2], color: r[3], net_g: r[4], price: r[5],
        temp_nozzle: r[6], temp_bed: r[7], sealed: !!r[8], note: r[9] || "" }));
    } catch { toast("Eintrage-Link ist beschädigt"); }
    history.replaceState(null, "", location.pathname);
  }
  if (pendingImport && auth && auth.refresh) { const l = pendingImport; pendingImport = null; importSheet(l); }
}

let pendingSpool = null;          // aus QR-Code (#s=…), wird geöffnet, sobald die Daten da sind
function openFromHash() {
  const m = location.hash.match(/s=([0-9a-f]+)/);
  if (m) { pendingSpool = m[1]; history.replaceState(null, "", location.pathname); }
  if (!pendingSpool || !auth || !auth.refresh) return;
  const sp = byUid(pendingSpool);
  if (sp) { pendingSpool = null; go("lager"); spoolSheet(sp); }
}
function moveSheet(f) {
  const c = doc.spools.filter((s) => s.remaining_g > 0 && s.fach !== f && !s.ordered);
  openSheet(`<h3>Spule in ${isSlot(f) ? esc(slotTitle(f)) : "Fach " + f} legen</h3>${c.map((s) => `<div class="row" data-mv="${s.id}"><span class="dot" style="width:26px;height:26px;border-width:2px;background:${esc(s.color)}"></span><div>${esc(label(s))}<br><small class="m">${s.fach ? "jetzt in " + s.fach : "ohne Fach"}</small></div></div>`).join("") || '<div class="m">Keine Spulen.</div>'}`);
  $("#sheet").onclick = (e) => { const r = e.target.closest("[data-mv]"); if (r) { const back = placeSpool(byId(+r.dataset.mv), f); closeSheet(); commit(); toast(back ? `Eingelegt – ${label(back)} liegt wieder in ${back.fach || "keinem Fach"}` : isSlot(f) ? "Eingelegt" : `In Fach ${f} gelegt`); } };
}

// ------------------------------------------------------------------ Ereignisse
$("#list").addEventListener("click", (e) => { const b = e.target.closest("[data-id]"); if (b) spoolSheet(byId(+b.dataset.id)); });
$("#chips").addEventListener("click", (e) => { const b = e.target.closest("[data-f]"); if (b) { ui.filter = b.dataset.f; renderList(); } });
$("#q").addEventListener("input", (e) => { ui.q = e.target.value; renderList(); });
$("#hist").addEventListener("click", (e) => {
  const u = e.target.closest("[data-undo]")?.dataset.undo; if (!u) return;
  const h = doc.history.find((x) => x.uid === u);
  if (h && confirm(`„${h.name}“ löschen und ${fmtG(h.grams)} zurückbuchen?`)) { doc.history = doc.history.filter((x) => x !== h); commit(); }
});
document.querySelectorAll("nav button").forEach((b) => b.addEventListener("click", () => go(b.dataset.v)));
$("#rq").addEventListener("input", (e) => { ui.rq = e.target.value; renderRegal(); });
for (const id of ["#kgrid", "#kprint"]) $(id).addEventListener("click", (e) => { const c = e.target.closest("[data-fach]"); if (c) { ui.fach = ui.fach === c.dataset.fach ? null : c.dataset.fach; renderRegal(); } });
$("#kdetail").addEventListener("click", (e) => {
  const r = e.target.closest("[data-id]"); if (r) return spoolSheet(byId(+r.dataset.id));
  const m = e.target.closest("[data-move]"); if (m) moveSheet(m.dataset.move);
  const bk = e.target.closest("[data-back]"); if (bk) { const s = byId(+bk.dataset.back), f = toShelf(s); commit(); toast(f ? `Zurück in Fach ${f}` : "Kein Fach frei"); return; }
  const t = e.target.closest("[data-ftog]");
  if (t) { const f = t.dataset.ftog, l = (doc.fach_off ||= []); const i = l.indexOf(f); if (i >= 0) l.splice(i, 1); else l.push(f); l.sort((a, b) => FAECHER.indexOf(a) - FAECHER.indexOf(b)); commit(); }
});
$("#qAdd").addEventListener("click", () => doc.spools.length ? useSheet(null, { plan: true }) : toast("Erst eine Spule anlegen"));
$("#queue").addEventListener("click", (e) => {
  const d = e.target.closest("[data-qdone]"), x = e.target.closest("[data-qdel]");
  if (d) { const q = doc.queue.find((i) => i.uid === d.dataset.qdone); if (q) useSheet(byUid(q.spool_uid), { info: q, queueUid: q.uid }); }
  if (x && confirm("Aus der Warteschlange löschen?")) { doc.queue = doc.queue.filter((i) => i.uid !== x.dataset.qdel); commit(); }
});
$("#shopCopy").addEventListener("click", () => {
  const items = shoppingList();
  const txt = items.length ? "Filament-Einkaufsliste\n" + items.map((g) => `- ${g.name} (noch ${fmtG(Math.max(g.rest, 0))})`).join("\n") : "Nichts zu kaufen";
  (navigator.clipboard ? navigator.clipboard.writeText(txt) : Promise.reject()).then(() => toast("Kopiert"), () => toast(txt));
});
$("#scanBtn").addEventListener("click", scanSheet);
$("#msAdd").addEventListener("click", () => minSheet(null));
$("#minstock").addEventListener("click", (e) => { const d = e.target.closest("[data-msdel]"); if (d && confirm("Regel löschen?")) { doc.min_stock.splice(+d.dataset.msdel, 1); commit(); } });
window.addEventListener("hashchange", () => { openFromHash(); openImport(); });
$("#fab").addEventListener("click", () => editSheet(null));
$("#sync").addEventListener("click", () => sync());
$("#bSync").addEventListener("click", () => sync());
$("#sKallax").addEventListener("change", (e) => {
  doc.kallax_layout = e.target.value; commit(); render();
  const lost = doc.spools.filter((s) => s.remaining_g > 0 && s.fach && !FAECHER.includes(s.fach)).length;
  if (lost) alert(`Regal umgestellt. ${lost} Spule(n) liegen jetzt in einem Fach, das es nicht mehr gibt – die bitte neu einsortieren.`);
});
$("#bLogout").addEventListener("click", logout);
for (const [id, k] of [["#sW", "watts"], ["#sKwh", "kwh"], ["#sLow", "low"], ["#sCap", "cap"]])
  $(id).addEventListener("change", (e) => { const v = num(e.target.value); if (v != null) { settings[k] = v; LS.set("settings", settings); render(); } });
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") sync(); });
window.addEventListener("online", () => sync());
setInterval(() => { if (document.visibilityState === "visible") sync(); }, 20000);

window.__fm = { mergeDocs, recompute };   // für automatische Tests

// ------------------------------------------------------------------ Start
function startApp() {
  $("#login").hidden = true; $("#app").hidden = false;
  if (navigator.userAgent.includes("FilamentApp")) $("#installCard").hidden = true;   // läuft schon als App
  recompute(doc); render();
}
(function boot() {
  const m = location.hash.match(/u=([^&]+)&k=([^&]+)/);    // Handy-Link aus dem PC-Programm
  if (m) {
    const cfg = LS.get("cfg", {}); cfg.url = decodeURIComponent(m[1]); cfg.key = decodeURIComponent(m[2]); LS.set("cfg", cfg);
    history.replaceState(null, "", location.pathname);
  }
  if (!Object.keys(snap).length && doc.spools.length + doc.history.length) takeSnap();
  openImport();
  if (auth && auth.refresh) { startApp(); openFromHash(); sync().then(() => { openFromHash(); openImport(); }); } else showLogin();
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
})();
}
