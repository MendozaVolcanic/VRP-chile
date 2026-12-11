// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia
// ningún valor publicado: sólo decide cuántas filas de «Últimas pasadas» se ven.
//
// POR QUÉ (decisión de Nicolás, 2026-11-29, S205). La tabla «Últimas pasadas» cortaba en las 20 más nuevas del período
// (renderDetail, `.slice(0, 20)`): con 30 días y tres sensores eso es un día o dos, y para ver una pasada de la semana
// pasada había que achicar el período. Este módulo agrega al pie «Mostrar 20 más», que suma de a 20 hasta completar el
// período. Abrir con 20 sigue siendo lo de siempre: la tabla no se alarga sola. Las filas nuevas las pinta la misma
// función de renderDetail que pinta las primeras (mismo valor, mismas marcas, mismo clic al mapa).
// Cuántas filas se ven se recuerda por volcán, sensor, período y filtro: el sondeo de 5 min redibuja la página y no
// debe devolver al turno a las 20 primeras mientras lee.
// Guard: tests/test_tablero_tabla_pasadas_s205.py

(function (raiz) {
  "use strict";

  const PASO = 20;
  const _mostradas = new Map();   // clave (volcán|sensor|período|filtro) -> filas visibles

  // Cuántas filas mostrar al dibujar la tabla: las recordadas para esa vista o PASO, nunca más que las que hay.
  function cuantas(clave, total) {
    const n = _mostradas.has(clave) ? _mostradas.get(clave) : PASO;
    return Math.max(0, Math.min(n, total));
  }

  // El tramo que agrega un clic: [desde, hasta) sobre la lista ordenada.
  function siguienteTramo(mostradas, total, paso) {
    const p = paso || PASO;
    return [Math.min(mostradas, total), Math.min(mostradas + p, total)];
  }

  // Texto del pie: cuántas se ven y, si faltan, el botón con lo que agrega.
  function textoPie(mostradas, total, paso) {
    const p = paso || PASO;
    const falta = Math.max(0, total - mostradas);
    return {
      resumen: "Se ven " + mostradas + " de " + total + " pasadas del período",
      boton: falta > 0 ? "Mostrar " + Math.min(p, falta) + " más" : null,
    };
  }

  // ── Desde aquí, sólo navegador ──────────────────────────────────────────────────────────────────────────────────
  // Pie de la tabla en `host`. o = { clave, total, mostradas, alPedir(desde, hasta) }: alPedir pinta esas filas.
  function montarPie(host, o) {
    if (!host || !o) return;
    while (host.firstChild) host.removeChild(host.firstChild);
    let mostradas = o.mostradas;
    const resumen = document.createElement("span");
    resumen.className = "tp-resumen";
    const boton = document.createElement("button");
    boton.type = "button";
    boton.className = "scale-btn tp-mas";
    const pintar = () => {
      const t = textoPie(mostradas, o.total);
      resumen.textContent = t.resumen;
      boton.textContent = t.boton || "";
      boton.hidden = !t.boton;
      boton.style.display = t.boton ? "" : "none";
    };
    boton.addEventListener("click", () => {
      const [a, b] = siguienteTramo(mostradas, o.total);
      if (b <= a) return;
      if (typeof o.alPedir === "function") o.alPedir(a, b);
      mostradas = b;
      if (o.clave != null) _mostradas.set(o.clave, mostradas);
      pintar();
    });
    host.append(resumen, boton);
    pintar();
  }

  const api = { PASO, cuantas, siguienteTramo, textoPie };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }
  raiz.TablaPasadas = Object.assign(api, { montarPie });
})(typeof window !== "undefined" ? window : this);
