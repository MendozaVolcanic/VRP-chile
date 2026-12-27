// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia
// ningún valor publicado: sólo deja bajar como CSV lo que una tabla ya muestra en pantalla.
//
// POR QUÉ (tarea del 2026-11-29, S205: una opción de descarga a la vista). Las únicas descargas eran dos
// botones «Exportar CSV» al pie de «Últimas pasadas», debajo de una tabla de cientos de filas, con 32 columnas técnicas
// del pipeline (muchas vacías en la vía «código MIROVA»). Quien revisa anomalías quiere la tabla tal como la lee: las
// mismas columnas, los mismos valores y el mismo orden. Este módulo agrega, junto al título de cada tabla:
//   - «CSV de esta tabla»: las celdas visibles, texto por texto (lo que se ve es lo que se baja);
//   - en «Últimas pasadas», además, «CSV completo» (el botón técnico que ya existía, sin cambios) y «JSON» (el archivo
//     de datos del volcán que lee la página).
// Separador coma y punto decimal, como el resto de las salidas del proyecto; con marca BOM para que Excel lea las
// tildes. Un Excel en configuración regional chilena (separador «;») debe abrirlo con Datos > Desde texto/CSV: así lo
// lee con coma y punto, en vez de confundir el punto decimal con el de miles (ese error sería silencioso).

(function (raiz) {
  "use strict";

  // Texto de una celda en una sola línea: los saltos internos (una marca debajo del valor) pasan a « | ».
  function textoCelda(t) {
    return String(t == null ? "" : t)
      .split(/\r?\n/).map(s => s.replace(/\s+/g, " ").trim()).filter(Boolean).join(" | ");
  }

  // Un valor CSV: entre comillas si lleva coma, comillas o salto (RFC 4180, comillas internas dobladas).
  // S242: la página escribe 0,31 y el CSV sigue con 0.31, como siempre: una planilla o un script que ya lo lee no se rompe.
  // Sólo la celda que es un número (con el * del tope, si lo lleva); un texto con una coma no se toca.
  function numeroCsv(s) { return /^-?\d+,\d+(\s*\*)?$/.test(s) ? s.replace(",", ".") : s; }

  function campoCsv(v) {
    const s = String(v == null ? "" : v);
    return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  }

  function filasACsv(filas) {
    return filas.map(f => f.map(campoCsv).join(",")).join("\r\n") + "\r\n";
  }

  // Nombre de archivo sin tildes ni espacios: VRP_<volcan>_<tabla>_<AAAA-MM-DD>.csv
  function nombreArchivo(partes, hoy) {
    const limpio = partes.filter(Boolean).map(p => String(p).normalize("NFD").replace(/[̀-ͯ]/g, "")
      .replace(/[^A-Za-z0-9-]+/g, "_").replace(/^_+|_+$/g, ""));
    return ["VRP"].concat(limpio, [hoy]).join("_") + ".csv";
  }

  // ── Desde aquí, sólo navegador ──────────────────────────────────────────────────────────────────────────────────
  function filasDeTabla(tabla) {
    const filas = [];
    for (const tr of tabla.querySelectorAll("tr")) {
      if (tr.offsetParent === null && tr.getClientRects().length === 0) continue;   // fila oculta: no se ve, no se baja
      const celdas = [...tr.children].filter(c => c.tagName === "TH" || c.tagName === "TD");
      if (!celdas.length) continue;
      const fila = [];
      for (const c of celdas) {
        fila.push(numeroCsv(textoCelda(c.innerText)));
        for (let k = 1; k < (c.colSpan || 1); k++) fila.push("");   // una celda que ocupa varias columnas no corre las demás
      }
      filas.push(fila);
    }
    return filas;
  }

  function bajar(texto, nombre) {
    const blob = new Blob(["﻿" + texto], { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = nombre;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }

  function hoyUtc() { return new Date().toISOString().slice(0, 10); }

  function boton(texto, titulo, alClic) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "scale-btn descarga-btn";
    b.textContent = texto;
    b.title = titulo;
    b.style.marginLeft = "6px";
    b.addEventListener("click", alClic);
    return b;
  }

  function volcanActual() {
    try { return typeof currentVolcano !== "undefined" ? currentVolcano : null; } catch (e) { return null; }
  }

  // URL del JSON que la página lee para el volcán (la sombra diaria de los 34 vive en el repo, no en Pages).
  function urlJsonVolcan(v) {
    try {
      if (v.fuente === "sombra_34" && typeof SOMBRA_34_BASE !== "undefined") return SOMBRA_34_BASE + v.name + ".json";
      return (typeof BASE_PATH !== "undefined" ? BASE_PATH : "../") + "data/mirova_equivalent/" + v.name + ".json";
    } catch (e) { return null; }
  }

  function grupo() {
    const s = document.createElement("span");
    s.className = "descargas";
    s.style.marginLeft = "auto";
    s.style.whiteSpace = "nowrap";
    return s;
  }

  // «Detecciones pasada por pasada»
  function armarNrt() {
    const cont = document.querySelector(".nrt-table-container");
    if (!cont || cont.querySelector(".descargas")) return;
    const h3 = cont.querySelector("h3"), tabla = cont.querySelector("table.nrt-table");
    if (!h3 || !tabla) return;
    const g = grupo();
    g.appendChild(boton("⭳ CSV", "Bajar esta tabla tal como se ve (mismas columnas y valores)", () =>
      bajar(filasACsv(filasDeTabla(tabla)), nombreArchivo(["detecciones_NRT"], hoyUtc()))));
    h3.style.display = "flex";
    h3.style.alignItems = "center";
    h3.appendChild(g);
  }

  // «Últimas pasadas» del volcán abierto
  function armarPasadas() {
    for (const hdr of document.querySelectorAll(".pasadas-hdr")) {
      if (hdr.querySelector(".descargas")) continue;
      const panel = hdr.parentElement;
      const tabla = panel && panel.querySelector("table.events-table");
      if (!tabla) continue;
      const v = volcanActual();
      const g = grupo();
      // La tabla abre con las 20 pasadas más nuevas y «Mostrar 20 más» agrega de a 20 (frontend/tabla_pasadas.js, S205):
      // este botón baja las filas que estén a la vista en el momento del clic, porque lee la tabla, no los datos.
      g.appendChild(boton("⭳ CSV de lo que se ve", "Las filas que se ven en esta tabla (20 al abrir; «Mostrar 20 más» agrega), con sus mismas columnas y valores", () =>
        bajar(filasACsv(filasDeTabla(tabla)), nombreArchivo([v && v.name, "pasadas"], hoyUtc()))));
      const tecnico = [...panel.querySelectorAll(".action-row button")].find(b => /Exportar CSV \(per/.test(b.textContent));
      if (tecnico) {
        if (tecnico.style) tecnico.style.display = "none";   // S239: mismo archivo en dos botones; se oculta (no se quita) porque éste le hace clic
        g.appendChild(boton("⭳ CSV del período", "Todas las pasadas del período y sensor elegidos, con todas las columnas del pipeline ",
          () => tecnico.click()));
      }
      const url = v && urlJsonVolcan(v);
      if (url) {
        const a = document.createElement("a");
        a.href = url;
        a.target = "_blank";
        a.rel = "noopener";
        a.className = "scale-btn descarga-btn";
        a.style.marginLeft = "6px";
        a.style.textDecoration = "none";
        a.textContent = "JSON";
        a.title = "Archivo de datos del volcán que lee esta página (toda la serie publicada)";
        g.appendChild(a);
      }
      hdr.appendChild(g);
    }
  }

  // Tablas de comparacion.html (y cualquier tabla marcada con data-descarga="<nombre>")
  function armarMarcadas() {
    for (const tabla of document.querySelectorAll("table[data-descarga]")) {
      const prev = tabla.closest(".vk-scroll") || tabla;
      if (prev.previousElementSibling && prev.previousElementSibling.classList.contains("descargas-fila")) continue;
      if (!tabla.rows.length) continue;
      const fila = document.createElement("div");
      fila.className = "descargas-fila";
      fila.style.cssText = "display:flex;justify-content:flex-end;margin:4px 0;";
      fila.appendChild(boton("⭳ CSV de esta tabla", "Bajar la tabla tal como se ve", () =>
        bajar(filasACsv(filasDeTabla(tabla)), nombreArchivo([tabla.dataset.descarga], hoyUtc()))));
      prev.parentNode.insertBefore(fila, prev);
    }
  }

  function armarTodo() { armarNrt(); armarPasadas(); armarMarcadas(); }

  const api = { textoCelda, numeroCsv, campoCsv, filasACsv, nombreArchivo };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }
  raiz.Descargas = Object.assign(api, { armarTodo, bajar });
  // Las tablas se redibujan al cambiar de volcán, sensor o período: se vuelve a armar cuando el DOM cambia.
  let pendiente = false;
  // setTimeout y no requestAnimationFrame: éste se pausa en una pestaña en segundo plano y la tabla quedaba sin botón.
  const programar = () => { if (pendiente) return; pendiente = true; setTimeout(() => { pendiente = false; armarTodo(); }, 50); };
  // Sin MutationObserver (el arnés de tests/test_tablero_falla_de_carga_r4fef.py) se arma una vez y no se vigila.
  const iniciar = () => {
    armarTodo();
    if (typeof MutationObserver !== "undefined") new MutationObserver(programar).observe(document.body, { childList: true, subtree: true });
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar); else iniciar();
})(typeof window !== "undefined" ? window : this);
