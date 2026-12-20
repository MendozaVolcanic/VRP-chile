// S230: qué es lo que el tablero publica en cada volcán preliminar, según la auditoría del 2026-12-20 (629 detecciones
// de «Solo cráter» del 2025-02-15 al 2026-12-19, revisadas contra la geometría del barrido, las otras pasadas de la
// noche y Sentinel-2, con verificador limpio; aprobado por Nicolás el 2026-12-20).
// POR QUÉ: el detector es el de MIROVA y no se toca; en los volcanes sin MIROVA no hay contra qué comparar, y un
// geólogo no tiene cómo saber si un punto es una fumarola, un lago tibio o una detección suelta. Sólo display: no
// cambia ningún valor publicado. Se revisa cuando se repita la auditoría. Prueba: tests/test_evaluacion_preliminares_s230.py
(function (raiz) {
  const TEXTOS = {
    volcanico: { corto: "Calor volcánico respaldado", largo: "Fuente fija y débil (unos 0,03 MW) junto a la cumbre, vista durante 22 meses y más clara cuando el satélite pasa encima: así se comporta una fumarola. Lo demás que se publique aquí se mira con la misma cautela que en el resto." },
    agua: { corto: "Lo del cráter es un lago", largo: "Casi todas las detecciones de cráter caen sobre agua (lago): de noche el agua queda más tibia que la roca vecina y el detector la marca. No es calor volcánico." },
    incendio_lejano: { corto: "Lejanas: incendios", largo: "Las detecciones lejanas de verano son incendios forestales (frentes de fuego y humo en Sentinel-2). Las de cráter no tienen respaldo." },
    fuente_dudosa: { corto: "Fuente repetida, sin confirmar", largo: "Hay un punto que se repite, pero se ve igual o más cuando el satélite mira de lado, que es más propio de un artefacto que de un foco. Falta confirmarlo en terreno." },
    aislada: { corto: "Detecciones sueltas", largo: "Lo publicado aquí son detecciones aisladas o de borde de barrido: no se repiten en otra pasada de la noche ni dejan rastro en la imagen de día. No se distinguen del ruido del detector." },
  };
  const CLASE = {
    Irruputuncu: "volcanico", Guallatiri: "volcanico",
    LagunaDelMaule: "agua", CarranLosVenados: "agua",
    NevadoDeLongavi: "incendio_lejano",
    Callaqui: "fuente_dudosa", Ollague: "fuente_dudosa", MochoChoshuenco: "fuente_dudosa",
  };
  function evaluacionDe(v) {
    if (!v || v.fuente !== "sombra_34") return null;
    const clase = CLASE[v.name] || "aislada";
    return Object.assign({ clase }, TEXTOS[clase]);
  }
  // S230 (fase 2): marca «sin réplica» por detección. POR QUÉ: un foco real dura horas y se repite en otra pasada de la
  // misma noche; un artefacto (borde del barrido, ruido) dura una pasada. De las 36 publicadas de 1 MW o más en los
  // preliminares, sólo una se repite. El cálculo lo hace al desplegar scripts/build_marcas_preliminares.py
  // (data/marcas_preliminares.json, clave «volcán|datetime_utc|sensor»: ninguna otra pasada válida de la noche con
  // detección a 2 km o menos, sin contar la otra banda del mismo paso); aquí sólo se lee, para tener un solo criterio.
  // Si el archivo no carga, o la pasada es más nueva que el despliegue, no se marca nada. Sólo display.
  // Prueba: tests/test_preliminares_sin_replica_s230.py
  const TXT_SIN_REPLICA = { corto: "sin réplica", largo: "Ninguna otra pasada de esa noche ve calor a 2 km o menos. Un foco real suele durar horas y repetirse; una detección de una sola pasada puede ser un artefacto." };
  function claveDeteccion(nombre, r) { return nombre + "|" + r.datetime_utc + "|" + r.sensor; }
  function sinReplica(J, v, r) {
    if (!J || !J.detecciones || !v || v.fuente !== "sombra_34" || !r) return false;
    const m = J.detecciones[claveDeteccion(v.name, r)];
    return !!m && m.sin_replica === true;
  }
  let promesa = null;
  function cargarMarcas(url) {   // una sola vez; null si falla (404, red, JSON inválido), sin lanzar
    if (!promesa) {
      promesa = Promise.resolve().then(() => fetch(url, { cache: "no-cache" }))
        .then(res => (res && res.ok ? res.json() : null))
        .then(J => (J && typeof J === "object" && J.detecciones ? J : null))
        .then(J => { api.marcas = J; return J; })
        .catch(() => null);
    }
    return promesa;
  }
  const api = { TEXTOS, CLASE, evaluacionDe, TXT_SIN_REPLICA, claveDeteccion, sinReplica, cargarMarcas, marcas: null };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else raiz.EvaluacionPreliminares = api;
})(typeof window !== "undefined" ? window : this);
