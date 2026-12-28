// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia
// ningún valor publicado: junta en un archivo CSV las pasadas que el tablero ya publica, volcán por volcán.
//
// POR QUÉ (aprobado por Nicolás el 2026-12-15, S228). El tablero sólo dejaba bajar un volcán a la vez; comparar volcanes
// en una planilla obligaba a repetir la descarga 53 veces y a pegar los archivos.
// CÓMO, y por qué así. Son unos 630 MB de JSON abiertos (35 MB comprimidos, medido el 2026-12-15; 44 MB el 2026-12-27, con la historia de los 42 preliminares): cargarlos juntos
// agota la memoria de la pestaña. Se lee UN volcán, se convierte en texto por bloques cortos que le devuelven el control al
// navegador, el texto pasa a un Blob (que el navegador puede guardar fuera de la memoria de la página) y los records se
// sueltan antes de leer el siguiente. Hacerlo en el navegador y no en un workflow evita una segunda copia, en Python, de
// la regla que decide qué publica el tablero: las filas las arma index.html con sus propias funciones.
// Un volcán que no se pudo leer NO se salta en silencio: se nombra en pantalla y el archivo se llama INCOMPLETO.
// Guard: tests/test_descarga_todo_s228.py

(function (raiz) {
  "use strict";

  const BLOQUE_MS = 30;   // trabajo seguido antes de soltar el hilo: bajo los 50 ms en que un clic empieza a sentirse lento

  // o = { volcanes, columnas, leer(v) -> Promise {records, faltas: [texto]}, fila(v, r) -> [valores], campo(x) -> texto CSV,
  //       alAvance({hechos, total, filas, bytes, volcan}), cancelado() -> bool, pausa() -> Promise, ahora() -> ms }
  // Devuelve { partes: [Blob], filas, bytes, faltas: [{volcan, falta}], cancelado }.
  async function armar(o) {
    const campo = o.campo || (x => String(x)), ahora = o.ahora || (() => Date.now());
    const pausa = o.pausa || (() => new Promise(r => setTimeout(r, 0)));
    const linea = vals => vals.map(campo).join(",") + "\r\n";
    const cabecera = new Blob(["\uFEFF" + linea(o.columnas)]);   // BOM: para que Excel lea las tildes
    const out = { partes: [cabecera], filas: 0, bytes: cabecera.size, faltas: [], cancelado: false };
    for (let i = 0; i < o.volcanes.length; i++) {
      const v = o.volcanes[i];
      if (o.cancelado && o.cancelado()) { out.cancelado = true; return out; }
      if (o.alAvance) o.alAvance({ hechos: i, total: o.volcanes.length, filas: out.filas, bytes: out.bytes, volcan: v });
      let serie;
      try { serie = await o.leer(v); } catch (e) { serie = { records: [], faltas: [String(e && e.message || e)] }; }
      for (const f of serie.faltas || []) out.faltas.push({ volcan: v, falta: f });
      if (o.cancelado && o.cancelado()) { out.cancelado = true; return out; }   // también si se canceló leyendo el último
      const trozos = [];
      let t0 = ahora();
      for (const r of serie.records || []) {
        trozos.push(linea(o.fila(v, r)));
        if (ahora() - t0 >= BLOQUE_MS) {
          await pausa();
          if (o.cancelado && o.cancelado()) { out.cancelado = true; return out; }
          t0 = ahora();
        }
      }
      if (trozos.length) {
        const b = new Blob(trozos);
        out.partes.push(b); out.bytes += b.size; out.filas += trozos.length;
      }
    }
    if (o.alAvance) o.alAvance({ hechos: o.volcanes.length, total: o.volcanes.length, filas: out.filas, bytes: out.bytes, volcan: null });
    return out;
  }

  const miles = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const enMB = b => (b / 1e6).toFixed(b < 1e7 ? 1 : 0).replace(".", ",") + " MB";
  function textoAvance(a) {
    return a.hechos + " de " + a.total + " volcanes · " + miles(a.filas) + " pasadas · " + enMB(a.bytes) +
      (a.volcan ? " · leyendo " + (a.volcan.display || a.volcan.name) + "…" : "");
  }
  function textoFinal(r) {
    const base = miles(r.filas) + " pasadas, " + enMB(r.bytes) + ".";
    if (!r.faltas.length) return "Listo: " + base;
    return "Archivo INCOMPLETO: " + base + " No se pudo leer: " +
      r.faltas.map(f => (f.volcan.display || f.volcan.name) + " (" + f.falta + ")").join("; ") + ". Vuelve a intentarlo más tarde.";
  }

  // ── Desde aquí, sólo navegador ──────────────────────────────────────────────────────────────────────────────────
  function nodo(tag, cls, texto) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (texto != null) n.textContent = texto;
    return n;
  }

  function montar(o) {
    const barra = document.querySelector(".orden-tarjetas");
    if (!barra || document.getElementById("descarga-todo")) return;
    const nPrel = o.volcanes.filter(o.esPreliminar).length;
    const caja = nodo("details", "descarga-todo");
    caja.id = "descarga-todo";
    caja.appendChild(nodo("summary", null, "⭳ Descargar todos los datos (CSV)"));
    caja.appendChild(nodo("p", null, "Un solo archivo con todas las pasadas publicadas en el repositorio: " +
      (o.volcanes.length - nPrel) + " volcanes con referencia de MIROVA y " + nPrel + " preliminares, desde febrero " +
      "de 2025. Baja unos 44 MB y arma un CSV de unos 72 MB (medido " +
      "en diciembre de 2026); toma desde un minuto, según la conexión. Puedes seguir usando el tablero, sin cerrar esta pestaña."));
    caja.appendChild(nodo("p", null, "Cómo distinguir cada fila: «serie» dice referencia_mirova o preliminar; «turno», dia " +
      "(puede incluir reflejo solar) o noche; «publicada», si la anomalía está en el cráter y el tablero la cuenta; " +
      "«vrp_publicado_mw» es la potencia que publica el tablero (0 si la pasada no se publica) y " +
      "«vrp_incluyendo_lejanas_mw» suma la que cae fuera del cráter; las dos van vacías si no se pudo medir. «estado» dice " +
      "por qué una pasada no se publica: fuera (del cráter), no_publicada (artefacto o descartada), nada, sin_datos, reflejo o no_medido. En Nevados de Chillán, " +
      "«final_hotspot_dist_km» y «hotspot_dist_km» miden desde el punto del catálogo, como en el archivo guardado; la " +
      "distancia que muestra el tablero, desde el cráter Nicanor, va en «dist_crater_nicanor_km». Horas en " +
      "UTC, separador coma y punto decimal: en un Excel en español ábrelo con Datos > Desde texto/CSV."));
    const fila = nodo("div", "descarga-todo-fila");
    const bajar = nodo("button", "scale-btn descarga-btn", "Preparar y descargar"), parar = nodo("button", "scale-btn descarga-btn", "Cancelar");
    bajar.type = parar.type = "button";
    parar.hidden = true;
    const barraAvance = nodo("progress");
    barraAvance.hidden = true;
    barraAvance.setAttribute("aria-label", "Avance de la descarga");
    const txt = nodo("span", "descarga-todo-txt");
    txt.setAttribute("role", "status");
    const enlace = nodo("a", "scale-btn descarga-btn", "Guardar de nuevo");
    enlace.hidden = true;
    fila.append(bajar, parar, barraAvance, txt, enlace);
    caja.appendChild(fila);
    barra.insertAdjacentElement("afterend", caja);

    let cancelar = false;
    parar.addEventListener("click", () => { cancelar = true; parar.disabled = true; txt.textContent = "Cancelando…"; });
    bajar.addEventListener("click", async () => {
      cancelar = false; parar.disabled = false;
      bajar.hidden = true; parar.hidden = false; barraAvance.hidden = false; enlace.hidden = true;
      if (enlace.href) { URL.revokeObjectURL(enlace.href); enlace.removeAttribute("href"); }
      barraAvance.max = o.volcanes.length; barraAvance.value = 0;
      try {
        const r = await armar(Object.assign({}, o, { campo: raiz.Descargas.campoCsv, cancelado: () => cancelar,
          alAvance: a => { barraAvance.value = a.hechos; if (!cancelar) txt.textContent = textoAvance(a); } }));
        if (r.cancelado) { txt.textContent = "Descarga cancelada: no se guardó ningún archivo."; return; }
        if (!r.filas) { txt.textContent = "No se pudo leer ningún volcán: revisa la conexión y vuelve a intentarlo."; return; }
        enlace.href = URL.createObjectURL(new Blob(r.partes, { type: "text/csv;charset=utf-8" }));
        enlace.download = raiz.Descargas.nombreArchivo(["todos_los_volcanes", r.faltas.length ? "INCOMPLETO" : null], new Date().toISOString().slice(0, 10));
        enlace.hidden = false;
        enlace.click();
        txt.textContent = textoFinal(r);
      } catch (e) {
        console.error("VRP Chile: falló la descarga de todos los datos", e);
        txt.textContent = "No se pudo armar el archivo (" + (e && e.message || e) + ").";
      } finally {
        bajar.hidden = false; parar.hidden = true; barraAvance.hidden = true;
      }
    });
  }

  const api = { armar, textoAvance, textoFinal };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }
  raiz.DescargaTodo = Object.assign(api, { montar });
})(typeof window !== "undefined" ? window : this);
