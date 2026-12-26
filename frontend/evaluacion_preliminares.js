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
    incendio_lejano: { corto: "Lejanas: incendios", largo: "Las detecciones lejanas de verano, a 18 a 31 km de la cumbre, son incendios forestales (frentes de fuego y humo en Sentinel-2). Las de cráter no tienen respaldo." },
    fuente_dudosa: { corto: "Fuente repetida, sin confirmar", largo: "Hay un punto que se repite, pero se ve igual o más cuando el satélite mira de lado, que es más propio de un artefacto que de un foco. Falta confirmarlo en terreno." },
    aislada: { corto: "Aisladas, pueden ser ruido", largo: "Lo publicado aquí son detecciones aisladas o de borde de barrido: no se repiten en otra pasada de la noche ni dejan rastro en la imagen de día. No se distinguen del ruido del detector." },
  };
  // S231 (verificador de #1405): los textos de arriba describen la foto de S230 (cifras, meses, imagen de Sentinel-2).
  // Cuando la clase viene del recálculo, el texto dice sólo el criterio con que el guion la decide
  // (scripts/build_marcas_preliminares.py, clase_volcan y clasificar), que vale para cualquier volcán y cualquier fecha.
  const TEXTOS_RECALCULO = {
    volcanico: "Hay un punto en la zona de la cumbre que se repite más noches de las que daría el azar y que se ve más cuando el satélite pasa encima que cuando mira de lado: así se comporta un foco real, como una fumarola. Lo demás que se publique aquí se mira con la misma cautela que en el resto.",
    agua: "La mitad o más de las detecciones publicadas se clasifican como agua (caen sobre un lago o pertenecen a un punto que está mayormente sobre agua): de noche el agua queda más tibia que la roca vecina y el detector puede marcarla. No descarta calor volcánico, por ejemplo en un lago de cráter.",
    fuente_dudosa: "Hay un punto que se repite más noches de las que daría el azar, pero no tiene la firma de un foco real: verse con frecuencia cuando el satélite pasa encima y al menos tres veces más que cuando mira de lado. Falta confirmarlo.",
    aislada: "Fuera de las clasificadas como agua (menos de la mitad), ninguna detección publicada pertenece a un punto que se repita más noches de las que daría el azar: son sueltas o de borde del barrido, sin evidencia de un foco.",
    sin_publicadas: "El tablero no ha publicado ninguna detección en «Solo cráter» desde que empieza su serie",
  };
  const CORTO_SIN_PUBLICADAS = "Sin detecciones publicadas";
  const CLASE = {
    Irruputuncu: "volcanico", Guallatiri: "volcanico",
    LagunaDelMaule: "agua", CarranLosVenados: "agua",
    NevadoDeLongavi: "incendio_lejano",
    Callaqui: "fuente_dudosa", Ollague: "fuente_dudosa", MochoChoshuenco: "fuente_dudosa",
  };
  // S231 (aprobado por Nicolás el 2026-12-21): la clase sale de data/marcas_preliminares.json, que
  // scripts/build_marcas_preliminares.py recalcula en cada despliegue con los criterios de la auditoría S230 (J es lo que
  // devuelve cargarMarcas). POR QUÉ: la tabla de arriba es una foto del 2026-12-20; un volcán que empieza o deja de
  // publicar cambia de clase sin que nadie edite este archivo. Si el archivo no cargó, no trae el volcán o trae una
  // clase sin texto, se usa la tabla fija. El texto largo dice la fecha del recálculo.
  function evaluacionDe(v, J) {
    if (!v || v.fuente !== "sombra_34") return null;
    const reg = J && J.volcanes && J.volcanes[v.name] ? J.volcanes[v.name] : null, deJ = reg ? reg.clase : null;
    const corto = deJ === "sin_publicadas" ? CORTO_SIN_PUBLICADAS : (deJ && TEXTOS[deJ] ? TEXTOS[deJ].corto : null);
    if (corto) {
      let largo = TEXTOS_RECALCULO[deJ] || TEXTOS[deJ].largo;   // incendio_lejano viene fijo de la imagen óptica de S230
      if (deJ === "sin_publicadas") largo += reg.primer_record ? " (" + String(reg.primer_record).slice(0, 10) + ")." : ".";
      return { clase: deJ, corto, largo: largo + " Evaluación recalculada el " + J.calculado_utc + " UTC con lo publicado hasta entonces.", calculado_utc: J.calculado_utc };
    }
    const clase = CLASE[v.name] || "aislada";
    return Object.assign({ clase }, TEXTOS[clase]);
  }
  // S231: aviso fijo por volcán, lo que el recálculo no puede ver. Nevado de Longaví: las lejanas de verano (18 a 31 km
  // de la cumbre) son incendios forestales, según la imagen óptica de la auditoría S230 (frentes de fuego y humo en
  // Sentinel-2); el guion no mira imágenes, así que la tarjeta lo dice siempre.
  const AVISO_FIJO = {
    NevadoDeLongavi: { corto: "Las lejanas de verano son incendios forestales", largo: "Las detecciones lejanas de verano de este volcán, a 18 a 31 km de la cumbre, son incendios forestales (frentes de fuego y humo en Sentinel-2), no calor volcánico." },
  };
  // S238: marca de despertar (R16FAD-103), aparte de la clase. POR QUÉ: la clase no mira la potencia, y un volcán que
  // despierta seguía «sin confirmar». La calcula scripts/build_marcas_preliminares.py; los números del criterio vienen en
  // el JSON (criterio_despertar), así que aquí no se escriben. Va en la misma línea de avisos de la tarjeta, sólo si es
  // reciente («vigente»), y en el globo de cada pasada marcada. Prueba: tests/test_despertar_preliminares_s238.py
  const SIN_CONFIRMAR = "Marca automática, sin confirmar";
  const num = x => String(Math.round(x * 100) / 100).replace(".", ",");
  const txtRepetido = (r, hasta) => "Calor que se repite: " + r.noches + " noches del " + r.desde.slice(0, 10) + " al " + hasta.slice(0, 10) + " (UTC), hasta " + num(r.vrp_max) + " MW";
  const txtFuerte = (mw, dt) => "Calor fuerte: " + num(mw) + " MW el " + dt + " UTC";
  function largoDespertar(c, rep, fue) {
    return [rep ? "Al menos " + c.noches + " noches en " + c.dias + " días con " + num(c.mw_repetido) + " MW o más en el mismo punto (" + num(c.radio_km) + " km o menos): un foco que despierta vuelve al mismo lugar, pero también una laguna tibia." : "",
      fue ? "Una sola pasada con " + num(c.mw_fuerte) + " MW o más: puede ser una erupción, un incendio o un artefacto." : "",
      "Es una marca automática para ir a mirar; nadie la ha confirmado y no cambia la evaluación del volcán."].filter(Boolean).join(" ");
  }
  function despertarDe(v, J) {
    const d = J && J.criterio_despertar && J.volcanes && J.volcanes[v.name] ? J.volcanes[v.name].despertar : null;
    if (!d) return null;
    const rep = d.repetido && d.repetido.vigente ? d.repetido : null, fue = d.fuerte && d.fuerte.vigente ? d.fuerte : null;
    if (!rep && !fue) return null;
    return { corto: [rep ? txtRepetido(rep, rep.hasta) : "", fue ? txtFuerte(fue.vrp_mw, fue.datetime_utc) : "", SIN_CONFIRMAR].filter(Boolean).join(". "),
             largo: largoDespertar(J.criterio_despertar, rep, fue) };
  }
  // Los avisos de la tarjeta (index y mosaico): el fijo del volcán y la marca de despertar, juntos si están los dos.
  // S239: con la clase «incendio_lejano» a la vista, el aviso fijo de los incendios la repite; la marca de despertar nunca se
  // omite. `ev` es evaluacionDe(v) si la tarjeta la muestra.
  function avisoFijoDe(v, ev) {
    if (!v || v.fuente !== "sombra_34") return null;
    const a = [despertarDe(v, api.marcas), ev && ev.clase === "incendio_lejano" ? null : AVISO_FIJO[v.name]].filter(Boolean);
    return a.length ? { corto: a.map(x => x.corto).join(". "), largo: a.map(x => x.largo).join(" ") } : null;
  }
  // S239 (aprobado por Nicolás el 2026-12-25): qué clases no se escriben en la tarjeta porque otra línea ya lo dice; van en el
  // globo del nombre. «Sin detecciones publicadas» repite «Sin anomalía» o «Nublado, sin detección»; «Lo del cráter es un
  // lago» repite el aviso fijo de agua.js, y sólo se omite si ese aviso existe para el volcán.
  function enTarjeta(v, ev) {
    if (!ev || ev.clase === "sin_publicadas") return false;
    const A = typeof AguaTablero !== "undefined" ? AguaTablero : null;
    return !(ev.clase === "agua" && A && A.avisoFijo && A.avisoFijo(v.name));
  }
  // S230 (fase 2): marca «sin réplica» por detección. POR QUÉ: un foco real dura horas y se repite en otra pasada de la
  // misma noche; un artefacto (borde del barrido, ruido) dura una pasada. De las 36 publicadas de 1 MW o más en los
  // preliminares, sólo una se repite. El cálculo lo hace al desplegar scripts/build_marcas_preliminares.py
  // (data/marcas_preliminares.json, clave «volcán|datetime_utc|sensor»: hubo otra pasada válida de la noche y ninguna con
  // detección a 2 km o menos, sin contar la otra banda del mismo paso); aquí sólo se lee, para tener un solo criterio.
  // S238 (R16FAD-102, aprobado por Nicolás el 2026-12-25): si no hubo otra pasada válida nadie más miró, y eso no hace
  // dudar de la detección; lleva su propia marca, «sin otra pasada esa noche» (sin_otra_pasada).
  // Si el archivo no carga, o la pasada es más nueva que el despliegue, no se marca nada. Sólo display.
  // Prueba: tests/test_preliminares_sin_replica_s230.py
  const TXT_SIN_REPLICA = { corto: "no se repitió esa noche"   /* S241 (A4): «réplica» es, en el resto del sitio, la copia de MIROVA */, largo: "Hubo al menos otra pasada válida esa noche y ninguna ve calor a 2 km o menos. Un foco real suele durar horas y repetirse; una detección de una sola pasada puede ser un artefacto." };
  function claveDeteccion(nombre, r) { return nombre + "|" + r.datetime_utc + "|" + r.sensor; }
  function sinReplica(J, v, r) {
    if (!J || !J.detecciones || !v || v.fuente !== "sombra_34" || !r) return false;
    const m = J.detecciones[claveDeteccion(v.name, r)];
    return !!m && m.sin_replica === true;
  }
  // S231 (aprobado por Nicolás el 2026-12-21; S238, cinco): las marcas por detección que publica el guion. POR QUÉ cada una:
  // agua, el lago queda de noche más tibio que la roca vecina; borde, con el satélite mirando muy de lado el píxel es
  // grande y ruidoso, y una detección de un solo píxel ahí no se distingue del ruido; sin réplica, ver arriba; VIIRS 750
  // sin la banda de 375 m, la banda más fina del mismo paso no ve calor ahí, firma de un artefacto de la banda M (51 de
  // 60 en la auditoría). null en v750_sin_banda_i (no es VIIRS 750 o no hay banda I válida) no marca.
  const TXT_MARCA = {
    agua: { corto: "sobre agua", largo: "El píxel más caliente cae sobre agua, o el punto que se repite está mayormente sobre agua: de noche el agua queda más tibia que la roca vecina y puede ser lo que el detector marca. No descarta calor volcánico." },
    borde: { corto: "borde del barrido, un píxel", largo: "El satélite miraba muy de lado (55° o más desde la vertical) y la detección es un solo píxel que no cae sobre agua ni pertenece a un punto que se repita más noches de las que daría el azar; en el borde del barrido el píxel es más grande y ruidoso que bajo el satélite." },
    sin_replica: TXT_SIN_REPLICA,
    sin_otra_pasada: { corto: "sin otra pasada esa noche", largo: "No hay otra pasada válida de este volcán esa noche entre las procesadas hasta ahora: no se puede saber si el calor se repite. No es una señal a favor ni en contra." },
    v750_sin_banda_i: { corto: "VIIRS 750 sin respaldo de la banda de 375 m", largo: "La banda de 375 m del mismo paso, más fina, no detecta calor a 2 km o menos: puede ser un artefacto de la banda de 750 m." },
  };
  function marcasDeteccion(J, v, r) {
    if (!J || !J.detecciones || !v || v.fuente !== "sombra_34" || !r) return [];
    const m = J.detecciones[claveDeteccion(v.name, r)];
    if (!m) return [];
    return ["agua", "borde", "sin_replica", "sin_otra_pasada", "v750_sin_banda_i"].filter(k => m[k] === true).map(k => Object.assign({ clave: k }, TXT_MARCA[k]));
  }
  function htmlDespertar(J, v, r) {
    const m = J && J.criterio_despertar && J.detecciones && v && v.fuente === "sombra_34" && r ? J.detecciones[claveDeteccion(v.name, r)] : null;
    if (!m || !(m.calor_repetido || m.calor_fuerte)) return "";
    const t = [m.calor_repetido ? txtRepetido(m.calor_repetido, r.datetime_utc) : "", m.calor_fuerte ? txtFuerte(m.vrp_mw, r.datetime_utc) : "", SIN_CONFIRMAR];
    return '<span style="color:#ff7043" title="' + largoDespertar(J.criterio_despertar, m.calor_repetido, m.calor_fuerte) + '">⚠ ' + t.filter(Boolean).join(". ") + "</span><br>";
  }
  function htmlMarcas(J, v, r) {   // una línea por marca para los globos de los mapas; textos de este módulo
    return htmlDespertar(J, v, r) + marcasDeteccion(J, v, r).map(x => '<span style="color:#ffb347" title="' + x.largo + '">' + x.corto.charAt(0).toUpperCase() + x.corto.slice(1) + "</span><br>").join("");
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
  const api = { TEXTOS, CLASE, evaluacionDe, AVISO_FIJO, avisoFijoDe, enTarjeta, TXT_SIN_REPLICA, TXT_MARCA, claveDeteccion, sinReplica, marcasDeteccion, htmlMarcas, cargarMarcas, marcas: null };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else raiz.EvaluacionPreliminares = api;
})(typeof window !== "undefined" ? window : this);
