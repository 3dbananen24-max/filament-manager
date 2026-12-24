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
const BRANDS = [
  "123-3D", "22 Network", "3D Fila", "3D Lab", "3D Printing Canada", "3D-basics", "3D-Fuel", "3DE", "3DEA", "3DFOX", "3DHoJor",
  "3DJake", "3DK Berlin", "3DO", "3DPower", "3DXTech", "4D-Lab", "Abaflex", "Aceaddity", "ACESAY", "add:north", "Alchemakes",
  "Alzament", "Amazon Basics", "Ambrosia", "AmeLeis", "American Filament", "Amolen", "Anycubic", "Arianeplast", "Artillery",
  "ATARAXIA ART", "Atomic Filament", "Aurapol", "Azurefilm", "Bambu Lab", "BASF Forward AM", "Bavaria Filaments", "BigRep",
  "BIQU", "Bresser", "Buddy3D", "BuildVolume", "C-tech", "Cai Lab", "CC3D", "CHCKX", "Clas Ohlson", "Cliever", "Closin",
  "COEX 3D", "ColorFabb", "Cookiecad", "Copymaster", "CR3D", "Creality", "Dancyn 3D Prints", "Das Filament", "Deeplee",
  "Devil Design", "Dremel", "Duramic", "EasyPrint", "EconoFil", "Elegoo", "Eolas Prints", "EPAX", "Eryone", "eSun", "EUMAKERS",
  "Extrudr", "F3D Filament", "Fiberlogy", "Fiberon", "FiberThree", "Filacraft", "FilaCube", "Filafarm", "Filamatrix",
  "Filament Unger", "Filamentive", "FilamentPM", "Filamentree", "Filamentworld", "Filatech", "Filaxix", "Filazoo", "Filkemp",
  "Fillamentum", "Flashforge", "Floreon3D", "Formfutura", "Francofil", "Fremover", "Fusion", "Geeetech", "Gembird", "Giantarm",
  "Gizmo Dorks", "GratKit", "GST3D", "Hatchbox", "Henkel", "Hobby Lobby", "Hotfine", "iBOSS 3D", "IC3D", "IEMAI", "igus",
  "IIID MAX", "Inland", "Insignia", "Inslogic", "Intamsys", "iSangHu", "iSANMATE", "Janbex", "Jayo", "Jessie", "Kexcelled",
  "Kimya", "Kingroon", "KiwiFil", "L3D", "Landu", "LayerWorks Solutions", "LDO", "LineBoss Filament", "LOCYFENS", "lostboyslab",
  "Lovoon", "Machi", "Make Market", "MarsWork", "Material 4 Print", "Matter3D Inc", "MatterHackers", "Mika3D",
  "Mitsubishi Chemical", "Mosaic", "Nanovia", "Nebula", "Nexaforge", "NextShapes", "NinjaTek", "Nobufil", "Noctuo", "Noulei",
  "NovaMaker", "Novtau", "NTH Grillon", "Numakers", "Overture", "OVV3D", "OWL Filament", "Panchroma", "Paramount 3D", "Patron EG",
  "Phrozen", "Plast Spaw", "Plasty Mladeč", "Polar Filament", "Polymaker", "Precision 3D Filament", "PrimaCreator", "PrimaSelect",
  "PrimaValue", "Print With Smile", "Print-Me", "Printed Solid", "Printy Please", "Professional LAB", "Prografen",
  "Proteor Print", "Protopasta", "Prusament", "Purefil", "Push Plastic", "Qidi", "R3D", "Raise3D", "RatRig", "Recreus",
  "RecyclingFabrik", "Redline Filament", "Renkforce", "Rosa3D", "RS PRO", "SainSmart", "Sakata 3D", "Siddament", "Siraya Tech",
  "Slic3D (Jaycar)", "SMART MATERIALS 3D", "SmartPrint", "Snapmaker", "Soleyin", "SOVB 3D", "Sovol", "Spectrum", "StrongHero3D",
  "Sunlu", "Taulman3D", "Tecbears", "Tectonic 3D", "TEQStone", "The Filament", "Tianse", "Tinmorry", "TreeD", "Ultimaker",
  "UniTak3D", "VANYO", "Verbatim", "Voolt3D", "Voxelab", "VoxelPLA", "Winkle", "Würth", "XZN", "YooPai", "YXPOLYER", "Ziro",
  "Zortrax", "Zyltech", "Sonstige"];
// Namen, die auch als normale Wörter auf Etiketten stehen: beim Foto-Erkennen nicht als Marke werten
const BRANDS_VAGUE = ["The Filament", "Fusion", "Mosaic", "Nebula"];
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
  const jobs = mergeList(a.jobs, b.jobs);
  jobs.sort((x, y) => ((x.t || 0) - (y.t || 0)) || ((x.uid || "") < (y.uid || "") ? -1 : (x.uid || "") > (y.uid || "") ? 1 : 0));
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
  return { v: 1, spools, history, queue, orders, jobs, deleted, memory: clone(newer.memory || {}), custom_brands: [...(newer.custom_brands || [])],
    min_stock: clone(newer.min_stock || []), fach_off: [...(newer.fach_off || (newer === a ? b : a).fach_off || ["A3", "B3", "C3", "D3"])],
    kallax_layout: newer.kallax_layout || (newer === a ? b : a).kallax_layout || "quer",
    inv: clone((newer.inv && Object.keys(newer.inv).length ? newer.inv : null) || (newer === a ? b : a).inv || {}),
    cfg: clone((newer.cfg && Object.keys(newer.cfg).length ? newer.cfg : null) || (newer === a ? b : a).cfg || {}),
    extra_mtime: Math.max(a.extra_mtime || 0, b.extra_mtime || 0), next_id: Math.max(a.next_id || 1, b.next_id || 1, top + 1) };
}

function recompute(d) {
  for (const s of d.spools) {
    const used = d.history.filter((h) => h.spool_uid === s.uid && (h.t || 0) > (s.base_time || 0)).reduce((a, h) => a + (h.grams || 0), 0);
    s.remaining_g = Math.max((s.base_g || 0) - used, 0);
  }
}

const APP_VERSION = "4.31";

// ------------------------------------------------------------------ Zustand
let doc = LS.get("doc", { v: 1, spools: [], history: [], queue: [], min_stock: [], fach_off: ["A3", "B3", "C3", "D3"], deleted: {}, memory: {}, custom_brands: [], extra_mtime: 0, next_id: 1 });
if (!doc.fach_off) doc.fach_off = ["A3", "B3", "C3", "D3"];   // untere Reihe nicht als Lager
let snap = LS.get("snap", {});
let snapExtra = LS.get("snapExtra", "");
const settings = Object.assign({ watts: 120, kwh: 0.35, low: 150, cap: 6 }, LS.get("settings", {}));
let auth = LS.get("auth", null);       // {url,key,email,access,refresh,exp,uid}
let ui = { view: "lager", filter: "alle", q: "", rq: "", fach: null };

const extraHash = () => stable([doc.memory || {}, doc.custom_brands || [], doc.min_stock || [], doc.fach_off || [], doc.kallax_layout || "quer", doc.inv || {}, doc.cfg || {}]);
function takeSnap() {
  snap = {};
  for (const r of [...doc.spools, ...doc.history, ...(doc.queue || []), ...(doc.orders || []), ...(doc.jobs || [])]) snap[r.uid] = recHash(r);
  snapExtra = extraHash();
}
function commit() {           // nach jeder Änderung: Zeitstempel setzen, speichern, syncen
  recompute(doc);
  const t = nowMs(), seen = new Set();
  for (const r of [...doc.spools, ...doc.history, ...(doc.queue || []), ...(doc.orders || []), ...(doc.jobs || [])]) {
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
  const tab = cfg().dry_days || {}, m = (s.material || "").toUpperCase();
  const k = Object.keys(tab).sort((a, b) => b.length - a.length).find((x) => m.startsWith(x.toUpperCase()));
  const lim = k ? +tab[k] : sensitive(s.material) ? 30 : 90;
  return [days, days > lim && s.remaining_g > 0];
}
const byId = (id) => doc.spools.find((s) => s.id === id);
const histCost = (x) => (x.cost_material || 0) + (x.cost_power || 0) + (x.cost_machine || 0);
const machineRate = () => +inv().hourly || 0;
const cfg = () => doc.cfg || {};
const FAIL_REASONS = ["Haftung / gelöst", "Spaghetti", "Düse verstopft", "Layer verschoben", "Filament leer / gerissen", "Warping", "Stromausfall / Abbruch", "Falsche Einstellung", "Sonstiges"];
const dotBg = (s) => s.color2 ? `linear-gradient(135deg, ${esc(s.color || "#888")} 50%, ${esc(s.color2)} 50%)` : esc(s.color || "#888");
const stars = (n) => (n ? "★".repeat(n) + "☆".repeat(5 - n) : "");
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
const PRINTERS = [["Kobra 4 · ACE Pro & Halter", ["ACE 1", "ACE 2", "ACE 3", "ACE 4", "Halter"]],
  ["Bambu Lab P1S · AMS & Halter", ["AMS 1", "AMS 2", "AMS 3", "AMS 4", "P1S Halter"]]];
const PRINTER_SLOTS = PRINTERS.flatMap((p) => p[1]);
const isSlot = (f) => PRINTER_SLOTS.includes(f);
const slotTitle = (f) => f === "Halter" ? "Spulenhalter am Kobra 4" : f === "P1S Halter" ? "Spulenhalter am P1S" : isSlot(f) ? `${f.startsWith("AMS") ? "AMS (P1S)" : "ACE Pro"} – Fach ${f.slice(-1)}` : `Fach ${f}`;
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
  const cost = h.reduce((a, x) => a + histCost(x), 0);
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
  renderList(); renderRegal(); renderPlan(); renderOrders(); renderJobs(); renderHist(); renderStats(); renderMore();
  pushWidget();
}

// Startbildschirm-Widget der Android-App mit den wichtigsten Zahlen füttern
function pushWidget() {
  try {
    if (!window.FMAndroid || !FMAndroid.setWidget) return;
    const sp = doc.spools.filter((s) => !s.ordered), low = sp.filter((s) => s.remaining_g > 0 && s.remaining_g < settings.low);
    const dryN = sp.filter((s) => dry(s)[1]).length, last = doc.history[0];
    const lines = [];
    if (low.length) lines.push("Fast leer: " + low.slice(0, 3).map((s) => `${s.color_name || "#" + s.id} ${s.material || ""} (${fmtG(s.remaining_g)})`).join(", ") + (low.length > 3 ? " …" : ""));
    if (dryN) lines.push(`${dryN}× trocknen fällig`);
    if (last) lines.push(`Zuletzt: ${last.name || "Druck"} · ${fmtG(last.grams)} · ${(last.date || "").slice(5)}`);
    const q = (doc.queue || []).length;
    if (q) lines.push(`${q} Druck(e) geplant`);
    FMAndroid.setWidget(`🦆 ${fmtG(sp.reduce((a, s) => a + s.remaining_g, 0))} auf Lager · ${sp.length} Spulen`, lines.join("\n") || "Alles im grünen Bereich");
  } catch {}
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
    $("#list").innerHTML = `<div class="emptyhint"><img src="drucker-ente.jpg" alt="">${doc.spools.length ? "Keine Spule passt zum Filter." : "Noch keine Spulen – tippe auf + oder synchronisiere mit dem PC."}</div>`;
    return;
  }
  $("#list").innerHTML = rows.map((s) => {
    const pct = Math.max(0, Math.min(100, (100 * s.remaining_g) / (s.net_g || 1)));
    const [days, over] = dry(s);
    const cls = ["spool", s.remaining_g <= 0 ? "empty" : s.remaining_g < settings.low ? "low" : "", s.sealed ? "sealed" : ""].join(" ");
    const badges = (s.sealed ? `<span class="badge b-seal">eingeschweißt</span>` : "") + (over ? `<span class="badge b-dry">trocknen · ${days} Tg.</span>` : "");
    return `<button class="${cls}" data-id="${s.id}">
      <span class="dot" style="background:${dotBg(s)}"></span>
      <span class="t">${esc(s.color_name || "Spule")} · ${esc(s.material || "")}${badges}</span>
      <span class="g">${fmtG(s.remaining_g)}</span>
      <span class="m">#${s.id} ${esc(s.brand || "")}${s.fach ? " · Fach " + esc(s.fach) : ""}${s.location ? " · " + esc(s.location) : ""}${s.rating ? ` · <span style="color:var(--orange)">${"★".repeat(s.rating)}</span>` : ""}</span>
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
  $("#kprint").innerHTML = PRINTERS.map(([titel, slots]) => `<div class="ptitle">${titel}</div>` + slots.map((f) => {
    const sp = fachSpools(f)[0];
    return `<button class="kcell${sp ? "" : " empty"}${hits.has(f) ? " hit" : ""}${ui.fach === f ? " sel" : ""}" data-fach="${f}">
      <span class="kh">${f.endsWith("Halter") ? "Halter" : f.slice(-1)}</span>
      <span class="kdots">${sp ? `<i style="background:${esc(sp.color)}"${q && !match(sp) ? ' class="dim"' : ""}></i>` : '<small class="m">frei</small>'}</span></button>`;
  }).join("")).join("");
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
  const g = h.reduce((a, x) => a + x.grams, 0), c = h.reduce((a, x) => a + histCost(x), 0);
  $("#histHead").textContent = `${h.length} Drucke · ${fmtG(g)} · ${fmtEur(c)}`;
  $("#hist").innerHTML = h.length ? h.slice(0, 200).map((x) => `<div class="hist">
      <div><b>${x.failed ? '<span class="bad">✗ Fehldruck:</span> ' : ""}${esc(x.name || "Druck")}</b>${x.project ? ` <span class="badge b-seal">${esc(x.project)}</span>` : ""}<br><small>${esc(x.date || "")} · ${esc(x.spool || "")}${x.hours ? " · " + fmtH(x.hours) : ""} · ${fmtEur(histCost(x))}${x.fail_reason ? " · " + esc(x.fail_reason) : ""}${x.flush_g ? ` · ${fmtG(x.flush_g)} Spülabfall` : ""}</small></div>
      <div class="x"><b>${fmtG(x.grams)}</b><br><button class="btn" style="padding:4px 10px;min-height:0;font-size:13px" data-undo="${esc(x.uid)}">Rückgängig</button></div></div>`).join("")
    : `<div class="emptyhint">Noch keine Drucke gebucht.</div>`;
}

function renderStats() {
  const h = doc.history, n = h.length;
  const g = h.reduce((a, x) => a + x.grams, 0), c = h.reduce((a, x) => a + histCost(x), 0);
  $("#kpis").innerHTML = [["Verbraucht", (g / 1000).toLocaleString("de-DE", { maximumFractionDigits: 2 }) + " kg"], ["Kosten", fmtEur(c)],
    ["Drucke", n], ["Ø pro Druck", n ? fmtG(g / n) : "–"],
    ["Druckstunden", Math.round(h.reduce((a, x) => a + (x.hours || 0), 0)) + " h"],
    ["Maschinenzeit", fmtEur(h.reduce((a, x) => a + (x.cost_machine || 0), 0))]].map(([k, v]) => `<div class="kpi"><span>${k}</span><b>${v}</b></div>`).join("");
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
  $("#insights").innerHTML = insightsHtml();
  $("#mats").innerHTML = items.length ? items.map(([m, v]) => `<div style="margin:8px 0"><div style="display:flex"><span>${esc(m)}</span><span style="margin-left:auto;color:var(--muted)">${fmtG(v)}</span></div><div class="bar" style="margin-top:4px"><i style="width:${(100 * v) / mm}%"></i></div></div>`).join("") : `<div class="m">–</div>`;
}

function insightsHtml() {
  const h = doc.history, out = [];
  const cut = nowMs() - 60 * 864e5, use = {};
  for (const x of h) if ((x.t || 0) >= cut) use[x.spool_uid] = (use[x.spool_uid] || 0) + x.grams;
  const soon = doc.spools.filter((s) => s.remaining_g > 0 && use[s.uid] > 0 && !s.ordered).map((s) => [s.remaining_g / (use[s.uid] / 60), s])
    .filter(([d]) => d <= 60).sort((a, b) => a[0] - b[0]).slice(0, 5);
  out.push(`<b>⏳ Bald leer</b><br>` + (soon.length ? soon.map(([d, s]) => `<span class="${d < 14 ? "bad" : ""}">${esc(label(s))} – reicht etwa ${Math.max(1, Math.round(d))} Tage</span>`).join("<br>") : `<span class="m">In den nächsten zwei Monaten wird nichts leer.</span>`));
  const d = new Date(), mk = (y, m) => `${y}-${String(m).padStart(2, "0")}`;
  const cur = mk(d.getFullYear(), d.getMonth() + 1), pd = new Date(d.getFullYear(), d.getMonth() - 1, 1), prev = mk(pd.getFullYear(), pd.getMonth() + 1);
  const sum = (k) => h.filter((x) => (x.date || "").startsWith(k)).reduce((a, x) => [a[0] + x.grams, a[1] + histCost(x)], [0, 0]);
  const [a, b] = [sum(cur), sum(prev)], pc = (x, y) => (y ? ` (${x >= y ? "+" : "−"}${Math.abs(Math.round(((x - y) / y) * 100))} %)` : "");
  out.push(`<b>📅 Dieser Monat vs. Vormonat</b><br>${fmtG(a[0])}${pc(a[0], b[0])} · ${fmtEur(a[1])}${pc(a[1], b[1])}<br><span class="m">Vormonat ${fmtG(b[0])} · ${fmtEur(b[1])}</span>`);
  const last = {};
  for (const x of h) last[x.spool_uid] = (last[x.spool_uid] || "") > (x.date || "") ? last[x.spool_uid] : (x.date || "").slice(0, 10);
  const stock = doc.spools.filter((s) => s.remaining_g > 0 && !s.ordered);
  const old = stock.filter((s) => { const r = last[s.uid] || s.added; return r && (new Date(today()) - new Date(r)) / 864e5 >= 90; });
  out.push(`<b>💰 Lagerwert</b><br>${fmtEur(stock.reduce((a2, s) => a2 + s.remaining_g * ppg(s), 0))} in ${stock.length} Spule${stock.length === 1 ? "" : "n"}` +
    (old.length ? `<br><span class="m">Ladenhüter (3+ Monate unbenutzt): ${old.slice(0, 5).map((s) => esc(label(s))).join(", ")}${old.length > 5 ? " …" : ""}</span>` : ""));
  const fails = h.filter((x) => x.failed);
  if (fails.length) {
    const r = {};
    for (const x of fails) r[x.fail_reason || "ohne Grund"] = (r[x.fail_reason || "ohne Grund"] || 0) + 1;
    out.push(`<b>✗ Fehldrucke</b><br>${fails.length} von ${h.length} · ${Object.entries(r).sort((p, q) => q[1] - p[1]).map(([k, v]) => `${esc(k)} ${v}×`).join(" · ")}`);
  }
  const L = cfg().learn || {};
  if (Object.keys(L).length) out.push(`<b>⚖️ Slicer gegen Waage</b><br>` + Object.entries(L).map(([k, x]) => { const [b2, m] = k.split("|"); return `${esc(b2.charAt(0).toUpperCase() + b2.slice(1))} ${esc((m || "").toUpperCase())}: ${Math.round(Math.abs(x.f - 1) * 100)} % ${x.f >= 1 ? "mehr" : "weniger"}`; }).join("<br>"));
  return out.map((x) => `<div style="margin:6px 0 12px">${x}</div>`).join("");
}

function renderMore() {
  $("#acct").innerHTML = auth ? `Angemeldet als <b>${esc(auth.email || "")}</b>` : "";
  $("#sKallax").value = doc.kallax_layout === "hoch" ? "hoch" : "quer";
  $("#appVer").textContent = `Filament-Manager ${APP_VERSION} 🦆`;
  $("#sCap").value = settings.cap; $("#sW").value = settings.watts; $("#sKwh").value = String(settings.kwh).replace(".", ","); $("#sLow").value = settings.low;
}

// ------------------------------------------------------------------ Bottom-Sheets
// ---- Versionsanzeige: oben im Kopf, Antippen zeigt alle Versionen und ob es Neues gibt
const APK_MIN = "4.28";   // neueste APK-Funktionen (Dateien aus Aufträgen öffnen) – darunter wird das Versions-Schild orange
const apkOld = () => (!!window.FMAndroid || navigator.userAgent.includes("FilamentApp")) && !(apkVersion() && vNum(apkVersion()) >= vNum("4.24"));   // Dateiauswahl ab 4.24
const REL = "https://github.com/3dbananen24-max/filament-manager/releases/latest/download/";
const apkVersion = () => { try { return window.FMAndroid && FMAndroid.version ? FMAndroid.version() : null; } catch { return null; } };
const vNum = (v) => String(v || "0").split(".").map(Number).reduce((a, x, i) => a + (x || 0) / 1000 ** i, 0);
async function latestVersion() {
  try { const t = await (await fetch("app.js?v=" + Date.now(), { cache: "no-store" })).text(); return (t.match(/APP_VERSION = "([\d.]+)"/) || [])[1] || null; }
  catch { return null; }
}
async function versionSheet() {
  const apk = apkVersion(), inApp = !!window.FMAndroid || navigator.userAgent.includes("FilamentApp");
  const row = (t, v, note) => `<div class="row"><div><b>${t}</b>${note ? `<br><small>${note}</small>` : ""}</div><div class="x"><b>${esc(v)}</b></div></div>`;
  openSheet(`<h3>Versionen</h3>
    ${row("Handy-App (Funktionen)", APP_VERSION, `<span id="vChk" class="m">prüfe auf GitHub …</span>`)}
    ${inApp ? row("Android-App (installierte APK)", apk || "alt", apk && vNum(apk) >= vNum(APK_MIN) ? `<span class="good">✓ aktuell genug</span>`
      : `<span class="bad">Bitte neue APK installieren</span> – sonst gehen Drucken und Teilen nicht`) : row("Geöffnet im Browser", "–", "keine APK nötig")}
    ${row("PC-Programm", "", `Die Version steht am PC oben im Fenstertitel.`)}
    <div class="acts">${inApp ? `<a class="btn wide" href="${REL}Filament-Manager.apk">📲 Neueste Android-App laden</a>` : ""}
    <button class="btn wide" id="vReload">🔄 Neu laden</button><button class="btn pri wide" id="vClose">Schließen</button></div>`);
  $("#sheet").onclick = null; $("#vClose").onclick = closeSheet;
  $("#vReload").onclick = async () => { try { for (const k of await caches.keys()) await caches.delete(k); } catch {} location.reload(); };
  const l = await latestVersion(), el = $("#vChk"); if (!el) return;
  if (!l) el.innerHTML = "Konnte GitHub nicht erreichen (offline?)";
  else if (vNum(l) > vNum(APP_VERSION)) el.innerHTML = `<span class="bad">Neue Version ${esc(l)} da</span> – „Neu laden“ tippen`;
  else el.innerHTML = `<span class="good">✓ Neueste Version</span>`;
}
async function versionBadge() {
  const b = $("#verBadge"); b.textContent = "v" + APP_VERSION;
  const l = await latestVersion(), apk = apkVersion(), inApp = !!window.FMAndroid || navigator.userAgent.includes("FilamentApp");
  const old = (l && vNum(l) > vNum(APP_VERSION)) || (inApp && !(apk && vNum(apk) >= vNum(APK_MIN)));
  b.classList.toggle("new", !!old); if (old) b.textContent = "v" + APP_VERSION + " · Update";
}
$("#verBadge").addEventListener("click", versionSheet);
setTimeout(versionBadge, 1500);

function openSheet(html) { $("#sheet").innerHTML = `<div class="grab"></div>` + html; $("#sheetBg").style.display = "block"; requestAnimationFrame(() => $("#sheet").classList.add("on")); }
function closeSheet() { $("#sheet").classList.remove("on"); $("#sheetBg").style.display = "none"; }
$("#sheetBg").addEventListener("click", closeSheet);

function spoolSheet(s) {
  const [days, over] = dry(s);
  openSheet(`<h3><span class="dot" style="display:inline-block;width:22px;height:22px;vertical-align:-4px;background:${dotBg(s)};border-width:2px"></span> ${esc(label(s))}</h3>
    <div class="m">${fmtG(s.remaining_g)} von ${fmtG(s.net_g)} · ${s.sealed ? "eingeschweißt" : `offen seit ${days} Tg.${over ? " – trocknen fällig" : ""}`}${s.location ? " · " + esc(s.location) : ""}${s.fach ? " · Fach " + esc(s.fach) : ""}${s.temp_nozzle ? ` · ${s.temp_nozzle} °C / ${s.temp_bed || 0} °C` : ""}${s.rating ? ` · ${stars(s.rating)}` : ""}${s.note ? `<br>${esc(s.note)}` : ""}</div>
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
      <button class="btn wide" data-a="nfc">NFC-Aufkleber beschreiben</button>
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
    else if (a === "nfc") nfcSheet(s);
    else if (a === "edit") editSheet(s);
    else if (a === "dried") { s.dried = today(); if (s.sealed) { s.sealed = false; s.opened = today(); } closeSheet(); commit(); toast("Als heute getrocknet markiert"); }
    else if (a === "seal") { if (s.sealed) { s.sealed = false; s.opened = today(); } else s.sealed = true; closeSheet(); commit(); }
    else if (a === "dup") {
      const c = { ...clone(s), id: nextId(), uid: newUid(), added: today(), dried: "", location: "", sealed: true, opened: "" };
      setRest(c, s.net_g); doc.spools.push(c); remember(c); closeSheet(); commit(); toast(`Neue volle Spule #${c.id} angelegt`);
    } else if (a === "del") { if (confirm(`Spule ${label(s)} löschen?`)) { doc.spools = doc.spools.filter((x) => x !== s); closeSheet(); commit(); } }
  };
}
// NFC-Aufkleber: derselbe Link wie im QR-Etikett. Direkt beschreiben kann nur Chrome auf Android, sonst Link für eine NFC-App kopieren.
function nfcSheet(s) {
  const link = location.origin + location.pathname + "#s=" + s.uid, geht = "NDEFReader" in window && window.top === window;
  openSheet(`<h3>NFC-Aufkleber</h3><div class="m">${esc(label(s))}</div>
    <div class="info" id="nI">${geht ? "Auf „Beschreiben“ tippen und den Aufkleber hinten ans Handy halten. Was vorher drauf war, wird ersetzt." : "Hier kann der Aufkleber nicht direkt beschrieben werden. Öffne die Seite in Chrome auf dem Handy – oder kopiere den Link und schreib ihn mit einer NFC-App als Webadresse auf den Aufkleber."}</div>
    <div class="acts"><button class="btn${geht ? "" : " pri"}" data-a="copy">Link kopieren</button>${geht ? '<button class="btn pri" data-a="write">Beschreiben</button>' : '<button class="btn" data-a="x">Schließen</button>'}</div>`);
  const info = (t) => { const i = $("#nI"); if (i) i.textContent = t; };
  $("#sheet").onclick = async (e) => {
    const a = e.target.closest("[data-a]")?.dataset.a; if (!a) return;
    if (a === "x") return closeSheet();
    if (a === "copy") { try { await navigator.clipboard.writeText(link); toast("Link kopiert"); } catch { info(link); } return; }
    const stop = new AbortController(), t = setTimeout(() => stop.abort(), 30000);
    info("Jetzt den Aufkleber hinten ans Handy halten …");
    try { await new NDEFReader().write({ records: [{ recordType: "url", data: link }] }, { signal: stop.signal }); info("Fertig! Handy dranhalten öffnet jetzt diese Spule."); }
    catch (err) { info(err.name === "NotAllowedError" ? "NFC wurde nicht erlaubt. Bitte im Browser erlauben und noch einmal versuchen." : err.name === "NotSupportedError" || err.name === "NotReadableError" ? "Bitte NFC in den Handy-Einstellungen einschalten." : "Hat nicht geklappt. Aufkleber ruhig länger dranhalten und noch einmal versuchen."); }
    finally { clearTimeout(t); }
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
    ${plan ? "" : `<div class="row2"><label class="f">Spülabfall (g)<input id="uFl" inputmode="decimal" placeholder="0"></label><label class="f">Projekt<input id="uPr" list="dlPr" placeholder="optional"></label></div>
    <datalist id="dlPr">${[...new Set(doc.history.map((x) => x.project).filter(Boolean))].map((v) => `<option value="${esc(v)}">`).join("")}</datalist>
    <label class="check"><input type="checkbox" id="uF"> Fehldruck / abgebrochen bei <input id="uP" inputmode="numeric" value="50" style="width:64px;padding:6px;border:1px solid var(--line);border-radius:8px;background:var(--field)"> %</label>
    <label class="f" id="uRw" hidden>Grund<select id="uR"><option value="">–</option>${FAIL_REASONS.map((r) => `<option>${esc(r)}</option>`).join("")}</select></label>`}
    <div class="info" id="uI"></div>
    <div class="acts"><button class="btn" data-a="x">Abbrechen</button><button class="btn pri" data-a="ok">${plan ? "In Warteschlange" : "Buchen"}</button></div>`);
  if (info.name) $("#uN").value = info.name;
  if (info.grams) $("#uG").value = String(+info.grams.toFixed(1)).replace(".", ",");
  if (info.hours) { const m = Math.round(info.hours * 60); $("#uH").value = Math.floor(m / 60); $("#uM").value = m % 60; }
  const vals = () => {
    let g = num($("#uG").value, 0), h = num($("#uH").value, 0) + num($("#uM").value, 0) / 60;
    const failed = !plan && $("#uF").checked, pct = Math.max(0, Math.min(100, num($("#uP") ? $("#uP").value : 100, 100)));
    let flush = plan ? 0 : Math.max(0, num($("#uFl").value, 0));
    if (failed) { g = (g * pct) / 100; h = (h * pct) / 100; flush = (flush * pct) / 100; }
    g += flush;
    return { g, h, failed, pct, flush };
  };
  const upd = () => {
    const s = byId(+$("#uS").value), { g, h, failed, flush } = vals();
    if ($("#uRw")) $("#uRw").hidden = !failed;
    const mat = g * ppg(s), pow = (h * settings.watts / 1000) * settings.kwh, mach = h * machineRate(), rest = s.remaining_g - g;
    $("#uI").innerHTML = (failed ? `Fehldruck – es zählt nur der gedruckte Anteil.<br>` : "") + `Material ${fmtEur(mat)} + Strom ${fmtEur(pow)} + Maschine ${fmtEur(mach)} = <b>${fmtEur(mat + pow + mach)}</b><br>Es werden ${fmtG(g)} abgezogen${flush ? ` (davon ${fmtG(flush)} Spülabfall)` : ""} · danach Rest ${fmtG(Math.max(rest, 0))}${rest < 0 ? " ⚠ reicht nicht!" : ""}${s.sealed ? "<br>Spule wird als geöffnet markiert." : ""}`;
  };
  ["#uS", "#uG", "#uH", "#uM", "#uF", "#uP", "#uFl"].forEach((k) => $(k) && $(k).addEventListener("input", upd)); upd();
  $("#sheet").onclick = (e) => {
    const a = e.target.closest("[data-a]")?.dataset.a; if (!a) return;
    if (a === "x") return closeSheet();
    const s = byId(+$("#uS").value), { g, h, failed, pct, flush } = vals();
    if (g <= 0 && !failed) return toast("Bitte Gramm eingeben");
    if (plan) {
      (doc.queue ||= []).push({ uid: newUid(), t: nowMs(), name: $("#uN").value.trim() || "Druck", grams: g, hours: h, spool_uid: s.uid });
      closeSheet(); commit(); return toast("In die Warteschlange eingetragen");
    }
    if (opt.queueUid) doc.queue = (doc.queue || []).filter((x) => x.uid !== opt.queueUid);
    if (s.sealed) { s.sealed = false; s.opened = today(); }
    const d = new Date();
    const rec = { uid: newUid(), t: nowMs(), name: $("#uN").value.trim() || "Druck", grams: g, hours: h,
      cost_material: +(g * ppg(s)).toFixed(4), cost_power: +((h * settings.watts / 1000) * settings.kwh).toFixed(4),
      cost_machine: +(h * machineRate()).toFixed(4), file: "",
      failed, pct: failed ? pct : 100,
      spool_id: s.id, spool_uid: s.uid, spool: label(s), material: s.material || "",
      date: `${today()} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}` };
    if (flush) rec.flush_g = +flush.toFixed(2);
    if ($("#uPr").value.trim()) rec.project = $("#uPr").value.trim();
    if (failed && $("#uR").value) rec.fail_reason = $("#uR").value;
    doc.history.unshift(rec);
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

function editSheet(s, preset) {
  const isNew = !s;
  if (isNew) {
    const b = top("brand") || "Anycubic", m = top("material") || "PLA";
    s = { brand: b, material: m, color_name: "", color: "#888888", location: top("location") || "",
      net_g: num(top("net", b) || top("net", "*"), 1000), empty_g: num(top("empty", b) || top("empty", "*"), 150),
      price: num(top("price", `${b}|${m}`) || top("price", b) || top("price", "*"), 18.99),
      diameter: num(top("diameter", b) || top("diameter", "*"), 1.75), sealed: true, note: "", dried: "" };
    s.remaining_g = s.net_g;
    if (preset) Object.assign(s, preset);
  }
  const dl = (id, vals) => `<datalist id="${id}">${vals.map((v) => `<option value="${esc(v)}">`).join("")}</datalist>`;
  const de = (v) => String(v ?? "").replace(".", ",");
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  openSheet(`<h3>${isNew ? "Neue Spule" : "Spule bearbeiten"}</h3>${isNew && SR ? `<button type="button" class="btn wide" id="eVoice" style="width:100%;margin:6px 0 2px">🎤 Per Sprache: „Neue Sunlu PETG in Schwarz“</button>` : ""}
    <label class="f">Marke / Hersteller<input id="eB" list="dlB" value="${esc(s.brand)}"></label>${dl("dlB", allBrands())}
    <label class="f">Material<input id="eM" list="dlM" value="${esc(s.material)}"></label>${dl("dlM", byUsage(MATERIALS, "material"))}
    <div class="row2"><label class="f">Farbe (Name)<input id="eC" value="${esc(s.color_name)}"></label><label class="f">Farbmuster<input id="eX" type="color" value="${esc(s.color || "#888888")}"></label></div>
    <div class="row2"><label class="check" style="margin-top:22px"><input type="checkbox" id="eX2on"${s.color2 ? " checked" : ""}> Zweifarbig / Verlauf</label><label class="f">2. Farbe<input id="eX2" type="color" value="${esc(s.color2 || "#ffffff")}"></label></div>
    <div class="row2"><label class="f">Fach<select id="eF"><option value="">–</option>${FAECHER.filter((f) => !fachOff(f) || s.fach === f).map((f) => `<option${s.fach === f ? " selected" : ""}>${f}</option>`).join("")}<optgroup label="Am Drucker">${PRINTER_SLOTS.map((f) => `<option${s.fach === f ? " selected" : ""}>${f}</option>`).join("")}</optgroup></select></label>
      <label class="f">&nbsp;<button type="button" class="btn" id="eFs" style="width:100%;margin-top:4px">Fach vorschlagen</button></label></div>
    <label class="f">Lagerort<input id="eL" list="dlL" value="${esc(s.location)}"></label>${dl("dlL", locations())}
    <div class="row2"><label class="f">Düse (°C)<input id="eTn" inputmode="numeric" value="${esc(s.temp_nozzle || "")}"></label><label class="f">Bett (°C)<input id="eTb" inputmode="numeric" value="${esc(s.temp_bed || "")}"></label></div>
    <div class="row2"><label class="f">Netto neu (g)<input id="eN" inputmode="decimal" value="${de(s.net_g)}"></label><label class="f">Restmenge (g)<input id="eR" inputmode="decimal" value="${de(Math.round(s.remaining_g))}"></label></div>
    <div class="row2"><label class="f">Leerspule (g)<input id="eE" inputmode="decimal" value="${de(s.empty_g)}"></label><label class="f">Preis (€)<input id="eP" inputmode="decimal" value="${de(s.price)}"></label></div>
    <div class="row2"><label class="f">Bewertung<select id="eRt">${[0, 1, 2, 3, 4, 5].map((n) => `<option value="${n}"${(s.rating || 0) === n ? " selected" : ""}>${n ? "★".repeat(n) : "–"}</option>`).join("")}</select></label><label class="f">Barcode (EAN)<input id="eEan" inputmode="numeric" value="${esc(s.ean || "")}"></label></div>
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
  $("#eX2").addEventListener("input", () => { $("#eX2on").checked = true; });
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
    const brand = allBrands().filter((b) => !BRANDS_VAGUE.includes(b) && t.includes(" " + b.toLowerCase() + " ")).sort((a, b) => b.length - a.length)[0];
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
      color2: $("#eX2on").checked ? $("#eX2").value : "", rating: +$("#eRt").value || 0, ean: $("#eEan").value.replace(/\D/g, ""),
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
  openSheet(`<h3>Scannen</h3><div class="m">Halte die Kamera auf das QR-Etikett der Spule – oder auf den Barcode (EAN) einer neuen Spule.</div><video id="scanVideo" playsinline muted></video>
    <div class="acts"><button class="btn wide" data-a="x">Abbrechen</button></div>`);
  let stream = null, timer = null;
  const stop = () => { clearInterval(timer); if (stream) stream.getTracks().forEach((t) => t.stop()); };
  $("#sheet").onclick = (e) => { if (e.target.closest("[data-a='x']")) { stop(); closeSheet(); } };
  $("#sheetBg").addEventListener("click", stop, { once: true });
  let det;
  try { det = new BarcodeDetector({ formats: ["qr_code", "ean_13", "ean_8", "upc_a", "upc_e"] }); } catch { det = new BarcodeDetector({ formats: ["qr_code"] }); }
  navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } }).then((st) => {
    stream = st; const v = $("#scanVideo"); v.srcObject = st; v.play();
    timer = setInterval(async () => {
      try {
        const codes = await det.detect(v);
        const m = codes.map((c) => c.rawValue.match(/#s=([0-9a-f]+)/)).find(Boolean);
        if (m) { stop(); const sp = byUid(m[1]); closeSheet(); if (sp) spoolSheet(sp); else toast("Spule nicht gefunden"); return; }
        const ean = codes.map((c) => c.rawValue).find((v) => /^\d{8,14}$/.test(v));
        if (ean) { stop(); closeSheet(); eanFound(ean); }
      } catch {}
    }, 350);
  }).catch(() => { closeSheet(); toast("Kein Kamera-Zugriff"); });
}
function eanFound(ean) {
  const same = doc.spools.filter((s) => (s.ean || "") === ean);
  if (same.length) {
    const x = same[same.length - 1], keep = ["brand", "material", "color_name", "color", "color2", "net_g", "empty_g", "price", "diameter", "temp_nozzle", "temp_bed", "shop_url", "ean"];
    const pre = Object.fromEntries(keep.filter((k) => x[k] != null).map((k) => [k, x[k]]));
    pre.remaining_g = pre.net_g || 1000; pre.sealed = true; pre.rating = 0;
    toast(`Barcode bekannt: ${x.brand || ""} ${x.material || ""} ${x.color_name || ""} – bitte kurz prüfen`);
    editSheet(null, pre);
  } else {
    toast("Neuer Barcode – leg die Spule einmal an, beim nächsten Mal geht's automatisch");
    editSheet(null, { ean });
  }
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

// ------------------------------------------------------------------ Aufträge, Kunden, Rechnungen (wie PC)
const ORDER_STATUS = ["Angebot", "Offen", "Druckt", "Fertig", "Abgeholt"];
const isOffer = (o) => o.status === "Angebot";
const INV_DEF = { name: "", address: "", contact: "", small: false, profit: 30, hourly: 0.5 };
const inv = () => Object.assign({}, INV_DEF, doc.inv || {});
const qtyOf = (o) => Math.max(o.qty || 1, 1);
// Rechnungspositionen: Hauptteil + weitere Teile (wie order_lines am PC)
const orderLines = (o) => [[o.name || "3D-Druck", qtyOf(o), +o.price || 0],
  ...(o.extras || []).filter((x) => (x.name || "").trim() || x.price).map((x) => [x.name || "Teil", Math.max(x.qty || 1, 1), +x.price || 0])];
const orderTotal = (o) => Math.round(Math.max(orderLines(o).reduce((a, [, q, p]) => a + q * p, 0) + (+o.shipping || 0) - (+o.discount || 0), 0) * 100) / 100;
function salePrice(s, g, h, more = []) {
  const mat = g * (s ? ppg(s) : 0.02) + more.reduce((a, [ms, mg]) => a + mg * (ms ? ppg(ms) : 0.02), 0), pow = (h * settings.watts / 1000) * settings.kwh, i = inv();
  const base = mat + pow, machine = h * (+i.hourly || 0), total = (base + machine) * (1 + (+i.profit || 0) / 100);
  return { material: mat, power: pow, machine, cost: base + machine, price: total > 0 ? Math.round(total * 2 + 0.4999) / 2 : 0 };
}
const fmtSize = (b) => (b >= 1048576 ? (b / 1048576).toFixed(1).replace(".", ",") + " MB" : Math.max(1, Math.round(b / 1024)) + " KB");
// ---- Mehrfarbige Aufträge: weitere Rollen pro Auftrag (wie order_parts am PC)
const orderParts = (o) => [...(o.spool_uid || o.grams ? [[o.spool_uid || "", +o.grams || 0]] : []),
  ...(o.more || []).filter((x) => x.spool_uid || x.grams).map((x) => [x.spool_uid || "", +x.grams || 0])];
const hexRgb = (h) => { const m = /^#?([0-9a-f]{6})$/i.exec(String(h || "").trim()); return m ? [0, 2, 4].map((i) => parseInt(m[1].slice(i, i + 2), 16)) : null; };
function suggestSpool(list, info) {          // wie suggest_spool am PC
  let best = null, top = 0; const want = hexRgb(info.color), mat = (info.material || "").toUpperCase().split(/\s+/)[0] || "";
  for (const s of list) {
    if (s.remaining_g <= 0) continue;
    let sc = 0;
    if (mat && (s.material || "").toUpperCase().startsWith(mat)) sc += 3;
    const have = hexRgb(s.color);
    if (want && have) { const d = Math.hypot(want[0] - have[0], want[1] - have[1], want[2] - have[2]); sc += d < 40 ? 4 : d < 90 ? 2 : 0; }
    if ((s.location || "").toLowerCase().includes("drucker")) sc += 1;
    if (s.remaining_g >= (info.grams || 0)) sc += 0.5;
    if (s.sealed) sc -= 2.5;
    if (sc > top) { best = s; top = sc; }
  }
  return best;
}
function matchFilaments(list, fil) {
  const used = new Set();
  return fil.map((f) => { const s = suggestSpool(list.filter((x) => !used.has(x.uid)), f); if (s) used.add(s.uid); return [s, f]; });
}
function slicerFilaments(gcode = "", infoXml = "") {      // wie slicer_filaments am PC
  const out = new Map();
  for (const m of String(infoXml).matchAll(/<filament\b([^>]*)>/g)) {
    const a = Object.fromEntries([...m[1].matchAll(/(\w+)="([^"]*)"/g)].map((x) => [x[1], x[2]]));
    const g = +a.used_g || 0; if (g <= 0) continue;
    const k = a.id || String(out.size);
    if (!out.has(k)) out.set(k, { material: a.type || "", color: (a.color || "").slice(0, 7), grams: 0 });
    out.get(k).grams += g;
  }
  if (!out.size && gcode) {
    const m = gcode.match(/;\s*(?:total\s+)?filament used \[g\]\s*[=:]\s*([^\n]+)/i), vals = m ? (m[1].match(/[\d.]+/g) || []).map(Number) : [];
    const cm = gcode.match(/;\s*(?:filament_colour|extruder_colour)\s*=\s*([^\n]+)/i), cols = cm ? cm[1].match(/#[0-9A-Fa-f]{6}/g) || [] : [];
    const tm = gcode.match(/;\s*filament_type\s*=\s*([^\n]+)/i), types = tm ? tm[1].split(/[;,]/).map((x) => x.trim()) : [];
    vals.forEach((g, i) => { if (g > 0) out.set(String(i), { material: types[i] || "", color: cols[i] || "", grams: g }); });
  }
  const lst = [...out.values()].sort((a, b) => b.grams - a.grams);
  lst.forEach((x) => { x.grams = Math.round(x.grams * 10) / 10; });
  return lst.length > 1 ? lst : [];
}
// Direkt abbuchen (für mehrfarbige Aufträge – eine Buchung pro Rolle)
function bookDirect(s, name, g, h) {
  if (s.sealed) { s.sealed = false; s.opened = today(); }
  const d = new Date();
  doc.history.unshift({ uid: newUid(), t: nowMs(), name: name || "Druck", grams: g, hours: h,
    cost_material: +(g * ppg(s)).toFixed(4), cost_power: +((h * settings.watts / 1000) * settings.kwh).toFixed(4),
    cost_machine: +(h * machineRate()).toFixed(4), file: "", failed: false, pct: 100,
    spool_id: s.id, spool_uid: s.uid, spool: label(s), material: s.material || "",
    date: `${today()} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}` });
}

// ---- Dateien am Auftrag (Supabase Storage, Bucket „auftraege“)
const BUCKET = "auftraege";
const safeName = (n) => (String(n).replace(/[^\p{L}\p{N} ._()-]/gu, "_").trim() || "Datei").slice(-120);
async function storeReq(method, path, body, type = "application/octet-stream", extra = {}) {
  await ensure();
  const r = await fetch(auth.url.replace(/\/$/, "") + path, { method, body, headers: { apikey: auth.key, Authorization: "Bearer " + auth.access, "Content-Type": type, ...extra } });
  if (!r.ok) {
    const t = await r.text();
    if ((r.status === 400 || r.status === 404) && /bucket/i.test(t)) throw new Error("Der Datei-Speicher ist in Supabase noch nicht eingerichtet (SQL aus supabase_dateien.sql ausführen).");
    if (r.status === 413 || /too large|exceeded/i.test(t)) throw new Error("Datei ist zu groß (max. 50 MB).");
    throw new Error(`Cloud-Fehler ${r.status}`);
  }
  return r;
}
const encPath = (p) => p.split("/").map(encodeURIComponent).join("/");
async function fileUpload(orderUid, file) {
  const name = safeName(file.name), path = orderUid === "druck" ? `${auth.uid}/druck/${newUid()}/${name}` : `${auth.uid}/${orderUid}/${name}`;
  await storeReq("POST", `/storage/v1/object/${BUCKET}/${encPath(path)}`, file, file.type || "application/octet-stream", { "x-upsert": "true" });
  return { name, path, size: file.size, date: today() };
}
async function fileOpen(f) {
  if (!f.path) return toast("Diese Datei liegt nur auf dem PC");
  toast(`Lade „${f.name}“ …`);
  try {
    const blob = await (await storeReq("GET", `/storage/v1/object/authenticated/${BUCKET}/${encPath(f.path)}`)).blob();
    if (window.FMAndroid && !FMAndroid.shareFile) return alert("Zum Öffnen von Dateien brauchst du die neue Android-App.\nOben auf das orange Versions-Schild tippen → „Neueste Android-App laden“.");
    if (window.FMAndroid && FMAndroid.shareFile) {
      const b64 = await new Promise((ok) => { const fr = new FileReader(); fr.onload = () => ok(String(fr.result).split(",")[1]); fr.readAsDataURL(blob); });
      return FMAndroid.shareFile(b64, f.name, "Datei aus dem Filament-Manager");
    }
    const file = new File([blob], f.name, { type: blob.type || "application/octet-stream" });
    if (navigator.canShare && navigator.canShare({ files: [file] })) { try { await navigator.share({ files: [file] }); } catch {} return; }
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = f.name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  } catch (e) { toast(e.message); }
}
// ---- Drucken vom Handy: Auftrag an das PC-Programm, das den Druck über die Anycubic-Cloud startet
const PRINTABLE = /\.(gcode|gco|3mf)$/i;
function sendPrint(name, file, orderUid = "") {
  if (!confirm(`„${name}“ jetzt drucken?\n\nDas PC-Programm startet den Druck (es muss laufen und das Drucken muss dort eingerichtet sein).\n\nIst die Druckplatte frei und sauber?`)) return;
  (doc.jobs ||= []).push({ uid: newUid(), t: nowMs(), name, order_uid: orderUid, file: { name: file.name, path: file.path }, status: "wartet", msg: "wartet auf den PC …", by: "Handy" });
  commit(); toast("🖨 Druckauftrag gesendet – der PC startet ihn gleich");
}
async function printLocalFile(f) {
  if (!PRINTABLE.test(f.name)) return toast("Bitte eine geslicte Datei wählen (.gcode oder geslicte .3mf)");
  if (f.size > 50 * 1024 * 1024) return toast("Datei ist größer als 50 MB");
  toast("Lade Datei hoch …");
  try { const m = await fileUpload("druck", f); sendPrint(f.name.replace(/\.(gcode|3mf)$/i, ""), m); }
  catch (e) { alert(e.message); }
}
const JOB_ICON = { wartet: "⏳", "läuft": "🔄", gestartet: "✅", fehler: "⚠️", abgelaufen: "⌛" };
function renderJobs() {
  const el = $("#jobs"); if (!el) return;
  const list = [...(doc.jobs || [])].sort((a, b) => (b.t || 0) - (a.t || 0)).slice(0, 5);
  el.innerHTML = list.length ? list.map((j) => {
    const d = new Date(j.t || 0);
    return `<div class="row" style="padding:8px 0"><div>${JOB_ICON[j.status] || "•"} <b>${esc(j.name || j.file?.name || "Druck")}</b><br><small class="${j.status === "fehler" || j.status === "abgelaufen" ? "bad" : "m"}">${esc(j.msg || j.status)}</small></div>
      <div class="x"><small class="m">${d.getDate()}.${d.getMonth() + 1}. ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}</small>${j.status === "wartet" ? `<br><button class="btn mini" data-jdel="${esc(j.uid)}">Abbrechen</button>` : ""}</div></div>`;
  }).join("") : `<div class="m" style="font-size:13px;margin-top:4px">Geslicte Dateien (G-Code / geslicte 3MF) kannst du von hier drucken – dein PC-Programm startet sie über die Anycubic-Cloud.</div>`;
}

async function filesSync(o, add, rem) {
  if (!add.length && !rem.length) return;
  const errs = [];
  for (const f of rem) { try { if (f.path) await storeReq("DELETE", `/storage/v1/object/${BUCKET}`, JSON.stringify({ prefixes: [f.path] }), "application/json"); } catch (e) { errs.push(e.message); } }
  if (add.length) toast(`Lade ${add.length} Datei(en) hoch …`);
  for (const file of add) {
    try { const m = await fileUpload(o.uid, file); o.files = [...(o.files || []).filter((x) => x.name !== m.name), m]; }
    catch (e) { errs.push(`${file.name}: ${e.message}`); }
  }
  commit();
  if (errs.length) alert("Nicht alles hat geklappt:\n" + errs.slice(0, 4).join("\n"));
  else if (add.length) toast(`${add.length} Datei(en) am Auftrag gespeichert ☁`);
}
function orderNeeds() {
  const left = Object.fromEntries(doc.spools.map((s) => [s.uid, s.remaining_g]));
  for (const q of doc.queue || []) left[q.spool_uid] = (left[q.spool_uid] || 0) - (q.grams || 0);
  const out = {};
  for (const o of doc.orders || []) {
    const parts = orderParts(o).filter(([u]) => u);
    if (!["Offen", "Druckt"].includes(o.status) || !parts.length || o.booked) continue;
    let ok = true, miss = 0;
    for (const [u, g] of parts) { left[u] = (left[u] || 0) - g * qtyOf(o); if (left[u] < 0) { ok = false; miss -= left[u]; } }
    out[o.uid] = [ok, miss];
  }
  return out;
}
function customers() {
  const c = {};
  for (const o of doc.orders || []) {
    const n = (o.customer || "").trim() || "(ohne Name)", x = (c[n] ||= { n: 0, sum: 0, open: 0, items: [] }), t = isOffer(o) ? 0 : orderTotal(o);
    x.n++; x.sum += t; if (!o.paid) x.open += t; if (o.name) x.items.push(o.name);
  }
  return Object.entries(c).sort((a, b) => a[0].localeCompare(b[0], "de", { sensitivity: "base" }));
}
function nextInvoiceNo() {
  const y = new Date().getFullYear(), re = new RegExp(`^${y}-(\\d+)$`);
  const used = (doc.orders || []).map((o) => (String(o.invoice_no || "").match(re) || [])[1]).filter(Boolean).map(Number);
  return `${y}-${String(Math.max(1, ...used.map((u) => u + 1))).padStart(3, "0")}`;
}
function renderOrders() {
  const needs = orderNeeds(), rank = Object.fromEntries(ORDER_STATUS.map((s, i) => [s, i]));
  const list = [...(doc.orders || [])].filter((o) => o.status !== "Abgeholt" || ui.showDone)
    .sort((a, b) => (rank[a.status] || 0) - (rank[b.status] || 0) || (a.t || 0) - (b.t || 0));
  $("#orders").innerHTML = list.length ? list.map((o) => {
    const s = byUid(o.spool_uid), q = qtyOf(o);
    let chk = "";
    if (needs[o.uid]) chk = needs[o.uid][0] ? `<span class="good">✓ Filament reicht</span>` : `<span class="bad">⚠ fehlen ${fmtG(needs[o.uid][1])}</span>`;
    else if (!s && ["Offen", "Druckt"].includes(o.status)) chk = `<span class="bad">Spule fehlt</span>`;
    else if (o.booked) chk = `<span class="good">✓ gebucht</span>`;
    return `<div class="row" data-oid="${esc(o.uid)}"${o.status === "Abgeholt" ? ' style="opacity:.6"' : ""}><span class="dot" style="width:26px;height:26px;border-width:2px;background:${esc(s ? s.color : "#888")}"></span>
      <div><b>${esc(o.customer || "(ohne Name)")}</b> <span class="ost">${esc(o.status || "Offen")}</span><br><small class="m">${esc(o.name || "")}${q > 1 ? ` · ${q} Stk.` : ""}${(o.more || []).length ? ` · 🎨 ${o.more.length + 1} Farben` : ""}${(o.files || []).length ? ` · 📎 ${o.files.length}` : ""}${(() => { const j = [...(doc.jobs || [])].reverse().find((x) => x.order_uid === o.uid); return j ? ` · ${JOB_ICON[j.status] || ""} ${esc(j.status === "gestartet" ? "Druck gestartet" : j.status)}` : ""; })()}${(o.extras || []).length ? ` + ${o.extras.length} weitere${o.extras.length > 1 ? "" : "s"} Teil${o.extras.length > 1 ? "e" : ""}` : ""}${s ? " · " + esc(s.color_name || s.material || "") : ""}</small><br><small>${chk}</small></div>
      <div class="x">${orderTotal(o) ? `<b>${fmtEur(orderTotal(o))}</b><br>` : ""}${isOffer(o) ? `<small class="m">${o.offer_no ? esc(o.offer_no) : "Angebot"}</small>` : `<small class="${o.paid ? "good" : "bad"}">${o.paid ? "✓ bezahlt" : "offen"}</small>`}${o.invoice_no ? `<br><small class="m">RE ${esc(o.invoice_no)}</small>` : ""}</div></div>`;
  }).join("") : `<div class="m" style="margin-top:8px">${(doc.orders || []).length ? "Alle Aufträge sind abgeholt." : "Noch keine Aufträge. Mit „+ Auftrag“ eintragen, wer was bestellt hat – daraus wird mit einem Tipp die Rechnung."}</div>`;
  const run = (doc.orders || []).filter((o) => !["Abgeholt", "Angebot"].includes(o.status)).length, offers = (doc.orders || []).filter(isOffer).length;
  const unpaid = (doc.orders || []).filter((o) => !o.paid && !isOffer(o)).reduce((a, o) => a + orderTotal(o), 0);
  $("#oSum").textContent = `${run} laufende Aufträge` + (offers ? ` · ${offers} Angebot${offers > 1 ? "e" : ""} offen` : "") + (unpaid ? ` · ${fmtEur(unpaid)} noch nicht bezahlt` : "");
  $("#oDone").checked = !!ui.showDone;
  const cs = customers();
  $("#custs").innerHTML = cs.length ? cs.map(([n, c]) => `<div class="row"><div><b>${esc(n)}</b><br><small class="m">${c.n} Auftrag${c.n > 1 ? "e" : ""}: ${esc(c.items.join(", ") || "–")}</small></div><div class="x">${fmtEur(c.sum)}${c.open ? `<br><small class="bad">offen ${fmtEur(c.open)}</small>` : ""}</div></div>`).join("")
    : `<div class="m" style="margin-top:8px">Kunden erscheinen hier automatisch.</div>`;
  const i = inv();
  $("#iName").value = i.name; $("#iAddr").value = i.address; $("#iCont").value = i.contact; $("#iSmall").checked = !!i.small;
  $("#iProfit").value = String(i.profit).replace(".", ","); $("#iHourly").value = String(i.hourly).replace(".", ",");
}
function orderSheet(o, preset = {}) {
  const isNew = !o, cur = o || { customer: "", name: "", spool_uid: "", grams: 0, hours: 0, qty: 1, price: 0, status: "Offen", paid: false, note: "", link: "", ...preset };
  const avail = doc.spools.filter((s) => s.remaining_g > 0 || s.uid === cur.spool_uid);
  const names = customers().map(([n]) => n).filter((n) => n !== "(ohne Name)");
  const m = Math.round((cur.hours || 0) * 60);
  const nf = (v) => (v ? String(+(+v).toFixed(2)).replace(".", ",") : "");
  const srcList = [
    ...(doc.queue || []).map((q) => ({ name: q.name, grams: q.grams, hours: q.hours, spool_uid: q.spool_uid, lab: `📋 geplant: ${q.name} · ${fmtG(q.grams)}` })),
    ...doc.history.filter((h) => !h.failed && h.grams > 0).slice(0, 60).map((h) => ({ name: h.name, grams: h.grams, hours: h.hours, spool_uid: h.spool_uid, hist: h.uid,
      lab: `${(h.date || "").slice(8, 10)}.${(h.date || "").slice(5, 7)}. ${h.name} · ${fmtG(h.grams)}${h.hours ? " · " + fmtH(h.hours) : ""}` })),
  ];
  let fromHist = null;
  const files = [...(cur.files || [])], filesAdd = [], filesDel = [];
  const fRow = (s, g) => `<div class="rrow" style="display:grid;grid-template-columns:1fr 70px 34px;gap:6px;margin-top:6px">
      <select class="rs"><option value="">(noch offen)</option>${doc.spools.filter((x) => x.remaining_g > 0 || (s && x.uid === s)).map((x) => `<option value="${esc(x.uid)}"${x.uid === s ? " selected" : ""}>${esc(label(x))} – ${fmtG(x.remaining_g)}</option>`).join("")}</select>
      <input class="rg" inputmode="decimal" placeholder="g" value="${g ? String(+(+g).toFixed(2)).replace(".", ",") : ""}"><button class="btn" type="button" data-rdel style="padding:0">✕</button></div>`;
  const more = () => [...document.querySelectorAll("#oR .rrow")].map((r) => [byUid(r.querySelector(".rs").value), num(r.querySelector(".rg").value, 0)]).filter(([s, g]) => s || g);
  const showFiles = () => {
    $("#oFl").innerHTML = files.map((f, i) => `<div class="row" style="padding:8px 0"><div>☁ <b>${esc(f.name)}</b><br><small class="m">${f.size ? fmtSize(f.size) + " · " : ""}${esc(dmy(f.date || ""))}</small></div>
        <div class="x"><button class="btn mini" type="button" data-fopen="${i}">Öffnen</button> <button class="btn mini" type="button" data-fdel="${i}">✕</button></div></div>`).join("") +
      filesAdd.map((f, i) => `<div class="row" style="padding:8px 0"><div>⇡ <b>${esc(f.name)}</b><br><small class="m">wird beim Speichern hochgeladen</small></div><div class="x"><button class="btn mini" type="button" data-fnew="${i}">✕</button></div></div>`).join("") ||
      `<div class="m" style="font-size:13px;margin-top:4px">Noch keine Dateien. Slicer-Dateien (3MF, G-Code) werden in der Cloud gespeichert und lassen sich am PC und Handy öffnen.</div>`;
  };
  const attach = (list) => { for (const f of list) { if (f.size > 50 * 1024 * 1024) { toast(`${f.name}: größer als 50 MB`); continue; } if (!filesAdd.some((x) => x.name === f.name && x.size === f.size)) filesAdd.push(f); } showFiles(); };
  const setFilaments = (fil) => {
    const pairs = matchFilaments(doc.spools.filter((x) => x.remaining_g > 0), fil);
    const [s0, f0] = pairs[0];
    if (s0 && [...$("#oS").options].some((op) => op.value === s0.uid)) $("#oS").value = s0.uid;
    $("#oG").value = nf(f0.grams);
    $("#oR").innerHTML = pairs.slice(1).map(([s, f]) => fRow(s ? s.uid : "", f.grams)).join("");
  };
  const fillFrom = (r, src) => {
    if (r.name && !$("#oN").value.trim()) $("#oN").value = r.name;
    if (r.grams) $("#oG").value = nf(Math.round(r.grams * 10) / 10);
    if (r.filaments && r.filaments.length > 1) setFilaments(r.filaments);
    if (r.hours) { const mm = Math.round(r.hours * 60); $("#oH").value = Math.floor(mm / 60); $("#oM").value = mm % 60; }
    if (!num($("#oP").value)) { const v = vals(); if (v.g || v.h) $("#oP").value = salePrice(v.s, v.g, v.h, more()).price.toFixed(2).replace(".", ","); }
    $("#oLinfo").innerHTML = r.estimate
      ? `<span class="good">≈ Schätzung aus ${esc(src)}:</span> ca. ${fmtH(r.hours)} · ca. ${fmtG(r.grams)}<br><small>gerechnet mit 15 % Füllung und 3 Wänden – genauer wird's mit einer geslicten 3MF</small>`
      : `<span class="good">✓ ${esc(src)}:</span> ${r.hours ? fmtH(r.hours) : "Zeit ?"} · ${r.grams ? fmtG(r.grams) : "Gramm ?"}` + (r.grams ? "" : " – Gramm bitte selbst eintragen") +
        (r.filaments && r.filaments.length > 1 ? `<br><small>🎨 ${r.filaments.length} Farben erkannt: ${r.filaments.map((f) => `${esc(f.material || "")} ${fmtG(f.grams)}`).join(" + ")} – Rollen bitte kurz prüfen</small>` : "");
    upd();
  };
  openSheet(`<h3>${isNew ? (cur.status === "Angebot" ? "Neues Angebot" : "Neuer Auftrag") : (cur.status === "Angebot" ? "Angebot" : "Auftrag")}</h3>
    <label class="f">Kunde<input id="oC" list="oCl" value="${esc(cur.customer)}" placeholder="Name"></label><datalist id="oCl">${names.map((n) => `<option value="${esc(n)}">`).join("")}</datalist>
    <div class="card" style="margin:12px 0 0;padding:10px 12px;border:2px solid var(--orange)"><b>🖨️ Aus Gedrucktem übernehmen</b>
      ${srcList.length ? `<select id="oFrom" style="display:block;width:100%;margin-top:6px;padding:11px 12px;border:1px solid var(--line);border-radius:12px;background:var(--field);font-size:16px"><option value="">Druck auswählen – füllt alles aus</option>${srcList.map((x, i) => `<option value="${i}">${esc(x.lab)}</option>`).join("")}</select>`
        : `<div class="m" style="margin-top:4px">Noch keine Drucke im Verlauf. Sobald du einen Druck buchst (am PC oder hier), kannst du ihn hier auswählen.</div>`}</div>
    <div class="card" style="margin:12px 0 0;padding:10px 12px;border:2px solid var(--orange)"><b>🔗 Modell-Link oder Datei</b>
      <input id="oL" type="url" inputmode="url" value="${esc(cur.link || "")}" placeholder="Link einfügen, z. B. makerworld.com/…" style="display:block;width:100%;margin-top:6px;padding:11px 12px;border:1px solid var(--line);border-radius:12px;background:var(--field);font-size:16px">
      <div class="row2" style="margin-top:6px"><button class="btn" type="button" id="oLget">Werte holen</button><label class="btn" style="text-align:center">STL / 3MF / ZIP<input type="file" id="oFile" multiple hidden></label></div>
      <label class="btn" style="display:block;text-align:center;margin-top:6px">📷 Foto / Screenshot lesen<input type="file" id="oImg" accept="image/*" hidden></label>
      <div class="m" id="oLinfo" style="margin-top:4px;font-size:13px">Füllt Druckzeit und Gramm automatisch aus.</div></div>
    <label class="f">Was wird gedruckt?<input id="oN" value="${esc(cur.name)}" placeholder="z. B. Schlüsselanhänger"></label>
    <label class="f">Farbe / Spule<select id="oS"><option value="">(noch offen)</option>${avail.map((s) => `<option value="${esc(s.uid)}"${s.uid === cur.spool_uid ? " selected" : ""}>${esc(label(s))} – ${fmtG(s.remaining_g)}${s.ordered ? " (unterwegs)" : ""}</option>`).join("")}</select></label>
    <div class="row2"><label class="f">Filament pro Stück (g)<input id="oG" inputmode="decimal" value="${nf(cur.grams)}"></label><label class="f">Stückzahl<input id="oQ" inputmode="numeric" value="${qtyOf(cur)}"></label></div>
    <div style="margin-top:12px"><b>🎨 Weitere Farben / Rollen</b><div class="m" style="font-size:13px">Für mehrfarbige Drucke – Gramm pro Stück je Rolle</div><div id="oR"></div>
      <button class="btn" type="button" id="oRadd" style="width:100%;margin-top:6px">+ weitere Rolle</button></div>
    <div class="row2"><label class="f">Druckzeit Std.<input id="oH" inputmode="numeric" value="${m ? Math.floor(m / 60) : ""}" placeholder="0"></label><label class="f">Min.<input id="oM" inputmode="numeric" value="${m ? m % 60 : ""}" placeholder="0"></label></div>
    <div class="row2"><label class="f">Preis pro Stück (€)<input id="oP" inputmode="decimal" value="${nf(cur.price)}"></label><label class="f">&nbsp;<button class="btn" type="button" id="oSug" style="width:100%;margin-top:4px">Preis vorschlagen</button></label></div>
    <div style="margin-top:14px"><b>Weitere Teile auf dieser Rechnung</b><div id="oX"></div>
      <button class="btn" type="button" id="oXadd" style="width:100%;margin-top:6px">+ Weiteres Teil</button></div>
    <div class="row2"><label class="f">Versand (€)<input id="oShip" inputmode="decimal" value="${nf(cur.shipping)}" placeholder="0"></label><label class="f">Rabatt (€)<input id="oDisc" inputmode="decimal" value="${nf(cur.discount)}" placeholder="0"></label></div>
    <div class="row2"><label class="f">Stand<select id="oSt">${ORDER_STATUS.map((x) => `<option${x === cur.status ? " selected" : ""}>${x}</option>`).join("")}</select></label>
    <label class="check" style="margin-top:34px"><input type="checkbox" id="oPd"${cur.paid ? " checked" : ""}> Bezahlt</label></div>
    <label class="f">Notiz<input id="oNo" value="${esc(cur.note || "")}"></label>
    <div style="margin-top:12px"><b>📎 Dateien am Auftrag</b><div id="oFl"></div>
      <label class="btn" style="display:block;text-align:center;margin-top:6px">+ Datei anhängen<input type="file" id="oFadd" multiple hidden></label>
      <label class="check" style="font-size:14px;margin-top:6px"><input type="checkbox" id="oAtt" checked> Gelesene Slicer-Dateien automatisch anhängen</label></div>
    <div class="info" id="oI"></div>
    <div class="acts">${isNew ? `<button class="btn" data-a="x">Abbrechen</button>` : `<button class="btn del" data-a="del">Löschen</button>`}<button class="btn pri" data-a="ok">Speichern</button>
    ${(cur.files || []).some((f) => f.path && PRINTABLE.test(f.name)) ? `<button class="btn wide" data-a="print" style="background:#1d4ed8;color:#fff">🖨 Jetzt drucken</button>` : ""}
    <button class="btn wide" data-a="offer">📄 Angebot ${cur.offer_no ? "ansehen (" + esc(cur.offer_no) + ")" : "erstellen"}</button>
    ${cur.status === "Angebot" && !isNew ? `<button class="btn wide" data-a="yes" style="background:#15803d;color:#fff">✓ Zugesagt – zum Auftrag machen</button>` : ""}
    ${isNew || cur.status === "Angebot" ? "" : `<button class="btn wide" data-a="inv">🧾 Rechnung ${cur.invoice_no ? "ansehen (" + esc(cur.invoice_no) + ")" : "erstellen"}</button>`}</div>`);
  const xRow = (x = {}) => `<div class="xrow" style="display:grid;grid-template-columns:1fr 52px 74px 34px;gap:6px;margin-top:6px">
      <input class="xn" placeholder="Was?" value="${esc(x.name || "")}"><input class="xq" inputmode="numeric" placeholder="Stk." value="${x.qty || 1}">
      <input class="xp" inputmode="decimal" placeholder="€/Stk." value="${nf(x.price)}"><button class="btn" type="button" data-xdel style="padding:0">✕</button></div>`;
  const extras = () => [...document.querySelectorAll("#oX .xrow")].map((r) => ({ name: r.querySelector(".xn").value.trim(),
    qty: Math.max(Math.round(num(r.querySelector(".xq").value, 1)), 1), price: num(r.querySelector(".xp").value, 0) })).filter((x) => x.name || x.price);
  const vals = () => ({ s: byUid($("#oS").value), g: num($("#oG").value, 0), q: Math.max(Math.round(num($("#oQ").value, 1)), 1),
    h: num($("#oH").value, 0) + num($("#oM").value, 0) / 60, p: num($("#oP").value, 0) });
  const upd = () => {
    const { s, g, q, h, p } = vals(), mr = more(), c = salePrice(s, g, h, mr), lines = [];
    if (s && (fromHist || (o && o.booked))) lines.push(`<span class="good">✓ Schon gedruckt</span> – Filament ist bereits abgebucht`);
    else if (s || mr.some(([x]) => x)) {
      for (const [ps, pg] of [[s, g], ...mr]) {
        if (!ps) continue;
        const other = (doc.orders || []).filter((x) => x !== o && !x.booked && ["Offen", "Druckt"].includes(x.status))
          .reduce((a, x) => a + orderParts(x).filter(([u]) => u === ps.uid).reduce((b, [, gg]) => b + gg, 0) * qtyOf(x), 0);
        const left = ps.remaining_g - other - pg * q, nm = mr.length ? `${esc(ps.color_name || label(ps))}: ` : "";
        lines.push((left >= 0 ? `<span class="good">✓ ${nm}Farbe da</span> – ` : `<span class="bad">⚠ ${nm}Reicht nicht</span> – `) + `braucht ${fmtG(pg * q)}, auf der Spule ${fmtG(ps.remaining_g)}` + (other ? `, andere Aufträge ${fmtG(other)}` : "") + (left < 0 ? ` → fehlen ${fmtG(-left)}` : ""));
      }
    } else lines.push("Noch keine Spule gewählt – gerechnet wird mit 20 €/kg.");
    lines.push(`Kosten pro Stück: Filament ${fmtEur(c.material)} · Strom ${fmtEur(c.power)} · Druckstunden ${fmtEur(c.machine)} → <b>${fmtEur(c.cost)}</b>`);
    lines.push(`Vorschlag: ${fmtEur(c.price)} pro Stück` + (p ? ` · Hauptteil ${fmtEur(p * q)}, Gewinn ${fmtEur((p - c.cost) * q)}` : ""));
    const tot = orderTotal({ name: "x", qty: q, price: p, extras: extras(), shipping: num($("#oShip").value, 0), discount: num($("#oDisc").value, 0) });
    if (tot) lines.push(`<b>Rechnungsbetrag: ${fmtEur(tot)}</b>`);
    $("#oI").innerHTML = lines.join("<br>");
  };
  $("#oX").innerHTML = (cur.extras || []).map(xRow).join("");
  $("#oXadd").addEventListener("click", () => { $("#oX").insertAdjacentHTML("beforeend", xRow()); $("#oX .xrow:last-child .xn").focus(); upd(); });
  $("#oX").addEventListener("click", (e) => { const d = e.target.closest("[data-xdel]"); if (d) { d.closest(".xrow").remove(); upd(); } });
  $("#oX").addEventListener("input", upd);
  $("#oR").innerHTML = (cur.more || []).map((x) => fRow(x.spool_uid, x.grams)).join("");
  $("#oRadd").addEventListener("click", () => { $("#oR").insertAdjacentHTML("beforeend", fRow("", 0)); upd(); });
  $("#oR").addEventListener("click", (e) => { const d = e.target.closest("[data-rdel]"); if (d) { d.closest(".rrow").remove(); upd(); } });
  $("#oR").addEventListener("input", upd); $("#oR").addEventListener("change", upd);
  showFiles();
  $("#oFl").addEventListener("click", (e) => {
    const b = e.target.closest("[data-fopen],[data-fdel],[data-fnew]"); if (!b) return;
    if (b.dataset.fopen != null) return fileOpen(files[+b.dataset.fopen]);
    if (b.dataset.fnew != null) { filesAdd.splice(+b.dataset.fnew, 1); return showFiles(); }
    const f = files[+b.dataset.fdel]; if (f && confirm(`„${f.name}“ vom Auftrag entfernen?`)) { filesDel.push(...files.splice(+b.dataset.fdel, 1)); showFiles(); }
  });
  $("#oFadd").addEventListener("change", (e) => { attach([...e.target.files]); e.target.value = ""; });
  $("#oFadd").closest("label").addEventListener("click", (e) => { if (apkOld()) { e.preventDefault(); alert("Für die Dateiauswahl brauchst du die neue Android-App."); } });
  ["#oS", "#oG", "#oQ", "#oH", "#oM", "#oP", "#oShip", "#oDisc"].forEach((k) => $(k).addEventListener("input", upd)); upd();
  $("#oLget").addEventListener("click", async () => {
    const url = $("#oL").value.trim();
    if (!/^https?:\/\//i.test(url)) return toast("Bitte erst einen Link einfügen");
    $("#oLinfo").textContent = "Lade Modellseite … (kann ein paar Sekunden dauern)";
    const info = await fetchModel(url);
    if (info === "noapp") { $("#oLinfo").innerHTML = "Link-Auslesen geht in der <b>Android-App</b> (neue APK). Im Browser: auf der Modellseite das Druckprofil als <b>3MF</b> laden und hier „3MF / G-Code“ wählen."; return; }
    if (!info || !info.profiles.length) {
      if (info && info.title && !$("#oN").value.trim()) $("#oN").value = info.title;
      const h = info && info.text ? (info.text.match(/(\d+(?:[.,]\d+)?)\s*h\b/) || [])[1] : null;
      if (h) return fillFrom({ hours: +h.replace(",", ".") }, "Druckzeit von der Seite");
      $("#oLinfo").innerHTML = `<span class="bad">Konnte keine Druckdaten lesen.</span> Druckprofil als 3MF herunterladen und „3MF / G-Code“ wählen.`; return;
    }
    const p = await pickProfile(info); if (!p) { $("#oLinfo").textContent = "Abgebrochen."; return; }
    fillFrom({ name: info.title || p.name, hours: p.hours, grams: p.grams }, p.name);
  });
  $("#oImg").addEventListener("change", async (e) => {
    const f = e.target.files[0]; e.target.value = ""; if (!f) return;
    $("#oLinfo").textContent = "Lese Foto … (beim ersten Mal lädt die Texterkennung, ca. 10 MB)";
    try {
      const text = await ocrImage(f, (p) => { $("#oLinfo").textContent = `Lese Foto … ${p} %`; });
      const r = parsePrintText(text);
      if (!r.hours && !r.grams) { $("#oLinfo").innerHTML = `<span class="bad">Keine Druckzeit oder Gramm im Bild gefunden.</span> Am besten einen Screenshot, auf dem die Zahlen gut lesbar sind.`; return; }
      fillFrom({ ...r, photo: true }, "Foto");
      $("#oLinfo").innerHTML += `<br><small>Bitte kurz prüfen, ob die Zahlen stimmen.</small>`;
    } catch (err) { $("#oLinfo").innerHTML = `<span class="bad">${esc(err.message || String(err))}</span>`; }
  });
  $("#oImg").closest("label").addEventListener("click", (e) => {
    if (apkOld()) { e.preventDefault(); alert("Für die Foto-Auswahl brauchst du die neue Android-App.\nOben auf das orange Versions-Schild tippen → „Neueste Android-App laden“."); }
  });
  $("#oFile").closest("label").addEventListener("click", (e) => {
    if (apkOld()) { e.preventDefault(); alert("Für die Dateiauswahl brauchst du die neue Android-App.\nOben auf das orange Versions-Schild tippen → „Neueste Android-App laden“."); }
  });
  $("#oFile").addEventListener("change", async (e) => {
    const picked = [...e.target.files]; if (!picked.length) return;
    $("#oLinfo").textContent = picked.length > 1 ? `Lese ${picked.length} Dateien …` : "Lese Datei …";
    if ($("#oAtt").checked) attach(picked.filter((f) => !/\.(png|jpe?g|webp)$/i.test(f.name)));
    try {
      const list = await parseSlicerFiles(picked);
      if (list.length === 1) fillFrom(list[0], list[0].name);
      else {
        const all = { name: `Alle ${list.length} Teile zusammen`, hours: list.reduce((a, x) => a + (x.hours || 0), 0), grams: list.reduce((a, x) => a + (x.grams || 0), 0), plates: 0, estimate: list.some((x) => x.estimate) };
        const p = await pickProfile({ profiles: [all, ...list.map((x) => ({ ...x, plates: 0 }))] }, "Welche Datei?");
        if (!p) $("#oLinfo").textContent = "Abgebrochen.";
        else fillFrom(p === all ? { ...all, name: "" } : p, p === all ? `${list.length} Dateien` : p.name);
      }
    } catch (err) { $("#oLinfo").innerHTML = `<span class="bad">${esc(err.message)}</span>`; }
    e.target.value = "";
  });
  if ($("#oFrom")) $("#oFrom").addEventListener("change", (e) => {
    const x = srcList[+e.target.value]; if (!x || e.target.value === "") return;
    $("#oN").value = x.name || ""; $("#oG").value = nf(x.grams);
    const mm = Math.round((x.hours || 0) * 60); $("#oH").value = mm ? Math.floor(mm / 60) : ""; $("#oM").value = mm ? mm % 60 : "";
    if (byUid(x.spool_uid) && [...$("#oS").options].some((op) => op.value === x.spool_uid)) $("#oS").value = x.spool_uid;
    fromHist = x.hist || null;
    if (!num($("#oP").value)) { const v = vals(); $("#oP").value = salePrice(v.s, v.g, v.h).price.toFixed(2).replace(".", ","); }
    upd(); toast(fromHist ? "Übernommen – Filament ist schon gebucht" : "Übernommen");
  });
  $("#oSug").addEventListener("click", () => { const { s, g, h } = vals(); $("#oP").value = salePrice(s, g, h, more()).price.toFixed(2).replace(".", ","); upd(); });
  const save = () => {
    const { s, g, q, h, p } = vals();
    if (!$("#oC").value.trim() && !$("#oN").value.trim()) { toast("Bitte Kunde oder Druck eintragen"); return null; }
    const t = o || { uid: newUid(), t: nowMs(), created: today() }, old = o ? o.status : null;
    Object.assign(t, { customer: $("#oC").value.trim(), name: $("#oN").value.trim(), spool_uid: s ? s.uid : "", grams: g, hours: h, qty: q,
      price: p, status: $("#oSt").value, note: $("#oNo").value.trim(), extras: extras(),
      shipping: num($("#oShip").value, 0), discount: num($("#oDisc").value, 0), link: $("#oL").value.trim(),
      more: more().map(([ms, mg]) => ({ spool_uid: ms ? ms.uid : "", grams: mg })), files });
    if (fromHist) { t.booked = true; t.history_uid = fromHist; }
    const paid = $("#oPd").checked;
    if (paid && !t.paid) t.paid_date = today();
    t.paid = paid;
    if (!o) (doc.orders ||= []).push(t);
    return [t, old];
  };
  $("#sheet").onclick = (e) => {
    const a = e.target.closest("[data-a]")?.dataset.a; if (!a) return;
    if (a === "x") return closeSheet();
    if (a === "del") { if (confirm(`Auftrag „${cur.name || cur.customer}“ wirklich löschen?`)) { doc.orders = doc.orders.filter((x) => x !== o); closeSheet(); commit(); } return; }
    const r = save(); if (!r) return;
    const [t, old] = r;
    if (filesAdd.length || filesDel.length) filesSync(t, [...filesAdd], [...filesDel]);
    closeSheet(); commit();
    if (a === "inv") return invoiceOpen(t);
    if (a === "offer") return invoiceOpen(t, "Angebot");
    if (a === "print") { const f = [...(t.files || [])].reverse().find((x) => x.path && PRINTABLE.test(x.name)); if (f) sendPrint(t.name || f.name, f, t.uid); return; }
    if (a === "yes") { t.status = "Offen"; commit(); toast("Zugesagt – jetzt ein Auftrag 👍"); return orderSheet(t); }
    toast(isNew ? (t.status === "Angebot" ? "Angebot angelegt" : "Auftrag angelegt") : "Gespeichert");
    if (old !== "Fertig" && t.status === "Fertig") orderFinished(t);
  };
}
function orderFinished(o) {
  const parts = orderParts(o).map(([u, g]) => [byUid(u), g]).filter(([ps, g]) => ps && g > 0);
  if (parts.length > 1 && !o.booked) {
    const q = qtyOf(o);
    if (!confirm(`„${o.name}“ ist fertig.\nFilament jetzt abbuchen?\n\n${parts.map(([ps, g]) => `• ${fmtG(g * q)} von ${label(ps)}`).join("\n")}`)) return;
    parts.forEach(([ps, g], k) => bookDirect(ps, `${o.name} für ${o.customer}`.trim(), g * q, k === 0 ? (o.hours || 0) * q : 0));
    o.booked = true; commit(); toast("Alle Rollen abgebucht"); return;
  }
  const s = byUid(o.spool_uid);
  if (!s || !o.grams || o.booked) return;
  if (!confirm(`„${o.name}“ ist fertig.\nFilament (${fmtG(o.grams * qtyOf(o))}) jetzt von ${label(s)} abbuchen?`)) return;
  o.booked = true; commit();
  useSheet(s, { info: { name: `${o.name} für ${o.customer}`.trim(), grams: o.grams * qtyOf(o), hours: (o.hours || 0) * qtyOf(o) } });
}
const docOf = (o, kind) => kind === "Angebot" ? { kind, no: o.offer_no, date: o.offer_date } : { kind: "Rechnung", no: o.invoice_no, date: o.invoice_date };
const dmy = (d) => (/^\d{4}-\d\d-\d\d$/.test(d || "") ? d.split("-").reverse().join(".") : d || "");
function nextOfferNo() {
  const y = new Date().getFullYear(), re = new RegExp(`^A-${y}-(\\d+)$`);
  const used = (doc.orders || []).map((o) => (String(o.offer_no || "").match(re) || [])[1]).filter(Boolean).map(Number);
  return `A-${y}-${String(Math.max(1, ...used.map((u) => u + 1))).padStart(3, "0")}`;
}
function docFoot(o, k) {         // Schlusszeilen (Text) für Rechnung bzw. Angebot
  if (k.kind === "Angebot") return [o.link ? `Modell: ${o.link}` : "", o.hours ? `Geschätzte Druckzeit: ${fmtH(o.hours * qtyOf(o))}` : "", "Dieses Angebot gilt 14 Tage. Ich freue mich auf deine Zusage!"].filter(Boolean);
  return [o.paid ? `Bezahlt${o.paid_date ? " am " + dmy(o.paid_date) : ""} – vielen Dank!` : "Bitte überweise den Betrag innerhalb von 14 Tagen."];
}
function invoiceHtml(o, kind) {
  const k = docOf(o, kind), i = inv(), s = byUid(o.spool_uid);
  let desc = esc(o.name || "3D-Druck");
  if (s) desc += `<br><small class="mu">${esc(s.material || "")} · ${esc(s.color_name || "")}</small>`;
  if (o.note) desc += `<br><small class="mu">${esc(o.note)}</small>`;
  const sender = [i.name, ...String(i.address || "").split(",")].map((x) => x.trim()).filter(Boolean).map(esc).join("<br>");
  return `<div class="inv"><div class="top"><div>${sender || '<span class="mu">(Absender in „Mehr → Rechnungen“ eintragen)</span>'}<br><span class="mu">${esc(i.contact)}</span></div><div class="mu">🦆 druck.ente</div></div>
    <p style="margin-top:32px">An:<br><b>${esc(o.customer || "")}</b></p>
    <h1>${k.kind}</h1><div class="mu">Nr. ${esc(k.no)} · ${esc(dmy(k.date))}</div>
    <table><thead><tr><th>Beschreibung</th><th>Menge</th><th>Einzelpreis</th><th>Gesamt</th></tr></thead>
    <tbody>${orderLines(o).map(([n, lq, lp], k) => `<tr><td>${k ? esc(n) : desc}</td><td>${lq}</td><td>${fmtEur(lp)}</td><td>${fmtEur(lq * lp)}</td></tr>`).join("")}
    ${+o.shipping ? `<tr><td>Versand</td><td></td><td></td><td>${fmtEur(+o.shipping)}</td></tr>` : ""}${+o.discount ? `<tr><td>Rabatt</td><td></td><td></td><td>−${fmtEur(+o.discount)}</td></tr>` : ""}</tbody>
    <tfoot><tr><td colspan="3">Gesamtbetrag</td><td>${fmtEur(orderTotal(o))}</td></tr></tfoot></table>
    ${i.small ? "<p>Gemäß § 19 UStG wird keine Umsatzsteuer berechnet.</p>" : ""}
    ${docFoot(o, k).map((t) => `<p${o.paid && k.kind === "Rechnung" ? ' class="paid"' : ""}>${esc(t)}</p>`).join("")}</div>`;
}
function invoiceOpen(o, kind = "Rechnung") {
  if (!orderTotal(o)) return toast("Bitte erst einen Preis eintragen");
  if (kind === "Angebot") { if (!o.offer_no) { o.offer_no = nextOfferNo(); o.offer_date = today(); commit(); } }
  else if (!o.invoice_no) {
    if (!inv().name && !confirm("Unter „Mehr → Rechnungen“ ist noch kein Absender eingetragen.\nTrotzdem eine Rechnung erstellen?")) return;
    o.invoice_no = nextInvoiceNo(); o.invoice_date = today(); commit();
  }
  ui.invOrder = o; ui.invKind = kind;
  const k = docOf(o, kind);
  $("#pDoc").innerHTML = invoiceHtml(o, kind);
  document.title = `${k.kind} ${k.no}`;
  $("#printArea").hidden = false;
}
$("#pClose").addEventListener("click", () => { $("#printArea").hidden = true; document.title = "Filament-Manager"; });
$("#pPrint").addEventListener("click", () => {
  if (window.FMAndroid && FMAndroid.print) FMAndroid.print(document.title);
  else if (navigator.userAgent.includes("FilamentApp")) alert("Zum Drucken bitte die Handy-App aktualisieren (neue APK) – oder die Seite im Browser öffnen.");
  else window.print();
});
// ---- Rechnung als PDF (jsPDF, liegt lokal bei der App) und teilen (WhatsApp & Co.)
function loadJsPdf() {
  if (window.jspdf) return Promise.resolve(window.jspdf);
  return new Promise((ok, bad) => { const sc = document.createElement("script"); sc.src = "jspdf.umd.min.js";
    sc.onload = () => ok(window.jspdf); sc.onerror = () => bad(new Error("PDF-Baustein konnte nicht geladen werden")); document.head.appendChild(sc); });
}
const pdfTxt = (t) => String(t ?? "").replace(/[−–]/g, "-").replace(/[^\x20-\xFF€\n]/g, "");
async function invoicePdf(o, kind) {
  const k = docOf(o, kind), { jsPDF } = await loadJsPdf(), d = new jsPDF({ unit: "mm", format: "a4" }), i = inv(), s = byUid(o.spool_uid);
  const eur = (v) => pdfTxt(fmtEur(v).replace(/\u00a0/g, " ")), L = 20, R = 190;
  d.setFont("helvetica", "normal"); d.setFontSize(10.5); d.setTextColor(29, 33, 40);
  let y = 22;
  for (const line of [i.name, ...String(i.address || "").split(",")].map((x) => x.trim()).filter(Boolean)) { d.text(pdfTxt(line), L, y); y += 5; }
  if (i.contact) { d.setTextColor(107, 114, 128); d.text(pdfTxt(i.contact), L, y); y += 5; }
  d.setTextColor(107, 114, 128); d.text("druck.ente", R, 22, { align: "right" });
  y = Math.max(y, 40) + 12; d.setTextColor(29, 33, 40); d.text("An:", L, y); d.setFont("helvetica", "bold"); d.text(pdfTxt(o.customer || ""), L, y + 5);
  y += 22; d.setFontSize(22); d.text(k.kind, L, y);
  d.setFont("helvetica", "normal"); d.setFontSize(10.5); d.setTextColor(107, 114, 128); d.text(pdfTxt(`Nr. ${k.no} · ${dmy(k.date)}`), L, y + 7);
  y += 20; d.setTextColor(29, 33, 40); d.setFont("helvetica", "bold");
  const C = [L, 128, 158, R];
  d.text("Beschreibung", C[0], y); d.text("Menge", C[1], y, { align: "right" }); d.text("Einzelpreis", C[2], y, { align: "right" }); d.text("Gesamt", C[3], y, { align: "right" });
  d.setDrawColor(229, 231, 235); d.line(L, y + 3, R, y + 3); y += 9; d.setFont("helvetica", "normal");
  orderLines(o).forEach(([n, q, p], k) => {
    const w = d.splitTextToSize(pdfTxt(n), 95); d.text(w, C[0], y);
    d.text(String(q), C[1], y, { align: "right" }); d.text(eur(p), C[2], y, { align: "right" }); d.text(eur(q * p), C[3], y, { align: "right" });
    let h = w.length * 5;
    if (k === 0 && s) { d.setFontSize(9); d.setTextColor(107, 114, 128); d.text(pdfTxt(`${s.material || ""} · ${s.color_name || ""}`), C[0], y + h); d.setFontSize(10.5); d.setTextColor(29, 33, 40); h += 5; }
    y += h + 3; d.line(L, y - 3, R, y - 3); y += 3;
    if (y > 250) { d.addPage(); y = 25; }
  });
  for (const [lab, v] of [["Versand", +o.shipping], ["Rabatt", -(+o.discount || 0)]]) if (v) { d.text(lab, C[0], y); d.text((v < 0 ? "-" : "") + eur(Math.abs(v)), C[3], y, { align: "right" }); y += 8; }
  y += 2; d.setFont("helvetica", "bold"); d.setFontSize(14); d.text("Gesamtbetrag", C[0], y); d.text(eur(orderTotal(o)), C[3], y, { align: "right" });
  d.setFont("helvetica", "normal"); d.setFontSize(10.5); y += 14;
  if (o.note) { d.setTextColor(107, 114, 128); d.text(d.splitTextToSize(pdfTxt(o.note), 170), L, y); y += 10; d.setTextColor(29, 33, 40); }
  if (i.small) { d.text(pdfTxt("Gemäß § 19 UStG wird keine Umsatzsteuer berechnet."), L, y); y += 7; }
  if (o.paid && k.kind === "Rechnung") d.setTextColor(21, 128, 61);
  for (const t of docFoot(o, k)) { const w = d.splitTextToSize(pdfTxt(t), 170); d.text(w, L, y); y += w.length * 5 + 2; }
  return d;
}
async function invoiceShare(o, kind) {
  const k = docOf(o, kind);
  const name = `${k.kind} ${k.no}${o.customer ? " " + o.customer.replace(/[^\p{L}\p{N} _-]/gu, "") : ""}.pdf`;
  const text = `Hallo${o.customer ? " " + o.customer : ""}, hier ist ${k.kind === "Angebot" ? "mein Angebot" : "deine Rechnung"} ${k.no} über ${fmtEur(orderTotal(o))}.` + (k.kind === "Angebot" ? " Sag einfach Bescheid, ob ich drucken soll!" : o.paid ? " Danke fürs Bezahlen!" : "") + " Viele Grüße" + (inv().name ? ", " + inv().name : "");
  let pdf;
  try { pdf = await invoicePdf(o, kind); } catch (e) { return toast(e.message); }
  if (window.FMAndroid && FMAndroid.sharePdf) return FMAndroid.sharePdf(pdf.output("datauristring").split(",")[1], name, text);
  const file = new File([pdf.output("blob")], name, { type: "application/pdf" });
  if (navigator.canShare && navigator.canShare({ files: [file] })) {
    try { await navigator.share({ files: [file], text }); } catch (e) { if (e.name !== "AbortError") toast("Teilen hat nicht geklappt"); }
    return;
  }
  if (window.FMAndroid) { alert("Zum Teilen als PDF bitte die Handy-App aktualisieren (neue APK). Ich öffne WhatsApp jetzt mit dem Text der Rechnung."); location.href = "https://wa.me/?text=" + encodeURIComponent(text); return; }
  pdf.save(name); toast("PDF gespeichert – jetzt in WhatsApp anhängen");
}
// ---- Modell-Werte holen: Link (MakerWorld, über die Android-App) oder Slicer-Datei (.3mf / .gcode, überall)
function modelFromNextData(data) {
  let found = null;
  const walk = (x, d = 0) => {
    if (found || d > 12 || !x || typeof x !== "object") return;
    if (Array.isArray(x)) { for (const v of x.slice(0, 200)) walk(v, d + 1); return; }
    if (Array.isArray(x.instances) && x.instances.some((i) => i && typeof i === "object" && "prediction" in i)) { found = x; return; }
    for (const v of Object.values(x)) walk(v, d + 1);
  };
  walk(data);
  if (!found) return null;
  return { title: String(found.title || ""), profiles: found.instances.filter((i) => i && typeof i === "object").map((i) => {
    let g = +i.weight || 0;
    if (!g) g = (i.instanceFilaments || []).reduce((a, f) => a + (+(f && (f.usedG || f.used_g)) || 0), 0);
    return { name: String(i.title || "Profil"), hours: (+i.prediction || 0) / 3600, grams: Math.round(g * 10) / 10, plates: Array.isArray(i.plates) ? i.plates.length : 0 };
  }).filter((p) => p.hours || p.grams) };
}
const parseDur = (t) => [...String(t).toLowerCase().matchAll(/(\d+(?:\.\d+)?)\s*([dhms])/g)].reduce((a, [, n, u]) => a + n * { d: 24, h: 1, m: 1 / 60, s: 1 / 3600 }[u], 0);
const sumNums = (t) => (String(t).match(/\d+(?:\.\d+)?/g) || []).reduce((a, x) => a + +x, 0);
function parseGcodeText(t) {          // wie parse_gcode_text am PC
  const r = {}; let m;
  if ((m = t.match(/;\s*(?:total\s+)?filament (?:used|weight) \[g\]\s*[=:]\s*([\d.,\s]+)/i))) r.grams = sumNums(m[1].replace(/,/g, " "));
  else if ((m = t.match(/;\s*Plastic weight:\s*([\d.]+)\s*g/i))) r.grams = +m[1];
  if ((m = t.match(/;\s*filament used \[mm\]\s*[=:]\s*([\d.,\s]+)/i))) r.length_mm = sumNums(m[1].replace(/,/g, " "));
  else if ((m = t.match(/;\s*Filament used:\s*([\d.,\s]+)m/i))) r.length_mm = sumNums(m[1].replace(/,/g, " ")) * 1000;
  for (const re of [/;\s*total estimated time\s*[:=]\s*([^;\n]+)/i, /;\s*estimated printing time \(normal mode\)\s*=\s*([^\n]+)/i, /;\s*Build time:\s*([^\n]+)/i]) {
    if ((m = t.match(re))) { const h = parseDur(m[1].replace(/hours?/g, "h").replace(/minutes?/g, "m")); if (h) { r.hours = h; break; } }
  }
  if (!r.hours && (m = t.match(/;\s*(?:PRINT\.)?TIME:\s*(\d+)/))) r.hours = m[1] / 3600;
  if ((m = t.match(/;\s*filament_type\s*=\s*([^\n;]+)/i))) r.material = m[1].trim();
  if ((m = t.match(/;\s*filament_density\s*=\s*([\d.]+)/i)) && +m[1] > 0) r.density = +m[1];
  if ((m = t.match(/;\s*filament_diameter\s*=\s*([\d.]+)/i))) r.diameter = +m[1];
  return r;
}
async function unzipEntries(buf, want, binary = false) {      // kleiner ZIP-Leser (3MF/ZIP) – nur benötigte Dateien
  const dv = new DataView(buf), u8 = new Uint8Array(buf), out = {};
  let e = buf.byteLength - 22; while (e >= 0 && dv.getUint32(e, true) !== 0x06054b50) e--;
  if (e < 0) throw new Error("Keine gültige 3MF/ZIP-Datei");
  let p = dv.getUint32(e + 16, true); const n = dv.getUint16(e + 10, true), dec = new TextDecoder();
  for (let k = 0; k < n; k++) {
    const meth = dv.getUint16(p + 10, true), csize = dv.getUint32(p + 20, true), nl = dv.getUint16(p + 28, true), xl = dv.getUint16(p + 30, true), cl = dv.getUint16(p + 32, true), off = dv.getUint32(p + 42, true);
    const name = dec.decode(u8.subarray(p + 46, p + 46 + nl)); p += 46 + nl + xl + cl;
    if (!want(name)) continue;
    const ds = off + 30 + dv.getUint16(off + 26, true) + dv.getUint16(off + 28, true), raw = u8.subarray(ds, ds + csize);
    let data = null;
    if (meth === 0) data = raw.slice();
    else if (meth === 8) data = new Uint8Array(await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream("deflate-raw"))).arrayBuffer());
    if (data) out[name] = binary ? data : dec.decode(data);
  }
  return out;
}
// ---- Schätzung aus reinen Modelldateien (STL / ungeslicte 3MF): Volumen + Oberfläche → Gramm und ca. Druckzeit
const EST = { infill: 0.15, shell_mm: 1.2, rate: 8, overhead: 1.2 };   // 15 % Füllung, ~3 Wände, 8 mm³/s im Schnitt
function meshStats(tris) {          // tris: Float32Array/Array mit 9 Zahlen pro Dreieck (mm)
  let vol = 0, area = 0;
  for (let i = 0; i + 8 < tris.length; i += 9) {
    const [ax, ay, az, bx, by, bz, cx, cy, cz] = [tris[i], tris[i + 1], tris[i + 2], tris[i + 3], tris[i + 4], tris[i + 5], tris[i + 6], tris[i + 7], tris[i + 8]];
    vol += (ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx)) / 6;
    const ux = bx - ax, uy = by - ay, uz = bz - az, vx = cx - ax, vy = cy - ay, vz = cz - az;
    area += Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx) / 2;
  }
  return { vol: Math.abs(vol), area };
}
function estimateFromMesh({ vol, area }, density = 1.24) {
  const V = vol / 1000, shell = Math.min(V, area / 100 * EST.shell_mm / 10);          // cm³
  const used = shell + (V - shell) * EST.infill, grams = used * density;
  const hours = used * 1000 / EST.rate / 3600 * EST.overhead + (used > 0 ? 0.1 : 0);
  return { grams: Math.round(grams * 10) / 10, hours, estimate: true };
}
function stlTris(buf) {
  const dv = new DataView(buf), n = buf.byteLength >= 84 ? dv.getUint32(80, true) : 0;
  if (buf.byteLength === 84 + n * 50 && n > 0) {              // binäre STL
    const t = new Float32Array(n * 9);
    for (let i = 0; i < n; i++) for (let k = 0; k < 9; k++) t[i * 9 + k] = dv.getFloat32(84 + i * 50 + 12 + k * 4, true);
    return t;
  }
  const txt = new TextDecoder().decode(buf), out = [];         // ASCII-STL
  for (const m of txt.matchAll(/vertex\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)/g)) out.push(+m[1], +m[2], +m[3]);
  if (!out.length) throw new Error("STL-Datei konnte nicht gelesen werden");
  return out;
}
function modelTris(xml) {           // 3MF-Netz(e) aus 3D/3dmodel.model
  const out = [];
  for (const mesh of xml.split(/<mesh[\s>]/).slice(1)) {
    const v = [...mesh.matchAll(/<vertex\s+x="([-\d.eE+]+)"\s+y="([-\d.eE+]+)"\s+z="([-\d.eE+]+)"/g)].map((m) => [+m[1], +m[2], +m[3]]);
    for (const m of mesh.matchAll(/<triangle\s+v1="(\d+)"\s+v2="(\d+)"\s+v3="(\d+)"/g)) {
      const a = v[+m[1]], b = v[+m[2]], c = v[+m[3]]; if (a && b && c) out.push(...a, ...b, ...c);
    }
  }
  return out;
}
const stlName = (n) => n.split("/").pop().replace(/\.(stl|3mf)$/i, "");
const zipNames = (buf) => {             // nur das Inhaltsverzeichnis eines ZIPs lesen
  const dv = new DataView(buf), u8 = new Uint8Array(buf), dec = new TextDecoder(), out = [];
  let e = buf.byteLength - 22; while (e >= 0 && dv.getUint32(e, true) !== 0x06054b50) e--;
  if (e < 0) return out;
  let p = dv.getUint32(e + 16, true);
  for (let k = 0, n = dv.getUint16(e + 10, true); k < n; k++) {
    const nl = dv.getUint16(p + 28, true), xl = dv.getUint16(p + 30, true), cl = dv.getUint16(p + 32, true);
    out.push(dec.decode(u8.subarray(p + 46, p + 46 + nl))); p += 46 + nl + xl + cl;
  }
  return out;
};
const SLICED = /\.(3mf|gcode|gco|g)$/i, MODEL_ONLY = /\.(stl|step|stp|obj|f3d|scad)$/i;
// Liest eine oder mehrere Dateien – auch ZIP-Ordner mit mehreren 3MF/G-Code-Dateien. Ergebnis: Liste [{name, hours, grams}]
async function parseSlicerFiles(files) {
  const out = [], errs = [], est = [];
  const addStl = async (name, buf) => { try { est.push({ ...estimateFromMesh(meshStats(stlTris(buf))), name: stlName(name) }); } catch (er) { errs.push(`${name}: ${er.message}`); } };
  for (const file of files) {
    const magic = new Uint8Array(await file.slice(0, 2).arrayBuffer()), isZip = magic[0] === 0x50 && magic[1] === 0x4b;
    if (isZip && !/\.3mf$/i.test(file.name)) {
      const buf = await file.arrayBuffer(), names = zipNames(buf);
      if (names.some((n) => /slice_info\.config$|3D\/3dmodel\.model$/i.test(n))) {          // ist selbst eine 3MF (ohne Endung)
        try { out.push(await parseSlicerFile(file)); } catch (er) { errs.push(er.message); }
        continue;
      }
      const inner = await unzipEntries(buf, (n) => (SLICED.test(n) || /\.stl$/i.test(n)) && !n.startsWith("__MACOSX"), true);
      for (const [n, data] of Object.entries(inner)) {
        if (/\.stl$/i.test(n)) { await addStl(n, data.buffer); continue; }
        try { out.push(await parseSlicerFile(new File([data], n.split("/").pop()))); } catch (er) { errs.push(`${n.split("/").pop()}: ${er.message}`); }
      }
      if (!Object.keys(inner).length) errs.push(names.some((n) => MODEL_ONLY.test(n)) ? "Im Ordner sind nur STEP/OBJ-Dateien – die kann die App nicht lesen. Bitte STL oder 3MF nehmen." : `${file.name}: keine 3MF-, G-Code- oder STL-Datei gefunden`);
      continue;
    }
    if (/\.stl$/i.test(file.name)) { await addStl(file.name, await file.arrayBuffer()); continue; }
    if (MODEL_ONLY.test(file.name)) { errs.push(`${file.name}: STEP/OBJ kann die App nicht lesen – bitte STL oder 3MF nehmen.`); continue; }
    try { out.push(await parseSlicerFile(file)); } catch (er) { errs.push(files.length > 1 ? `${file.name}: ${er.message}` : er.message); }
  }
  const all = out.length ? out : est;          // echte Slicer-Daten haben Vorrang vor Schätzungen
  if (!all.length) throw new Error(errs[0] || "Keine 3MF-, G-Code- oder STL-Datei gefunden.");
  return all;
}
async function parseSlicerFile(file) {
  let r = {};
  const magic = new Uint8Array(await file.slice(0, 2).arrayBuffer());
  if (/\.3mf$/i.test(file.name) || (magic[0] === 0x50 && magic[1] === 0x4b)) {     // 3MF = ZIP („PK“)
    const f = await unzipEntries(await file.arrayBuffer(), (n) => /slice_info\.config$/i.test(n) || /plate_1\.gcode$/i.test(n) || (/\.gcode$/i.test(n)));
    const g = Object.keys(f).find((n) => /\.gcode$/i.test(n)); if (g) r = parseGcodeText(f[g].slice(0, 300000) + "\n" + f[g].slice(-600000));
    const info = Object.keys(f).find((n) => /slice_info\.config$/i.test(n));
    const fil = slicerFilaments(g ? f[g].slice(0, 400000) + f[g].slice(-400000) : "", info ? f[info] : ""); if (fil.length) r.filaments = fil;
    if (info) {
      const x = f[info], w = [...x.matchAll(/key="weight"\s+value="([\d.]+)"/g)].reduce((a, m) => a + +m[1], 0), pr = [...x.matchAll(/key="prediction"\s+value="(\d+)"/g)].reduce((a, m) => a + +m[1], 0);
      if (w > 0 && !r.grams) r.grams = w; if (pr && !r.hours) r.hours = pr / 3600;
      const mt = x.match(/<filament[^>]*type="([^"]+)"/); if (mt && !r.material) r.material = mt[1];
    }
    if (!g && !info) {                         // Projekt-3MF ohne Druckdaten → aus dem Modell schätzen
      const m = await unzipEntries(await file.arrayBuffer(), (n) => /\.model$/i.test(n));
      const tris = Object.values(m).flatMap((x) => modelTris(x));
      if (!tris.length) throw new Error("Diese 3MF enthält keine Druckdaten und kein lesbares Modell.");
      return { ...estimateFromMesh(meshStats(tris)), name: stlName(file.name) };
    }
  } else {
    const head = await file.slice(0, 262144).text(), tail = file.size > 786432 ? await file.slice(file.size - 524288).text() : await file.slice(262144).text();
    r = parseGcodeText(head + "\n" + tail);
    const fil = slicerFilaments(head + "\n" + tail); if (fil.length) r.filaments = fil;
  }
  if (!r.grams && r.length_mm) r.grams = r.length_mm / 10 * Math.PI * ((r.diameter || 1.75) / 20) ** 2 * (r.density || 1.24);
  if (!r.grams && !r.hours) throw new Error("In der Datei wurden keine Druckdaten gefunden.");
  r.name = file.name.replace(/(\.gcode)?\.3mf$|\.gcode$|\.gco$|\.g$/i, "").replace(/^\d{8}-\d{6}__/, "");
  return r;
}
// ---- Foto / Screenshot lesen (Texterkennung direkt auf dem Handy, nichts wird hochgeladen)
function loadTesseract() {
  if (window.Tesseract) return Promise.resolve(window.Tesseract);
  return new Promise((ok, bad) => { const sc = document.createElement("script"); sc.src = "ocr/tesseract.min.js";
    sc.onload = () => ok(window.Tesseract); sc.onerror = () => bad(new Error("Texterkennung konnte nicht geladen werden (offline?)")); document.head.appendChild(sc); });
}
let ocrWorker = null;
async function ocrImage(file, progress) {
  const T = await loadTesseract(), base = new URL("ocr/", location.href).href;
  if (!ocrWorker) ocrWorker = await T.createWorker(["deu", "eng"], 1, {
    workerPath: base + "worker.min.js", corePath: base, langPath: base, gzip: true, workerBlobURL: false,
    logger: (m) => progress && m.status === "recognizing text" && progress(Math.round(m.progress * 100)) });
  const { data } = await ocrWorker.recognize(file);
  return data.text || "";
}
// Druckzeit und Gramm aus erkanntem Text (Slicer, MakerWorld, Drucker-Display …)
function parsePrintText(raw) {
  const t = raw.replace(/[|]/g, " ").replace(/(\d)\s*[,.]\s*(\d)/g, "$1.$2"), lines = t.split(/\n+/);
  const KEY_T = /(gesamt|total|druckzeit|print(ing)?\s*time|estimated|dauer|zeit|time|prediction)/i, KEY_G = /(gesamt|total|filament|gewicht|weight|verbrauch|used|material)/i;
  const durs = [], grams = [];
  lines.forEach((ln, i) => {
    const ctx = ln + " " + (lines[i - 1] || ""), l = ln.toLowerCase();
    // 1d 2h 3m 4s / 2 Std 5 Min / 1h23m
    const parts = [...l.matchAll(/(\d+(?:\.\d+)?)\s*(d|tage?|h|std\.?|stunden?|hours?|m(?![m²³])|min\.?|minuten?|minutes?|s|sek\.?|sec)\b/g)];
    if (parts.length) {
      let h = 0;
      for (const [, n, u] of parts) h += +n * (/^d|^tag/.test(u) ? 24 : /^h|^std|^stun|^hour/.test(u) ? 1 : /^m/.test(u) ? 1 / 60 : 1 / 3600);
      if (h > 0.01 && h < 500) durs.push({ h, key: KEY_T.test(ctx) });
    }
    for (const m of l.matchAll(/\b(\d{1,2}):(\d{2})(?::(\d{2}))?\b/g)) {          // 1:23:45 oder 12:30
      const h = m[3] != null ? +m[1] + m[2] / 60 + m[3] / 3600 : +m[1] + m[2] / 60;
      if (h > 0.01 && (m[3] != null || KEY_T.test(ctx))) durs.push({ h, key: KEY_T.test(ctx) });
    }
    for (const m of l.matchAll(/[\[(]\s*g\s*[\])]\s*[:=]?\s*(\d+(?:\.\d+)?)/g)) { const g = +m[1]; if (g > 0.2 && g < 5000) grams.push({ g, key: true }); }   // „Filament used [g] 17.8“
    for (const m of l.matchAll(/(\d+(?:\.\d+)?)\s*(kg|g)\b(?!\/)/g)) {
      const g = m[2] === "kg" ? m[1] * 1000 : +m[1];
      if (g > 0.2 && g < 5000 && !(m[2] === "kg" && +m[1] === 1)) grams.push({ g, key: KEY_G.test(ctx) });   // „1 kg“ = Spulengröße
    }
  });
  const best = (arr, k) => { const a = arr.filter((x) => x.key); return (a.length ? a : arr).reduce((m, x) => (x[k] > m[k] ? x : m), arr[0]); };
  return { hours: durs.length ? best(durs, "h").h : 0, grams: grams.length ? Math.round(best(grams, "g").g * 10) / 10 : 0 };
}
let modelCb = null;
window.__fmModel = (txt) => {          // Antwort der Android-App (verstecktes Laden der Modellseite)
  const cb = modelCb; modelCb = null; if (!cb) return;
  let res = null;
  try { const d = JSON.parse(txt || "null"); res = d && d.next ? modelFromNextData(JSON.parse(d.next)) : null; if (d && !res) res = { title: d.title || "", profiles: [], text: d.text || "" }; } catch {}
  cb(res);
};
function fetchModel(url) {
  return new Promise((ok) => {
    if (!(window.FMAndroid && FMAndroid.loadModel)) return ok("noapp");
    modelCb = ok; FMAndroid.loadModel(url);
    setTimeout(() => { if (modelCb === ok) { modelCb = null; ok(null); } }, 35000);
  });
}
function pickProfile(info, title = "Druckprofil wählen") {
  return new Promise((ok) => {
    if (info.profiles.length === 1) return ok(info.profiles[0]);
    const box = document.createElement("div"); box.className = "pick";
    box.innerHTML = `<div class="pickc"><b>${esc(title)}</b>${info.profiles.map((p, i) => `<button class="btn wide" data-p="${i}" style="margin-top:8px;text-align:left">${esc(p.name)}<br><small class="m">${p.estimate ? "≈ " : ""}${p.hours ? fmtH(p.hours) : "?"}${p.grams ? " · " + fmtG(p.grams) : ""}${p.plates > 1 ? ` · ${p.plates} Platten` : ""}</small></button>`).join("")}
      <button class="btn wide" data-p="-1" style="margin-top:10px">Abbrechen</button></div>`;
    box.onclick = (e) => { const b = e.target.closest("[data-p]"); if (!b) return; box.remove(); ok(+b.dataset.p >= 0 ? info.profiles[+b.dataset.p] : null); };
    document.body.appendChild(box);
  });
}
$("#pShare").addEventListener("click", () => ui.invOrder && invoiceShare(ui.invOrder, ui.invKind));
$("#oAdd").addEventListener("click", () => orderSheet(null));
$("#jFile").addEventListener("change", (e) => { const f = e.target.files[0]; e.target.value = ""; if (f) printLocalFile(f); });
$("#jFile").closest("label").addEventListener("click", (e) => { if (apkOld()) { e.preventDefault(); alert("Für die Dateiauswahl brauchst du die neue Android-App."); } });
$("#jobs").addEventListener("click", (e) => { const b = e.target.closest("[data-jdel]"); if (!b) return; const j = (doc.jobs || []).find((x) => x.uid === b.dataset.jdel);
  if (j && j.status === "wartet" && confirm("Druckauftrag abbrechen?")) { j.status = "fehler"; j.msg = "Vom Handy abgebrochen"; commit(); } });
$("#oOffer").addEventListener("click", () => orderSheet(null, { status: "Angebot" }));
$("#oDone").addEventListener("change", (e) => { ui.showDone = e.target.checked; renderOrders(); });
$("#orders").addEventListener("click", (e) => { const r = e.target.closest("[data-oid]"); if (r) { const o = (doc.orders || []).find((x) => x.uid === r.dataset.oid); if (o) orderSheet(o); } });
for (const [id, k, n] of [["#iName", "name"], ["#iAddr", "address"], ["#iCont", "contact"], ["#iProfit", "profit", 1], ["#iHourly", "hourly", 1]])
  $(id).addEventListener("change", (e) => { const v = n ? num(e.target.value) : e.target.value.trim(); if (v == null) return; doc.inv = Object.assign(inv(), { [k]: v }); commit(); });
$("#iSmall").addEventListener("change", (e) => { doc.inv = Object.assign(inv(), { small: e.target.checked }); commit(); });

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
