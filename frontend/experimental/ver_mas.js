// S255 (aprobado por Nicolás el 2026-12-31). Lo que la réplica de MIROVA dejó de marcar al rehacer enero a agosto de 2026.
// POR QUÉ: son puntos apenas más tibios que su entorno, calor fumarólico débil o variación del fondo; no hay cómo separarlos. La vista
// principal replica a MIROVA y no los publica, así que se muestran sólo aquí. Lista fija (experiments/_s255_ver_mas/extraer.py):
// no se actualiza, no suma a ninguna cifra y ninguna otra página la lee. Prueba: tests/test_lab_ver_mas_s255.py
"use strict";
(function () {
  // De norte a sur y con el nombre del tablero (volcanes.js; la prueba exige que coincidan).
  const VOLCANES = [["Isluga", "Isluga"], ["Lascar", "Láscar"], ["Lastarria", "Lastarria"], ["Tupungatito", "Tupungatito"],
    ["PlanchonPeteroa", "Planchón-Peteroa"], ["NevadosDeChillan", "Nevados de Chillán"], ["Copahue", "Copahue"], ["Llaima", "Llaima"],
    ["Villarrica", "Villarrica"], ["PuyehueCordonCaulle", "Puyehue-Cordón Caulle"], ["Chaiten", "Chaitén"]];
  const NOMBRE = Object.fromEntries(VOLCANES), MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago"];
  const INICIO = Date.UTC(2026, 0, 1), LARGO = Date.UTC(2026, 8, 1) - INICIO, JUNTOS = 10 * 864e5;
  const ms = (p) => Date.parse(p.utc.replace(" ", "T") + ":00Z");
  const pct = (t) => (100 * (t - INICIO) / LARGO).toFixed(2);
  const num = (x, d) => x.toFixed(d).replace(".", ",");
  const sensor = (s) => s.startsWith("MODIS") ? "MODIS" : s.endsWith("_750") ? "VIIRS 750 m" : "VIIRS 375 m";
  const CHILE = new Intl.DateTimeFormat("es-CL", { timeZone: "America/Santiago", day: "numeric", month: "long", hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
  function cuando(p) {
    const x = Object.fromEntries(CHILE.formatToParts(ms(p)).map((q) => [q.type, q.value]));
    return `${+x.day} de ${x.month}, ${x.hour}:${x.minute}`;
  }
  const texto = (p) => `${NOMBRE[p.volcan]}, ${cuando(p)} · ${num(p.mw, 2)} MW · a ${num(p.km, 1)} km del cráter · ${sensor(p.sensor)}`;

  function dibujo(puntos) {
    const meses = MESES.map((m, i) => `<i style="left:${pct(Date.UTC(2026, i, 1))}%">${m}</i>`).join("");
    const filas = VOLCANES.map(([v, nombre]) => {
      const p = puntos.filter((x) => x.volcan === v).sort((a, b) => ms(a) - ms(b)), fin = [];
      const marcas = p.map((x) => {   // los que caen casi en la misma fecha van en renglones distintos, para que no se tapen
        let r = fin.findIndex((t) => ms(x) - t > JUNTOS);
        if (r < 0) r = fin.length;
        fin[r] = ms(x);
        return `<b class="pt ${x.crater ? "crater" : "lejos"}" style="left:${pct(ms(x))}%;top:${r * 13 + 4}px" title="${texto(x)}"></b>`;
      }).join("");
      return `<div class="fila"><span>${nombre}</span><div class="pista" style="height:${Math.max(1, fin.length) * 13 + 8}px">${marcas}</div><span class="n">${p.length}</span></div>`;
    }).join("");
    return `<div class="fila meses" aria-hidden="true"><span></span><div class="pista">${meses}</div><span></span></div>${filas}`;
  }
  function tabla(puntos) {
    const orden = VOLCANES.flatMap(([v]) => puntos.filter((x) => x.volcan === v).sort((a, b) => ms(a) - ms(b)));
    return `<table><tr><th>Volcán</th><th>Hora de Chile</th><th>MW</th><th>km al cráter</th><th>Zona</th><th>Sensor</th></tr>` + orden.map((p) =>
      `<tr><td>${NOMBRE[p.volcan]}</td><td>${cuando(p)}</td><td>${num(p.mw, 2)}</td><td>${num(p.km, 1)}</td><td>${p.crater ? "cráter" : "más lejos"}</td><td>${sensor(p.sensor)}</td></tr>`).join("") + "</table>";
  }
  async function pintar() {
    const e = document.getElementById("ver-mas");
    try {
      const r = await fetch("ver_mas.json", { cache: "no-cache" });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const { puntos } = await r.json();
      if (!puntos.length) throw new Error("vacía");
      e.innerHTML = `<p class="clave"><b class="pt crater"></b> en la zona del cráter <b class="pt lejos"></b> más lejos</p>${dibujo(puntos)}
        <p class="dato" id="ver-mas-detalle">Pasa el cursor o toca un punto para ver su fecha y su potencia.</p>
        <details><summary>Ver la lista completa</summary><p class="dato">La zona del cráter se mide desde el centro de la grilla de MIROVA. Por eso dos puntos de Planchón-Peteroa, a menos de 2 km del cráter, figuran más lejos.</p><div class="lista">${tabla(puntos)}</div></details>`;
      const mostrar = (ev) => { if (ev.target.matches(".pista .pt")) document.getElementById("ver-mas-detalle").textContent = ev.target.title; };
      e.addEventListener("mouseover", mostrar); e.addEventListener("click", mostrar);
    } catch (_) {
      e.textContent = "No se pudo leer esta lista. Eso no dice nada sobre los volcanes.";
    }
  }
  if (typeof module !== "undefined") module.exports = { VOLCANES, texto, dibujo, tabla, pintar };
  else pintar();
})();
