// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia
// ningún valor publicado: sólo decide cuál de los gráficos ya dibujados se ve y dónde.
//
// POR QUÉ (tarea del 2026-11-29, S205: gráficos con menos información a la vez). La página del
// volcán mostraba la misma serie dos veces: arriba «Evolución, como MIROVA» (mes y año lado a lado, dos párrafos de
// explicación y una leyenda de unos 10 ítems) y debajo el gráfico del período con sus pestañas. El turno lee una cosa
// a la vez. Este módulo deja los dos en UN panel con un selector de ventana: corto (1 mes), medio (3 meses), largo (1 año)
// y el período elegido en barras (S227; antes 2 meses y 2 años en «Combinado», 1 mes y 1 año por sensor). Por defecto
// el corto. Las explicaciones quedan plegadas en «¿Cómo leer este gráfico?», y «Ampliar» lleva el panel a pantalla
// completa para mirar una pasada sin lupa.
// CÓMO, y por qué así. Los gráficos los siguen dibujando armarEvolucion, drawChart y drawSecondary de index.html, sin
// cambios: aquí sólo se mueven nodos y se marca `data-ventana` en el panel; lo que no corresponde lo oculta la hoja
// vista_volcan.css. Así un gráfico que se redibuja (llega la historia, cambia el modo log o distancia) cae en el lugar
// correcto sin que este módulo se entere.
// Guard: tests/test_tablero_vista_grafico_s205.py

(function (raiz) {
  "use strict";

  const FIJAS = ["corto", "medio", "largo"];
  const VENTANAS = FIJAS.concat("atras", "barras");   // S242: «atras» sólo existe si se bajó un año anterior (historia_atras.js)
  const POR_DEFECTO = "corto";
  const DIA_MS = 86400000;

  function normalizar(v) { return VENTANAS.indexOf(v) >= 0 ? v : POR_DEFECTO; }

  // Texto corto de una ventana fija de la evolución, para el botón del selector.
  function rotuloDias(dias) {
    return ({ 30: "1 mes", 90: "3 meses", 365: "1 año" })[dias] || (dias + " días");
  }

  // El período del gráfico de barras, tal como lo da Periodo.rotuloCorto («30 d», «24 h», «todo», un rango).
  function rotuloBarras(rotuloCorto) {
    const s = String(rotuloCorto == null ? "" : rotuloCorto).trim();
    const m = /^(\d+) d$/.exec(s);
    const txt = m ? m[1] + (m[1] === "1" ? " día" : " días") : s === "todo" ? "Todo el período" : s;
    return (txt || "Período") + " (barras)";
  }

  // Las opciones del selector. `evol` es lo que devuelve ventanasEvol() en index.html ([{dias}, {dias}, {dias}]).
  function opciones(evol, rotuloCorto) {
    const e = evol || [];
    return FIJAS.map((clave, i) => ({ clave, rotulo: rotuloDias(e[i] && e[i].dias), dias: e[i] ? e[i].dias : null }))
      .concat(e[3] ? { clave: "atras", rotulo: e[3].rotulo, dias: e[3].dias } : [])
      .concat({ clave: "barras", rotulo: rotuloBarras(rotuloCorto), dias: null });
  }

  // S242: la ventana de años anteriores no existe en un volcán al que no se le bajó ninguno: ahí se ve el año.
  function vigente(ventana, ops) {
    const v = normalizar(ventana);
    return v === "atras" && !(ops || []).some(o => o.clave === v) ? "largo" : v;
  }

  // Desde cuándo muestra datos la ventana visible (para saber si hace falta la historia de un volcán de los 32).
  // `inicioPeriodoMs` es el comienzo del período elegido; las ventanas fijas cuentan hacia atrás desde ahora.
  function desdeMs(ventana, ops, ahoraMs, inicioPeriodoMs) {
    const o = (ops || []).find(x => x.clave === vigente(ventana, ops));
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

  // S228 (aprobado por Nicolás el 2026-12-15). Botones para apagar un sensor o las pasadas de día. POR QUÉ: la leyenda de
  // Chart.js se podía tocar, pero nada lo decía, y al apagar VIIRS 375 sus soles seguían dibujados porque el sol juntaba a
  // los tres sensores. Los botones valen para las cuatro ventanas y reemplazan en la leyenda a las series que controlan.
  // El estado no vive aquí: es `sensorVisible` de index.html, el mismo de la leyenda de la cabecera.
  function tieneBoton(ds) {
    return !!ds && (ds.claveLeyenda === "diurna" || /^(MODIS|VIIRS (375|750)m)$/.test(ds.label || ""));
  }

  // Qué dice la nota cuando hay algo apagado. POR QUÉ: un sensor apagado también sale de otras partes de la página, y un
  // gráfico con menos marcas no debe leerse como un volcán más tranquilo.
  function textoApagados(filtros) {
    const f = (filtros || []).filter(x => !x.encendido), sens = f.filter(x => x.clave !== "DIA").map(x => x.rotulo);
    const out = [];
    if (sens.length) out.push("Apagado: " + sens.join(", ").replace(/, ([^,]*)$/, " y $1") + ". Tampoco cuenta en la última pasada de abajo, el mapa, la VRE acumulada ni las tarjetas de la " +
      "portada; las cajas de máximo, promedio y detecciones lo siguen contando.");
    if (f.length > sens.length) out.push("Las pasadas de día no se dibujan.");
    return out.join(" ");
  }

  let enfocar = null;   // el botón recién tocado: la página se redibuja entera y el teclado perdería su lugar
  function filaFiltros(filtros, alFiltrar) {
    const fila = nodo("div", "vg-filtros");
    fila.setAttribute("role", "group");
    fila.setAttribute("aria-label", "Series del gráfico");
    fila.appendChild(nodo("span", "vg-filtros-rotulo", "Mostrar:"));
    for (const f of filtros) {
      const b = nodo("button", "vg-filtro" + (f.encendido ? "" : " apagado"));
      b.type = "button";
      b.setAttribute("data-clave", f.clave);
      b.setAttribute("aria-pressed", f.encendido ? "true" : "false");
      b.title = (f.encendido ? "Encendido: clic para ocultar " : "Apagado: clic para mostrar ") +
        (f.clave === "DIA" ? "las pasadas de día de todos los sensores" : "las pasadas de " + f.rotulo + ", de noche y de día");
      const marca = nodo("span", "vg-filtro-color", f.clave === "DIA" ? "☀" : "");
      marca.setAttribute("aria-hidden", "true");
      if (marca.style) marca.style.color = f.color;   // el círculo toma currentColor (vista_volcan.css)
      b.append(marca, nodo("span", "vg-filtro-txt", f.rotulo));
      b.addEventListener("click", () => { enfocar = f.clave; alFiltrar(f.clave); });
      fila.appendChild(b);
      if (enfocar === f.clave) { enfocar = null; if (typeof setTimeout === "function") setTimeout(() => { if (b.focus) b.focus({ preventScroll: true }); }, 0); }
    }
    const nota = textoApagados(filtros);
    if (nota) fila.appendChild(nodo("span", "vg-filtros-nota", nota));
    return fila;
  }

  // Arma el panel en el lugar de `o.evolHost` dentro de `dp` y mueve ahí la evolución, las pestañas y el gráfico del
  // período. o = { evolHost, tabs, chartsGrid, notaBarras, evol (ventanasEvol), rotuloPeriodo, alCambiar(ventana),
  // filtros: [{clave, rotulo, color, encendido}], alFiltrar(clave) }.
  // `alCambiar` avisa a la página (index.html pide ahí la historia de los 32 si la ventana nueva la necesita).
  function montar(dp, o) {
    if (!dp || !o || !o.evolHost) return null;
    const ops = opciones(o.evol, o.rotuloPeriodo);
    const sec = nodo("section", "vista-grafico"), visible = vigente(ventana, ops);
    sec.setAttribute("data-ventana", visible);
    const cab = nodo("div", "vg-cab");
    cab.appendChild(nodo("h4", "vg-titulo", "Evolución de la potencia radiada (VRP)"));
    const sel = nodo("div", "vg-ventanas");
    sel.setAttribute("role", "group");
    sel.setAttribute("aria-label", "Ventana de tiempo del gráfico");
    for (const op of ops) {
      const b = nodo("button", "chart-tab vg-ventana" + (op.clave === visible ? " active" : ""), op.rotulo);
      b.type = "button";
      b.setAttribute("data-clave", op.clave);
      b.title = op.clave === "barras"
        ? "Máximo diario del período elegido arriba, con sus pestañas (lineal, log, distancia, energía)"
        : "Una marca por pasada en su hora real, como los gráficos por volcán de MIROVA (no cambia con el período)";
      b.addEventListener("click", () => {
        if (sec.getAttribute("data-ventana") === op.clave) return;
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
    if (o.filtros && o.filtros.length && typeof o.alFiltrar === "function") sec.appendChild(filaFiltros(o.filtros, o.alFiltrar));   // S228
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

  const api = { VENTANAS, POR_DEFECTO, normalizar, rotuloDias, rotuloBarras, opciones, desdeMs, tieneBoton, textoApagados };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }
  raiz.VistaGrafico = Object.assign(api, { montar, ventana: () => ventana, elegir: v => { ventana = normalizar(v); } });
})(typeof window !== "undefined" ? window : this);
