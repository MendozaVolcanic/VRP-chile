// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia
// ningún valor publicado: sólo decide cuál de los gráficos ya dibujados se ve y dónde.
//
// POR QUÉ (pedido de Nicolás, 2026-11-29, S205: «algunos gráficos se ven con mucha información»). La página del
// volcán mostraba la misma serie dos veces: arriba «Evolución, como MIROVA» (mes y año lado a lado, dos párrafos de
// explicación y una leyenda de unos 10 ítems) y debajo el gráfico del período con sus pestañas. El turno lee una cosa
// a la vez. Este módulo deja los dos en UN panel con un selector de ventana: corto (2 meses en «Combinado», 1 mes por
// sensor, como MIROVA), largo (2 años o 1 año) y el período elegido en barras. Por defecto el corto, que es el estilo
// de MIROVA. Las explicaciones quedan plegadas en «¿Cómo leer este gráfico?», y «Ampliar» lleva el panel a pantalla
// completa para mirar una pasada sin lupa.
// CÓMO, y por qué así. Los gráficos los siguen dibujando armarEvolucion, drawChart y drawSecondary de index.html, sin
// cambios: aquí sólo se mueven nodos y se marca `data-ventana` en el panel; lo que no corresponde lo oculta la hoja
// vista_volcan.css. Así un gráfico que se redibuja (llega la historia, cambia el modo log o distancia) cae en el lugar
// correcto sin que este módulo se entere.
// Guard: tests/test_tablero_vista_grafico_s205.py

(function (raiz) {
  "use strict";

  const VENTANAS = ["corto", "largo", "barras"];
  const POR_DEFECTO = "corto";
  const DIA_MS = 86400000;

  function normalizar(v) { return VENTANAS.indexOf(v) >= 0 ? v : POR_DEFECTO; }

  // Texto corto de una ventana fija de la evolución, para el botón del selector.
  function rotuloDias(dias) {
    return ({ 30: "1 mes", 60: "2 meses", 365: "1 año", 730: "2 años" })[dias] || (dias + " días");
  }

  // El período del gráfico de barras, tal como lo da Periodo.rotuloCorto («30 d», «24 h», «todo», un rango).
  function rotuloBarras(rotuloCorto) {
    const s = String(rotuloCorto == null ? "" : rotuloCorto).trim();
    const m = /^(\d+) d$/.exec(s);
    const txt = m ? m[1] + (m[1] === "1" ? " día" : " días") : s === "todo" ? "Todo el período" : s;
    return (txt || "Período") + " (barras)";
  }

  // Las tres opciones del selector. `evol` es lo que devuelve ventanasEvol(sensor) en index.html ([{dias}, {dias}]).
  function opciones(evol, rotuloCorto) {
    const e = evol || [];
    return [
      { clave: "corto", rotulo: rotuloDias(e[0] && e[0].dias), dias: e[0] ? e[0].dias : null },
      { clave: "largo", rotulo: rotuloDias(e[1] && e[1].dias), dias: e[1] ? e[1].dias : null },
      { clave: "barras", rotulo: rotuloBarras(rotuloCorto), dias: null },
    ];
  }

  // Desde cuándo muestra datos la ventana visible (para saber si hace falta la historia de un volcán de los 32).
  // `inicioPeriodoMs` es el comienzo del período elegido; las ventanas fijas cuentan hacia atrás desde ahora.
  function desdeMs(ventana, ops, ahoraMs, inicioPeriodoMs) {
    const o = (ops || []).find(x => x.clave === normalizar(ventana));
    if (!o || o.dias == null) return inicioPeriodoMs;
    return ahoraMs - o.dias * DIA_MS;
  }

  // ── Estado del panel (sobrevive al redibujo de la página: sondeo de 5 min, cambio de sensor o de período) ────────
  let ventana = (() => { try { return normalizar(sessionStorage.getItem("vrp_vista_ventana")); } catch (e) { return POR_DEFECTO; } })();
  let ampliado = false;
  let abiertoLeer = false;

  // ── Desde aquí, sólo navegador ──────────────────────────────────────────────────────────────────────────────────
  function nodo(tag, cls, texto) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (texto != null) n.textContent = texto;
    return n;
  }

  // Chart.js no se entera solo de que su caja cambió de tamaño cuando pasa de oculta a visible o a pantalla completa.
  function redimensionar(caja) {
    const cv = caja && caja.querySelectorAll ? caja.querySelectorAll("canvas") : [];
    const ch = raiz.Chart;
    if (!ch || typeof ch.getChart !== "function") return;
    const hacer = () => { for (const c of cv) { const g = ch.getChart(c); if (g) g.resize(); } };
    if (typeof requestAnimationFrame === "function") requestAnimationFrame(hacer); else hacer();
    if (typeof setTimeout === "function") setTimeout(hacer, 120);   // segunda pasada: en una pestaña en segundo plano rAF se atrasa
  }

  function alTeclado(e) {
    if (e.key === "Escape" && ampliado) {
      const sec = document.querySelector(".vista-grafico.vg-ampliado");
      if (sec) fijarAmpliado(sec, false);
    }
  }

  function fijarAmpliado(sec, si) {
    ampliado = !!si;
    sec.classList.toggle("vg-ampliado", ampliado);
    if (document.body && document.body.classList) document.body.classList.toggle("vg-sin-scroll", ampliado);
    const b = sec.querySelector(".vg-ampliar");
    if (b) {
      b.textContent = ampliado ? "✕ Cerrar" : "⤢ Ampliar";
      b.title = ampliado ? "Volver a la página (también con la tecla Esc)" : "Ver el gráfico a pantalla completa";
    }
    if (ampliado) document.addEventListener("keydown", alTeclado);
    else document.removeEventListener("keydown", alTeclado);
    redimensionar(sec);
  }

  function fijarVentana(sec, v) {
    ventana = normalizar(v);
    try { sessionStorage.setItem("vrp_vista_ventana", ventana); } catch (e) {}
    sec.setAttribute("data-ventana", ventana);
    for (const b of sec.querySelectorAll(".vg-ventana")) b.classList.toggle("active", b.getAttribute("data-clave") === ventana);
    redimensionar(sec);
  }

  // Arma el panel en el lugar de `o.evolHost` dentro de `dp` y mueve ahí la evolución, las pestañas y el gráfico del
  // período. o = { evolHost, tabs, chartsGrid, notaBarras, evol (ventanasEvol), rotuloPeriodo, alCambiar(ventana) }.
  // `alCambiar` avisa a la página (index.html pide ahí la historia de los 32 si la ventana nueva la necesita).
  function montar(dp, o) {
    if (!dp || !o || !o.evolHost) return null;
    const ops = opciones(o.evol, o.rotuloPeriodo);
    const sec = nodo("section", "vista-grafico");
    sec.setAttribute("data-ventana", ventana);
    const cab = nodo("div", "vg-cab");
    cab.appendChild(nodo("h4", "vg-titulo", "Evolución de la potencia radiada (VRP)"));
    const sel = nodo("div", "vg-ventanas");
    sel.setAttribute("role", "group");
    sel.setAttribute("aria-label", "Ventana de tiempo del gráfico");
    for (const op of ops) {
      const b = nodo("button", "chart-tab vg-ventana" + (op.clave === ventana ? " active" : ""), op.rotulo);
      b.type = "button";
      b.setAttribute("data-clave", op.clave);
      b.title = op.clave === "barras"
        ? "Máximo diario del período elegido arriba, con sus pestañas (lineal, log, distancia, energía, MIROVA)"
        : "Una marca por pasada en su hora real, como los gráficos por volcán de MIROVA (no cambia con el período)";
      b.addEventListener("click", () => {
        if (ventana === op.clave) return;
        fijarVentana(sec, op.clave);
        if (typeof o.alCambiar === "function") o.alCambiar(ventana);
      });
      sel.appendChild(b);
    }
    const amp = nodo("button", "scale-btn vg-ampliar", "⤢ Ampliar");
    amp.type = "button";
    amp.title = "Ver el gráfico a pantalla completa";
    amp.addEventListener("click", () => fijarAmpliado(sec, !ampliado));
    cab.append(sel, amp);
    dp.insertBefore(sec, o.evolHost);
    sec.appendChild(cab);
    sec.appendChild(o.evolHost);
    if (o.tabs) sec.appendChild(o.tabs);
    if (o.chartsGrid) sec.appendChild(o.chartsGrid);
    // La leyenda de símbolos del gráfico de barras también es explicación: plegada, como la de la evolución.
    if (o.notaBarras) {
      const leer = nodo("details", "vg-leer vg-leer-barras");
      leer.open = abiertoLeer;
      leer.addEventListener("toggle", () => { abiertoLeer = leer.open; });
      leer.appendChild(nodo("summary", null, "¿Cómo leer este gráfico?"));
      leer.appendChild(o.notaBarras);
      sec.appendChild(leer);
    }
    // Un redibujo de la página con el panel ampliado (el sondeo de 5 min) lo deja ampliado.
    if (ampliado) fijarAmpliado(sec, true);
    return sec;
  }

  const api = { VENTANAS, POR_DEFECTO, normalizar, rotuloDias, rotuloBarras, opciones, desdeMs };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }
  raiz.VistaGrafico = Object.assign(api, { montar, ventana: () => ventana });
})(typeof window !== "undefined" ? window : this);
