# Bloque de arranque S234 (escrito por S233, 2026-12-23 02:55 UTC)

S233 coordinó desde las 14:40 UTC del 2026-12-22 y cerró por contexto. El computador estuvo suspendido entre las 19:31 y las 02:40 UTC.
Bitácora: `C:\vrp-trabajo\temporales\s233\NOTA_VIVA.md`. Informe al dueño: `C:\vrp-trabajo\temporales\s233\INFORME_NICOLAS_S233.md`.
Traspaso local, con lo que no va al repo: `C:\vrp-trabajo\temporales\s233\TRASPASO_LOCAL.md`. **Verificar todo antes de creerlo.** El estado se fijó con trabajo en curso (sección b).

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| main | ficha v1.347 | #1407 (v1.345), #1408 (v1.346), #1409 (v1.347), mergeados el 2026-12-22 |
| Copia local de git | reempaquetada: `.git/objects` de 11 a 1,5 GB | 205.223 objetos, 0 faltantes; refs iguales; `git fsck --connectivity-only` 0 |
| Consultas a mirovaweb.it | antes 62.200 al día (21-dic); después 2.726 en 10 h, unas 6.500 al día | `D:\vrp-trabajo\temporales\s232_apertura\despues.py`; falta el día completo |
| NRT | verde desde las 17:10 UTC del 22-dic; rojo a las 14:10 y 16:10 | runs 51078391983 y 51105566270: 401 intermitente de NASA |
| Sombra de los 34 | sin verde desde el 20-dic (#1396) | run 51154237769: Antuco, Quetrupillán, Yanteles, Reclus |
| Disco | C: 12 GB, D: 12 GB | crítico bajo 3 GB |

## b. Sesiones vivas y trabajo en vuelo

| Sesión | Id | Qué falta |
|---|---|---|
| nhi-plan | local_07a0126c-89f0-43c1-b9aa-c19268d04867 | PR de Landsat de Chillán (rama s233-nhi-chillan-landsat, 3fefcfd04) y PR-A (s231-nhi-tablero, b10dfe56f). Ambas están en el remoto (comprobado 02:55 UTC); lo que falta por PR está arriba en `C:\vrp-trabajo\temporales\s231\nhi_plan\NOTA_VIVA.md`. Después la variante NHI, con verificador |
| diahist-antes-sep | local_c18e64fd-c8ff-4440-a9ea-82db668b25fe | Tandas A, B y C verdes (60, 49 y 36). Run 51230447272 en cola, creo que es la D: comprobarlo. Falta consolidar, veredicto e integración |
| otro-observatorio | local_a9161291-a373-4418-9ba3-d59b90c01fca | Informe a medio escribir en `C:\vrp-trabajo\temporales\s232\apertura\otro_observatorio\`; la app la mostraba esperando una respuesta |
| alta-resolucion-plan | local_a91fa1f2-08cf-4f13-93e8-29405b27e579 | Terminó sus dos pruebas; espera la decisión 2. La app la mostraba esperando una respuesta |

Turnos de ficha: el primero que esté listo toma v1.348. USGS M2M: una sola carga a la vez; hoy la usa nhi-plan. El token del NRT lo comparte el día histórico:
una tanda a la vez, y si aparece un 401 repetido, parar.

**Anidado.** El dueño quiere las sesiones de trabajo anidadas bajo la coordinadora y sin secciones aparte. Claude no puede anidar una sesión que ya existe: sólo quedan anidadas las
que inicia la propia coordinadora y no se separan. Por eso, cuando cada sesión de la tabla llegue a un corte natural, S234 inicia su continuación y archiva la antigua.

## c. Decisiones del dueño

| # | Pregunta | Recomendación |
|---|---|---|
| 1 | R9FW-111: publicar lo procesado aunque el NRT falle después | Sí, primero. El 22-dic pasó dos veces: 4 volcanes y 3 volcanes, una hora de atraso cada vez |
| 2 | Ficha de laboratorio con Landsat nocturno de onda corta | Sí, sólo para ubicar calor en cráteres conocidos; no mide potencia |
| 3 | Comparar nuestro NHI con el original en Google Earth Engine | Sí. El dueño tiene cuenta y falta que inicie sesión; guion en `C:\vrp-trabajo\temporales\s231\nhi_gee\`, nunca corrido |
| 4 | `CLAUDE.md` línea 56: dice que calzan 48.360 filas | Corregir: 48.334 de 48.360; las otras 26 son de VIIRS 750 a más de 50 grados |
| 5 | Diurnas de Chillán (#1399, #1401, #1402) | Aceptarlas como límite, con la causa sin identificar. No anotarlas como juzgadas antes |
| 6 | Titular del código (`NOTICE`) | Consultarlo; sin eso no hay licencia MIT adicional |
| 7 | Acta de la ronda 17 (12 decisiones) y de la 16 | Informe S232, sección 6.1 |
| 8 | Correo a USGS y pedido a GitHub Support | Los envía el dueño |

## d. Resultados de S233

1. **Coincidencia con MIROVA, 22-oct a 21-dic, por pasada.** Noche: 670 de 683 (98,1 %). Día: 115 de 123 (93,5 %). La auditoría semanal mezcla día y noche aunque su campo `criteria` diga «nocturnas».
   Script y salida: `experiments/_s232_portada/`.
2. **Landsat nocturno.** Villarrica NO PASA el criterio sellado (ubica 66 de 67; detecta 4 de 25 noches frías). Antuco, apagado: 0 de 213 en el cráter. Fuera del cráter hay píxeles falsos en 116 de 344 recortes.
   `C:\vrp-trabajo\temporales\s232\alta_resolucion\landsat_noche\apagado\INFORME.md`.
3. **Variante NHI de la lámina.** Sola NO pasa (nube gruesa en 7 tomas). Limitada a píxeles junto a calor v1.5 pasa: +318 píxeles en 89 de 327 tomas. Irá como opción apagada. Falta verificador.
4. **Landsat sin paginar.** `scene-search` cortaba en 1.000. Villarrica, Láscar y Caulle no perdieron escenas (comprobado por nhi-plan); Chillán sí.
5. **Centro de grilla.** El archivo público de MIROVA trae el centro de grilla de 182 volcanes (informado por otro-observatorio, sin comprobar por S233).

## e. Hipótesis

- CONFIRMADO: los 401 del 22-dic no son el token. Vence el 2027-01-22 y otros volcanes descargaron con él en las mismas corridas.
- SOSPECHA: la sombra sigue roja por la misma inestabilidad de NASA. S233 no abrió los logs del último run.
- SOSPECHA: el paquete de GitHub tiene el mismo defecto que tenía la copia local.
- DESCARTADO: NODD y geolocalización de NOAA como causa de las diurnas de Chillán (MIROVA calza con NASA en 19 de 20).

## f. Cerrado, no rehacer

Reempaquetado local; medición de consultas «antes»; crédito visible y portada; borrador público antiguo reemplazado; nulo de Landsat nocturno en volcán apagado.

## g. Lecciones

1. Una cifra de resumen se abre por sensor, por pasada o por noche, y por día o noche antes de citarla: el 99 % era un sensor, por noche y con día incluido.
2. El rótulo de un campo no prueba lo que contiene (`criteria`).
3. Dos sesiones en una misma rama: quien toma la rama lo dice y espera el acuse antes de empujar.
4. Un PR en borrador no se mergea: `gh pr ready` antes de esperar el CI.
5. Las esperas largas no corren con el computador suspendido: medir por ventana de tiempo, no por el momento del aviso.

## h. Prompt para S234

```
Eres S234, coordinadora del loop de VRP Chile y única dueña. Si naciste anidada, sepárate con detach_session("self").
1. Lee tasks/BLOQUE_ARRANQUE_S234.md y C:\vrp-trabajo\temporales\s233\TRASPASO_LOCAL.md. Comprueba: ficha de main, PR, NRT, disco, worktrees y run 51230447272.
2. Avisa tu id a las cuatro sesiones de la sección b. Lo que digan se verifica. Las continuaciones las inicias tú, para que queden anidadas; no crees secciones.
3. Mide las consultas a MIROVA del 23-dic completo (comando en el traspaso local) y corrige el README de mirova-tif-archive, que dice «previsto».
4. Lleva las decisiones de la sección c al dueño. Si aprueba R9FW-111: plan, prueba roja primero, verificador limpio en otro modelo, ficha al mergear.
5. Sigue la cola de fichas desde v1.348 y mide el sitio tras cada despliegue.
Reglas: A45, A47, git add por archivo, español de Chile, sin guiones largos ni la palabra vetada para máximos, rutas absolutas, nada de citas del dueño ni de contactos externos en git.
Bitácora: C:\vrp-trabajo\temporales\s234\NOTA_VIVA.md. Cierra hacia 300 o 400 mil tokens; si no alcanza, escribe el bloque S235.
```
