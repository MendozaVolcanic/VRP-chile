# Cron externo del NRT: paso a paso (S142)

> ⚠️ **S220**: este documento ya no es sólo del NRT. La sección 6 trae los tres trabajos nuevos de cron-job.org
> (`nrt-monitor.yml`, `nrt-healthcheck.yml`, `swir-diario.yml`) y la sección 7 el aviso del header
> `X-GitHub-Api-Version`. El horario de la sección 2 (`10 1-12`) quedó atrás: el NRT se despacha cada hora las 24 h
> desde el 2026-12-09 18:10 UTC.

Decisión de Nicolás en S142: **opción A** de `docs/audit_s141/NRT_CRON_EXTERNO.md` (servicio externo que
dispara `workflow_dispatch`), dejando el cron de GitHub como respaldo. Este documento es lo que falta para
activarlo. La parte con credenciales la haces tú: yo no creo cuentas ni tokens, y el valor del token no
se escribe en ningún archivo del workspace.

## Por qué (el fenómeno)

El cron declarado en `nrt.yml` no es un reloj propio: GitHub crea el evento programado con una mediana de
56 min de atraso y funde franjas, así que hoy hay ~4,75 corridas diarias de las 12 declaradas
(`experiments/_s141_cron/atraso_despacho.json`). No se pierden datos, porque cada corrida reprocesa siete
días, pero una anomalía de madrugada puede llegar al dashboard horas tarde. Un `workflow_dispatch` nace en
el momento de la llamada y arranca en ~3 s.

## 1. Token (lo haces tú, en GitHub)

1. GitHub, Settings, Developer settings, Personal access tokens, **Fine-grained tokens**, Generate new token.
2. Nombre: `vrp-chile-cron-externo`. Expiración: 90 días (anótala).
3. Resource owner: `MendozaVolcanic`. Repository access: **Only select repositories**, sólo `VRP-chile`.
4. Permisos del repositorio: **Actions: Read and write**. Nada más (Metadata: Read queda puesto solo).
5. Copia el token. No lo pegues en ningún chat ni archivo del workspace.

## 2. Trabajo en cron-job.org (lo haces tú)

1. Crea la cuenta en https://cron-job.org (gratuita) y un cron job nuevo.
2. **URL**: `https://api.github.com/repos/MendozaVolcanic/VRP-chile/actions/workflows/nrt.yml/dispatches`
3. **Horario**: personalizado, expresión **`10 1-12 * * *`**, zona **UTC** (cada hora de 01:10 a 12:10, doce
   corridas al día). ⚠️ **Cambiado en S150** (antes `10 1-23/2 * * *`, cada 2 h todo el día): medido sobre el
   1-sep al 2-oct de 2026, todas las pasadas nocturnas que usa el pipeline se adquieren entre las 00 y las 08
   UTC (MODIS 00 a 02 y 07 a 08, VIIRS 04 a 07) y NASA las publica 1,4 a 3,5 h después, o sea entre las 01:30
   y las 12:00 UTC. Cada hora en esa franja da las mismas doce corridas diarias que hoy declara `nrt.yml`,
   concentradas donde llegan los datos; una simulación sobre los pares de latencia estima la mediana en
   2,4 a 2,9 h (contra 3,1 a 3,4 h con cada 2 h; MIROVA, 2,77 h). Medir después, no creerle a la estimación.
   El cron de GitHub (`0 */2`) sigue como respaldo.
   ⚠️ **Cambiado de nuevo desde el 2026-12-09 18:10 UTC** (S217; medido en S220): el trabajo despacha cada hora
   las 24 h, en el minuto 10 (todas las horas con despacho desde ese instante en la API de GitHub). El texto de
   arriba se conserva como historia. El vigilante del disparador (`decidirDisparador` en
   `scripts/nrt_monitor_decision.js`) cuenta las 24 h desde S220.
4. Pestaña Advanced:
   - Request method: **POST**
   - Headers:
     - `Accept: application/vnd.github+json`
     - `Authorization: Bearer <el token del paso 1>`
     - `X-GitHub-Api-Version: 2022-11-28`
   - Request body: `{"ref":"main"}`
5. Guarda y usa "Test run". GitHub responde **204 No Content** si funcionó.

## 3. Verificación (me la puedes pedir a mí)

- Justo después del test: `gh run list -R MendozaVolcanic/VRP-chile --workflow nrt.yml --limit 3` debe
  mostrar una corrida con evento `workflow_dispatch` creada en ese minuto.
- A la semana: `python scripts/medir_atraso_despacho_nrt.py --n 60` y comprobar ~12 corridas diarias en total
  y el healthcheck con el dato del Tier A a menos de 3 h.
- S150: el monitor del NRT ya cuenta las corridas `workflow_dispatch` (`scripts/nrt_monitor_decision.js`); antes
  solo miraba las `schedule` y no habría visto las del disparador externo.
- La latencia "después" se mide con scripts que hoy viven fuera del repo
  (`first_seen.py`, `pair.py`): conviene traerlos al repo antes de medir.

## 4. Qué pasa si falla o vence

El disparador deja de llamar y la latencia vuelve a la del cron de GitHub, que sigue declarado. **No se
pierden datos.** Dos corridas cercanas no se pisan: el grupo `push-main` las serializa y el store no duplica
records. El token está anotado en `REGISTRO_CREDENCIALES.md` §2 (sin el valor), con su vencimiento.

## 5. Lo que NO cambia

`nrt.yml` no se toca: ya acepta `workflow_dispatch` y conserva su `schedule`. Por eso no aplica A45 (no hay
cambio en el pipeline, el perfil ni el workflow).

## 6. Tres trabajos más: el monitor, el chequeo de salud y la capa SWIR (S220)

### Por qué

El cron de GitHub no es sólo lento con el NRT: la auditoría S219 midió que entrega cerca del 22 % de los disparos
programados de todo el repositorio. Tres workflows con hora dependían sólo de él y nadie se enteraba cuando no
corrían: `nrt-monitor.yml` (el que avisa si el NRT falla, si faltan las sombras y si el disparador externo calla),
`nrt-healthcheck.yml` (el único aviso por datos viejos, satélite callado y token de Earthdata por vencer) y
`swir-diario.yml` (la capa SWIR de día; el 2026-12-11 su cron de las 04:40 UTC no llegó en todo el día). Aprobado por
Nicolás el 2026-12-11: pasan a disparo externo como el NRT y las sombras. Sus cron de GitHub quedan como respaldo.

Desde S220, además, `vigilancia-cadencia.yml` abre un issue (`Cadencia: <workflow> sin corrida en <N> h`, etiqueta
`nrt-alert`) si alguno de los tres no tiene una corrida terminada en su ventana, contando las programadas y las
despachadas. No tiene cron: corre al terminar cada corrida del NRT. Hasta que estos tres trabajos existan, esos
issues se van a abrir: es la degradación del cron haciéndose visible, no una falla nueva.

### Orden: primero los trabajos, después el merge

Antes de mergear el PR de S220, crea los tres trabajos (abajo) y prueba cada uno con «Test run». La vigilancia de
cadencia empieza a contar con la primera corrida del NRT que termina después del merge, y mira hacia atrás: si en ese
momento un workflow no corrió en su ventana, abre el issue de inmediato. Con el cron de GitHub solo, el monitor pasa
pocas veces al día, así que sin los trabajos hay que esperar issues que se abren y se cierran solos más de una vez
al día.

Si se mergea antes, o si un trabajo se apaga después, estos son los issues que aparecen (etiqueta `nrt-alert`):

| Issue | Se abre cuando | Se cierra solo cuando |
|---|---|---|
| `Cadencia: nrt-monitor.yml sin corrida en 8 h` | el monitor no terminó ninguna corrida en main en 8 h | termina una corrida del monitor (programada o despachada) |
| `Cadencia: nrt-healthcheck.yml sin corrida en 26 h` | el chequeo de salud no corrió en 26 h | termina una corrida del chequeo |
| `Cadencia: swir-diario.yml sin corrida en 26 h` | la capa SWIR no corrió en 26 h | termina una corrida de SWIR, verde o roja |
| `Cadencia: barrido-nrt-standard.yml sin corrida en 192 h` | el barrido semanal de records NRT a Standard no terminó ninguna corrida en serio en 192 h (una semana más 24 h; un despacho en seco no cuenta) | termina una corrida del barrido que no sea en seco |
| `Cadencia: barrido-huecos.yml sin corrida en 192 h` | (S235) el barrido semanal de huecos (domingos 20:43 UTC) no corrió en 8 días: nadie vuelve a buscar las pasadas de 9 a 30 días atrás que quedaron sin medir | termina una corrida del barrido, programada o despachada |
| `Cadencia: pages-deploy.yml sin corrida verde en 4 h` | (S223) el sitio publicado no tuvo ningún despliegue VERDE en 4 h; una corrida roja no cuenta, porque deja el tablero con los datos de la última vez | termina un despliegue verde |
| `Cadencia: vigilancia-pages.yml sin corrida en 5 h` | (S223) la revisión del sitio servido no terminó en 5 h (corre tras cada despliegue verde; los del bot la piden con un job propio) | termina una revisión |
| `Cadencia: reproc-watchdog.yml sin corrida en 30 h` | (S223) el vigilante de reprocesos no corrió en 30 h (cron de GitHub cada hora; en 30 días llegó unas 2,5 veces al día) | termina una corrida del vigilante |
| `Cadencia: aviso-protegidas.yml sin corrida en 32 h` | (S241) el aviso diario de alertas de MIROVA de 1 MW o más que no publicamos no corrió en 32 h; reemplaza a las vigilancias de la guardia K, retiradas | termina una corrida de ese aviso |
| `Cadencia: vigilar-osf-mirova.yml sin corrida en 216 h` | (S223) la vigilancia semanal del OSF de MIROVA no corrió en 9 días | termina una corrida |
| `Cadencia: audit-weekly.yml sin corrida en 192 h` | (S223) la auditoría semanal de paridad no corrió en 8 días | termina una corrida |
| `Cadencia: controles-datos.yml sin corrida en 192 h` | (S236) los controles semanales de los datos publicados no corrieron en 8 días: nadie recalcula si los records son coherentes | termina una corrida, tras la auditoría semanal, por su cron o a mano |
| `Cadencia: laboratorio-nhi.yml sin corrida en 36 h` | (S231) la serie diaria del laboratorio NHI (Sentinel-2 y Landsat, no toca el tablero operacional) no corrió en 36 h; corre tras la sombra de los preliminares (11:01 UTC; S241), con cron de respaldo a las 15:23 UTC | termina una corrida, verde o roja (una roja abre su propio issue) |
| `Cadencia: cobertura-sombra-34.yml sin corrida verde en 36 h` | (S235) la publicación de las pasadas no medidas de la sombra de los 34 no terminó verde en 36 h; sin ella la alarma de pasadas perdidas queda ciega | termina una corrida verde |
| `Cadencia: sync-mirova-csv.yml sin corrida verde en 6 h` | (S243) la copia de la tabla de MIROVA no se actualizó en 6 h: el tablero puede decir «sin publicación de MIROVA» donde sí la hubo | termina una corrida verde |
| `Cadencia: comparacion-via-k.yml sin corrida verde en 36 h` | (S243) la comparación diaria con MIROVA no terminó verde en 36 h; corre tras la sombra de los preliminares, con cron de respaldo a las 23:25 UTC | termina una corrida verde |
| `Cadencia: sectores-laboratorio.yml sin corrida verde en 36 h` | (S243) la serie diaria de calor por sector (laboratorio) no terminó verde en 36 h; corre tras la misma sombra, con cron de respaldo a las 14:37 UTC | termina una corrida verde |
| `Cadencia: vigilancia-cadencia.yml sin corrida en 3 h` | la abre `nrt-monitor.yml` si la vigilancia misma no corrió en 3 h (por ejemplo, si alguien renombró `nrt.yml`) | la vigilancia vuelve a correr al terminar una corrida del NRT |

En cada caso el issue se cierra solo: la vigilancia siguiente que vea una corrida dentro de la ventana deja un
comentario «Recuperado» y lo cierra. Mientras sigue abierto, su cuerpo se refresca sin notificar. Justo después del
merge, el último de la tabla puede abrirse un momento si el monitor pasa antes de la primera corrida de la vigilancia;
se cierra solo en la hora siguiente.

### Cómo crearlos

Igual que el del NRT (sección 2, pasos 1, 4 y 5). Sirve el **mismo token**: es de grano fino, con `Actions: Read and
write` sobre `VRP-chile`, y eso alcanza para despachar cualquier workflow del repositorio. Nunca pegues su valor en un
archivo ni en un chat. Ojo: con este cambio un solo token mueve seis trabajos (NRT, dos sombras y estos tres); si
vence o se rota mal, callan todos a la vez. La fila del token en `REGISTRO_CREDENCIALES.md` debe decirlo.

En los tres: método **POST**, los mismos headers del NRT (`Accept: application/vnd.github+json`,
`Authorization: Bearer <el token>`, `X-GitHub-Api-Version: 2022-11-28`; ver la sección 7), cuerpo **`{"ref":"main"}`**
y zona horaria **UTC**. Ninguno de los tres pide `inputs` obligatorios: SWIR usa sus valores por defecto (10 días de
Sentinel-2, 30 de Landsat), los mismos de su cron.

| Trabajo | URL | Horario (UTC) | Por qué ese horario |
|---|---|---|---|
| Monitor del NRT | `https://api.github.com/repos/MendozaVolcanic/VRP-chile/actions/workflows/nrt-monitor.yml/dispatches` | `30 0,6,12,18 * * *` (00:30, 06:30, 12:30 y 18:30) | El mismo de su cron (`30 */6`): las reglas del monitor (3 fallas, 26 h de las sombras) están pensadas para un chequeo cada 6 h. El minuto 30 no choca con el NRT (minuto 10) ni con las sombras. Su vigilancia de cadencia alerta a las 8 h sin corrida. |
| Chequeo de salud | `https://api.github.com/repos/MendozaVolcanic/VRP-chile/actions/workflows/nrt-healthcheck.yml/dispatches` | `0 12 * * *` (12:00) | El mismo de su cron. A esa hora NASA ya publicó las pasadas nocturnas del día (entre 01:30 y 12:00 UTC, sección 2), así que si una noche no llegó se ve ese mismo día. Alerta de cadencia a las 26 h. |
| Capa SWIR | `https://api.github.com/repos/MendozaVolcanic/VRP-chile/actions/workflows/swir-diario.yml/dispatches` | `40 4 * * *` (04:40) | El mismo de su cron: las pasadas de día de Sentinel-2 y Landsat sobre Chile son cerca de las 14:30 UTC, y a las 04:40 del día siguiente ya están publicadas. Minuto que no usa ningún otro trabajo. Alerta de cadencia a las 26 h. |

Después de guardar cada uno, «Test run» tiene que dar **204 No Content**, y
`gh run list -R MendozaVolcanic/VRP-chile --workflow <archivo> --limit 3` tiene que mostrar una corrida
`workflow_dispatch` de ese minuto. Un despacho de prueba no hace daño: el monitor y el chequeo son idempotentes, y SWIR
salta las escenas ya registradas.

### Opcional: el barrido semanal NRT a Standard (S220)

`barrido-nrt-standard.yml` corre los miércoles a las 21:17 UTC con el cron de GitHub y la vigilancia de cadencia
alerta si en 192 h no terminó ninguna corrida en serio (tabla de arriba). No necesita trabajo externo para quedar
vigilado: en la semana que midió la auditoría S219, los tres cron semanales del repositorio llegaron, con 5,4 a 14,6 h
de atraso. Si el issue se abre más de una vez, conviene un cuarto trabajo, igual a los de arriba, con dos diferencias:

| Trabajo | URL | Horario (UTC) | Cuerpo |
|---|---|---|---|
| Barrido NRT a Standard | `https://api.github.com/repos/MendozaVolcanic/VRP-chile/actions/workflows/barrido-nrt-standard.yml/dispatches` | `17 21 * * 3` (miércoles 21:17) | `{"ref":"main","inputs":{"en_seco":false}}` |

El cuerpo **tiene que** llevar `"en_seco":false`: el valor por defecto del despacho es en seco (sólo lista y no baja
nada), y una corrida en seco no cuenta para la vigilancia. «Test run» de este trabajo corre el barrido en serio
(puede bajar Standard y subir JSON), lo que no hace daño cualquier día salvo el domingo, cuando el barrido de huecos
escribe los mismos archivos. Después del «Test run», la corrida tiene que llamarse en Actions «Barrido NRT a
Standard», sin «(en seco)»: así se comprueba que el cuerpo llegó bien.

### Cuánto gana la alerta del disparador del NRT

Simulación con despachos a las hh:10 las 24 h, el disparador muerto a cada hora del día y el monitor pasando a las
00:30, 06:30, 12:30 y 18:30 (script de simulación de la sesión S220 que corre `decidirDisparador` de antes y de
ahora minuto a minuto durante 48 h tras cada muerte): con el código de antes
la regla pasaba a alerta entre 2,5 y 14,5 h después de la muerte, y el primer chequeo del monitor en alerta llegaba
hasta 19,5 h después; con el de S220, la regla pasa a alerta a las 2,5 h siempre y el primer chequeo llega a más
tardar 7,5 h después. Eso supone que el monitor corre a su hora. Si muere todo cron-job.org (cuenta o token), el
monitor también vuelve al cron de GitHub; entonces el primer aviso lo da la vigilancia de cadencia al terminar la
siguiente corrida del NRT por cron de GitHub, que ve al monitor sin corrida en 8 h.

### Un trabajo que sobra: la sombra de los 11 (S241)

`sombra-codigo-mirova.yml` se retiró (aprobado por Nicolás el 2026-12-26). Su trabajo de las 11:40 UTC en cron-job.org ya
no hace falta y sólo tú puedes borrarlo. Mientras exista no hace daño: el despacho corre unos segundos, sin credenciales,
y termina verde. Después de borrarlo, el archivo del repositorio también se puede borrar.

## 7. El header `X-GitHub-Api-Version` tiene fecha de término

Los trabajos usan `X-GitHub-Api-Version: 2022-11-28`. Según la página de versiones de la API de GitHub
(https://docs.github.com/en/rest/about-the-rest-api/api-versions, leída el 2026-12-11), esa versión deja de tener
soporte el **2028-03-10**. Desde ese día, una llamada que la pida recibe **410 Gone**: los seis trabajos dejarían de
despachar a la vez y sólo quedaría el cron de GitHub. La versión vigente es `2026-03-10`. Antes de esa fecha hay que
cambiar el header en todos los trabajos y comprobar con «Test run» que el despacho sigue respondiendo como se espera;
no lo comprobé con la versión nueva, así que el código de respuesta con ella es SIN DATO. Para los trabajos nuevos de
la sección 6 conviene usar ahora el mismo header que los que ya funcionan, y migrar todos juntos.
