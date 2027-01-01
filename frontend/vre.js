// FICHA (Resolución CPLT N°372): módulo de presentación del tablero de VRP Chile. No detecta, no clasifica ni cambia ningún
// valor guardado: calcula la cifra y la curva de «Energía emitida en el período (VRE)» a partir de la potencia ya publicada.
//
// POR QUÉ (S254). La energía radiada es potencia por tiempo, y las pasadas de una misma noche miran el mismo período. Antes
// cada pasada con calor sumaba 6 horas: con ocho pasadas, una sola noche quedaba contada como 48 horas, y la cifra crecía
// con el número de satélites. Ahora cada noche (fecha UTC) vale el promedio de sus pasadas medidas, las sin calor incluidas,
// por 24 horas. La pasada que la vía no midió (motivo_vacio) y no publica potencia no entra: no es un cero.
// Es el paso diario del «método 1» de Coppola et al. 2023 (doi 10.3389/feart.2023.1240107, p. 4), que promedia la semana.
// Límite: las pasadas con nube entran como cero, así que la cifra tiende a quedar corta.
//
// POR QUÉ (S255, auditoría Codex ronda 21). Tres cosas que la cifra callaba:
//  - Si al satélite le faltó el dato sobre el cráter, su 0 no dice que esté frío: tampoco entra. Mismo criterio que el resto del
//    tablero (CraterNoMedido.esNoMedido) y que crater_ciego de pipeline/store.py. Si publicó calor, entra: ese calor se vio.
//  - Una ventana móvil corta noches a medias, pero cada una vale 24 horas: «últimas 24 h» puede sumar dos. Se dice cuando
//    hay más noches que días pedidos.
//  - Con el sensor saturado la potencia no es una medición (crater_no_medido.js): se dice cuántas de esas pasadas suma.
//
// Medición: experiments/_s254_vre/ y experiments/_s255_vre/. Prueba: tests/test_vre_por_noche_s254.py
(function (raiz) {
  "use strict";

  const HORAS = 24, GJ_POR_MWH = 3.6;
  const enNode = typeof module !== "undefined" && module.exports;
  const crater = () => enNode ? require("./crater_no_medido.js") : raiz.CraterNoMedido;

  // valorDe(record) es la potencia publicada en MW. Devuelve una fila por noche, en orden de fecha.
  function porNoche(records, valorDe) {
    const noches = new Map(), C = crater();
    for (const r of records || []) {
      const mw = Math.max(0, valorDe(r) || 0);
      if (!mw && r.diag_codigo_mirova && r.diag_codigo_mirova.motivo_vacio) continue;
      const m = C ? C.craterNoMedido(r) : null;
      if (!mw && m && C.esNoMedido(m)) continue;
      const fecha = String(r.datetime_utc).slice(0, 10);
      const n = noches.get(fecha) || { suma: 0, pasadas: 0, saturadas: 0 };
      n.suma += mw; n.pasadas += 1;
      if (mw && m && m.nSat) n.saturadas += 1;
      noches.set(fecha, n);
    }
    let acumulado = 0;
    return [...noches.keys()].sort().map(fecha => {
      const n = noches.get(fecha), gj = n.suma / n.pasadas * HORAS * GJ_POR_MWH;
      acumulado += gj;
      return { fecha, gj, acumulado, saturadas: n.saturadas };
    });
  }

  // La cifra como se lee en la página. noches: lo que devuelve porNoche; periodo: el de periodo.js ({dias} o {desde, hasta}).
  function texto(noches, periodo) {
    const gj = noches.length ? noches[noches.length - 1].acumulado : 0;
    if (!(gj > 0)) return "sin detecciones";
    const sat = noches.reduce((s, n) => s + n.saturadas, 0), dias = periodo && periodo.dias;
    return gj.toFixed(1).replace(".", ",") + " GJ" +
      (dias && noches.length > dias ? ", suma de " + noches.length + " noches completas" : "") +
      (sat ? ", incluye " + sat + (sat === 1 ? " pasada" : " pasadas") + " con el sensor saturado" : "");
  }

  const api = { porNoche, texto };
  if (enNode) module.exports = api;
  else raiz.Vre = api;
})(typeof window !== "undefined" ? window : this);
