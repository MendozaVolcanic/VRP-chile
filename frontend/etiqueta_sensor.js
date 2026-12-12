// etiqueta_sensor.js (S220). Nombre claro de un sensor para lo que se muestra: instrumento, satélite y resolución.
// Sólo display: las claves internas y las de los JSON no cambian.
//
// POR QUÉ. El tablero mostraba la clave cruda del record («VIIRS_NOAA20: 0.024 MW» en el tooltip del gráfico de una
// pasada) y quien la lee no sabe si es VIIRS de 375 m (bandas I, la I4 en el infrarrojo medio) o de 750 m (bandas M,
// la M13): son dos detectores distintos, con su propio umbral de detección y su propio píxel, y el mismo foco da cifras
// distintas en cada uno. La convención del repo (regla A48, la misma que familiaSensor de cambio_detector.js):
// VIIRS_SNPP, VIIRS_NOAA20 y VIIRS_NOAA21 son 375 m; VIIRS_*_750, 750 m; MODIS_TERRA y MODIS_AQUA, 1 km (el tamaño
// nominal del píxel en el nadir de las bandas térmicas que usa la vía). Los nombres de satélite son los de
// cobertura.js y kmz_pixeles.js («Suomi NPP», «NOAA-20», «NOAA-21», «Terra», «Aqua»).
//
// También traduce las claves de MIROVA (data/mirova/*.json: «MODIS», «VIIRS375» y «VIIRS», que en MIROVA es el VIIRS
// de 750 m, nombre histórico; ver sensorGroupMirova en index.html) y las de familia del tablero y del índice de
// imágenes de MIROVA («VIIRS375», «VIIRS750»). Esas no dicen el satélite, así que el nombre sale sin él.
// Una clave que no se reconoce se devuelve tal cual: mejor la clave cruda que un nombre inventado.
(function (raiz) {
  "use strict";

  const SATELITE = { TERRA: "Terra", AQUA: "Aqua", SNPP: "Suomi NPP", NOAA20: "NOAA-20", NOAA21: "NOAA-21" };
  const SIN_SATELITE = {
    MODIS: { instrumento: "MODIS", satelite: null, resolucion: "1 km" },
    VIIRS375: { instrumento: "VIIRS", satelite: null, resolucion: "375 m" },
    VIIRS750: { instrumento: "VIIRS", satelite: null, resolucion: "750 m" },
    VIIRS: { instrumento: "VIIRS", satelite: null, resolucion: "750 m" },   // clave de MIROVA para el VIIRS de 750 m
  };

  // {instrumento, satelite, resolucion} de una clave, o null si no se reconoce.
  function partes(clave) {
    const s = String(clave == null ? "" : clave).trim();
    if (Object.prototype.hasOwnProperty.call(SIN_SATELITE, s)) return Object.assign({}, SIN_SATELITE[s]);
    let m = /^MODIS_(TERRA|AQUA)$/.exec(s);
    if (m) return { instrumento: "MODIS", satelite: SATELITE[m[1]], resolucion: "1 km" };
    m = /^VIIRS_(SNPP|NOAA20|NOAA21)(_750)?$/.exec(s);
    if (m) return { instrumento: "VIIRS", satelite: SATELITE[m[1]], resolucion: m[2] ? "750 m" : "375 m" };
    return null;
  }

  // «VIIRS NOAA-20 375 m», «VIIRS NOAA-20 750 m», «MODIS Aqua 1 km»; «VIIRS 750 m» para una clave sin satélite;
  // la clave tal cual si no se reconoce; "" si no hay clave.
  function nombre(clave) {
    const p = partes(clave);
    if (!p) return String(clave == null ? "" : clave);
    return p.instrumento + (p.satelite ? " " + p.satelite : "") + " " + p.resolucion;
  }

  const api = { partes, nombre };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.EtiquetaSensor = api;
})(typeof window !== "undefined" ? window : this);
