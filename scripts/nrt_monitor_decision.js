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

function decidir(runs, ahoraMs, maxHoras) {
  const completas = (runs || [])
    .filter((r) => r && r.created_at && (CONCLUSION_VERDE.has(r.conclusion) || CONCLUSION_FALLA.has(r.conclusion)))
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

// S169 (P3-09 de experiments/_s169/audit_patrones/f3/INFORME_F3.md, en loop/activo). Vigilancia de la sombra
// «codigo MIROVA» (.github/workflows/sombra-codigo-mirova.yml, cron diario 15:00 UTC), probada en
// tests/test_monitor_sombra_s169.py y llamada desde nrt-monitor.yml.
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
const DISPARADOR_HORAS_UTC = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12];
const DISPARADOR_MINUTO = 10;

function esBot(r) {
  const a = (r && (r.triggering_actor || r.actor)) || {};
  return a.type === 'Bot' || String(a.login || '').endsWith('[bot]');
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
    .filter((r) => r && r.event === 'workflow_dispatch' && r.created_at && !esBot(r) &&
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

module.exports = { decidir, decidirSombra, esCorridaDiaria, SOMBRA_DESDE, decidirAusencia, desdeConAlta, SOMBRA_34_DESDE,
  VIGILANCIA_34_DESDE, decidirDisparador };
