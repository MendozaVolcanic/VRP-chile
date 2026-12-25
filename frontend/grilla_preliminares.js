// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia
// ningún valor publicado: sólo ordena en pantalla las tarjetas que buildCards ya armó.
//
// POR QUÉ (tarea del 2026-11-29, S205). La grilla mezclaba los 11 volcanes con referencia de MIROVA (NRT de
// 2 h, paridad medida) con los 32 preliminares (sombra diaria, sin MIROVA con qué comparar), y cada tarjeta de los 32
// repetía 4 o 5 líneas de estado iguales («Preliminar · paridad no medida», «sin detección en 48 h», la última pasada,
// «se actualiza 1 vez al día»). El turno vigila primero los 11. Ahora van primero los 11 y los 32 quedan en un bloque
// plegable con el rótulo una sola vez en su título, cerrado salvo que alguno haya tenido anomalía en las últimas 48 h
// (la misma detección que la barra «Últimas detecciones»: nivel nocturno distinto de cero). Dentro, tarjetas compactas: nombre, nivel y
// barras del período; los avisos que dicen algo de una pasada concreta (falla de carga, píxel en la cumbre, de día,
// sobre agua, cráter no medido) siguen a la vista. Lo que se oculta queda en la tarjeta, sólo que no se ve (CSS).
// Guard: tests/test_tablero_grilla_preliminares_s205.py

(function (raiz) {
  "use strict";

  // null = lo decide la regla; true o false = el usuario lo abrió o cerró a mano y eso manda hasta recargar la página.
  let eleccionUsuario = null;

  // ¿Abrir el bloque? «solo34» es pedir ver sólo los 32: se abre siempre. Si no, manda lo que eligió el usuario y,
  // sin elección, se abre si alguno tuvo anomalía en las últimas 48 h o si alguno tiene los datos atrasados.
  // S207 (auditoría de Codex, ronda 7, R7FT-110): con la sombra diaria detenida el bloque quedaba cerrado y nada a la
  // vista decía que los 32 no se estaban vigilando. Un volcán sin pasadas recientes no está tranquilo: no se sabe.
  // Guard: tests/test_tablero_sombra_detenida_r7ft110_s207.py
  function debeAbrir(conAnomalia, orden, eleccion, atrasados) {
    if (orden === "solo34") return true;
    if (eleccion === true || eleccion === false) return eleccion;
    return conAnomalia > 0 || atrasados > 0;
  }

  // «solo11» es pedir no verlos: el bloque entero se esconde.
  function debeOcultar(orden, n) { return orden === "solo11" || !(n > 0); }

  function titulo(n) {
    return "Otros " + n + " volcanes (preliminares, sin referencia de MIROVA)";
  }

  // S239: sin «preliminar, paridad no medida» ni «una vez al día»: lo dicen el título de este bloque y la nota de «Ordenar
  // volcanes», y el porqué va en el globo. El aviso de atraso se queda.
  function detalleTitulo(conAnomalia, atrasados) {
    const anom = conAnomalia > 0
      ? conAnomalia + " con anomalía en las últimas 48 h"
      : "Ninguno con anomalía en las últimas 48 h";
    const atr = atrasados > 0 ? " · " + atrasados + " sin pasadas recientes (la sombra diaria puede estar detenida)" : "";
    return anom + atr;
  }

  // ── Desde aquí, sólo navegador ──────────────────────────────────────────────────────────────────────────────────
  // Marca una tarjeta de los 32 como compacta. `conValor`: tiene detección en 48 h y su número se sigue viendo.
  function compactar(card, conValor) {
    if (!card || !card.classList) return;
    card.classList.add("vc-compacta");
    if (conValor) card.classList.add("vc-con-valor");
  }

  // Título, apertura y visibilidad del bloque. o = { n, conAnomalia, atrasados, orden, ayuda }.
  function ajustar(bloque, o) {
    if (!bloque || !o) return;
    const sum = bloque.querySelector ? bloque.querySelector("summary") : null;
    if (sum) {
      while (sum.firstChild) sum.removeChild(sum.firstChild);
      const t = document.createElement("span");
      t.className = "g34-titulo";
      t.textContent = titulo(o.n);
      const s = document.createElement("small");
      s.className = "g34-detalle" + (o.atrasados > 0 ? " g34-atraso" : "");
      s.textContent = detalleTitulo(o.conAnomalia, o.atrasados);
      if (o.ayuda) s.title = o.ayuda;
      sum.append(t, s);
    }
    bloque.hidden = debeOcultar(o.orden, o.n);
    const abrir = debeAbrir(o.conAnomalia, o.orden, eleccionUsuario, o.atrasados);
    if (bloque.open !== abrir) { bloque._abriendo = abrir; bloque.open = abrir; }
    if (!bloque._oyente && bloque.addEventListener) {
      bloque._oyente = true;
      // El evento «toggle» llega también cuando lo abre el código: sólo cuenta como elección si no es lo que pidió.
      bloque.addEventListener("toggle", () => {
        if (bloque._abriendo === bloque.open) { bloque._abriendo = undefined; return; }
        bloque._abriendo = undefined;
        eleccionUsuario = bloque.open;
      });
    }
  }

  const api = { debeAbrir, debeOcultar, titulo, detalleTitulo };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }
  raiz.GrillaPreliminares = Object.assign(api, { compactar, ajustar });
})(typeof window !== "undefined" ? window : this);
