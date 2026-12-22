// FICHA (Resolución CPLT N°372): módulo de presentación de archivo.html (S230). No detecta, no clasifica ni cambia ningún
// valor publicado: filtra las filas de data/archivo/ (scripts/build_archivo_json.py), las agrega por día, semana y mes,
// calcula estadísticas y arma los CSV con el formato del archivo histórico de MIROVA (OSF v2.5).
//
// POR QUÉ ASÍ. Quien ya usa el explorador del archivo de MIROVA tiene que poder comparar sin traducir: las reglas de
// abajo se midieron contra los números de su propio explorador (Láscar, clase 1, 2026-12-20):
//  - Energía acumulada diaria: la fila de cada día suma, de los días anteriores con dato, el máximo diario × 86.400 s
//    (igual a MIROVA en todas las filas probadas). La de la estadística suma todos los días.
//  - Estadísticas: percentiles con interpolación lineal y desvío muestral (n-1): iguales a las de MIROVA.
//  - Media mensual: media de las medias semanales cuyo lunes cae en el mes (307 de 311 meses de MIROVA).
//  - Media semanal: media de las pasadas de la semana, de lunes a domingo. MIROVA da otra cosa en la mayoría de las semanas
//    (coincide en 294 de 1.350) y su regla no está publicada; la nuestra queda escrita aquí y en la página.
//  - Energía acumulada semanal y mensual: la media del período anterior × su duración (7 días; los días del mes).
// Prueba: tests/test_archivo_s230.py

(function (raiz) {
  "use strict";

  const DIA_S = 86400;
  const num = x => (x === "" || x == null ? null : Number(x));

  // filtros: {desde, hasta (YYYY-MM-DD), satelite, resolucion, clase, dia (texto, "" = todos),
  //           zenMin, zenMax, aziMin, aziMax, vrpMin, vrpMax (MW), distMin, distMax (km), latMin, latMax, lonMin, lonMax}
  function filtrar(filas, f) {
    f = f || {};
    const rango = (v, a, b) => (a == null || a === "" || (v != null && v >= Number(a))) && (b == null || b === "" || (v != null && v <= Number(b)));
    const igual = (v, x) => x == null || x === "" || String(v) === String(x);
    return filas.filter(r => {
      const d = String(r.timeUTC).slice(0, 10);
      if (f.desde && d < f.desde) return false;
      if (f.hasta && d > f.hasta) return false;
      if (!igual(r.Satellite, f.satelite) || !igual(r.Resolution, f.resolucion) || !igual(r["class"], f.clase) || !igual(r.Dayflag, f.dia)) return false;
      const vrp = num(r.VRP), dist = num(r.Max_Dist);
      return rango(num(r.SatZen), f.zenMin, f.zenMax) && rango(num(r.SatAzi), f.aziMin, f.aziMax) &&
        rango(vrp == null ? null : vrp / 1e6, f.vrpMin, f.vrpMax) && rango(dist == null ? null : dist / 1000, f.distMin, f.distMax) &&
        rango(num(r.LAT), f.latMin, f.latMax) && rango(num(r.LON), f.lonMin, f.lonMax);
    });
  }

  const ms = d => Date.parse(d + "T00:00:00Z");
  const iso = t => new Date(t).toISOString().slice(0, 10);
  function lunes(d) {
    const t = new Date(ms(d));
    t.setUTCDate(t.getUTCDate() - (t.getUTCDay() + 6) % 7);
    return iso(t.getTime());
  }
  const media = a => a.reduce((x, y) => x + y, 0) / a.length;
  const diasDelMes = d => new Date(Date.UTC(+d.slice(0, 4), +d.slice(5, 7), 0)).getUTCDate();

  // Una fila por fecha, del primer al último día, con las columnas del export «Aggregate» de MIROVA ("" donde no hay).
  function agregar(filas) {
    if (!filas.length) return [];
    const maxDia = {}, semana = {};
    for (const r of filas) {
      const d = String(r.timeUTC).slice(0, 10), v = Number(r.VRP);
      maxDia[d] = Math.max(maxDia[d] ?? -Infinity, v);
      (semana[lunes(d)] = semana[lunes(d)] || []).push(v);
    }
    const medSem = {}, mes = {};
    for (const w of Object.keys(semana)) {
      medSem[w] = media(semana[w]);
      (mes[w.slice(0, 7)] = mes[w.slice(0, 7)] || []).push(medSem[w]);
    }
    const medMes = {};
    for (const m of Object.keys(mes)) medMes[m] = media(mes[m]);
    const dias = Object.keys(maxDia).sort();
    const ini = ms(lunes(dias[0]).slice(0, 7) + "-01");   // el día 1 del mes del primer lunes: si la semana empieza en el mes anterior, su media mensual tiene fila
    const fin = ms(dias[dias.length - 1]);
    const out = [];
    let eDia = null, eSem = null, eMes = null, prevDia = null, prevSem = null, prevMes = null;
    for (let t = ini; t <= fin; t += DIA_S * 1000) {
      const d = iso(t), w = lunes(d) === d ? d : null, m = d.endsWith("-01") ? d.slice(0, 7) : null;
      const fila = { date: d, daily_max_VRP_W: "", weekly_avg_VRP_W: "", monthly_avg_VRP_W: "",
                     cum_energy_daily_J: "", cum_energy_weekly_J: "", cum_energy_monthly_J: "" };
      // energía diaria: empieza en 0 el primer día con dato y suma el día anterior si tuvo dato
      if (eDia === null && maxDia[d] !== undefined) eDia = 0;
      else if (eDia !== null && prevDia !== null) eDia += prevDia * DIA_S;
      if (eDia !== null) fila.cum_energy_daily_J = eDia;
      prevDia = maxDia[d] !== undefined ? maxDia[d] : null;
      if (maxDia[d] !== undefined) fila.daily_max_VRP_W = maxDia[d];
      if (w) {
        if (eSem === null && medSem[w] !== undefined) eSem = 0;
        else if (eSem !== null && prevSem !== null) eSem += prevSem * 7 * DIA_S;
        if (eSem !== null) fila.cum_energy_weekly_J = eSem;
        prevSem = medSem[w] !== undefined ? medSem[w] : null;
        if (medSem[w] !== undefined) fila.weekly_avg_VRP_W = medSem[w];
      }
      if (m) {
        if (eMes === null && medMes[m] !== undefined) eMes = 0;
        else if (eMes !== null && prevMes !== null) eMes += prevMes.v * prevMes.dias * DIA_S;
        if (eMes !== null) fila.cum_energy_monthly_J = eMes;
        prevMes = medMes[m] !== undefined ? { v: medMes[m], dias: diasDelMes(d) } : null;
        if (medMes[m] !== undefined) fila.monthly_avg_VRP_W = medMes[m];
      }
      if (Object.keys(fila).some(k => k !== "date" && fila[k] !== "")) out.push(fila);
    }
    return out;
  }

  function percentil(orden, p) {
    const h = (orden.length - 1) * p, lo = Math.floor(h);
    return orden[lo] + (h - lo) * (orden[Math.min(lo + 1, orden.length - 1)] - orden[lo]);
  }
  const pct = (n, tot) => n + " (" + (tot ? (100 * n / tot).toFixed(2) : "0.00") + "%)";

  // Pares [métrica, valor] con los nombres del export «Statistics» de MIROVA, más NOAA-21.
  function estadisticas(filas) {
    const n = filas.length;
    if (!n) return [["Observations", 0]];
    const mw = filas.map(r => Number(r.VRP) / 1e6), orden = [...mw].sort((a, b) => a - b);
    const m = media(mw);
    const sd = n > 1 ? Math.sqrt(mw.reduce((s, x) => s + (x - m) ** 2, 0) / (n - 1)) : 0;
    const t = filas.map(r => String(r.timeUTC)).sort();
    let iMax = 0;
    mw.forEach((v, i) => { if (v > mw[iMax]) iMax = i; });
    const maxDia = {};
    for (const r of filas) { const d = String(r.timeUTC).slice(0, 10); maxDia[d] = Math.max(maxDia[d] ?? -Infinity, Number(r.VRP)); }
    const cuenta = f => filas.filter(f).length, entre = (a, b) => mw.filter(v => v >= a && v < b).length;
    return [
      ["Observations", n], ["First observation", t[0]], ["Last observation", t[n - 1]],
      ["Minimum (MW)", orden[0]], ["25th percentile (MW)", percentil(orden, 0.25)], ["Median (MW)", percentil(orden, 0.5)],
      ["Mean (MW)", m], ["75th percentile (MW)", percentil(orden, 0.75)], ["Maximum (MW)", orden[n - 1]],
      ["Maximum measured", String(filas[iMax].timeUTC)], ["Std. deviation (MW)", sd],
      ["Low (<10 MW)", pct(entre(-Infinity, 10), n)], ["Medium (10-100 MW)", pct(entre(10, 100), n)],
      ["High (100-1,000 MW)", pct(entre(100, 1000), n)], ["Very high (1-10 GW)", pct(entre(1000, 10000), n)],
      ["Extreme (>=10 GW)", pct(entre(10000, Infinity), n)],
      ["Cumulative energy (J)", Object.values(maxDia).reduce((a, b) => a + b, 0) * DIA_S],
      ["MODIS Terra", cuenta(r => +r.Satellite === 1)], ["MODIS Aqua", cuenta(r => +r.Satellite === 2)],
      ["VIIRS Suomi-NPP", cuenta(r => +r.Satellite === 3)], ["VIIRS NOAA-20", cuenta(r => +r.Satellite === 4)],
      ["VIIRS NOAA-21", cuenta(r => +r.Satellite === 5)],
      ["Night observations", cuenta(r => String(r.Dayflag) === "0")], ["Day observations", cuenta(r => String(r.Dayflag) === "1")],
    ];
  }

  // Campo CSV: los números van tal cual; el texto, entre comillas (como el timeUTC y los nombres del archivo de MIROVA).
  function campo(x) {
    if (x === "" || x == null) return "";
    if (typeof x === "number") return Number.isFinite(x) ? String(x) : "";
    return '"' + String(x).replace(/"/g, '""') + '"';
  }
  const csvCrudo = (columnas, filas) => [columnas.join(","), ...filas.map(f => f.map(campo).join(","))].join("\n") + "\n";
  const csvAgregado = ag => {
    const c = ["date", "daily_max_VRP_W", "weekly_avg_VRP_W", "monthly_avg_VRP_W", "cum_energy_daily_J", "cum_energy_weekly_J", "cum_energy_monthly_J"];
    return [c.join(","), ...ag.map(a => c.map(k => k === "date" ? a[k] : campo(a[k])).join(","))].join("\n") + "\n";
  };
  // est: [[nombreVolcán, pares]], uno o dos volcanes, en columnas como el export de MIROVA
  const csvEstadisticas = est => {
    const lin = [["Metric", ...est.map(e => e[0])].map(campo).join(",")];
    const base = est.reduce((a, e) => (e[1].length > a.length ? e[1] : a), []);   // un volcán sin filas sólo trae Observations
    base.forEach(([k], i) => lin.push([campo(k), ...est.map(e => campo((e[1].find(x => x[0] === k) || [])[1]))].join(",")));
    return lin.join("\n") + "\n";
  };

  const API = { filtrar, agregar, estadisticas, csvCrudo, csvAgregado, csvEstadisticas, lunes };
  if (typeof module !== "undefined" && module.exports) module.exports = API;
  else raiz.ArchivoVrp = API;
})(typeof window !== "undefined" ? window : globalThis);
