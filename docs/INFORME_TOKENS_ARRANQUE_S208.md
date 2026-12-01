# Cuánto cuesta arrancar una sesión de VRP Chile y qué conviene hacer (S208, 2026-12-01)

Pedido de Nicolás (2026-12-01): «cada vez que iniciamos sesión gastamos cerca de 200 mil tokens, quizás debemos ampliar
el margen de la sesión o ver cómo reducir eso sin perjudicar nuestro trabajo».

## En una pantalla

- **De los ~200 mil, unos 120 mil están cargados antes de que yo lea nada.** El primer turno de las últimas 8 sesiones de
  VRP Chile midió entre 112 y 120 mil tokens (S208: 119.700). `/retomar` agrega sólo 15 a 20 mil (a ~135 mil en el turno
  15); lo que sigue hasta 150 o 200 mil ya es trabajo.
- **Ese piso no es un gasto de arranque: se paga en cada turno.** Cada llamada relee el contexto entero, así que los 120
  mil van en los ~640 turnos de una sesión. En S207 y S204 el piso fue el **31 a 32 %** de todo lo procesado (75 y 84
  millones de 242 y 261 millones).
- **Ampliar el margen encarece, no ahorra.** Con el modelo medido del informe de compactación, cada 150 mil de umbral
  extra suben los tokens ~19 % por la misma cantidad de trabajo (550 mil: 382 M; 700 mil: 454 M; 900 mil: 551 M por 1.000
  turnos). Lo que de verdad cuesta reiniciar (13 turnos de `/cierre` al tope y 9 de `/retomar`) es ~10 % de una sesión.
- **Recortar el piso sí ahorra, pero poco: 3 a 5 %.** De los 120 mil, unos 85 a 90 mil los pone el entorno (instrucciones
  de la app, definiciones de herramientas, lista de skills) y aparecen igual en cualquier proyecto; lo propio de VRP son
  ~30 mil, y de eso se pueden quitar sin perder reglas unos 10 a 15 mil.
- **Recomendación:** mantener el cierre en 550 mil (o bajarlo a ~450 mil si se quiere ahorrar ~10 %), no subirlo;
  acortar el `CLAUDE.md` del proyecto y el `MEMORY.md` con punteros; desactivar los plugins de negocio que no se usan.
  Nada de esto se cambió: espera tu sí.

## 1. De dónde sale el piso (medido)

Primer turno (contexto antes de leer nada) del `.jsonl` de cada sesión, `input + cache_creation + cache_read`:

| Sesión | Primer turno | Máximo de los 15 primeros | Al final |
|---|---|---|---|
| S208 (esta) | 119.700 | 137.501 | (en curso) |
| S207 | 117.878 | 133.391 | 581.113 |
| S206 | 118.495 | 131.276 | 569.871 |
| S205 | 118.477 | 136.200 | 530.984 |
| S204 | 119.208 | 141.946 | 585.109 |

Otros proyectos en la misma semana (último `.jsonl` de cada carpeta): Fondos Concursables 81.307, Viajes 87.729,
Hipotecario 89.361, congreso 90.357, Goes 112 a 114 mil. **El entorno común pesa 81 a 90 mil**; VRP Chile suma unos 30 mil.

Lo propio de VRP que se carga en cada turno (caracteres medidos; tokens aproximados a 3 a 3,5 caracteres por token en
español con Markdown):

| Fuente | Caracteres | Tokens aprox. |
|---|---|---|
| `VRP Chile\CLAUDE.md` | 40.994 | 12 a 13 mil |
| `MEMORY.md` del proyecto | 18.138 | 5 a 6 mil |
| `Volcanologia\CLAUDE.md` | 3.308 | ~1 mil |
| `~\.claude\CLAUDE.md` (global, también en los demás proyectos) | 17.144 | ~5 mil |
| Avisos de hooks, estado de git, lista de carpetas de notas de sesiones (32 rutas en S208) | variable | 2 a 5 mil |

Del entorno común, lo que se puede tocar: la lista de skills (273 propias más ~95 de plugins de cuenta: ventas,
finanzas, legal, marketing, RR. HH., operaciones, producto) y servidores MCP sin usar. Las instrucciones de la app y
las definiciones de herramientas no se pueden recortar desde el proyecto.

## 2. Ampliar el margen o recortar (simulación)

`D:\vrp-trabajo\temporales\s208\tokens\simular.py` (salida al lado): 1.000 turnos de trabajo, crecimiento 1.835 tokens por
turno, `/retomar` de 9 turnos (+20 mil), `/cierre` de 13 turnos al tope (modelo de
`C:\Users\nmend\OneDrive\Escritorio\claude\INFORME_COMPACTACION_VS_CIERRE.md` §4).

| Piso | Corte 400 mil | Corte 550 mil (hoy) | Corte 700 mil | Corte 900 mil |
|---|---|---|---|---|
| 120 mil (hoy) | 315 M, 7,1 sesiones | **382 M, 4,5 sesiones** | 454 M, 3,3 | 551 M, 2,4 |
| 105 mil (recorte de 15 mil) | 304 M | 373 M | 445 M | 543 M |
| 95 mil (recorte de 25 mil) | 297 M | 367 M | 439 M | 537 M |

Por qué el umbral pesa más que el piso: el turno 600 de una sesión larga relee 550 mil o más; cortar antes hace que ese
turno se haga en una sesión nueva a 140 mil. El costo fijo de cambiar de sesión (los 22 turnos de cierre y retomar) se
amortiza rápido.

## 3. Opciones, con lo que se gana y lo que se arriesga

| Opción | Ahorro sobre el total | Riesgo para el trabajo | Recomendación |
|---|---|---|---|
| A. Subir `UMBRAL_MIN_POR_PROYECTO` de VRP a 700 o 900 mil | **-19 a -44 %** (gasta más) | Menos cierres, pero contexto muy lleno: el informe de compactación no midió mejor retención | **No** |
| B. Mantener 550 mil | 0 | Ninguno nuevo | Sí, si se valora la continuidad |
| C. Bajar a ~450 mil | ~10 % | Un cierre más cada ~1.000 turnos; cada `/retomar` caza afirmaciones viejas (3 de 5 en el informe), así que no es pérdida | Opcional |
| D. `CLAUDE.md` de VRP de 41 mil a ~18 mil caracteres: dejar el estado vigente de cada regla en una línea y mover las marcas «⚠️ S1NN» y su texto a `docs/CLAUDE_HISTORIA.md` (que ya existe para eso) | ~2 % | Bajo: las reglas siguen, con puntero; exige cuidar que ninguna regla vinculante pierda su línea | **Sí** |
| E. `MEMORY.md` de 18 mil a ~9 mil: estado previo y feedback viejo a los archivos de archivo que ya existen | ~1 % | Bajo | **Sí** |
| F. Desactivar plugins de cuenta que no se usan (ventas, finanzas, legal, marketing, RR. HH., operaciones, producto) | ~1 % | Ninguno en VRP; afecta a todos los proyectos | Sí, si no los usas en otro lado |
| G. `/retomar` más corto (no leer la bitácora entera, sólo el bloque de arranque) | ~0,5 % | Pierde el cruce con la bitácora | No vale la pena |

Con D, E y F juntos el piso baja de ~120 a ~105 mil: ~4 % menos tokens por sesión, sin cambiar el umbral.

## 4. Qué no se hizo

No se tocó ningún hook, `CLAUDE.md`, `MEMORY.md` ni configuración. Las cifras de tokens por archivo son aproximadas
(caracteres medidos, razón de 3 a 3,5); las del primer turno y de las sesiones completas son exactas del registro.
