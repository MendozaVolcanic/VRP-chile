// azufral.js (S220, rótulo aprobado por Nicolás el 2026-12-11). Aviso de sólo display «la potencia puede incluir el
// campo geotermal El Azufral» en las pasadas de Puyehue-Cordón Caulle.
//
// POR QUÉ. En Cordón Caulle la potencia publicada es la suma de TODOS los píxeles alertados de la pasada (regla A10,
// D32 y D36 de docs/MIROVA_DIVERGENCES.md, igual que MIROVA), no la del cúmulo del cráter. El campo geotermal El
// Azufral, a unos 3 km al suroeste del cráter 2011 y dentro del radio de la cumbre (20 km), deja píxeles alertados en
// algunas pasadas de producción: esas noches la potencia publicada mezcla el calor del cráter con el de un campo
// geotermal. El geólogo de turno tiene que saberlo antes de leer un alza como actividad del cráter. El aviso no mueve
// nada: ni la detección, ni la potencia, ni el nivel, ni la clase, ni la posición. Sólo avisa.
//
// POSICIÓN. Dorsch, K. (2003), tesis doctoral LMU München, doi 10.5282/edoc.1828, Anexo 2 p. 138: UTM 18 S
// E 739800, N 5508200, sobre cartas IGM en PSAD56 (p. 10). Convertida de EPSG:24878 a WGS84 con pyproj:
// -40,5456, -72,1710. Que las muestras de la tesis estén en PSAD56 es una inferencia; la respalda Las Sopas, cuyo
// punto aportado por SERNAGEOMIN el 2026-12-11 queda a 40 m del de Dorsch leído como PSAD56 y a 411 m leído como WGS84
// (estudio S220 de calor persistente, §3.1 bis).
//
// RADIO. Un píxel de la grilla puede contener calor de El Azufral si su celda alcanza el punto, contando la
// incertidumbre de la coordenada. La celda más lejana que lo contiene tiene su centro a media diagonal: 0,265 km en
// VIIRS 375 (celda de 375 m), 0,53 km en VIIRS 750 y 0,71 km en MODIS (1 km). La incertidumbre de la coordenada suma
// unos 0,11 km: la tesis la da redondeada a 100 m (hasta 0,07 km) y el datum PSAD56 calza a 0,04 km en Las Sopas.
// Sumas: 0,375 km en VIIRS 375, 0,64 km en VIIRS 750 y 0,82 km en MODIS. Radios, siempre iguales o mayores que la suma:
// 0,4 km en VIIRS 375 y 0,8 km en VIIRS 750 (los del estudio S220) y 0,85 km en MODIS (el estudio usó 0,8 km, menos
// que la suma; con los datos publicados al 2026-12-12 ningún píxel MODIS alertado cae a 1,2 km o menos del campo, así
// que el cambio no mueve ningún aviso). El radio
// no crece con la oblicuidad de la mirada ni cuenta el error de geolocalización del sensor (SIN DATO aquí), y el área
// del campo no está publicada: el aviso dice «puede incluir», no «incluye». Ojo con el borde: la celda de VIIRS 375
// al este del punto (-40,5462, -72,1661) tiene su centro a 0,42 km y queda fuera; es un foco persistente que el
// estudio no atribuyó a El Azufral ni a otra fuente.
//
// QUÉ RECORDS. Sólo los de la vía «código MIROVA» (via_codigo_mirova true): su lista de píxeles trae todos los
// alertados y su potencia es la suma de todos ellos (D32). Los de otra vía pueden traer la lista recortada (A46) y
// publicar otra magnitud: no se marcan.
//
// UN SOLO LUGAR para las tres vistas (A102), como cumbre.js y agua.js. Prueba: tests/test_tablero_azufral_s220.py
(function (raiz) {
  "use strict";

  const COLOR = "#80cbc4";
  const SIMBOLO = "♨";   // ♨, aguas termales
  const CAMPO = {
    nombre: "El Azufral",
    lat: -40.5456, lon: -72.1710,
    fuente: "Dorsch (2003), tesis LMU München, doi 10.5282/edoc.1828, Anexo 2 p. 138 (PSAD56 convertido a WGS84)",
  };
  // Volcanes con un campo geotermal rotulado (nombre interno de volcanoes.yaml).
  const CAMPOS = { PuyehueCordonCaulle: CAMPO };
  const RADIO_KM = { V375: 0.4, V750: 0.8, MODIS: 0.85 };

  function grupoSensor(s) {
    s = String(s || "");
    if (s.indexOf("MODIS") === 0) return "MODIS";
    if (s.indexOf("VIIRS") === 0) return /_750$/.test(s) ? "V750" : "V375";
    return null;
  }

  function distKm(lat1, lon1, lat2, lon2) {
    const R = 6371.0, rad = Math.PI / 180;
    const dLat = (lat2 - lat1) * rad, dLon = (lon2 - lon1) * rad;
    const h = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin(dLon / 2) ** 2;
    return 2 * R * Math.asin(Math.sqrt(h));
  }

  function fmtKm(x) { return x.toFixed(1).replace(".", ","); }
  // Radio tal cual (0,4; 0,85), sin redondear a un decimal.
  function fmtRadio(x) { return String(x).replace(".", ","); }

  // {campo, n, total, dMinKm, radioKm} si la pasada tiene alertados a radio o menos del campo del volcán; null si no.
  function azufralEnPasada(r, volcan) {
    const campo = CAMPOS[volcan];
    if (!campo || !r || r.via_codigo_mirova !== true) return null;
    const radio = RADIO_KM[grupoSensor(r.sensor)];
    if (radio == null) return null;
    const px = r.anomaly_pixels || [];
    let n = 0, dMin = Infinity;
    for (const p of px) {
      if (!p || !Number.isFinite(p.lat) || !Number.isFinite(p.lon)) continue;
      const d = distKm(campo.lat, campo.lon, p.lat, p.lon);
      if (d > radio) continue;
      n++;
      if (d < dMin) dMin = d;
    }
    if (!n) return null;
    return { campo: campo.nombre, n, total: px.length, dMinKm: dMin, radioKm: radio };
  }

  // Texto corto: «la potencia puede incluir el campo geotermal El Azufral (1 de 4 píxeles, a 0,1 km)».
  function textoAzufral(m) {
    if (!m) return "";
    return "la potencia puede incluir el campo geotermal " + m.campo + " (" + m.n + " de " + m.total +
      (m.total === 1 ? " píxel" : " píxeles") + ", a " + fmtKm(m.dMinKm) + " km)";
  }

  // Explicación para el operador (title).
  function tituloAzufral(m) {
    if (!m) return "";
    return (m.n === 1 ? "1 de los " + m.total + " píxeles alertados de esta pasada cae"
      : m.n + " de los " + m.total + " píxeles alertados de esta pasada caen") +
      " a " + fmtRadio(m.radioKm) + " km o menos del campo geotermal " + m.campo + " (el más cercano a " + fmtKm(m.dMinKm) +
      " km), a unos 3 km al suroeste del cráter 2011. La potencia publicada es la suma de todos los alertados, como en " +
      "MIROVA, así que en esta pasada puede sumar calor geotermal además del calor del cráter. El aviso no cambia la " +
      "detección, la potencia ni el nivel: sólo avisa. Posición del campo: " + CAMPO.fuente + ".";
  }

  // Nota general para la ficha del volcán; null si el volcán no tiene campo rotulado.
  function notaFicha(volcan) {
    const campo = CAMPOS[volcan];
    if (!campo) return null;
    return {
      texto: SIMBOLO + " La potencia publicada suma todos los píxeles alertados. A veces incluye el campo geotermal " +
        campo.nombre + ", a unos 3 km al suroeste del cráter 2011: esas pasadas llevan el aviso " + SIMBOLO + ".",
      title: "Como en MIROVA, la potencia de cada pasada es la suma de todos los píxeles alertados, no sólo los del " +
        "cráter. " + campo.nombre + " cae dentro del radio de la cumbre (20 km), así que su calor puede entrar en la " +
        "potencia publicada. La pasada con algún píxel alertado a " + fmtRadio(RADIO_KM.V375) + " km o menos del campo " +
        "(VIIRS 375 m), a " + fmtRadio(RADIO_KM.V750) + " km o menos (VIIRS 750 m) o a " + fmtRadio(RADIO_KM.MODIS) +
        " km o menos (MODIS) lleva el aviso en el gráfico, " +
        "la tabla y el mapa. Sólo avisa: no cambia la detección ni el valor. Posición: " + campo.fuente + ".",
    };
  }

  // Elemento listo para la tabla, el popup o la tarjeta (o null). `doc` es el document de la página.
  function marca(r, volcan, doc, etiqueta) {
    const m = azufralEnPasada(r, volcan);
    if (!m || !doc) return null;
    const host = doc.createElement(etiqueta || "div");
    host.textContent = SIMBOLO + " " + textoAzufral(m);
    host.title = tituloAzufral(m);
    host.style.color = COLOR;
    host.style.fontSize = "0.7rem";
    host.style.fontWeight = "500";
    host.style.whiteSpace = "normal";
    return host;
  }

  // Cuántas pasadas de la lista llevan el aviso.
  function contar(records, volcan) {
    let k = 0;
    for (const r of records || []) if (azufralEnPasada(r, volcan)) k++;
    return k;
  }

  const api = { COLOR, SIMBOLO, CAMPO, CAMPOS, RADIO_KM, grupoSensor, distKm, azufralEnPasada, textoAzufral,
                tituloAzufral, notaFicha, marca, contar };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.AzufralTablero = api;
})(typeof window !== "undefined" ? window : this);
