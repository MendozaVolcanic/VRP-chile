// S150 (auditoria S150, A-2). Decision del monitor del NRT, como funcion pura para poder probarla con node
// (tests/test_nrt_monitor_decision_s150.py) y llamarla desde .github/workflows/nrt-monitor.yml.
//
// POR QUE: el 2026-10-07 06:19 el monitor cerro el issue del apagon (#754) como "recuperado" con el NRT
// todavia caido. La API de GitHub le devolvio tres corridas verdes del 2026-09-03 y el monitor no miraba
// su fecha. Ademas filtraba solo corridas `schedule`, asi que no veria las que dispara un cron externo
// (workflow_dispatch). Una alerta que se cierra sola en falso es peor que no tener alerta: el operador
// cree que el sistema volvio.
//
// Reglas: (1) se cuentan todas las corridas completadas, de cualquier evento; (2) se ordenan por fecha y
// se usan las tres mas nuevas, sin confiar en el orden de la API; (3) si la mas nueva tiene mas de
// `maxHoras` horas, la respuesta de la API no describe el presente: SIN DATO, ni se alerta ni se cierra.
// La antiguedad del DATO publicado la vigila aparte nrt-healthcheck.yml.

// S190 (auditoria de Codex, ronda 2, F6-106, verificado): solo deciden las conclusiones que dicen algo de la salud
// del NRT. Antes contaba como falla solo failure y timed_out, asi que tres corridas `cancelled` (el grupo push-main
// cancela la que espera cuando llega otra) daban "0 de 3 fallaron" y el monitor cerraba la alerta como recuperado con
// el NRT caido; y una cancelada entre dos fallas impedia abrirla. Ahora las no decisivas se saltan y se usan las tres
// decisivas mas nuevas; startup_failure (workflow invalido, 0 jobs, S160) cuenta como falla.
// Prueba: tests/test_nrt_monitor_canceladas_s190.py.
const CONCLUSION_VERDE = new Set(['success']);
const CONCLUSION_FALLA = new Set(['failure', 'timed_out', 'startup_failure']);
// S231 (auditoria de Codex, ronda 17, V16-A2-701, confirmado por el verificador limpio A2): listWorkflowRuns trae
// corridas de todas las ramas, y tres verdes de una rama de trabajo cerraban el issue del apagon de main como
// «Recuperado». Solo deciden las corridas de main (RAMA_DIARIA, la del cron y del disparador externo). Prueba:
// tests/test_monitor_rama_y_actor_r17_s231.py.
const RAMA_NRT = 'main';

function decidir(runs, ahoraMs, maxHoras) {
  const completas = (runs || [])
    .filter((r) => r && r.created_at && r.head_branch === RAMA_NRT &&
      (CONCLUSION_VERDE.has(r.conclusion) || CONCLUSION_FALLA.has(r.conclusion)))
    .slice()
    .sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at));
  const usadas = completas.slice(0, 3);
  if (usadas.length < 3) {
    return { accion: 'sin_dato', motivo: `menos de 3 corridas completadas con conclusion decisiva (${usadas.length})`,
      usadas };
  }
  const edadHoras = (ahoraMs - Date.parse(usadas[0].created_at)) / 3.6e6;
  if (edadHoras > maxHoras) {
    return {
      accion: 'sin_dato',
      motivo: `la corrida mas nueva que entrego la API es vieja (${edadHoras.toFixed(1)} h, tope ${maxHoras} h): ` +
        'no se puede decidir si el NRT esta sano',
      usadas,
    };
  }
  const fallas = usadas.filter((r) => CONCLUSION_FALLA.has(r.conclusion)).length;
  if (fallas === 3) return { accion: 'alerta', motivo: '3 de 3 corridas recientes fallaron', usadas };
  if (fallas === 0) return { accion: 'recuperado', motivo: '3 de 3 corridas recientes en verde', usadas };
  return { accion: 'nada', motivo: `${fallas} de 3 corridas recientes fallaron`, usadas };
}

// S238 (ronda 17 de Codex, V16-A2-702; aprobado por Nicolas el 2026-12-25). Lo que el issue dice de las fallas sale de la
// misma lista que decide. POR QUE: una corrida startup_failure es un flujo invalido, sin trabajos: no se midio ninguna
// pasada. La alerta salia, pero el texto contaba aparte solo failure y timed_out y decia «las ultimas 0 corridas
// fallaron». Prueba: tests/test_monitor_corrida_invalida_r17_s238.py.
function describirFallas(runs) {
  const fallas = (runs || []).filter((r) => CONCLUSION_FALLA.has(r.conclusion));
  const noParten = fallas.filter((r) => r.conclusion === 'startup_failure').length;
  const nota = noParten === 0 ? '' : `\n\n**${noParten} de ellas no ${noParten === 1 ? 'partió' : 'partieron'}** ` +
    '(`startup_failure`): GitHub no arrancó ningún trabajo, como pasa cuando `.github/workflows/nrt.yml` queda ' +
    'inválido. Revisa primero el último cambio de ese archivo.';
  return { n: fallas.length, texto: fallas.map((r) => `- [${r.created_at}](${r.html_url}): ${r.conclusion}`).join('\n') + nota };
}

// S169 (P3-09 de experiments/_s169/audit_patrones/f3/INFORME_F3.md, en loop/activo). Vigilancia de la sombra
// «codigo MIROVA» (.github/workflows/sombra-codigo-mirova.yml, cron diario 15:00 UTC), probada en
// tests/test_monitor_sombra_s169.py y llamada desde nrt-monitor.yml.
// S241 (aprobado por Nicolas el 2026-12-26): esa sombra se retiro y nrt-monitor.yml ya no la mira. decidirSombra sigue viva:
// es la regla de ausencia que usan decidirAusencia y decidirSombra34 para la sombra de los preliminares.
//
// POR QUE: nadie miraba ese workflow. Un job rojo dejaba una X en Actions y un cron que no llega (workflow
// desactivado, evento `schedule` perdido como el 2026-08-27) no deja nada; sobre esas noches se decide si la via
// pasa a produccion. La regla es de AUSENCIA, no de fallas seguidas: desde la primera corrida con datos
// (2026-11-03 15:00 UTC, scripts/ventana_sombra.py), alerta si no hay una corrida DIARIA terminada en verde en
// las ultimas `maxHoras` (26: el cron es diario y el monitor pasa cada 6 h, asi que una corrida de las 15:00 que
// falla se ve en el chequeo de las 18:30). Un despacho a mano parcial (medir, un solo volcan, fechas) no prueba que la
// corrida diaria completa salio.
//
// S217 (issues #1266 y #1267, falsa alarma): desde el 2026-12-09 las sombras las despacha cron-job.org
// (workflow_dispatch; sombra-34 a las 11:00 y sombra-codigo-mirova a las 11:40 UTC, bloque S217) porque el cron de
// GitHub las entregaba hasta 15 h tarde. Contando solo `schedule`, la alerta quedaba abierta con la sombra verde. Ahora
// cuenta la corrida DIARIA (esCorridaDiaria): `schedule`, o `workflow_dispatch` cuyo titulo (display_title) es el
// nombre del workflow. Cada sombra le pone otro titulo a la corrida parcial con `run-name`. OJO: con `run-name`, el
// campo `name` de la corrida en la API es tambien su titulo (medido en el despacho parcial 48556327583 de la rama
// s217-monitor), no el del workflow; por eso nrt-monitor.yml lee el nombre con getWorkflow y se lo pega a cada corrida
// como `nombre_workflow`. Un despacho sin esos dos campos, o de otro evento (push, workflow_run...), no cuenta. Si
// alguien cambia el `name` sin el `run-name`, los despachos dejan de contar y la alerta se ve: nunca un verde falso.
// Prueba: tests/test_monitor_despacho_externo_s217.py.
// Verificador de #1272 (H1): listWorkflowRuns trae corridas de todas las ramas, y un despacho desde una rama sin el
// run-name (loop/activo, una vieja) se titula con el nombre del workflow aunque sea parcial. La corrida diaria es la
// de main (el cron de GitHub corre en la rama por defecto y cron-job.org despacha `ref: main`): otra rama no cuenta.
const RAMA_DIARIA = 'main';
const SOMBRA_DESDE = '2026-11-03T15:00:00Z';

function esCorridaDiaria(r) {
  if (!r || r.head_branch !== RAMA_DIARIA) return false;
  if (r.event === 'schedule') return true;
  return r.event === 'workflow_dispatch' && typeof r.nombre_workflow === 'string' && r.nombre_workflow !== '' &&
    r.display_title === r.nombre_workflow;
}

function decidirSombra(runs, ahoraMs, desde = SOMBRA_DESDE, maxHoras = 26, horasPendiente = 6) {
  if (ahoraMs < Date.parse(desde)) {
    return { accion: 'inactivo', motivo: `la sombra mide desde ${desde}`, ultima_verde: null };
  }
  const verdes = (runs || [])
    .filter((r) => r && r.created_at && esCorridaDiaria(r) && r.status === 'completed' &&
      r.conclusion === 'success')
    .slice()
    .sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at));
  const ultima = verdes[0] || null;
  if (ultima && (ahoraMs - Date.parse(ultima.created_at)) / 3.6e6 <= maxHoras) {
    return { accion: 'ok', motivo: `corrida diaria verde del ${ultima.created_at} (${ultima.event})`,
      ultima_verde: ultima };
  }
  // S169 ronda 2 (VV169-04): GitHub retrasa el cron del minuto 0, y a las 18:30 la corrida de hoy puede seguir en cola
  // o corriendo. Si hay una corrida diaria (S217: programada o despachada completa) sin terminar creada hace menos de
  // `horasPendiente`, todavia no se sabe: ni se alerta ni se cierra. Mas vieja que eso ya no es retraso, es una corrida
  // colgada, y la alerta sigue.
  const pendiente = (runs || []).find((r) => r && esCorridaDiaria(r) && r.status !== 'completed' &&
    r.created_at && (ahoraMs - Date.parse(r.created_at)) / 3.6e6 < horasPendiente);
  if (pendiente) {
    return { accion: 'pendiente', motivo: `corrida diaria del ${pendiente.created_at} (${pendiente.event}) todavia ` +
      `en ${pendiente.status}`, ultima_verde: ultima };
  }
  if (!ultima) {
    return { accion: 'alerta', motivo: 'ninguna corrida diaria verde (programada o despachada completa) en lo que ' +
      'entrego la API', ultima_verde: null };
  }
  return {
    accion: 'alerta',
    motivo: `la ultima corrida diaria verde es del ${ultima.created_at} (${ultima.event}; tope ${maxHoras} h)`,
    ultima_verde: ultima,
  };
}

// S172 (VS34-04): la misma regla de ausencia para la sombra de los 34 (.github/workflows/sombra-34.yml, cron 13:07 UTC)
// y para su vigilancia de datos frescos (.github/workflows/vigilancia-sombra-34.yml, cron 23:27 UTC), probada en
// tests/test_sombra_34_s172.py. POR QUE: la vigilancia de datos frescos depende del mismo cron de GitHub que la sombra;
// si GitHub deja de entregar el evento `schedule`, las dos caen juntas y nadie lo ve. nrt-monitor (cron cada 6 h) es
// el tercero que mira. Diferencia con la sombra de los 11: no se sabe cuando se mergean, asi que la regla empieza en
// max(fecha fija, llegada del workflow a main + margenAltaHoras); sin eso, el primer chequeo despues del merge
// alertaria antes de la primera corrida programada. Sin dato de la llegada, sólo la fecha fija (peor caso: una alerta
// de mas el primer dia, nunca una de menos).
const SOMBRA_34_DESDE = '2026-11-03T13:07:00Z';
const VIGILANCIA_34_DESDE = '2026-11-03T23:27:00Z';

function desdeConAlta(fijo, altaIso, margenAltaHoras = 30) {
  const alta = Date.parse(altaIso || '');
  if (!Number.isFinite(alta)) return fijo;
  return new Date(Math.max(Date.parse(fijo), alta + margenAltaHoras * 3.6e6)).toISOString();
}

function decidirAusencia(runs, ahoraMs, fijo, altaIso, maxHoras = 26, margenAltaHoras = 30) {
  return decidirSombra(runs, ahoraMs, desdeConAlta(fijo, altaIso, margenAltaHoras), maxHoras);
}

// S235 (#1396): la corrida diaria de la sombra de los 34 cuenta por lo que midio, no por su color. POR QUE: son 42
// volcanes en trabajos separados y una descarga cortada en uno pone roja la corrida entera. Del 20 al 23-dic-2026 hubo
// cinco rojas seguidas (1 a 9 volcanes de 42) sin una sola pasada perdida: cada pendiente se midio en la corrida
// siguiente. REGLA: una roja cuenta si menos de la mitad de la matriz cayo. Media matriz caida es una causa comun
// (token, dependencia, NASA caida) y sigue alertando a las 26 h. Las pasadas que de verdad se pierden las avisa
// scripts/vigilar_sombra_34.py (data/cobertura/). Sin recuento, o con una matriz corta, la roja NO cuenta: sin dato no
// es sano. `trabajos` = {total, caidos} lo agrega nrt-monitor.yml con contarTrabajos. Prueba:
// tests/test_sombra_datos_perdidos_s235.py.
const SOMBRA_34_MATRIZ_MINIMA = 30;

function contarTrabajos(jobs) {
  const m = (jobs || []).filter((j) => j && /^process \(/.test(j.name || ''));
  return { total: m.length, caidos: m.filter((j) => j.conclusion !== 'success').length };
}

function decidirSombra34(runs, ahoraMs, altaIso, maxHoras = 26) {
  const cumple = (r) => r && r.conclusion === 'failure' && r.trabajos &&
    Number.isInteger(r.trabajos.total) && Number.isInteger(r.trabajos.caidos) &&
    r.trabajos.total >= SOMBRA_34_MATRIZ_MINIMA && r.trabajos.caidos * 2 < r.trabajos.total;
  const d = decidirAusencia((runs || []).map((r) => (cumple(r) ? { ...r, conclusion: 'success' } : r)),
    ahoraMs, SOMBRA_34_DESDE, altaIso, maxHoras);
  const cuenta = (r) => (r && r.trabajos && Number.isInteger(r.trabajos.caidos)
    ? `; en la del ${r.created_at} cayeron ${r.trabajos.caidos} de ${r.trabajos.total} volcanes` : '');
  const ultima = d.accion === 'ok' ? d.ultima_verde : (runs || []).find((r) => esCorridaDiaria(r) && r.trabajos);
  return { ...d, motivo: d.motivo.replace(/diaria verde/, 'diaria util (menos de la mitad de los volcanes caidos)') + cuenta(ultima) };
}

// S214 (auditoria integral S213, C-508; experiments/_s213_audit/vc/VEREDICTO.md en loop/activo). Vigilancia del
// disparador externo del NRT (cron-job.org), probada en tests/test_disparador_externo_nrt_s214.py y llamada desde
// nrt-monitor.yml.
//
// POR QUE: el NRT de los 11 lo despacha cron-job.org (workflow_dispatch de nrt.yml a las hh:10 UTC, de 01:10 a 12:10:
// 12 por dia, todos los dias desde el 2026-11-01). Si deja de despachar (cuenta, token o trabajo apagado), el NRT
// vuelve al cron de GitHub, que en la ventana de la auditoria dio 2,5 corridas al dia: las pasadas nocturnas se
// procesan horas tarde y el NRT sigue VERDE. `decidir` solo mira fallas y la cadencia del cron solo cuenta `schedule`,
// asi que nadie lo veia. Regla: se toman las `ranuras` horas de despacho mas recientes ya vencidas (hh:10 mas
// `toleranciaMin`); si desde la primera de ellas no hubo NINGUN workflow_dispatch del NRT de un usuario, alerta. Un
// despacho de un bot (nrt-retry.yml, con el token del workflow) no cuenta: no prueba que el disparador externo viva.
// Con 3 ranuras el nulo aguanta el peor hueco real (2 h en 36 dias, cadencia_despachos_salida.txt de S214) y la alerta
// llega en el primer chequeo despues de la tercera hora perdida.
// Verificador limpio de #1209: un despacho a mano de Nicolas sale con el MISMO usuario que el disparador, asi que el
// actor no los separa; un manual a las 15:00 daba ok unas 10,5 h y cerraba el issue como «Recuperado» con el
// disparador muerto. Los separa el minuto: los 432 despachos automaticos desde el 1-nov cayeron en el minuto 10
// (segundos 10 a 39) y los manuales en los minutos 06, 19, 22, 27, 30, 39, 40, 52, 55 y 58 (minuto_real_salida.txt
// de S214). Solo cuenta como despacho del disparador el que cae en una hora de despacho (01 a 12 UTC) entre el minuto
// 10 y el 14 (`minutosDespacho` = 5: hasta 4 min de atraso de cron-job.org, sin tocar los manuales medidos); la
// recuperacion exige lo mismo. Si Nicolas cambia el minuto en cron-job.org, hay que cambiar DISPARADOR_MINUTO.
// ⚠️ S220 (auditoria S219, F2-204 y V19-701, confirmados): «de 01:10 a 12:10» y «01 a 12 UTC» de este comentario estan
// OBSOLETOS desde el 2026-12-09 18:10 UTC: cron-job.org despacha el NRT cada hora las 24 h (56 despachos en el minuto
// 10 del 2026-12-09 al 2026-12-11 13:10, todas las horas desde las 18:10 del 9-dic, contados en la API de GitHub con
// las corridas workflow_dispatch de nrt.yml en main). Con el modelo de 12 horas, si el disparador moria a las 13:00 las tres ranuras vencidas
// mas nuevas seguian siendo 10:10, 11:10 y 12:10 (con despacho) y la alerta llegaba unas 14,5 h tarde. Ahora las
// ranuras son las 24 horas: la alerta es posible desde las hh:30 de la tercera hora perdida. El texto original se
// conserva (A113).
const DISPARADOR_HORAS_UTC = Array.from({ length: 24 }, (_, h) => h);
const DISPARADOR_MINUTO = 10;

function esBot(r) {
  const a = (r && (r.triggering_actor || r.actor)) || {};
  return a.type === 'Bot' || String(a.login || '').endsWith('[bot]');
}

// S231 (auditoria de Codex, ronda 17, A-02, confirmado por el verificador limpio A2): un despacho prueba que el
// disparador externo vive solo si es de main (cron-job.org despacha `ref: main`; un despacho a mano en una rama de
// trabajo en el minuto 10 a 14 cerraba el issue con el disparador muerto) y trae un usuario identificado (sin
// `actor` ni `triggering_actor`, esBot decia «no es bot» y contaba). Prueba: tests/test_monitor_rama_y_actor_r17_s231.py.
function esDespachoExterno(r) {
  const a = (r && (r.triggering_actor || r.actor)) || {};
  return !!r && r.event === 'workflow_dispatch' && r.head_branch === RAMA_NRT && typeof a.login === 'string' &&
    a.login !== '' && !esBot(r);
}

function esDeRanura(ms, minutosDespacho) {
  const d = new Date(ms);
  const m = d.getUTCMinutes();
  return DISPARADOR_HORAS_UTC.includes(d.getUTCHours()) && m >= DISPARADOR_MINUTO &&
    m < DISPARADOR_MINUTO + minutosDespacho;
}

function decidirDisparador(runs, ahoraMs, ranuras = 3, toleranciaMin = 20, minutosDespacho = 5) {
  const tol = toleranciaMin * 6e4;
  const vencidas = [];
  const hoy = new Date(ahoraMs);
  for (let dia = 0; dia < 3 && vencidas.length < ranuras; dia++) {
    const base = Date.UTC(hoy.getUTCFullYear(), hoy.getUTCMonth(), hoy.getUTCDate() - dia);
    for (const h of DISPARADOR_HORAS_UTC.slice().reverse()) {
      const t = base + h * 3.6e6 + DISPARADOR_MINUTO * 6e4;
      if (t + tol <= ahoraMs && vencidas.length < ranuras) vencidas.push(t);
    }
  }
  const desde = Math.min(...vencidas) - tol;
  const externos = (runs || [])
    .filter((r) => r && esDespachoExterno(r) && r.created_at &&
      Date.parse(r.created_at) <= ahoraMs && esDeRanura(Date.parse(r.created_at), minutosDespacho))
    .slice()
    .sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at));
  const ultimo = externos.length ? externos[0].created_at : null;
  const enTramo = externos.filter((r) => Date.parse(r.created_at) >= desde);
  const tramo = `desde ${new Date(desde).toISOString()} (${ranuras} despachos esperados a las hh:${DISPARADOR_MINUTO} UTC; ` +
    'un despacho a mano fuera de ese minuto no cuenta)';
  if (enTramo.length) {
    return { accion: 'ok', motivo: `${enTramo.length} despacho(s) externo(s) ${tramo}`, ultimo, desde };
  }
  return {
    accion: 'alerta',
    motivo: `ningun despacho externo del NRT ${tramo}; ultimo despacho externo: ${ultimo || 'ninguno en lo que entrego la API'}`,
    ultimo, desde,
  };
}

// S220 (auditoria S219, F2-203 y F2-205, confirmados por el verificador; aprobado por Nicolas el 2026-12-11).
// Vigilancia de CADENCIA de los workflows con hora que nadie miraba, probada en tests/test_vigilancia_cadencia_s220.py.
//
// POR QUE: el cron de GitHub entrega cerca del 22 % de los disparos programados del repo (dos semanas medidas en
// S219). nrt-monitor.yml (cada 6 h) paso 11 de 28 veces con huecos de 17,7 h; nrt-healthcheck.yml (diario, el unico
// aviso por datos viejos y token por vencer) llego hasta 16,9 h tarde y perdio un dia; swir-diario.yml (diario 04:40)
// no recibio su primer disparo programado (cifras de los hallazgos F2-201 a F2-205 de la auditoria S219, medidas con la
// API de GitHub sobre las corridas del 2026-12-04 al 2026-12-11). Un cron que no llega no deja rastro: ni X roja ni issue. Los tres pasan a
// disparo externo en cron-job.org (docs/audit_s142/CRON_EXTERNO_PASO_A_PASO.md, seccion 6) y esta regla avisa si
// igual no corren.
//
// Regla de AUSENCIA: alerta si el workflow no tiene en la rama main ninguna corrida TERMINADA (verde, roja o vencida)
// creada en las ultimas `maxHoras`. Cuenta `schedule` y `workflow_dispatch` (leccion S217: contar solo `schedule` dio
// las falsas alarmas #1266 y #1267 cuando el disparo empezo a llegar por cron-job.org). Una corrida roja cuenta como
// corrida porque la falla ya tiene su propio aviso (correo de Actions; issue «Falla la capa SWIR diaria»): aqui se
// vigila que el disparo llegue. Una cancelada (grupo de concurrencia) o un startup_failure (workflow invalido, 0 jobs)
// no prueban que el workflow haya hecho su trabajo y no cuentan. Una corrida sin terminar creada hace menos de
// `horasPendiente` (2 h; el mas largo, SWIR, tiene tope de 90 min) es «pendiente»: ni se alerta ni se cierra.
// maxHoras = periodo + 2 h: tolera el atraso de un disparo, no la perdida de uno entero.
const CONCLUSION_CORRIO = new Set(['success', 'failure', 'timed_out']);
const EVENTOS_CADENCIA = ['schedule', 'workflow_dispatch'];

const VIGILADOS_CADENCIA = [
  { wf: 'nrt-monitor.yml', maxHoras: 8, que: 'el monitor del NRT (3 fallas seguidas, sombras y disparador externo)' },
  { wf: 'nrt-healthcheck.yml', maxHoras: 26, que: 'el chequeo diario de salud (datos viejos, satelite callado, token)' },
  { wf: 'swir-diario.yml', maxHoras: 26, que: 'la capa SWIR diaria (Sentinel-2 y Landsat)' },
  // S220 (arreglo menor 4): el barrido semanal de records NRT a Standard (barrido-nrt-standard.yml, miercoles 21:17
  // UTC). POR QUE: si su disparo no llega, los records provisorios de mas de 8 dias quedan asi para siempre y nadie lo
  // ve. Depende del cron de GitHub, que en la semana medida por la auditoria S219 entrego sus tres cron semanales
  // (1 de 1 cada uno) con 5,4 a 14,6 h de atraso. 192 h = una semana mas 24 h: tolera ese atraso y un reproceso largo,
  // no la perdida de un miercoles entero. Un despacho «en seco» (solo lista; es el valor por defecto a mano) no prueba que
  // el barrido haya trabajado: no cuenta (`excluirTitulo`, el run-name del workflow lo marca «(en seco)»).
  { wf: 'barrido-nrt-standard.yml', maxHoras: 192, excluirTitulo: '(en seco)',
    que: 'el barrido semanal de records NRT a Standard (miercoles 21:17 UTC, cron de GitHub)' },
  // S235 (auditoria de Codex, ronda 18, A-04): el barrido semanal de huecos (barrido-huecos.yml, domingos 20:43 UTC, cron
  // de GitHub). POR QUE: es lo unico que vuelve a buscar una pasada que salio de la ventana de 8 dias sin medirse, en los
  // 11 y en los preliminares; si no llega, a los 30 dias esa pasada deja de figurar como no medida. 192 h = una semana
  // mas 24 h: el mayor hueco entre sus 4 corridas programadas (2026-11-30 a 12-20) fue de 175,1 h.
  { wf: 'barrido-huecos.yml', maxHoras: 192,
    que: 'el barrido semanal de huecos de 9 a 30 dias (domingos 20:43 UTC, cron de GitHub)' },
  // S223 (auditoria de vigilantes). POR QUE: cada uno de estos avisa de algo, y si deja de correr su issue no se abre
  // nunca y el silencio se lee como «todo bien». Ventanas medidas sobre las corridas reales del 2026-11-14 al
  // 2026-12-14 (API de GitHub): con ellas la regla no habria alertado nunca en ese tramo (nulo, A110) y un corte
  // simulado de las corridas alerta dentro de la ventana (control positivo).
  // El sitio publicado: cuenta solo el despliegue VERDE. Una roja deja el sitio con los datos de la ultima vez y,
  // ademas, la revision de vigilancia-pages.yml se omite (corre solo tras un despliegue exitoso): sin esto, un
  // despliegue que falla cada hora no abre ningun issue. 4 h: desde que cron-job.org despacha el NRT cada hora
  // (2026-12-09) el mayor hueco entre despliegues verdes fue de menos de 3 h; tolera tres ciclos perdidos.
  { wf: 'pages-deploy.yml', maxHoras: 4, eventos: ['workflow_run', 'schedule', 'push', 'workflow_dispatch'],
    conclusiones: ['success'], que: 'el despliegue del sitio publicado (tras cada NRT; el tablero queda con datos viejos)' },
  // La revision del sitio servido (S223, #1344): corre tras cada despliegue verde (workflow_run y, para los del bot,
  // despachada por pages-deploy.yml). 5 h: la ventana del despliegue mas una hora de revision y cola.
  { wf: 'vigilancia-pages.yml', maxHoras: 5, eventos: ['workflow_run', 'workflow_dispatch'],
    que: 'la revision del sitio publicado contra lo desplegado (archivos vacios o distintos)' },
  // Cron de GitHub cada hora: en 30 dias llego 76 veces (unas 2,5 al dia), con huecos de hasta 26,7 h. 30 h.
  { wf: 'reproc-watchdog.yml', maxHoras: 30, que: 'el vigilante de reprocesos (corridas fallidas o colgadas)' },
  // S241 (aprobado por Nicolas el 2026-12-26): reemplaza a las dos vigilancias de la guardia K, retiradas. Corre tras la
  // corrida diaria de los preliminares (despachada a las 11:01 UTC) y con un cron de respaldo. 32 h: un dia mas 8 h.
  { wf: 'aviso-protegidas.yml', maxHoras: 32, eventos: ['workflow_run', 'schedule', 'workflow_dispatch'],
    que: 'el aviso diario de alertas de MIROVA de 1 MW o mas que no publicamos' },
  // S231: la serie diaria del laboratorio NHI (laboratorio-nhi.yml). POR QUE: corre tras la sombra de los preliminares (S241) con
  // un cron de respaldo; si deja de correr, el visor se congela sin aviso (es laboratorio, el tablero operacional no
  // depende de ella). 36 h: la sombra que la dispara tuvo un hueco maximo de 32,0 h entre corridas diarias terminadas en
  // main (61 corridas desde el 2026-11-20, medido en S241), mas 4 h de margen. Una corrida roja cuenta: su falla abre su
  // propio issue («Laboratorio NHI: la serie diaria fallo»), incluida la de frescura (datos viejos con corrida verde).
  { wf: 'laboratorio-nhi.yml', maxHoras: 36, eventos: ['workflow_run', 'schedule', 'workflow_dispatch'],
    que: 'la serie diaria del laboratorio NHI (Sentinel-2 y Landsat por volcan; no toca el tablero operacional)' },
  // S235 (verificador de #1418): publica las pasadas no medidas de los 42 (data/cobertura/), que es lo que mira la
  // alarma de la sombra. POR QUE: si deja de publicar, esos archivos quedan congelados y la alarma dice OK. Solo la
  // verde: una roja no publico. 36 h: corre tras cada sombra y su mayor hueco entre verdes fue de 23,7 h (100 corridas).
  { wf: 'cobertura-sombra-34.yml', maxHoras: 36, eventos: ['workflow_run', 'workflow_dispatch'],
    conclusiones: ['success'], que: 'la publicacion de pasadas no medidas de la sombra de los 34 (data/cobertura)' },
  // Semanales por cron de GitHub: huecos de hasta 184,6 h (OSF) y 169,6 h (auditoria). 216 h y 192 h.
  { wf: 'vigilar-osf-mirova.yml', maxHoras: 216, que: 'la vigilancia semanal del OSF de MIROVA (codigo nuevo publicado)' },
  { wf: 'audit-weekly.yml', maxHoras: 192, que: 'la auditoria semanal de paridad con MIROVA' },
  // S236: corre al terminar la auditoria semanal y con cron de respaldo; la misma ventana que ella.
  { wf: 'controles-datos.yml', maxHoras: 192, eventos: ['workflow_run', 'schedule', 'workflow_dispatch'],
    que: 'los controles semanales de los datos publicados (records imposibles o incoherentes)' },
  // S243 (auditoria de flujos, B4). POR QUE: si se detienen, el tablero dice «sin publicacion de MIROVA» donde si la hubo
  // o una pagina queda congelada, y nadie avisaba. Solo cuenta la verde: ninguno abre un issue propio al fallar.
  // Huecos entre verdes en main, medidos el 2026-12-27 con `gh run list`: sync 3,5 h (424 corridas desde el 12-13; ya con el
  // NRT despachado cada hora); comparacion 30,4 h (128 desde el 11-14); sectores 23,5 h (40 desde el 12-14). Los dos
  // ultimos cuelgan de la sombra de los preliminares, que llego a 32,0 h: 36 h, como laboratorio-nhi.yml.
  { wf: 'sync-mirova-csv.yml', maxHoras: 6, eventos: ['workflow_run', 'schedule', 'workflow_dispatch'],
    conclusiones: ['success'], que: 'la copia de la tabla de MIROVA que muestra el tablero (tras cada NRT)' },
  { wf: 'comparacion-via-k.yml', maxHoras: 36, eventos: ['workflow_run', 'schedule', 'workflow_dispatch'],
    conclusiones: ['success'], que: 'la comparacion diaria de produccion contra MIROVA (frontend/comparacion.html)' },
  { wf: 'sectores-laboratorio.yml', maxHoras: 36, eventos: ['workflow_run', 'schedule', 'workflow_dispatch'],
    conclusiones: ['success'], que: 'la serie diaria de calor nocturno por sector (laboratorio)' },
];
// vigilancia-cadencia.yml no tiene cron: la dispara workflow_run al terminar cada corrida de nrt.yml (unas 24 al dia).
// Si alguien renombra nrt.yml, el workflow_run deja de llegar sin aviso; por eso la vigila nrt-monitor.yml. 3 h: una
// corrida del NRT por hora mas 2 h.
const VIGILADOS_DEL_MONITOR = [
  { wf: 'vigilancia-cadencia.yml', maxHoras: 3, eventos: ['workflow_run', 'workflow_dispatch'],
    que: 'la vigilancia de cadencia (corre al terminar cada corrida del NRT)' },
];

// S223 (auditoria de vigilantes): `conclusiones` opcional. Para el despliegue del sitio (pages-deploy.yml) una corrida
// roja no prueba nada: el sitio sigue con lo de la ultima vez y la revision de vigilancia-pages.yml se omite. Ahi solo
// cuenta la verde (`['success']`). Sin `conclusiones`, la regla de S220 (verde, roja o vencida) no cambia.
function decidirCadencia(runs, ahoraMs, maxHoras, eventos = EVENTOS_CADENCIA, horasPendiente = 2, conclusiones = null) {
  const ev = eventos || EVENTOS_CADENCIA;
  const valen = conclusiones ? new Set(conclusiones) : CONCLUSION_CORRIO;
  const deMain = (runs || []).filter((r) => r && r.created_at && r.head_branch === RAMA_DIARIA && ev.includes(r.event));
  const terminadas = deMain
    .filter((r) => r.status === 'completed' && valen.has(r.conclusion))
    .sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at));
  const ultima = terminadas[0] || null;
  if (ultima && (ahoraMs - Date.parse(ultima.created_at)) / 3.6e6 <= maxHoras) {
    return { accion: 'ok', motivo: `corrida del ${ultima.created_at} (${ultima.event}, ${ultima.conclusion})`, ultima };
  }
  const pendiente = deMain.find((r) => r.status !== 'completed' &&
    (ahoraMs - Date.parse(r.created_at)) / 3.6e6 < horasPendiente);
  if (pendiente) {
    return { accion: 'pendiente', motivo: `corrida del ${pendiente.created_at} (${pendiente.event}) todavia en ` +
      `${pendiente.status}`, ultima };
  }
  return {
    accion: 'alerta',
    motivo: `ninguna corrida terminada${conclusiones ? ` en ${conclusiones.join(' o ')}` : ''} en main (${ev.join(' o ')}) ` +
      `en las ultimas ${maxHoras} h; ultima: ` +
      (ultima ? `${ultima.created_at} (${ultima.event}, ${ultima.conclusion})` : 'ninguna en lo que entrego la API'),
    ultima,
  };
}

function tituloCadencia(v) {
  const verde = Array.isArray(v.conclusiones) && v.conclusiones.length === 1 && v.conclusiones[0] === 'success';
  return `Cadencia: ${v.wf} sin corrida${verde ? ' verde' : ''} en ${v.maxHoras} h`;
}

// Lee las corridas de cada vigilado, decide y abre, refresca (sin notificar) o cierra su issue, con el patron de los
// demas vigilantes de nrt-monitor.yml (etiqueta nrt-alert). Devuelve los que no se pudieron leer: sin dato no es verde,
// y el paso que la llama deja el job en rojo.
async function vigilarCadencia(github, owner, repo, vigilados, ahoraMs, log = () => {}) {
  const sinDato = [];
  for (const v of vigilados) {
    let runs;
    try {
      runs = (await github.rest.actions.listWorkflowRuns({ owner, repo, workflow_id: v.wf, per_page: 100 }))
        .data.workflow_runs || [];
    } catch (e) {
      sinDato.push(`${v.wf}: ${e.message}`);
      continue;
    }
    if (v.excluirTitulo) runs = runs.filter((r) => !String(r.display_title || '').includes(v.excluirTitulo));
    const d = decidirCadencia(runs, ahoraMs, v.maxHoras, v.eventos, undefined, v.conclusiones);
    log(`${v.wf}: ${d.accion} (${d.motivo})`);
    if (d.accion === 'pendiente') continue;
    const titulo = tituloCadencia(v);
    const abierto = (await github.rest.issues.listForRepo({
      owner, repo, state: 'open', labels: 'nrt-alert', per_page: 50 })).data.find((i) => i.title === titulo);
    if (d.accion === 'ok') {
      if (abierto) {
        await github.rest.issues.createComment({ owner, repo, issue_number: abierto.number,
          body: `## Recuperado\n\n${d.motivo}.\n\nCierro automaticamente.` });
        await github.rest.issues.update({ owner, repo, issue_number: abierto.number,
          state: 'closed', state_reason: 'completed' });
      }
      continue;
    }
    const recientes = runs.slice(0, 5).map((r) =>
      `- [${r.created_at}](${r.html_url}) [${r.event}, ${r.head_branch}]: ${r.status} ${r.conclusion || ''}`).join('\n');
    const cuerpo = `**Alerta automatica de cadencia (${v.wf})**: ${v.que} no corrio.\n\n${d.motivo}.\n\n` +
      'Ultimas corridas que entrego la API:\n\n' + (recientes || '(ninguna)') + '\n\nVerificar:\n' +
      '1. ¿El trabajo de cron-job.org de este workflow sigue activo y su historial muestra despachos aceptados (204)? ' +
      '(docs/audit_s142/CRON_EXTERNO_PASO_A_PASO.md, seccion 6)\n' +
      '2. ¿El workflow esta desactivado en Actions, o su archivo dejo de ser valido (startup_failure)?\n' +
      '3. ¿El token que usa cron-job.org sigue valido? (REGISTRO_CREDENCIALES.md; si vencio, callan todos los trabajos ' +
      'externos a la vez y el issue del disparador del NRT tambien deberia estar abierto)\n\n' +
      '(El cuerpo se refresca en cada chequeo sin notificar.) Generado por scripts/nrt_monitor_decision.js ' +
      '(vigilarCadencia).';
    if (abierto) {
      await github.rest.issues.update({ owner, repo, issue_number: abierto.number, body: cuerpo });
    } else {
      await github.rest.issues.create({ owner, repo, title: titulo, body: cuerpo, labels: ['nrt-alert', 'priority-high'] });
    }
  }
  return { sinDato };
}

module.exports = { decidir, describirFallas, decidirSombra, esCorridaDiaria, SOMBRA_DESDE, decidirAusencia, desdeConAlta, SOMBRA_34_DESDE,
  decidirSombra34, contarTrabajos,
  VIGILANCIA_34_DESDE, decidirDisparador, decidirCadencia, tituloCadencia, vigilarCadencia, VIGILADOS_CADENCIA,
  VIGILADOS_DEL_MONITOR };
