# Preregistro: aviso de «foco nuevo» por celda o por sector (S222, P0 (2) del plan experimental S196)

Escrito y sellado antes de correr `foco_nuevo.py` sobre los datos reales. Lo que ya se sabía o se miró antes va en el
§7. Va al perfil experimental (pestaña Laboratorio), no a la réplica (`docs/MISSION.md`): no toca la detección, ni
`pipeline/`, ni nada publicado en la vista operacional.

## 1. Pregunta y por qué

Un volcán con una fuente térmica constante (el lago de lava de Villarrica, el cráter de Láscar, el lacolito de Cordón
Caulle) puede abrir un foco nuevo en otra parte del edificio: una fisura, un domo, una fumarola que se calienta. La
réplica publica una sola posición y una sola potencia por pasada, así que ese foco débil se pierde dentro de la
anomalía conocida (plan S196 §2b, mecanismo 1). La partición por sectores (#1323, #1326) ya dice dónde cae cada
alertado. La pregunta: **¿un aviso de «calor en una celda o un sector que estuvo callado» da una tasa que una persona
pueda revisar a mano, y esos avisos se juntan alrededor de episodios con fecha de terreno más que en tiempo tranquilo?**

Límite que se dice antes: el aviso sólo marca focos que el detector de producción ya alertó. Un foco escondido por el
umbral (mecanismos 2 y 3 del §2b) nunca lo dispara; eso lo trata el P0 (4).

## 2. Datos

- `data/mirova_equivalent/<Volcan>.json` de los 11 Tier A en `origin/main` `bbed6f6ab01fbaa6826030291dc6cc1e26e41f68`
  (worktree `D:\vrp-trabajo\worktrees\p0_2`, rama `s222-p0-2-foco-nuevo`), `config/areas_laboratorio.yaml` y
  `volcanoes.yaml` del mismo commit.
- Sólo records de la vía (`via_codigo_mirova` true), desde 2025-02-15, nocturnos (`particion.es_nocturna`: dayflag 0 y
  Sol bajo el horizonte), los tres sensores juntos, sin escenas con `motivo_vacio`.
- Noche = fecha UTC menos 12 h (`particion.noche_de`). Noche observada = al menos una pasada nocturna válida.

## 3. Definición del aviso (código: `foco_nuevo.py`)

- **Unidad celda**: casilla de 1 × 1 km en coordenadas locales desde el cráter; su vecindad es el 3 × 3 de casillas
  (el centro de un mismo píxel cambia de casilla entre pasadas).
- **Unidad sector**: el área de `particion.Areas.asignar`: cráter, cada campo geotermal por separado, agua,
  vegetación, flanco, resto. Su vecindad es él mismo.
- **Inicio** de la unidad u en la noche d: u alerta en d; ningún alertado en la vecindad de u en las N noches previas;
  al menos N/2 de esas N noches observadas; y la vecindad de u alerta en al menos **M** noches distintas de
  [d, d + K − 1], con **K = 7** (d cuenta).
- **Aviso**: en celda, las celdas con inicio en la misma noche unidas por vecindad 8-conexa son un aviso; en sector,
  cada sector con inicio es un aviso. La noche del aviso es d (la de su primer calor); la de disparo, la M-ésima.
- **Noche evaluable**: d entre la primera noche + N y la última noche − (K − 1), con su base observada al menos N/2.
- **Barrido**: N ∈ {30, 60, 90} noches, M ∈ {1, 2, 3}, las dos unidades: 18 combinaciones.
- **Tasa** de un volcán = avisos / (noches evaluables / 30,4375), en avisos por mes.

## 4. Vara

**Episodios con fecha de terreno** (T0 nunca de satélite térmico), los mismos del estudio de anticipación, ya
sellados en `experiments/_s221_anticipacion/PREREGISTRO.md` §7 con sus fuentes en
`experiments/_s221_anticipacion/fuentes_episodios/EPISODIOS_FUENTES.md`:

| id | volcán | T0 | indicio |
|---|---|---|---|
| E1 | Nevados de Chillán | 2026-06-15 | explosiones de ceniza, sube a Amarilla |
| E2 | Nevados de Chillán | 2026-09-25 | incandescencia recurrente, inicio de la fase efusiva |
| E3 | Villarrica | 2026-06-03 | incandescencia aislada en cámaras |
| E4 | Villarrica | 2026-08-16 | incandescencia intermitente, lleva a Amarilla |
| E5 | Láscar | 2026-02-09 | columna de más de 1000 m en cámara |
| C1 | Tupungatito | 2026-02-01 | enjambre VT sin cambios en superficie (control) |
| C2 | Puyehue-Cordón Caulle | 2026-01-07 | enjambre VT, sólo sísmico (control) |

- Ventana del episodio: [T0 − 30, T0 + 60] noches (91). Evaluable si al menos la mitad de sus noches son evaluables.
- **Con aviso**: al menos un aviso cuya noche cae en la ventana.
- **Placebo** (por episodio): todas las ventanas de 91 noches del mismo volcán, corridas de a una noche, que no se
  solapan con ninguna ventana de episodio o control de ese volcán y tienen al menos la mitad de noches evaluables;
  p = fracción de ellas con tantos avisos o más que la del episodio. **CREÍBLE** si hay aviso y p < 0,10; **AZAR** si
  hay aviso y p ≥ 0,10; **SIN_AVISO**; **NO_EVALUABLE**; SIN_PLACEBO si no hay ventanas de placebo.
- **Controles**: C1 y C2 (enjambres sin superficie) y los volcanes sin episodio fechado en la ventana (Copahue, Llaima,
  Chaitén) no votan: se informan. En los controles, un CREÍBLE sería una alarma sobre el método.

## 5. Criterios y veredicto (por combinación)

- **C1 carga**: tasa media de los 11 volcanes ≤ 1,0 aviso por volcán y mes, y ningún volcán sobre 3,0.
- **C2 reducción**: tasa media ≤ la de la referencia (celda, N 30, M 1: la cuenta de `m0d` sin persistencia,
  extendida a toda la historia) dividida por 10. Es el «bajar un orden de magnitud» del plan S196 §2b.
- **C3 sensibilidad**: aviso en al menos 2 de los episodios E evaluables y en al menos la mitad de ellos.
- **C4 especificidad**: al menos 2 episodios E CREÍBLE.
- Veredicto: **UTIL_AVISO** si C1, C2, C3 y C4; **INVENTARIO** si C1 y C2 pero no C3 y C4 (tasa revisable, sin
  relación demostrada con episodios: sirve como lista de «zonas nuevas por revisar», no como aviso);
  **NO_REVISABLE** si falla C1 o C2.
- **Combinación recomendada**: la de mejor veredicto (UTIL_AVISO, luego INVENTARIO); a igualdad, más episodios
  CREÍBLE; luego M menor (aviso más rápido); luego N menor; luego celda antes que sector.
- **Qué haría útil o inútil mostrarlo en la pestaña Laboratorio**: UTIL_AVISO, se propone mostrar como aviso con su
  tasa; INVENTARIO, se propone mostrar sólo como lista de zonas nuevas para revisar a mano, sin llamarlo aviso ni
  colorearlo como alerta; NO_REVISABLE en las 18, no se muestra y se dice que la persistencia no alcanza.

## 6. Verificación

Un verificador limpio en otro modelo (subagente Sonnet, sin este contexto) relee el código contra este preregistro y
rehace por su cuenta, con un script propio, la tasa de al menos dos combinaciones y el estado de al menos dos
episodios. Sus discrepancias se informan; si encuentra un error de código, se corrige, se dice y se vuelve a correr
con una enmienda fechada (este archivo no se edita).

## 7. Lo que ya se sabía o se miró antes de sellar

- `experiments/_s196_plan_mejoras/salida_m0d_tasa_zona_nueva.txt`: con N 30, sin persistencia, sin vecindad en la
  base, 2026-03 a 2026-11, seis volcanes: Láscar 194 casillas nuevas, Lastarria 229, Isluga 192, Chillán 99, Cordón
  Caulle 38, Villarrica 38 (10 a 47 % pegadas a una ya alertada).
- Resultado del estudio de anticipación (`experiments/_s221_anticipacion/INFORME.md` §0 y §2.2): producción vio el
  primer calor del cráter de Chillán el 2026-05-18 (E1) y el 2026-09-04 (E2), y de Villarrica el 2026-05-10 (E3) y el
  2026-07-19 (E4), antes de T0; Láscar ya alertaba al empezar 2026. Esto anticipa que en E1 a E4 podría haber avisos
  en el cráter dentro de la ventana; no se miró ninguna celda ni sector.
- Esquema de los records (campos de `anomaly_pixels`; ningún `motivo_vacio` en Láscar) y fechas de la primera y la
  última pasada de Láscar (2025-02-15 y 2026-12-13).
- La prueba sintética `test_foco_nuevo.py` (7 casos, pasa): inicio tras silencio con persistencia, N que lo apaga, M
  que no alcanza, vecina no nueva, persistencia fuera de K, base sin mirar no evaluable, agrupación 8-conexa, sector
  sin vecindad y placebo.

## 8. Sello (2026-12-13, antes de correr sobre los datos reales)

sha256 (los de este archivo, en `PREREGISTRO.sha256`):

```
d305794b0bf4d4911b697f4151a95cb38277e35f1676922832f29bbf12684aa4  foco_nuevo.py
1ae1ceb361e45fe87fe9bb5ff1b533d568df3e76e6c18bbbcf0a68ff79203c39  test_foco_nuevo.py
```
