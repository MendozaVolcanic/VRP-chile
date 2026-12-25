// FICHA (Resolución CPLT N°372): módulo de presentación de series.html. No detecta, no clasifica ni cambia ningún valor.
//
// POR QUÉ (S237, aprobado por Nicolás el 2026-12-25). La vista de todas las series de un volcán tiene que mostrar el mismo
// VRP que su tarjeta: si una pasada valiera distinto en dos páginas, el turno no sabría a cuál creerle. Qué parte de una
// pasada se publica (calor en la cumbre, tope de cordura, núcleo de los records antiguos) lo deciden estas funciones, que
// son copia de las de mosaico.html sin sus comentarios, como en las otras vistas (regla S92). El porqué de cada una está allá.
// No se editan aquí: se cambian allá y se copian. tests/test_series_volcan_s237.py exige que el código sea igual.
(function (raiz) {
"use strict";
const CambioDetector = raiz.CambioDetector;   // en node, la prueba lo deja en globalThis
const RADIO_CUMBRE_SOMBRA_KM = 5;
const USE_F5_CORE = true;
const F5_R_CORE_KM = 0.75;
const F5_BT_EXT_K = 295.0;
function derivarClaseSombra(records) {
  for (const r of records || []) {
    if (!r || r.distance_class) continue;
    const pc = r.primary_cluster;
    const d = pc ? pc.centroid_dist_km : null;
    if (d == null) continue;
    r.distance_class = d <= RADIO_CUMBRE_SOMBRA_KM ? "summit" : "far";
    r._clase_derivada = true;
  }
}
function mirovaEqVrp(r, innerKm = 10, includeFar = false) {
  if (!r) return 0;
  if (!r.primary_cluster) {
    const vfb = r.vrp_mw ?? r.vrp_mir_mw ?? 0;
    return vfb > 50000 && r.vrp_exceeds_sanity_cap !== true ? 0 : Math.max(0, vfb);
  }
  if (r.distance_class && r.distance_class !== "summit" && !includeFar) return 0;
  const pc = r.primary_cluster;
  if (!includeFar && pc.centroid_dist_km != null && pc.centroid_dist_km > innerKm) return 0;
  const vmw = pc.vrp_mw ?? 0;
  return vmw > 50000 && r.vrp_exceeds_sanity_cap !== true ? 0 : Math.max(0, vmw);
}
function _havKm(lat1, lon1, lat2, lon2) {
  const R = 6371.0, rad = Math.PI / 180;
  const p1 = lat1 * rad, p2 = lat2 * rad;
  const dp = (lat2 - lat1) * rad, dl = (lon2 - lon1) * rad;
  const a = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(a));
}
function f5CoreMagnitude(r, innerKm) {
  if (r && typeof CambioDetector !== "undefined" && CambioDetector.esViaCodigoMirova(r)) return null;
  if (r && typeof r.f5_core_vrp_mw === "number") return r.f5_core_vrp_mw;
  const pixels = r && r.anomaly_pixels;
  if (!pixels || !pixels.length) return null;
  const pc = r.primary_cluster;
  if (!pc || pc.centroid_lat == null || pc.centroid_lon == null) return null;
  const cand = pixels.filter(p => p.lat != null && p.lon != null && _havKm(p.lat, p.lon, pc.centroid_lat, pc.centroid_lon) <= innerKm);
  if (!cand.length) return null;
  let peak = 0;
  for (let i = 1; i < cand.length; i++)
    if ((cand[i].vrp_mw ?? 0) > (cand[peak].vrp_mw ?? 0)) peak = i;
  const plat = cand[peak].lat, plon = cand[peak].lon;
  if (plat == null || plon == null) return null;
  let sum = 0;
  for (const p of cand) {
    const keep = (p === cand[peak])
      || ((p.lat != null && p.lon != null) && _havKm(p.lat, p.lon, plat, plon) <= F5_R_CORE_KM)
      || ((p.bt_k ?? 0) >= F5_BT_EXT_K);
    if (keep) sum += (p.vrp_mw ?? 0);
  }
  return sum;
}
function mirovaEqVrpCore(r, innerKm) {
  const base = mirovaEqVrp(r, innerKm, false);
  if (base <= 0) return base;
  const s = String((r && r.sensor) || "").toUpperCase();
  if (!(s.startsWith("VIIRS") && !s.endsWith("_750"))) return base;
  const core = f5CoreMagnitude(r, innerKm);
  if (core == null || core <= 0) return base;
  return core > 50000 && r.vrp_exceeds_sanity_cap !== true ? 0 : core;
}
function isCirrusArtifact(r, innerKm = 10) {
  if (!r || r._mirova_confirmed || (typeof CambioDetector !== "undefined" && CambioDetector.esViaCodigoMirova(r))) return false;
  if (r.t_max_k == null || r.t_max_k >= 273.15) return false;
  return mirovaEqVrp(r, innerKm, false) > 10;
}
function isDiffuseFieldArtifact(r, innerKm = 10) {
  if (!r || r._mirova_confirmed || (typeof CambioDetector !== "undefined" && CambioDetector.esViaCodigoMirova(r))) return false;
  const pc = r.primary_cluster;
  if (!pc || r.t_max_k == null || r.t_max_k >= 278.15) return false;
  const npx = pc.n_pixels ?? 0;
  if (npx < 100) return false;
  const eq = mirovaEqVrp(r, innerKm, false);
  return eq >= 50 && (eq / npx) < 1.0;
}
function isThermalArtifact(r, innerKm = 10) {
  return isCirrusArtifact(r, innerKm) || isDiffuseFieldArtifact(r, innerKm);
}
function parseUtcMs(s) {
  if (s == null) return NaN;
  let str = String(s).replace(" ", "T");
  if (!/[zZ]$|[+-]\d\d:?\d\d$/.test(str)) str += "Z";
  return new Date(str).getTime();
}
function eqVrpDisplay(r, innerKm) {
  if (isThermalArtifact(r, innerKm)) return 0;
  return USE_F5_CORE ? mirovaEqVrpCore(r, innerKm) : mirovaEqVrp(r, innerKm, false);
}
const api = { derivarClaseSombra, mirovaEqVrp, eqVrpDisplay, parseUtcMs };
if (typeof module !== "undefined" && module.exports) module.exports = api; else raiz.VrpPublicado = api;
})(typeof window !== "undefined" ? window : globalThis);
