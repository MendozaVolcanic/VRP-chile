// mayor_noche.js (S241, aprobado por Nicolás el 2026-12-26). El número grande de una noche es su mayor detección, y al lado
// va la última. Lo usan la tarjeta, la barra y la línea «Anoche» de index.html y mosaico.html.
//
// POR QUÉ. El calor que ve el satélite cambia de una pasada a otra: el foco se abre o se tapa, y el ángulo de vista
// cambia cuánto se alcanza a ver. La madrugada del 2026-12-26 Nevados de Chillán dio 101,8 MW a las 03:06 y 12,2 a las
// 05:50 (hora de Chile), y la portada decía sólo 12,2, «Moderado». Quien llega al turno necesita saber lo más fuerte que
// pasó esa noche, y también cómo iba al final. En 90 días, en 34 de 419 noches con calor la última quedó en otro nivel que la mayor.
//
// QUÉ NOCHE. La de la última detección (18 a 18 UTC, como anoche.js), no el máximo de 48 h: un valor de anteanoche no
// puede tapar lo de anoche.
//
// LA OTRA BANDA. VIIRS mira con 375 y con 750 m en el mismo instante. Si la otra banda queda en otro nivel y con menos de
// la mitad de la potencia, se dice. No significa siempre lo mismo: el 2026-12-26 el dato original de NASA mostró el
// foco caliente en ocho bandas de 750 m, y las de onda corta respaldan el orden de magnitud de la de 750 (D38). Por eso el texto da el otro valor sin decidir cuál
// es el bueno. Si la otra banda no vio nada en el cráter, no hay respaldo y se pide cautela.
// S244 (Codex ronda 19, V19-B1-701): no publicar en la cumbre no es no ver calor ahí. Si el foco mayor de la otra banda está
// lejos pero también alertó píxeles en la cumbre (cumbre.js), sí hay respaldo: se dice eso y no se pide cautela.
//
// Sólo display: no cambia ninguna detección, valor ni umbral. Prueba: tests/test_mayor_de_la_noche_s241.py
(function (raiz) {
  "use strict";
  const H = 3600000, DIA = 24 * H, HORA_BORDE = 18;
  const noche = t => Math.floor((t - HORA_BORDE * H) / DIA);

  // ultima: lo que devuelve la función de la página, con su record en `rec`. detDe(record) -> lo mismo para un solo record, o null.
  // o: { parse(texto) -> ms, vrp(det) -> MW, nivel(MW) -> clave del nivel, noMidio(record) -> true si no midió, enCumbre(record) -> true si alertó en la cumbre,
  //      hueco(record) -> true si le faltó parte del cráter: puede decir que vio calor, no que no lo vio (S245, Codex B-01) }
  function titular(ultima, records, detDe, o) {
    if (!ultima || !ultima.rec) return ultima;
    const n = noche(o.parse(ultima.rec.datetime_utc));
    let mayor = ultima;
    for (const r of records) {
      if (r === ultima.rec || noche(o.parse(r.datetime_utc)) !== n) continue;
      const d = detDe(r);
      if (d && o.vrp(d) > o.vrp(mayor)) mayor = d;
    }
    return Object.assign({}, mayor, { ultima: mayor === ultima ? null : ultima, otraBanda: otraBanda(mayor, records, detDe, o) });
  }
  function otraBanda(det, records, detDe, o) {
    const s = String(det.rec.sensor || "");
    if (!s.startsWith("VIIRS")) return null;
    const otro = s.endsWith("_750") ? s.slice(0, -4) : s + "_750";
    const r = records.find(x => x.sensor === otro && x.datetime_utc === det.rec.datetime_utc);
    if (!r || (o.noMidio && o.noMidio(r))) return null;
    const d = detDe(r), v = d ? o.vrp(d) : 0, m = o.vrp(det);
    const enCumbre = v === 0 && !!o.enCumbre && !!o.enCumbre(r);
    if (v === 0 && !enCumbre && o.hueco && o.hueco(r)) return null;
    if (!(v < m / 2) || (o.nivel(v) === o.nivel(m)) || (v === 0 && m < 1)) return null;   // bajo 1 MW la banda de 750 m muchas veces no alcanza a verlo
    return { nombre: otro.endsWith("_750") ? "VIIRS 750 m" : "VIIRS 375 m", vrp: v, enCumbre: enCumbre || undefined };
  }
  function textoOtraBanda(b, mw) {
    return b.vrp > 0 ? { texto: b.nombre + ": " + mw(b.vrp) + " en esa pasada", cautela: false,
      titulo: "Las dos bandas de VIIRS miraron el volcán en el mismo instante y no dan la misma potencia. " + (b.nombre === "VIIRS 375 m"
        ? "En Nevados de Chillán es frecuente que la de 375 m dé menos cuando el satélite pasa casi por encima." : "La de 750 m mezcla más terreno en cada píxel.") + " MIROVA publica las dos por separado." }
      : b.enCumbre ? { texto: b.nombre + " también vio calor en la cumbre; su foco mayor está lejos", cautela: false,
      titulo: "Las dos bandas de VIIRS miraron el volcán en el mismo instante y las dos alertaron píxeles dentro del radio de la cumbre. La potencia de esta se ubica en su foco más fuerte, que está lejos: respalda que hubo calor en la cumbre, pero no dice cuánto." }
      : { texto: b.nombre + " no vio calor en el cráter en esa pasada", cautela: true,
      titulo: "Las dos bandas de VIIRS miraron el volcán en el mismo instante y sólo una vio calor en el cráter: el valor no tiene ese respaldo. Míralo con cautela." };
  }
  const M = { titular, otraBanda, textoOtraBanda, noche };
  if (typeof module !== "undefined" && module.exports) module.exports = M;
  else raiz.MayorNoche = M;
})(typeof window !== "undefined" ? window : this);
