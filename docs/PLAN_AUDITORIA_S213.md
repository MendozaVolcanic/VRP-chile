# Plan de la auditoría integral S213 (escrito por S212, 2026-12-06; lo ejecuta S213)

Pedido de Nicolás (2026-12-06, textual): «revisa si podemos generar una auditoria de todo el proyecto piensa tu que es
todo, para que no falte nada, codigos, visor, reglas etc, que busque posibles errores, formas de mejorar, cosas
faltantes y otras cosas que tu recomiendes generar un plan con skills, tenemos tokens de sobra para todo, necesitamos
hacerlo en paralelo si es posible, puedes iniciar sesiones nueva tu mismo, y que no estan anidadas».

Método: `C:\Users\nmend\OneDrive\Escritorio\claude\GUIA_MAESTRA_AUDITORIAS.md` (§4 frentes, §5 prompting, §6 del
hallazgo al arreglo) y `docs/PROTOCOLO_AUDITORIA_PROFUNDA.md` (técnicas T1 a T9 y registro de ejes). Molde operativo:
`docs/PLAN_AUDITORIA_S179.md` y sus scripts `experiments/_s179_audit/armar_prompts.py` y `armar_verificadores.py`.
Preámbulo que se pega entero: `docs/_prompts/PREAMBULO-AUDITOR.md` (la copia de `main`; revisarlo antes de lanzar).

## 0. En una pantalla

- **Por qué ahora.** La última auditoría completa es S179 (2026-11-11), 33 sesiones atrás (A51 pide una cada 20). Desde
  entonces cambió casi todo lo operacional: la vía en los tres sensores, 11 rondas de Codex, la sombra de los 34 que
  pasó a 42, el NRT acelerado, el cese de Terra y el tablero por sensor. Codex auditó el código del pipeline en
  profundidad; **lo que nadie miró de punta a punta** es el producto (tablero y visores), las reglas escritas contra lo
  que hace el código hoy, lo que vence solo con la fecha, y la paridad contra MIROVA con evidencia de otro sensor.
- **Siete frentes disjuntos**, cada uno con un eje que no repite el barrido general (regla de rendimiento: rinde el eje
  nuevo, no la profundidad). Dos olas de 4 y 3 sesiones en paralelo, cada frente en **su propia sesión de primer
  nivel** (no anidada), más un verificador con contexto limpio por frente y la síntesis en `docs/AUDIT_S213.md`.
- **Entregable para Nicolás**: un acta con las decisiones, recomendación por cada una, y la cola de arreglos con
  prueba que falle antes y verificador.

## 1. Base (fijada por hash)

Al lanzar la ola 1, S213 hace `git fetch` y fija `BASE = git rev-parse origin/main` (esperado v1.160 o más, con el acta
r11 mergeada) y la escribe en `experiments/_s213_audit/BASE.txt` con la hora del servidor. Cada informe declara esa
base. Lo que cambie en `main` durante la auditoría (por ejemplo, R11FY-102 en `store.py`) se rotula como posterior y se
mide aparte. Documentos del loop: rama `loop/activo` al mismo instante, en `BASE_LOOP.txt`.

## 2. Puerta de entrada: pendientes que cada frente hereda

Cada pendiente va al frente de su eje. Fuentes: §2 y §5 de `docs/AUDIT_S179.md` (lo que quedó sin verificar o
decidido sin hacer), las deudas declaradas de las actas de Codex rondas 1 a 11 (gravedad 1 y 2,
`docs/ACTA_CIERRE_AUDITORIA_CODEX_*.md`), `docs/MIROVA_DIVERGENCES.md` (D abiertas) y §d del bloque S213. S213 arma la
lista con un script (no a mano) en `experiments/_s213_audit/puerta_entrada.csv` antes de lanzar.

## 3. Los frentes

| Frente | Eje (último uso) | Qué mira | Skills que el auditor invoca | Línea base roja (tiene que reencontrarla) |
|---|---|---|---|---|
| **A. Tablero y visores como producto** | uso: promesa, supuesto, control (S131, 82 sesiones atrás) | `frontend/index.html`, `diario.html`, `mosaico.html`, `comparacion.html`, pestaña Laboratorio, KMZ, capas de agua, cobertura, preliminares (42), visor de radios; **en navegador real** (preview del repo) y en GitHub Pages; móvil y escritorio; qué ve el geólogo de turno a las 3 de la mañana cuando algo falla | `run` o el navegador interno, `playwright-expert`, `superpowers-systematic-debugging`, `dataviz` (gráficos) | nombres «Yate-Hornopirén» y «Corcovado-Yanteles» que chocan con Hornopirén y Yanteles (verificador #1195) |
| **B. Reglas y documentos contra el código** | declarado contra efectivo, T9 (S127) | `CLAUDE.md` (reglas científicas, geométricas, A1 a A119, arquitectura, constraints), `docs/MIROVA_DIVERGENCES.md` (D1 a D36), `docs/FICHA_SDA_VRP_CHILE.md` y la Resolución CPLT N°372, `docs/MISSION.md`, docstrings «POR QUÉ» de `pipeline/`; cada afirmación verificable sale CUMPLE, NO CUMPLE o SIN EVIDENCIA con su comando | `verify-claims`, `code-review`, `superpowers-systematic-debugging` | CLAUDE.md decía «los 34 restantes» con 44 en `volcanoes.yaml` (corregido en #1195: el instrumento tiene que verlo en la base anterior, `33927d5d8`) |
| **C. Vencimientos, dependencias e infraestructura** | por vencimientos (nunca usado en VRP) | `EARTHDATA_TOKEN` (50 días; `REGISTRO_CREDENCIALES.md`), cron-job.org, cron de GitHub, minutos de Actions, **peso del repo (13,7 GB y +264 MB por semana)**, CMR y LANCE (congelamientos, cambio de versión), earthaccess, ceses (Terra cumplido, **Aqua con huecos el 4 y 5-dic**, NOAA), GitHub Pages, concurrencia y timeouts de los workflows; **se mide simulando la ausencia**, no leyendo | `github-actions-docs`, `devops-engineer`, `monitoring-expert`, `investigacion` (avisos de NASA) | la tarde sin disparo en cron-job.org (MODIS de día espera 3,4 h) |
| **D. Paridad con MIROVA y evidencia exógena** | exógeno: TIF y KMZ por pasada, otro sensor (S131; 4 de 4 usos encontraron algo) | últimos 30 días, 3 sensores, 11 volcanes: alertas protegidas perdidas (lectura A), sobrepublicación, posición contra imágenes de MIROVA; discordancias contra SWIR de Landsat 8/9 y Sentinel-2 (repos `Landsat-v1`, `NHI-v1`, salida publicada, nunca su `data/` por disco) | `pandas-pro`, `data-analysis`, `statistical-analysis`, `scientific-critical-thinking` | Chillán 2026-11-28 21:10 (Standard con 16,45 MW, MIROVA RUTINA; R8FU-103) |
| **E. Censo de cierres** | por cierres (mayor rendimiento en proyectos con historia) | todo lo que dice cerrado, agotado, no reabrir, fiel, irreducible o FALSO desde S179 en docs, bloques, memoria y actas; cada uno VERIFICADO, EN PARTE, REFUTADO, SIN EVIDENCIA o «no era un cierre»; instrumento `experiments/_s145_censo_cierres/censo.py` (es un piso) | `verification-before-completion`, `scientific-critical-thinking`, `pyzotero` o `investigacion` si un cierre cita un paper | «A23: D9 viva sólo en la co-validación» frente al encabezado de D9 en `MIROVA_DIVERGENCES.md` (comprobar que el instrumento ve la tensión) |
| **F. Sombra de los 42, expansión a los 87 y laboratorio** | subsistema nuevo (nunca auditado entero) | `sombra-34.yml`, `revisar_sombra.py`, `vigilar_sombra_34.py`, grillas de los 44, vecinos, `historia_34`, rótulo preliminar, plan de los 87 (Antártica, monogenéticos, Isla de Pascua), costo de Actions; el experimental congelado: qué falta para el P0 y si sus pruebas siguen corriendo | `geopandas`, `python-pro`, `python-testing-patterns` | la vigilancia abre un issue falso con un volcán nuevo antes de su primera corrida (verificador #1195, gravedad 3) |
| **G. Magnitudes y unidades** | frente L (cadena de magnitud, S125) | toda constante que manda en `pipeline/` y `pipeline/profiles/*.yaml` con su unidad y su espacio (K, W m⁻² sr⁻¹ µm⁻¹, MW, km contra celdas, grados, fracción), umbrales de los tres sensores, coeficientes de Wooster, áreas de píxel; qué pasa con un rango chico, medio y grande | `python-pro`, `sympy` o `formula-derivation` si hay que rederivar | K1 −0,7 y piso de 750 en MODIS donde la Tabla 1 dice −0,8 y 0,01 (D36: declarado; el censo tiene que listarlo) |

Fuera de alcance: rehacer lo que Codex ya auditó y quedó verificado (rondas 1 a 11) salvo el delta posterior a su base;
la suite completa como hallazgo (sólo como instrumento).

## 4. Orquestación (sesiones paralelas de primer nivel)

- **S213 es la dueña** (orquesta, no audita). Antes de lanzar: verificar C: (estaba en 6,2 GB; bajo 5 GB, pedir a
  Nicolás reiniciar antes de lanzar; bajo 3 GB, parar), memoria comprometida, `BASE.txt`, `puerta_entrada.csv`, y
  armar los prompts con `armar_prompts.py` adaptado (preámbulo entero, bloque de autonomía, paradas, carpeta, rango de
  ID por frente: A 301+, B 401+, C 501+, D 601+, E 701+, F 801+, G 901+).
- **Ola 1**: A, B, D y E. **Ola 2**: C, F y G, apenas termine cualquiera de la ola 1 (tope 4 a la vez: el límite de la
  API se agota con 7 en una hora, guía §5).
- **Cada frente en una sesión nueva** con `mcp__ccd_session__start_session` (`initiation: "user_asked"`, `context:
  "fresh"`, sin worktree propio si sólo lee; con worktree en D: si corre scripts que escriben) y enseguida
  `mcp__ccd_session_mgmt__detach_session` con su id, para que quede de primer nivel como pidió Nicolás. Modelo:
  auditores Fable 5.2 a esfuerzo `high`; verificadores Opus 5.5 `high` (el otro modelo del que encontró).
- **Carpetas**: `experiments/_s213_audit/<frente>/` (informe, `hallazgos.csv` escrito con la biblioteca csv, scripts y
  salidas). Ninguna sesión de auditoría hace commit, push, merge ni despacha workflows; S213 commitea las carpetas.
- **Reglas de recursos**: una sola sesión corre pytest a la vez (memoria comprometida alta, MemoryError en S205);
  temporales y worktrees en D:; nada de credenciales de Nicolás (A71); `experiments/_s176_codex/` no se toca.
- **Corte del verificador** (fijado antes de lanzar): pasan por verificador todos los de gravedad 3 o más y todo hallazgo
  que sostenga una decisión aunque sea de gravedad baja; los de gravedad 1 y 2 sin verificar se publican con su conteo
  en la síntesis (son la puerta de la próxima auditoría).
- **Verificadores**: uno por frente, sesión nueva y de primer nivel, recibe sólo título y archivo:línea (sin el
  razonamiento del auditor), escribe sus caminos de ruptura con sha256 y hora antes de abrir nada.
- **Síntesis**: S213 escribe `docs/AUDIT_S213.md` sólo con veredictos de verificador, y un acta con decisiones y
  recomendación para Nicolás. Los arreglos van después, uno por PR, con prueba que falle antes y verificador limpio
  (guía §6), A45 donde toque.

## 5. Costo estimado

S179: cuatro auditores y cuatro verificadores. Aquí siete y siete: del orden del doble. Nicolás dijo que hay tokens de
sobra; el límite real es la tasa de la API (dos olas) y la memoria del computador (una suite a la vez).

## 6. Lo que decide Nicolás antes de lanzar

Nada: el pedido del 2026-12-06 autoriza el plan y el lanzamiento en paralelo. Sí conviene que **reinicie el computador
antes de la ola 1** (C: 6,2 GB y memoria comprometida 48 de 52,5 GB por procesos de otras sesiones).
