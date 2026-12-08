// Ski App – logique commune à toutes les pages.

export const MODELS = [
  ["meteoswiss_icon_seamless", "MétéoSuisse (ICON-CH)"],
  ["ecmwf_ifs025", "ECMWF (centre européen)"],
];

export const LANDI_URL = "https://www.landi.ch/fr/meteo";

// Véhicules : consommation moyenne estimée
export const VEHICULES = {
  suv: { label: "Grosse voiture / SUV", court: "SUV", conso: 9, unite: "l/100 km", prix: 1.85, energie: "Essence" },
  petite: { label: "Petite voiture", court: "Petite voiture", conso: 5.5, unite: "l/100 km", prix: 1.85, energie: "Essence" },
  electrique: { label: "Voiture électrique", court: "Électrique", conso: 20, unite: "kWh/100 km", prix: 0.45, energie: "Électricité" },
  train: { label: "Train / transports publics", court: "Train", conso: 0, unite: "", prix: 0, energie: "Billet de train", train: true },
};

// ---------- Transports publics (transport.opendata.ch) ----------
const TP = "https://transport.opendata.ch/v1";
export async function arretProche(lat, lon) {
  const r = await fetch(`${TP}/locations?x=${lat}&y=${lon}&type=station`).then((x) => x.json());
  const st = (r.stations || []).filter((s) => s.id && s.name);
  return st[0] || null;
}
export async function connexions(depart, arrivee, date, heure = "07:00") {
  const q = new URLSearchParams({ from: depart, to: arrivee, date, time: heure, limit: "4" });
  const r = await fetch(`${TP}/connections?${q}`).then((x) => x.json());
  return r.connections || [];
}
export function dureeTP(d) { // "00d01:45:00" -> minutes
  const m = /(\d+)d(\d+):(\d+)/.exec(d || "");
  return m ? (+m[1]) * 1440 + (+m[2]) * 60 + (+m[3]) : null;
}
export function lienHoraire(depart, arrivee, date) {
  const q = new URLSearchParams({ from: depart, to: arrivee, date: date.split("-").reverse().join("."), time: "07:00" });
  return `https://search.ch/fahrplan/?${q}`;
}

export const DEPARTS = {
  "Genève": [46.2044, 6.1432], "Lausanne": [46.5197, 6.6323], "Yverdon-les-Bains": [46.7785, 6.6412],
  "Neuchâtel": [46.9900, 6.9293], "Fribourg": [46.8065, 7.1620], "Bulle": [46.6193, 7.0571],
  "Sion": [46.2331, 7.3606], "Martigny": [46.1027, 7.0720], "Montreux": [46.4312, 6.9107],
  "Berne": [46.9480, 7.4474], "Bienne": [47.1368, 7.2468], "Bâle": [47.5596, 7.5886],
  "Lucerne": [47.0502, 8.3093], "Zurich": [47.3769, 8.5417], "Coire": [46.8508, 9.5320], "Lugano": [46.0037, 8.9511],
};

const WSCORE = { Soleil: 10, Nuageux: 7, Neige: 6, Brouillard: 4, Pluie: 2, Orage: 1 };

// ---------- Préférences (gardées dans l'URL et le navigateur) ----------
const DEFAULTS = { jour: "", depart: "Yverdon-les-Bains", niveau: "moyen", personnes: 3, budget: "", vehicule: "" };

export function loadPrefs() {
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem("skiapp-prefs") || "{}"); } catch (e) { saved = {}; }
  const url = Object.fromEntries(new URLSearchParams(location.search));
  const p = { ...DEFAULTS, ...saved, ...url };
  p.personnes = Math.min(9, Math.max(1, parseInt(p.personnes, 10) || 3));
  if (p.depart !== "Ma position" && !DEPARTS[p.depart]) p.depart = DEFAULTS.depart;
  if (p.vehicule && !VEHICULES[p.vehicule]) p.vehicule = "";
  return p;
}
export function savePrefs(p) {
  try { localStorage.setItem("skiapp-prefs", JSON.stringify({ depart: p.depart, niveau: p.niveau, personnes: p.personnes, budget: p.budget, pos: p.pos, vehicule: p.vehicule })); } catch (e) { /* stockage indisponible */ }
}

// ---------- Données ----------
async function getJSON(path) {
  try {
    const r = await fetch(path, { cache: "no-cache" });
    if (!r.ok) throw new Error(r.status);
    return await r.json();
  } catch (e) {
    console.log("[SkiApp] impossible de charger", path, e);
    return null;
  }
}

export async function loadData() {
  const [stations, prix, meteo, recharge] = await Promise.all([
    getJSON("data/stations.json"), getJSON("data/prix.json"), getJSON("data/meteo.json"), getJSON("data/recharge.json"),
  ]);
  const prixById = Object.fromEntries((prix?.stations || []).map((p) => [p.id, p]));
  const list = (stations?.stations || []).map((s) => ({ ...s, prix: s.prix_id ? prixById[s.prix_id] : null, recharge: recharge?.stations?.[s.id] || null }));
  return { stations: list, meteo, prixReleve: prix?.releve, stationsSource: stations?.source };
}

// ---------- Outils ----------
export const chf = (x) => (x == null || isNaN(x) ? "—" : `CHF ${Math.round(x)}.–`);
export const fmt1 = (x) => x.toFixed(1).replace(".", ",");
export const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

export function categorie(code) {
  if (code == null) return null;
  if (code <= 1) return "Soleil";
  if (code <= 3) return "Nuageux";
  if (code <= 48) return "Brouillard";
  if ((code >= 71 && code <= 77) || code === 85 || code === 86) return "Neige";
  if (code >= 95) return "Orage";
  return "Pluie";
}

function distKm(a, b) {
  const R = 6371, rad = Math.PI / 180;
  const dLat = (b[0] - a[0]) * rad, dLon = (b[1] - a[1]) * rad;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a[0] * rad) * Math.cos(b[0] * rad) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}

export function departCoords(p) {
  if (p.depart === "Ma position" && p.pos) return p.pos.split(",").map(Number);
  return DEPARTS[p.depart] || DEPARTS[DEFAULTS.depart];
}

// Jours disponibles : ceux de la météo, sinon les 7 prochains jours.
export function jours(meteo) {
  const any = meteo && Object.values(meteo.stations || {})[0];
  let dates = any ? any.jours.map((j) => j.date) : [];
  const today = new Date(); today.setHours(0, 0, 0, 0);
  const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  dates = dates.filter((d) => d >= iso(today));
  if (!dates.length) for (let i = 0; i < 7; i++) { const d = new Date(today); d.setDate(d.getDate() + i); dates.push(iso(d)); }
  return dates;
}
export function jourParDefaut(dates) {
  return dates.find((d) => new Date(d + "T12:00").getDay() === 6) || dates[0];
}
export function nomJour(date, long = true) {
  const d = new Date(date + "T12:00");
  return d.toLocaleDateString("fr-CH", long ? { weekday: "long", day: "numeric", month: "long" } : { weekday: "short", day: "numeric" });
}

// ---------- Calcul pour une station ----------
export function analyse(s, meteo, p, date) {
  const dep = departCoords(p);
  const vol = distKm(dep, [s.lat, s.lon]);
  const route = vol * 1.35;
  const enTrain = p.vehicule === "train";
  const minutes = enTrain ? Math.round((route / 50) * 60 + 25) : Math.round((route / 65) * 60 + 10);
  const v = VEHICULES[p.vehicule] || VEHICULES.petite;
  const essence = v.train ? null : (route * 2 / 100) * v.conso * v.prix;
  const prix = s.prix?.prix ?? null;
  const parPers = prix != null ? prix + (enTrain ? 0 : essence / p.personnes) : null;

  // Météo du jour choisi
  const jm = meteo?.stations?.[s.id]?.jours?.find((j) => j.date === date) || null;
  let sources = [], ref = null, accord = null, dispo = 0, ms = null;
  if (jm) {
    sources = MODELS.map(([k, nom]) => ({ nom, ...(jm.modeles[k] || {}), cat: categorie(jm.modeles[k]?.code) }));
    ms = sources[0];
    const valides = sources.filter((x) => x.cat);
    dispo = valides.length;
    ref = ms.cat;
    if (!ref && valides.length) {
      const n = {}; valides.forEach((x) => (n[x.cat] = (n[x.cat] || 0) + 1));
      ref = Object.keys(n).sort((a, b) => n[b] - n[a])[0];
    }
    accord = valides.filter((x) => x.cat === ref).length;
    sources.forEach((x) => (x.accord = x.cat === ref));
  }
  const neige = jm?.neige_sol_cm ?? null;

  // Niveau du groupe (répartition des pistes OpenSkiMap)
  let niveau = { ok: null, label: "Niveau des pistes inconnu" };
  const ps = s.pistes;
  if (ps && ps.total_km > 0) {
    const fac = ps.facile_km / ps.total_km, dif = ps.difficile_km / ps.total_km;
    const ok = p.niveau === "debutant" ? fac >= 0.3 : p.niveau === "moyen" ? dif <= 0.35 : true;
    niveau = { ok, label: ok ? "Adapté à ton groupe" : p.niveau === "debutant" ? "Peu de pistes faciles" : "Domaine exigeant", fac, dif };
  }

  // Score sur 10
  let score = null;
  if (ref) {
    const w = WSCORE[ref] ?? 5;
    const a = dispo >= 2 ? (accord / dispo) * 10 : 5;
    const n = neige == null ? 5 : Math.min(neige / 100, 1) * 10;
    const tTrajet = Math.max(0, 10 - Math.max(0, minutes - 45) / 15);
    const tCout = parPers == null ? 5 : Math.max(0, 10 - Math.max(0, parPers - 40) / 8);
    score = 0.45 * w + 0.2 * a + 0.2 * n + 0.15 * ((tTrajet + tCout) / 2);
    if (niveau.ok === false) score -= 1;
    score = Math.max(0, Math.min(10, score));
  }
  const fiab = !ref ? null : dispo < 2 ? "une seule source" : accord === dispo ? "élevée" : "faible";
  const budgetMax = parseFloat(p.budget);
  const horsBudget = !isNaN(budgetMax) && parPers != null && parPers > budgetMax;

  const rc = s.recharge;
  const recharge = !rc ? { ok: null, label: "Bornes : données indisponibles" }
    : rc.points ? { ok: true, label: `${rc.points} borne${rc.points > 1 ? "s" : ""} à ${String(rc.plus_proche_km).replace(".", ",")} km`, n: rc.points }
    : { ok: false, label: "Aucune borne à moins de 6 km", n: 0 };
  return { s, route, minutes, essence, vehicule: v, prix, parPers, sources, ms, ref, accord, dispo, fiab, neige, niveau, score, horsBudget, jm, recharge };
}

export function dureeTxt(min) {
  const h = Math.floor(min / 60), m = min % 60;
  return h ? `${h} h ${String(m).padStart(2, "0")}` : `${m} min`;
}

export function prixTxt(prix) {
  if (!prix || prix.prix == null) return "Prix non disponible";
  return prix.type === "des" ? `dès ${chf(prix.prix)}` : chf(prix.prix);
}

export function lienBillets(s) {
  if (s.prix?.billetterie) return { url: s.prix.billetterie, label: `Acheter sur ${new URL(s.prix.billetterie).hostname.replace(/^www\./, "")}` };
  const q = encodeURIComponent(`${s.nom_affiche || s.nom} forfait ski billetterie officielle`);
  return { url: `https://duckduckgo.com/?q=${q}`, label: "Chercher la billetterie officielle" };
}

// ---------- Saison (hiver / été) ----------
export function saison() {
  return document.documentElement.dataset.saison === "ete" ? "ete" : "hiver";
}
export function changerSaison(s) {
  try { localStorage.setItem("saison", s); } catch (e) {}
  document.documentElement.dataset.saison = s;
  location.reload();
}

const LOGO = `<svg width="46" height="46" viewBox="0 0 120 120" aria-hidden="true"><defs><clipPath id="logoClip"><circle cx="60" cy="60" r="56"/></clipPath></defs>
<circle cx="60" cy="60" r="56" style="fill:var(--logo-c)"/><g clip-path="url(#logoClip)"><circle cx="60" cy="52" r="22" style="fill:var(--logo-sun)"/>
<path d="M4 74 H116 M8 86 H112 M16 98 H104" fill="none" stroke="#fff" stroke-width="6"/><path d="M10 84 L44 42 L60 62 L76 46 L110 84 Z" style="fill:var(--logo-mt)"/>
<path d="M38 50 L44 42 L50 50 Z M70 54 L76 46 L82 54 Z" fill="#fff"/></g></svg>`;

// ---------- En-tête commun ----------
export function header(actif) {
  const l = (href, txt, key) => `<a href="${href}"${actif === key ? ' aria-current="page"' : ""}>${txt}</a>`;
  const s = saison();
  const b = (k, txt) => `<button type="button" data-saison="${k}" aria-pressed="${s === k}">${txt}</button>`;
  setTimeout(() => document.querySelectorAll(".saison button").forEach(el => el.addEventListener("click", () => {
    if (el.dataset.saison !== saison()) changerSaison(el.dataset.saison);
  })), 0);
  return `<header class="top"><div class="wrap">
    <a class="brand" href="index.html">${LOGO}Ski App</a>
    <nav class="nav" aria-label="Navigation">${l("index.html", "Classement", "home")}${l("comparer.html", "Comparer", "cmp")}${l("index.html#carte", "Carte", "map")}${l("sources.html", "Sources", "src")}</nav>
    <div class="saison" role="group" aria-label="Saison">${b("hiver", "❄ Hiver")}${b("ete", "☀ Été")}</div>
  </div></header>
  <div class="stripes" aria-hidden="true"><span></span><span></span><span></span><span></span></div>
  <div class="wrap ete-only"><p class="ete-note"><strong>Mode été – aperçu.</strong> Les données des bike parks, remontées d’été et activités arrivent au printemps. En attendant, le classement utilise la météo réelle et les stations actuelles.</p></div>`;
}

export function choixVehiculeHtml(actuel) {
  const ic = {
    suv: '<path d="M3 15v-3l2-4h11l3 4h2v3z"/><circle cx="7" cy="16" r="2"/><circle cx="17" cy="16" r="2"/>',
    petite: '<path d="M4 15v-2l2-3h8l3 3h2v2z"/><circle cx="7.5" cy="16" r="1.8"/><circle cx="16" cy="16" r="1.8"/>',
    electrique: '<path d="M13 3L5 14h6l-1 7 8-11h-6z"/>',
    train: '<rect x="6" y="3" width="12" height="13" rx="3"/><path d="M6 10h12M9 20l-2 2M15 20l2 2M9 16.5h.01M15 16.5h.01"/>',
  };
  return Object.entries(VEHICULES).map(([k, v]) => `<button type="button" class="veh" data-vehicule="${k}" aria-pressed="${k === actuel}">
      <svg width="34" height="34" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round">${ic[k]}</svg>
      <strong>${v.label}</strong><span class="tiny muted">${v.train ? "Horaires CFF en direct sur chaque fiche" : String(v.conso).replace(".", ",") + " " + v.unite}${k === "electrique" ? " · bornes de recharge affichées" : ""}</span></button>`).join("");
}

export function footer(meteo) {
  const maj = meteo?.mise_a_jour ? new Date(meteo.mise_a_jour).toLocaleString("fr-CH", { dateStyle: "short", timeStyle: "short" }) : "pas encore disponible";
  return `<footer class="wrap">Projet scolaire CPNV – TECH ES. Météo : Source MétéoSuisse et ECMWF via Open-Meteo (mise à jour ${maj}).
  Stations et pistes : OpenSkiMap, © contributeurs OpenStreetMap (ODbL). Prix : tarifs officiels relevés à la main. Bornes de recharge : OFEN, je-recharge-mon-auto.ch. Voir <a href="sources.html">Sources</a>.
  Les durées de trajet sont des estimations.</footer>`;
}

// ---------- Régions ----------
export const REGIONS = [
  ["valais-romand", "Valais romand (Bas-Valais, Valais central)"],
  ["haut-valais", "Haut-Valais"],
  ["alpes-vaudoises", "Alpes vaudoises"],
  ["alpes-fribourgeoises", "Alpes fribourgeoises"],
  ["alpes-bernoises", "Alpes bernoises"],
  ["jura", "Jura (VD, NE, JU, BE)"],
  ["suisse-centrale", "Suisse centrale"],
  ["grisons", "Grisons"],
  ["suisse-orientale", "Suisse orientale"],
  ["tessin", "Tessin"],
];

export function region(s) {
  const c = s.canton;
  if (["st-luc-chandolin", "grimentz-zinal", "vercorin", "nax", "evolene", "arolla", "anzere", "crans-montana"].includes(s.prix_id)) return "valais-romand";
  if (c === "VS") return s.lon < 7.61 ? "valais-romand" : "haut-valais";
  if (c === "VD") return s.lon < 6.75 || s.lat > 46.62 ? "jura" : "alpes-vaudoises";
  if (c === "FR") return "alpes-fribourgeoises";
  if (c === "BE") return s.lat > 47.05 ? "jura" : "alpes-bernoises";
  if (c === "NE" || c === "JU" || c === "SO") return "jura";
  if (["LU", "OW", "NW", "UR", "SZ", "ZG"].includes(c)) return "suisse-centrale";
  if (c === "GR") return "grisons";
  if (["SG", "AR", "AI", "GL", "TG", "ZH", "SH"].includes(c)) return "suisse-orientale";
  if (c === "TI") return "tessin";
  return "autre";
}

// Note météo seule (pour le tri « meilleure météo ») : ciel puis accord des sources.
export function noteMeteo(r) {
  if (!r.ref) return -1;
  const w = { Soleil: 10, Nuageux: 7, Neige: 6, Brouillard: 4, Pluie: 2, Orage: 1 }[r.ref] ?? 5;
  return w + (r.dispo ? r.accord / r.dispo : 0);
}

export const norm = (x) => String(x || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();

// ---------- Application installable (PWA) ----------
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("./sw.js").catch(() => {});
}
