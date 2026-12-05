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
  return { v: 1, spools, history, queue, deleted, memory: clone(newer.memory || {}), custom_brands: [...(newer.custom_brands || [])],
    extra_mtime: Math.max(a.extra_mtime || 0, b.extra_mtime || 0), next_id: Math.max(a.next_id || 1, b.next_id || 1, top + 1) };
}

function recompute(d) {
  for (const s of d.spools) {
    const used = d.history.filter((h) => h.spool_uid === s.uid && (h.t || 0) > (s.base_time || 0)).reduce((a, h) => a + (h.grams || 0), 0);
    s.remaining_g = Math.max((s.base_g || 0) - used, 0);
  }
}

// ------------------------------------------------------------------ Zustand
let doc = LS.get("doc", { v: 1, spools: [], history: [], queue: [], deleted: {}, memory: {}, custom_brands: [], extra_mtime: 0, next_id: 1 });
let snap = LS.get("snap", {});
let snapExtra = LS.get("snapExtra", "");
const settings = Object.assign({ watts: 120, kwh: 0.35, low: 150 }, LS.get("settings", {}));
let auth = LS.get("auth", null);       // {url,key,email,access,refresh,exp,uid}
let ui = { view: "lager", filter: "alle", q: "" };

const extraHash = () => stable([doc.memory || {}, doc.custom_brands || []]);
function takeSnap() {
  snap = {};
  for (const r of [...doc.spools, ...doc.history, ...(doc.queue || [])]) snap[r.uid] = recHash(r);
  snapExtra = extraHash();
}
function commit() {           // nach jeder Änderung: Zeitstempel setzen, speichern, syncen
  recompute(doc);
  const t = nowMs(), seen = new Set();
  for (const r of [...doc.spools, ...doc.history, ...(doc.queue || [])]) {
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
    startApp(); sync();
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
  const sp = doc.spools;
  const total = sp.reduce((a, s) => a + s.remaining_g, 0);
  const sealed = sp.filter((s) => s.sealed && s.remaining_g > 0).length;
  const low = sp.filter((s) => s.remaining_g > 0 && s.remaining_g < settings.low).length;
  $("#hTotal").textContent = fmtG(total);
  $("#hSub").textContent = `${sp.length} Spulen` + (sealed ? ` · ${sealed} eingeschweißt` : "") + (low ? ` · ${low} fast leer` : "");
  renderList(); renderHist(); renderStats(); renderMore();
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

function renderHist() {
  const h = doc.history;
  const g = h.reduce((a, x) => a + x.grams, 0), c = h.reduce((a, x) => a + (x.cost_material || 0) + (x.cost_power || 0), 0);
  $("#histHead").textContent = `${h.length} Drucke · ${fmtG(g)} · ${fmtEur(c)}`;
  $("#hist").innerHTML = h.length ? h.slice(0, 200).map((x) => `<div class="hist">
      <div><b>${esc(x.name || "Druck")}</b><br><small>${esc(x.date || "")} · ${esc(x.spool || "")}${x.hours ? " · " + fmtH(x.hours) : ""}</small></div>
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
  $("#mats").innerHTML = items.length ? items.map(([m, v]) => `<div style="margin:8px 0"><div style="display:flex"><span>${esc(m)}</span><span style="margin-left:auto;color:var(--muted)">${fmtG(v)}</span></div><div class="bar" style="margin-top:4px"><i style="width:${(100 * v) / mm}%"></i></div></div>`).join("") : `<div class="m">–</div>`;
}

function renderMore() {
  $("#acct").innerHTML = auth ? `Angemeldet als <b>${esc(auth.email || "")}</b>` : "";
  $("#sW").value = settings.watts; $("#sKwh").value = String(settings.kwh).replace(".", ","); $("#sLow").value = settings.low;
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
      <button class="btn del" data-a="del">Löschen</button>
    </div>`);
  $("#sheet").onclick = (e) => {
    const a = e.target.closest("[data-a]")?.dataset.a; if (!a) return;
    if (a === "use") useSheet(s);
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

function useSheet(pre) {
  const avail = doc.spools.filter((s) => s.remaining_g > 0 || s === pre);
  openSheet(`<h3>Verbrauch buchen</h3>
    <label class="f">Spule<select id="uS">${avail.map((s) => `<option value="${s.id}"${s === pre ? " selected" : ""}>${esc(label(s))} (${fmtG(s.remaining_g)}${s.sealed ? " · eingeschweißt" : ""})</option>`).join("")}</select></label>
    <label class="f">Druck / Modell<input id="uN" placeholder="z. B. Nest-Hub-Halter"></label>
    <label class="f">Verbrauch (g)<input id="uG" inputmode="decimal" placeholder="aus dem Slicer"></label>
    <div class="row2"><label class="f">Stunden<input id="uH" inputmode="numeric" placeholder="0"></label><label class="f">Minuten<input id="uM" inputmode="numeric" placeholder="0"></label></div>
    <div class="info" id="uI"></div>
    <div class="acts"><button class="btn" data-a="x">Abbrechen</button><button class="btn pri" data-a="ok">Buchen</button></div>`);
  const upd = () => {
    const s = byId(+$("#uS").value), g = num($("#uG").value, 0), h = num($("#uH").value, 0) + num($("#uM").value, 0) / 60;
    const mat = g * ppg(s), pow = (h * settings.watts / 1000) * settings.kwh, rest = s.remaining_g - g;
    $("#uI").innerHTML = `Material ${fmtEur(mat)} + Strom ${fmtEur(pow)} = <b>${fmtEur(mat + pow)}</b><br>Danach Rest: ${fmtG(Math.max(rest, 0))}${rest < 0 ? " ⚠ reicht nicht!" : ""}${s.sealed ? "<br>Spule wird als geöffnet markiert." : ""}`;
  };
  ["#uS", "#uG", "#uH", "#uM"].forEach((k) => $(k).addEventListener("input", upd)); upd();
  $("#sheet").onclick = (e) => {
    const a = e.target.closest("[data-a]")?.dataset.a; if (!a) return;
    if (a === "x") return closeSheet();
    const s = byId(+$("#uS").value), g = num($("#uG").value, 0), h = num($("#uH").value, 0) + num($("#uM").value, 0) / 60;
    if (g <= 0) return toast("Bitte Gramm eingeben");
    if (s.sealed) { s.sealed = false; s.opened = today(); }
    const d = new Date();
    doc.history.unshift({ uid: newUid(), t: nowMs(), name: $("#uN").value.trim() || "Druck", grams: g, hours: h,
      cost_material: +(g * ppg(s)).toFixed(4), cost_power: +((h * settings.watts / 1000) * settings.kwh).toFixed(4), file: "",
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
  openSheet(`<h3>${isNew ? "Neue Spule" : "Spule bearbeiten"}</h3>
    <label class="f">Marke / Hersteller<input id="eB" list="dlB" value="${esc(s.brand)}"></label>${dl("dlB", allBrands())}
    <label class="f">Material<input id="eM" list="dlM" value="${esc(s.material)}"></label>${dl("dlM", byUsage(MATERIALS, "material"))}
    <div class="row2"><label class="f">Farbe (Name)<input id="eC" value="${esc(s.color_name)}"></label><label class="f">Farbmuster<input id="eX" type="color" value="${esc(s.color || "#888888")}"></label></div>
    <label class="f">Lagerort<input id="eL" list="dlL" value="${esc(s.location)}"></label>${dl("dlL", locations())}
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
      note: $("#eO").value.trim(), sealed: $("#eS").checked });
    if (wasSealed && !s.sealed) s.opened = today();
    if (isNew) { Object.assign(s, { id: nextId(), uid: newUid(), added: today(), opened: "", diameter: s.diameter || 1.75 }); setRest(s, rest); doc.spools.push(s); }
    else if (Math.abs(rest - s.remaining_g) > 0.05) setRest(s, rest);
    remember(s); closeSheet(); commit(); toast(isNew ? `Spule #${s.id} angelegt` : "Gespeichert");
  };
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
document.querySelectorAll("nav button").forEach((b) => b.addEventListener("click", () => {
  ui.view = b.dataset.v;
  document.querySelectorAll("nav button").forEach((x) => x.classList.toggle("on", x === b));
  document.querySelectorAll(".view").forEach((v) => v.classList.toggle("on", v.id === "v-" + ui.view));
  $("#fab").style.display = ui.view === "lager" ? "" : "none";
  window.scrollTo(0, 0);
}));
$("#fab").addEventListener("click", () => editSheet(null));
$("#sync").addEventListener("click", () => sync());
$("#bSync").addEventListener("click", () => sync());
$("#bLogout").addEventListener("click", logout);
for (const [id, k] of [["#sW", "watts"], ["#sKwh", "kwh"], ["#sLow", "low"]])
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
  if (auth && auth.refresh) { startApp(); sync(); } else showLogin();
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
})();
}
