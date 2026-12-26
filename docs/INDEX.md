# Índice de documentos de VRP Chile

**Entra por [`README.es.md`](../README.es.md)** (o [`README.md`](../README.md), en inglés): dice qué es el sistema, cuánto coincide con MIROVA y
cómo se corre. Después, los demás de esta tabla, según lo que busques.

## Canónicos: lo que rige hoy

Son siete. Si otro documento los contradice, valen éstos.

| Documento | Qué responde |
|---|---|
| [`README.es.md`](../README.es.md) | Qué es, qué cubre, cuánto coincide con MIROVA y cómo citarlo. Es la única entrada |
| [`GUIA_CARPETAS.md`](GUIA_CARPETAS.md) | Qué hay en cada carpeta del repositorio |
| [`MISSION.md`](MISSION.md) | Qué se busca y las tres preguntas antes de tocar la detección |
| [`MIROVA_DIVERGENCES.md`](MIROVA_DIVERGENCES.md) | En qué nos diferenciamos de MIROVA; el estado de cada diferencia va en su encabezado |
| [`SINTOMAS.md`](SINTOMAS.md) | Qué está medido y qué cerrado para cada problema conocido. Se lee antes de proponer un cambio |
| [`FICHA_SDA_VRP_CHILE.md`](FICHA_SDA_VRP_CHILE.md) | Ficha pública de transparencia algorítmica (Resolución CPLT N°372) e historial de versiones |
| [`CLAUDE.md`](../CLAUDE.md) | Reglas de trabajo para quien modifica el proyecto, y dónde está el último traspaso |

Un documento nuevo se anota más abajo, en la misma sesión en que se escribe. A esta tabla entra sólo si reemplaza a uno de los siete.

## Evidencia: auditorías, resultados y guías

Cada fila vale para su fecha: dice qué se midió entonces, no lo que rige hoy. Ningún archivo se movió al reordenar este índice (S241). Las rutas
son relativas a `docs/`, salvo donde se indica.

| Doc | Qué es | Desde |
|---|---|---|
| archivo/README_HASTA_S231.md | Portada del repositorio hasta S231, histórica (STATUS de la sesión 6 y monitor.bat están en tasks/_archive_s80/) | S232 |
| **CLAUDE_HISTORIA.md** | **Copia íntegra del CLAUDE.md largo al commit `80aafc49e` con todas las marcas A113; el CLAUDE.md de la raíz es la versión operativa corta y remite acá con «(historia: …)». Leerlo antes de reabrir un frente cerrado o citar un número** | S173 |
| **S158_CODIGO_MIROVA_VS_VRP_CHILE.md** | **El código operacional de MIROVA para VIIRS 750 (OSF zm62w) comparado punto por punto con lo que corría en S158 (K). Desde S186 ese código es la producción en los tres sensores (D34); lo que la vía decide fuera de él está en D36 de MIROVA_DIVERGENCES.md** | S158 |
| **AUDIT_S218_LECTURA_INSUMOS.md** | **Auditoría S218 de la lectura de insumos (tras la saturación de I04 de S217): lo que leemos de MODIS, VIIRS 375, VIIRS 750, Sentinel-2 y Landsat contra la documentación oficial y contra una segunda fuente (SDR de NOAA, producto de fuego de NASA), píxel a píxel. 5 frentes y 3 verificadores limpios; 60 hallazgos, 14 verificados, 0 refutados. Lectura de producción sana en MODIS, VIIRS 750 y SWIR; el techo de #1279 no es cota inferior (#1282); saturación escondida en V375 y banda 7 de Landsat doblada, confirmadas en parte; guardia K con lecturas sesgadas; 44 records MODIS quedaron NRT. Plan e informes fuera del repo, en `D:\vrp-trabajo\temporales\s218\`** | **S218** |
| **AUDIT_S175.md** | **Auditoría S175 sobre el sistema corriendo después de la S160: 5 frentes con verificador de otro modelo (la vía MODIS «código MIROVA» en producción, VIIRS 375 contra MIROVA por volcán y por cenit, la identidad del pareo con MIROVA, decisiones y cierres S160 a S174, pendientes de S160). ⚠️ S175 VX (marca A113; el texto anterior decía que los aciertos «son la misma anomalía» y que la distancia del OCR «no sirve de vara», ver su §11.2): con la distancia de la tabla los aciertos no chocan en radio con nuestros píxeles, pero la identidad del foco no está medida (nulo 93 %); el recall por noche acepta otra pasada, la distancia del OCR discrepa de la tabla en el 19 % de las pasadas con ambas y el truncado del VRP es del OCR; un token mal pegado deja el NRT verde sin datos; la vigilancia de la guardia MODIS es ciega por volcán. Plan en `PLAN_AUDITORIA_S175.md`; informes en `experiments/_s175_audit/`** | **S175** |
| S175_AUDITORIA_RESULTADOS.md | Traspaso de la sesión de la auditoría S175: estado, PR en borrador, pendientes y qué repetir (con marcas A113 de lo cambiado después) | S175 |
| **AUDIT_S160.md** | **Auditoría S160, la primera diseñada con la guía maestra mejorada: los instrumentos de decisión (la regla con que se adoptó K aprueba un placebo al azar, pero K supera el margen y la adopción se sostiene; D18 y D22 cerrados sobre instrumentos ciegos), unidades y magnitudes (30 de 97 cúmulos de cumbre VIIRS 750 en 0,0 MW por el recorte a cero), dependencias que vencen (una plataforma callada deja el NRT en «Cobertura: completa») y cierres desde S146 (el reemplazo con K, #883, no llegó a los documentos rectores; 27 marcas A113). Abre `COLA_CAMPO.md`. Plan: `PLAN_AUDITORIA_S160.md`** | S160 |
| **AUDIT_S158.md** | **Auditoría contra el código operacional de MIROVA para VIIRS 750 (OSF zm62w, publicado el 2026-07-24): 6 frentes con una lente cada uno (traductor literal, historiador de decisiones, volcanólogo, estadístico de inferencia, metrólogo, escéptico de la fuente) y 3 verificadores limpios, más un oráculo en Python que reproduce la pasada de Etna del OSF. Hallazgo central: la brecha de magnitud es el fondo del VRP (en Etna, con los mismos 5 píxeles, toda la brecha). Gravedad 4: el A/B de D25 sin el 18-oct; cero gránulos se registra como cobertura completa. Plan en `PLAN_AUDITORIA_S158.md`; informes en `experiments/_s158_audit/`** | **S158** |
| **AUDIT_S155.md** | **Auditoría post-K (un día después de que el detector K entró a producción, #850): 5 frentes (propagación de K en los textos, lo que ve el operador, instrumentos, cierres medidos bajo C0, magnitud de Chillán en erupción) con un verificador limpio cada uno. Hallazgo central: la frontera C0/K de los datos es la fecha de observación 2026-09-18, no el merge (arreglada en #860). Gravedad 4: el auto-audit mezcla C0 y K, protegidas MODIS de Chillán sin detección ni instrumento, Chillán un nivel bajo MIROVA, cúmulo parcial en VIIRS 750 y MODIS. Informes en `experiments/_s155_audit/`** | **S155** |
| **_s153_fk_v2/README.md** (en `experiments/`) | ⚠️ **S186: K ya no es producción** (guardia desde el 2026-11-11; la vía «código MIROVA» corre en los tres sensores y la historia publicada es de la vía desde el 2026-11-12); esta fila es la evidencia de la adopción de K en su momento. **⚠️ Fila agregada S157 (propagación de K, `experiments/_s155_audit/frente_1_verif/INFORME.md` F1-13): faltaba en este índice. Evidencia de la adopción del detector K (sin el Test 1 integrado, conectiva `max`, banda 22 primaria en MODIS), que está en producción desde #850 (squash `34cea39e`, 2026-10-18 09:57:30 UTC; en los datos desde la observación del 2026-09-18). Regla de decisión aprobada antes del resultado: `experiments/_s151_prereg_fk_11/REGLA_ADOPCION.md` (#848). Ficha pública: `docs/FICHA_SDA_VRP_CHILE.md` v1.9. Estado anterior: tag `pre-s153-adopcion-k`** | **S153** |
| **AUDIT_S150.md** | **Auditoría S150 con un volcán en erupción (Nevados de Chillán) y tras un apagón de 5 días del NRT por token vencido: 4 frentes (operación, tablero en la erupción, magnitudes en erupción, instrumentos) + verificador limpio. Seis familias: el aviso no llega a una persona, MODIS en erupción (etiqueta far, tope D9 de 5 MW, detector ruidoso), magnitud en erupción (modo de un píxel), la línea de MIROVA del tablero sin OCR, instrumentos, infraestructura. Informes en `audit_s150/`; prueba de Chillán en `experiments/_s150_ndc/`** |
| **AUDIT_S149.md** | **Auditoría S149 para el plan final: 7 frentes + verificador limpio. Eje nuevo: conocimiento perdido o deformado al resumirlo (la regla de VIIRS del dueño resumida como corte de 0,5 MW; la tabla de terminado del 2026-09-14 sin puntero; el veredicto de S27 que fundó el Test 1 medido contra un literal sin Tests 2 y 3). Estado por sensor medido hoy, plan en cinco fases, metas contra la variabilidad de MIROVA, y las decisiones que quedan para Nicolás. Informes en `audit_s149/plan_final/`** |
| **AUDIT_S146.md** | **Auditoría S146 de los cierres, no del código: 5 frentes + verificador limpio en dos tramos, 17 afirmaciones verificadas, ninguna refutada, 13 con matiz. Hallazgo central: las rebajas no bajan a los hijos (MISSION.md y encabezados del catálogo siguen diciendo lo viejo). El Test 1 integrado y el test de temperatura de brillo no están en el paper. Detalle en `docs/audit_s146/`; plan en `PLAN_PARIDAD_POST_AUDITORIA_S146.md`** | **S146** |
| **AUDIT_S138.md** | **Auditoría integral S138: 6 ejes + verificador limpio. 16 hallazgos fundidos; 6 contradicciones entre fuentes (regla A51: se pausa el frente D21/D22 y se consolida). El fondo del anillo, no la compuerta, borra el cráter; la batería del Apéndice A no mide lo que dice; PyMuPDF no cura los operadores del PDF. Detalle por eje en `docs/audit_s138/`** | **S138** |
| **PLAN_AUDITORIA_S138.md** | **Plan de la auditoría S138: seis ejes en paralelo (cierres contra el PDF, matriz de conformidad desde el PDF, verificador de instrumentos S137, D21/D22 en VIIRS, la batería como instrumento, decisiones e higiene) + verificador limpio** | **S137** |
| **_s137/RESULTADO_FONDO_LOCAL.md** (en `experiments/`) | ⚠️ **S157**: el «ninguno cumple» cayó en S146 (con la vara corregida en A2 el mejor brazo da 9 de 9, encabezado de D21 en `MIROVA_DIVERGENCES.md`), y esa combinación entró a producción con K en #850. Texto original: **Batería del Apéndice A, 8 brazos: B22 + sin compuerta + fondo local + prosa = 5/6 y 3/3; hoy 6/6 y 0/3; ninguno cumple** | **S137** |
| _s137/RESULTADO_ETAPA_Y_FIGURAS.md (en `experiments/`) | La compuerta `bt > t_bg + 3 K` elimina el cráter de Villarrica (figura A6); sigma del dNTI de MIROVA medido en sus figuras (~0,0008); A2 detectado por el autor a 9,6 km | S137 |
| _s137/RESULTADO_SIGMA_DNTI.md (en `experiments/`) | La banda 21 fabrica el primer paso de MODIS: con B22 el sigma del dNTI cae 3,5 a 4,7× y el primer paso queda vacío en 80 de 84 escenas | S137 |
| _s137/EL_CIERRE_DE_S136_ES_CIRCULAR.md (en `experiments/`) | El corolario "sigma irrelevante" valía sólo bajo `min`, que S136 refutó | S137 |
| _s137/EL_AB_DE_D1_YA_ESTABA_CORRIDO.md (en `experiments/`) | El A/B de keep_peak corrió en S135; ningún brazo cumple; corrección de una recomendación propia | S137 |
| AUDIT_S134.md | El anillo y la paridad: posición del cúmulo → magnitud → paridad por pasada (F1), TIF MIROVA misma pasada (F2), mecanismo por etapa (F3), solape del barrido (F4), regla C (F5) | S134 |
| AUDIT_S131.md | Resultados + dashboard + utilidad OVDAS; 6 ejes (magnitud/ATBD, dashboard, T9, pendientes, TIF por pasada, otro sensor) | S131 |
| AUDIT_S128.md | Evidencia exógena: ángulo de vista, grilla desde KMZ, D2 medida, GAP #A reabierto | S128 |
| AUDIT_S127.md | Eje «declarado ≠ efectivo» (T9): 4 afirmaciones falsas, 3 guards | S127 |
| AUDIT_S125_PROFUNDA.md | Sub-reporte aislado en VIIRS375; rebaja de A82 | S125 |
| AUDIT_S124.md | Banda de paridad, filtro solar, D15/D16/D17 | S124 |
| PROTOCOLO_AUDITORIA_PROFUNDA.md | Las 9 técnicas validadas (T9 = declarado vs efectivo) | S124+ |
| AUDIT_S123.md | Auditoría integral 6 ejes | S123 |
| AUDIT_S122.md · AUDIT_S121_MEJORA_INTEGRAL.md | Anteriores (deuda docs; multi-modelo) | S121-S122 |

> ⚠️ **No hardcodear cuál es «la vigente» acá.** Este índice marcó S123 como VIGENTE
> durante cuatro sesiones mientras existían S124, S125 y S127, y ni S124 ni S125 estaban
> listadas. Es el mismo defecto que la propia AUDIT_S127 audita. Para saber cuál es la
> última: `ls docs/AUDIT_S*.md | sort -V | tail -1` (ojo, `sort -V`: el orden alfabético
> pone S99 después de S122).

| AUDIT_S119.md · AUDIT_S116.md · AUDIT_S105.md | Auditorías integrales anteriores (históricas) | S105-S119 |
| AUDIT_S86.md | Marco FPs: 95% son realidad física (A54) — matizado por A69/A82 | S86 |
| META_RULES_S80.md | Reglas meta M1-M9 + A56-A60 | S80 |
| SESSION_INDEX_CONSOLIDATED_S80.md | Ancla consolidada sesiones S1-S80 | S80 |
| SESSION_CLOSE_CHECKLIST.md | Checklist obligatorio de cierre de sesión | S20 |
| HYPOTHESIS_LOG.md | Log vivo de hipótesis confirmadas/refutadas | S17 |
| DATA_SOURCES.md | Inventario vivo de fuentes de datos | S17 |
| PAPER_PRIVADO.md | El manuscrito del paper (antes `PAPER_VRP_CHILE_DRAFT_S72.md` y `docs/paper/`) vive en un repo privado desde S173 | S173 |
| R2_GATES_BY_REGIME.md | Gates R2 por régimen térmico (operacional) | S70 |
| PROCESS_RULES_S33.md | Reglas de proceso R1-R8 (adopciones) | S33 |
| RESEARCH_WORKFLOW.md | Workflow bibliográfico del proyecto | S36+ |
| PAPERS_AUDIT.md | Audit vivo papers autoritativos vs código | S17 |
| MIROVA_DETAILED_CITATIONS.md | Citas detalladas MIROVA (referencia biblio) | S26+ |
| MIROVA_IMG_READING_GUIDE.md | Cómo leer imágenes/TIF de mirovaweb | S70+ |
| BEYOND_MIROVA_EXTENSIONS.md | Catálogo vivo extensiones beyond-MIROVA (EXT-*) | S99 |
| AUDIT_S103_OVERDETECTION_PCC_VILLARRICA.md | Diagnóstico vivo sobre-detección sistémica (A68) | S103 |
| AUDIT_S103_PRE_VIIRS.md | Auditoría profunda pre-flip nadir VIIRS | S103 |
| AUDIT_S104_SYSTEMIC_DIVERGENCE.md | Diagnóstico vivo divergencia sistémica | S104 |
| AUDIT_S104_VIIRS_POSITION_OFFSET.md | Diagnóstico vivo sesgo topográfico MIR (A69) | S104 |
| S103_S2_VIIRS750_PATHD_PREP.md | Prep frente path D (§2, abierto) | S103 |
| AUDIT_S108_AB_MODIS_VEREDICTO.md | Veredicto vivo: fix §2 magnitud MODIS (fondo-local) REFUTADO | S108 |
| AUDIT_S108_ESTADO.md | Estado global vivo vs MIROVA por sensor (gap MODIS 10.8%, ratio VIIRS 0.5×) | S108 |
| AUDIT_S108_DASHBOARD.md | Auditoría dashboard/frontend (0 bugs, display dist=cráter) | S108 |
| LOCAL_NRT_SETUP.md | Guía setup NRT local (operacional) | — |
| EARTHDATA_TOKEN_SETUP.md | Guía setup credenciales Earthdata | — |
| superpowers/specs/2026-06-10-test1-local-bg-nti-design.md | (⚠️ **S157**: diseño sobre el Test 1 integrado, apagado en producción desde K, #850, D30; el «ABIERTO» es previo a K.) Design frente ABIERTO fondo-local NTI | S105 |
| superpowers/specs/2026-06-09-test1-nti-covalidation-design.md | (⚠️ **S157**: diseño sobre el Test 1 integrado, apagado en producción desde K, #850, D30; el «ABIERTO» es previo a K.) Design frente ABIERTO Test1-NTI co-validación | S104 |
| superpowers/specs/2026-06-05-frente-modis-campo-difuso-design.md | Design frente ABIERTO MODIS campo difuso | S101 |

### Agregados S123 — docs S106-S123 que faltaban en el índice

**Veredictos y cierres (leer antes de reabrir cualquier frente — anti-A8):**

| Doc | Qué cierra / concluye | Sesión |
|---|---|---|
| AUDIT_S114_PARITY_BY_SENSOR.md | far→summit MODIS **irreducible** (A82); detección MODIS fiel a Coppola file:line ⚠️ **rebajado S146 (AUDIT_S146 V-02 y V-08)**: el «90 % pipeline-cráter» que sostiene el «irreducible» no tiene tasa base (89,1 % de 4.800 negativos contra 93,7 % de 158 positivos), y el «dual-ROI 5/10» que el mismo informe cita como fidelidad no está en la Tabla 1. Ver D11 y D31 del catálogo | S114 |
| AUDIT_S116_FOLLOWUP.md | No existe discriminante físico universal cat-b vs artefacto (A83); refina A80 | S116 |
| AUDIT_S116_C2_GATES.md · AUDIT_S118_C2_GATES_AB.md | Gates intra-radio: investigación → A/B real → **flip OFF** (A85) | S116-S118 |
| AUDIT_S121_D12_AB.md | D12 ancla honesta MODIS: **NO ADOPTAR** (cura Láscar, destapa path-D) | S121 |
| AUDIT_S122_C2_PASO0.md | C2 peak-of-kernel **no viable** (máximo solapa nevados); D12 cerrable | S122 |
| AUDIT_S109_MODIS_FOCAL_VEREDICTO.md · AUDIT_S108_AB_MODIS_VEREDICTO.md | Magnitud focal MODIS adoptada / fondo-local refutado | S108-S109 |
| S103_VIIRS_NADIR_PROMOTE_RESULTS.md · S102_NADIR_PROMOTE_RESULTS.md | nadir-fijo adoptado y promovido (A66/A67) | S102-S103 |
| S113_A46_COHERENCE_GUARD.md | Guard de coherencia A46 (summit→far) live | S113 |
| S112_TEST1_LOWMAG_AB_RESULTS.md | Magnitud "Muy Bajo" VIIRS375, anillo [1.5,3] (A79) | S112 |

**Diagnósticos y planes vivos:**

| Doc | Qué es | Sesión |
|---|---|---|
| PLAN_EXPERIMENTAL_BEYOND_MIROVA_S122.md | Plan del modo experimental (M1 zonas, M2 AVTOD, backfill P4) | S122 |
| M2_AVTOD_INTEGRATION_S122.md | AVTOD: premisa refutada (no publica VRP en watts) | S122 |
| S121_GIT_FILTER_REPO_DESIGN.md | Diseño poda de historia git (autorizado, **sin ejecutar**) | S121 |
| S122_ANGLE_BIAS_FINDING.md | Geometría de observación per-record | S122 |
| BACKFILL_PLAN_S120.md | Plan de backfill (usado en la recuperación del 04-ago) | S120 |
| AUDIT_S110_NDC_PATH_DIAGNOSTIC.md · AUDIT_S111_TEST1_LOWMAG_FN.md | Diagnósticos NdC / FN régimen bajo | S110-S111 |
| AUDIT_S112_DASHBOARD_MIROVA.md · S101_DASHBOARD_AUDIT.md · S100_DASHBOARD_AUDIT.md | Auditorías de dashboard | S100-S112 |
| AUDIT_S106.md · AUDIT_S109_VIIRS_FRENTES.md · S101_SENSOR_PERFORMANCE.md | Estado por sensor / frentes VIIRS | S106-S109 |
| EARTHDATA_TOKEN_SETUP.md | Setup de credenciales NASA — **relevante tras el incidente 20-jul** | — |
| **s133/ANILLO_TIER_A.md** | **El anillo de Villarrica está en 9 de 11 Tier A: cúmulo a 2,3-2,8 km del cráter; Láscar control positivo** | **S133** |
| superpowers/plans/2026-09-05-auditoria-s134-anillo-y-paridad.md | Plan de la auditoría S134 (eje nuevo: posición → magnitud → paridad por pasada) | S133 |
| _prompts/PREAMBULO-AUDITOR.md | Bloque canónico que abre todo prompt de auditor (guía maestra §5/§8) | S133 |
| s133/AB_AREA_VEREDICTO_CHUNK1.md | A/B del área: el área corrige el gradiente pero INVIERTE el signo (borde 0,62 -> 1,36) | S133 |
| s133/AB_B22_VEREDICTO.md | ⚠️ **S157**: la banda 22 primaria está en producción desde K (#850, D21); este veredicto describe el A/B de S133, medido con el detector de entonces. Texto original: A/B de B22: NO ADOPTAR (C1 y C3 fallan); el fondo cae 1,2 K, no 0,004 | S133 |
| **s133/AUDITORIA_DEL_INCIDENTE.md** | **La alerta de 4,75 MW que no vimos y los 5 defectos que la escondieron** | **S133** |
| s133/AUDITORIA_NRT_MODIS.md | El NRT de MODIS pedía una colección inexistente (`MYD021KM_NRT` v61) | S133 |
| s133/CADENCIA_DEL_CRON.md | La entrega de eventos programados cayó 51 %; sin pérdida de datos | S133 |
| s133/SUSTRATO_AREA_GEOLOCALIZADA.md | El A/B del área no tenía sustrato de código | S133 |
| s133/B22_EVIDENCIA.md | B22 banda primaria: evidencia + criterios C1-C4 pre-registrados | S133 |
| s133/C2_NORMALIZADO_INNER_RADIUS.md | C2 de `distance_class` era tautológico; C2' propuesto | S133 |
| s132/AB_AREA_GEOLOCALIZADA.md | Criterio pre-registrado del A/B del área (**no se toca**) | S132 |
| s132/AB_DISTANCE_CLASS_MODIS.md | A/B corrido: NO ADOPTAR (falló C2, mal calibrado — A91) | S132 |
| s131/REMUESTREO_LEY_DE_AREA.md | El área explica el gradiente cenital entero; ATBD 4,38× | S131 |

### Agregados S151: documentos de S147 a S150 que faltaban en el índice

> Tarea 0.3 del loop (`tasks/LOOP_OBJETIVOS.md`), hallazgo F4-14 de
> `audit_s150/meta/AUDITOR_F4_PROPAGACION.md`: doce documentos de la raíz de `docs/` agregados desde el
> 2026-09-20 no estaban acá; al indexarlos aparecieron dos más (`LIBRO_DE_PRUEBAS.md` y
> `S147_TEST1_ESTADISTICO_CORREGIDO.md`). Los informes de las subcarpetas `audit_s147/` a `audit_s150/`
> se alcanzan desde AUDIT_S149 y AUDIT_S150, y desde la fila de `audit_s150/meta/` de abajo.

| Doc | Qué es o qué concluye | Sesión |
|---|---|---|
| audit_s150/meta/ (carpeta) | Meta-auditoría de las auditorías pasadas: cuatro auditores (pendientes, números, vara retroactiva, propagación) y dos verificadores con contexto limpio (datos y documentos). Fuente del plan del loop autónomo | S150 |
| S151_CRITERIO_CLASE_MIROVA.md | Qué es una alerta protegida: alerta de MIROVA con VRP de la pasada de 1 MW o más, recalculado, nunca leído de la columna `Clasificacion Mirova` (que escribe el scraper). Operacionaliza el criterio decidido por Nicolás (alertas de clase Bajo para arriba) con el banner de MIROVA (no con el paper). (⚠️ **S160** (hallazgo 283, `experiments/_s160_audit/v4/INFORME.md` §3): el 439 y el 992 son de la unión del 2026-10-14, donde se reproducen exactos; sobre la de main `d516b9d8c` dan 478 y 1.055 por corpus vivo, A90; marca S160 del criterio en `docs/MISSION.md`.) Lectura A por defecto (439 pasadas); la lectura B (992, a cualquier distancia) es la decisión pendiente D-4, issue #782 (⚠️ **S157**: D-4 ya está decidida, lectura A, Nicolás el 2026-10-14, issue #782 cerrado; glosario de `CLAUDE.md`, «Recall»); el loop evalúa con las dos. PR #780 | S151 |
| S150_RESULTADO_MESES.md | La conectiva `max` y la banda 22 mes a mes, marzo a agosto; verificado con contexto limpio. En MODIS, con banda 22, Láscar separa alertas de negativos | S150 |
| S150_IMAGENES_SNPP.md | Las cinco «alertas fuertes» de Suomi NPP que `max` perdía son filas del OCR con la distancia y la clase de otra pasada (el VRP sí es suyo) | S150 |
| S150_ALERTAS_DEBILES_MAX.md | Las alertas de MIROVA que `max` pierde y por qué. **Sin verificador con contexto limpio**: orienta, no decide | S150 |
| PLAN_AUDITORIA_S150.md | Plan de AUDIT_S150, con el NRT caído cinco días y Nevados de Chillán en erupción | S150 |
| S149_RESULTADO_CONECTIVA_MAYO.md | Mayo repite septiembre: con `max`, VIIRS 375 baja de 30,1 a 2,3 % de publicación donde MIROVA no vio nada; verificado con salvedades | S149 |
| S149_COSTO_OCULTO_MAX.md | De las 50 publicaciones que `max` apaga en noches con alerta por otra pasada, en 34 MIROVA listó esa misma pasada como RUTINA con VRP 0; verificado con salvedades | S149 |
| PLAN_AUDITORIA_S149.md | Plan de AUDIT_S149: el eje nuevo es el conocimiento perdido o deformado al resumirlo | S149 |
| S148_RESULTADO_AB_CONECTIVA.md | A/B de la conectiva (brazo F) sobre la ventana completa de septiembre: hipótesis confirmada en VIIRS 375; no autoriza producción | S148 |
| S148_LECTURA_PRELIMINAR_CAJA.md | La caja de 5 × 5 km no era medible: el flag sólo llegaba al primer pase. ⚠️ Cableado arreglado en S149 (PR #738, A118); la caja (D18) sigue sin medir | S148 |
| S147_RESULTADO_AB_SIN_TEST1.md | A/B sin el Test 1 integrado (run 35521542153). ⚠️ Su «NO ADOPTAR» cayó en S149 (`AUDIT_S149.md` §3, l. 72) | S147 |
| S147_LECTURA_PRELIMINAR_CONECTIVA.md | Lectura preliminar del A/B de la conectiva (1 a 17 de septiembre); no es veredicto; auditada en S148 con salvedades | S147 |
| S147_TEST1_ESTADISTICO_CORREGIDO.md | D30, cara del estadístico: el Test 1 integrado medido contra su propio nulo; el arreglo entra apagado por omisión | S147 |
| DISENO_SENSIBILIDAD_POR_ZONA_S147.md | Diseño para bajar el umbral sólo donde puede haber procesos volcánicos, en el perfil experimental; no es adopción y nunca entra a la réplica | S147 |
| LIBRO_DE_PRUEBAS.md | Registro único de las pruebas del proyecto, generado por `scripts/libro_de_pruebas.py`; no se edita a mano | S146 |

## HISTÓRICO-CERRADO (referencia, NO fuente de verdad actual)

### Auditorías y sesiones superseded
| Doc | Qué fue | Cerrado en |
|---|---|---|
| SESSION_INDEX.md | Índice sesiones viejo | Superseded S80 |
| SESSION_CLOSE_S77.md | Cierre puntual S77 | S77 |
| SESSION_CLOSE_S78.md | Cierre puntual S78 | S78 |
| AUDITORIA_PRE_REPROC_S77.md | Auditoría pre-reproc | S77 |
| AUDITORIA_PRE_REPROC_S77_ADDENDUM_V2.md | Addendum v2 (corrige regex subagente A48) | S77 |
| AUDITORIA_PASADA_POR_PASADA_S78.md | Auditoría pasada-por-pasada | S78 |
| AUDIT_INTEGRAL_S81.md | Auditoría integral S81 | S81 |
| AUDIT_S93_artefactos_sobreestimacion.md | Audit artefactos sobre-estimación | S93 |
| AUDIT_S94_per_sensor_metrics.md | Métricas per-sensor, loader corregido | S94 |
| AUDIT_S95_gaps_sistemicos.md | Auditoría 5 ejes gaps sistémicos | S95 |
| REAUDITORIA_S52.md | Re-auditoría S52 | S52 |
| DRIFTS_S17.md | Drifts D1-D3 código vs papers (resueltos) | S17 |
| MIROVA_DIVERGENCES_CATALOG_S71.md | Catálogo divergencias (superseded por MIROVA_DIVERGENCES.md) | S71 |
| F_PRECISION_GAP_INVESTIGATION_S86.md | Investigación gap precisión (insumo AUDIT_S86) | S86 |

### Resultados de sesiones cerradas (S97-S103)
| Doc | Qué fue | Cerrado en |
|---|---|---|
| S97_DEEP_AUDIT.md | Deep audit S97 | S97 |
| S97_TUPUNGATITO_ROOTCAUSE.md | Root cause ancla Tupungatito (resuelto S98) | S98 |
| S97_A46_A07_DIAGNOSIS.md | Diagnóstico A46/A07 anomaly_pixels | S97 |
| S97_STAGING_CLEANUP_INVENTORY.md | Inventario cleanup staging | S97 |
| S98_ANCHOR_FIX_RESULTS.md | Resultados fix ancla (promovido) | S98 |
| S98_PROMOTION_PROCEDURE.md | Procedimiento promoción S98 | S98 |
| S99_TEST1_AB_RESULTS.md | A/B 4 candidatos magnitud Test1 | S99 |
| S99_DORMANT_FINDINGS_AUDIT.md | Auditoría hallazgos dormidos | S99 |
| S99_AUDIT_SYNTHESIS.md | Síntesis auditoría S99 | S99 |
| S100_TEST1_FULL_AB.md | A/B paired ctxpeak (adoptado) | S100 |
| S100_DASHBOARD_AUDIT.md | Auditoría coherencia dashboard | S100 |
| S101_DASHBOARD_AUDIT.md | Auditoría dashboard S101 | S101 |
| S101_SENSOR_PERFORMANCE.md | Performance por sensor | S101 |
| S102_NADIR_PROMOTE_RESULTS.md | Promoción nadir-fijo MODIS | S102 |
| S103_VIIRS_NADIR_PROMOTE_RESULTS.md | Promoción nadir-fijo VIIRS | S103 |
| S103_WORKFLOWS_CLEANUP_INVENTORY.md | Inventario cleanup workflows | S103 |

### Frentes F* ejecutados/cerrados
| Doc | Qué fue | Cerrado en |
|---|---|---|
| A33_FALSA_ALARMA_F25b.md | Falsa alarma F25b | — |
| F26_VERDICT_CONSOLIDATED_S72.md | Veredicto F26 consolidado | S72 |
| F28_SATURATION_INVESTIGATION.md | Investigación saturación MODIS/VIIRS | S73-74 |
| F28_HYPOTHESIS_LOG.md | Hipótesis F28 | S73-74 |
| F28_LIT_SEARCH_S73.md | Búsqueda literatura F28 | S73 |
| F28_DATA_ARCHIVE_INVENTORY.md | Inventario archive F28 | S73 |
| F30_FRONTEND_BUGS_PLAN_S74.md | Plan bugs frontend (ejecutado) | S74 |
| F31_AVENI_VRPTIR_PLAN_S74.md | Plan VRP-TIR Aveni (ejecutado S75) | S75 |
| F31_AVENI_2024_TIRVOLCH_VERIFY.md | Verificación Aveni 2024 TIRVolcH | S74 |
| F31_AVENI_GRL_2025_EXTRACT.md | Extracto Aveni GRL 2025 | S74 |
| F31_AGUILERA_2021_PETEROA.md | Extracto Aguilera 2021 Peteroa | S74 |
| F46_VRP_TIR_BUG_S76.md | Bug VRP-TIR | S76 |
| F46_AB_TEST_PLAN.md | Plan A/B F46 | S76 |
| F46_LASTARRIA_IMPACT_S77.md | Impacto F46 Lastarria | S77 |
| F46_VRP_TIR_GATE_S81.md | Gate VRP-TIR | S81 |
| F47_NDC_RECALL_S76.md | Bug recall NdC (cluster_rescue, A46) | S77 |
| F48_LLAIMA_COPAHUE_REFS_GAP.md | Gap refs Llaima/Copahue | S76+ |
| F49_SCRAPER_MIROVA_DOWN_S77.md | Scraper MIROVA caído | S77 |
| F50_MODIS_07_25_AUDIT_S77.md | Audit MODIS 07/25 | S77 |
| F51_NRT_DOWN_INVESTIGATION_S77.md | Investigación NRT caído | S77 |
| F52_TUPUNGATITO_PCC_AUDIT_S77.md | Audit Tupungatito/PCC | S77 |
| F52_VILLARRICA_OVER_ESTIMATION_S77.md | Sobre-estimación Villarrica | S77 |
| F5_CALIBRATION_S95.md | Calibración F5' núcleo (adoptada) | S95 |
| F5_DISPLAY_S96.md | F5' display toggle (deployado) | S96 |
| F60_VSROI_BRAINSTORM_S78.md | Brainstorm VSROI | S78 |
| F61_NTI_RIGOR_BRAINSTORM_S78.md | Brainstorm rigor NTI | S78 |
| F61_F63_F57_INTEGRATED_PLAN_S78.md | Plan integrado F61/F63/F57 | S78 |
| F62_TEST1_K_SIGMA_BRAINSTORM_S78.md | Brainstorm k-sigma Test1 | S78 |
| F63_CLUSTER_CONNECTIVITY_BRAINSTORM_S78.md | Brainstorm conectividad cluster | S78 |
| F64_NTI_METHOD_BRAINSTORM_S78.md | Brainstorm método NTI | S78 |
| F65_APPROACHES_ALTERNATIVOS_S78.md | Approaches alternativos | S78 |
| F66_BG_KERNEL_LOCAL_DEEP_S78.md | Deep dive kernel-bg local | S78-80 |
| F_S81_A_ADOPTION_S84.md | Adopción F_S81_A | S84 |
| F_S81_A_FASE1B_SANITY_P95.md | Sanity P95 fase 1b | S84 |
| F_S81_B_PRIME_ADOPTION_S85.md | Adopción B-prime | S85 |
| F_S81_B_PRIME_SECOND_PASS_GATE.md | Gate second-pass (redundante per A55) | S85-86 |
| F_S81_B_SANITY_VIIRS.md | Sanity VIIRS | S81+ |
| F_S81_C_1_ZONES_CATALOG.md | Catálogo zonas | S81+ |
| F_S81_C_R3_NATURE_AUDIT.md | Audit naturaleza R3 | S81+ |
| MIROVA_INTRA_RADIO_GATE_S81.md | Gate intra-radio (anti-patrón per A55) | S86 |
| PLAN_S53_VRPTIR_AVENI2025.md | Plan VRP-TIR Aveni (ejecutado) | S53 |

### Hallazgos, inventarios y snapshots
| Doc | Qué fue | Cerrado en |
|---|---|---|
| AVTOD_CROSS_VALIDATION_S72.md | Cross-validación AVTOD | S72 |
| BASELINE_LITERATURA_TIER_A_S77.md | Baseline literatura Tier A | S77 |
| BRANCHES_CLEANUP_S80.md | Cleanup de branches | S80 |
| DATA_SUBDIRS_INVENTORY_S80.md | Inventario data/_*/ subdirs | S80 |
| EXCELS_INVENTORY_S57.md | Inventario excels | S57 |
| MIROVA_IMAGES_INVENTORY.md | Inventario imágenes MIROVA (snapshot) | — |
| MIROVA_V1_PARITY_PROPOSAL_S77.md | Propuesta paridad Mirova-v1 | S77 |
| PAPERS_MIROVA_SYNTHESIS_S71.md | Síntesis papers MIROVA (snapshot S71) | S71 |
| REFS_TIER1_S72.md | Refs tier 1 | S72 |
| TUPUNGATITO_FINDING_S72.md | Hallazgo Tupungatito | S72 |
| papers_mirova_processed_S72_backlog.md | Backlog papers procesados | S72 |

### superpowers/plans/ (todos ejecutados)
| Doc | Qué fue | Cerrado en |
|---|---|---|
| 2026-04-25-s21-d6-foundation.md | Plan fundación D6 | S21 |
| 2026-04-26-s23-audit-followup.md | Follow-up auditoría | S23 |
| 2026-04-27-s26-dual-roi-bt-path.md | Dual-ROI BT path | S26 |
| 2026-04-28-mirova-literal-puro.md | Plan MIROVA literal puro | S27+ |
| 2026-05-15-s46-coppola-literal-implementation.md | Implementación Coppola literal | S46 |
| 2026-05-18-s61-local-kernel-bg-adoption.md | Adopción kernel-bg local | S61 |
| 2026-05-19-s62-pcc-lastarria-tupungatito.md | Plan PCC/Lastarria/Tupungatito | S62 |
| 2026-05-23-f28-saturation-guard.md | Guard saturación F28 | S73-74 |

### superpowers/specs/ (frentes cerrados)
| Doc | Qué fue | Cerrado en |
|---|---|---|
| 2026-05-06-vrp-integrated-eq1.md | VRP integrado Eq1 | S33 |
| 2026-05-10-d8-cluster-selection.md | D8 selección cluster | S35+ |
| 2026-05-10-h8-eruption-filter-pixel-level.md | H8 filtro pixel-level | S35 |
| 2026-05-11-plan-integrado-s36.md | Plan integrado S36 | S36 |
| 2026-05-12-d8-combo-fix.md | D8 combo fix | S36+ |
| 2026-05-12-paths-retirement-analysis.md | Análisis retiro de paths | S36+ |
| 2026-05-13-frontend-audit-s38.md | Audit frontend | S38 |
| 2026-05-15-s46-coppola-literal-design.md | Design Coppola literal | S46 |
| 2026-05-17-vrp-three-regimes-design.md | Design 3 regímenes VRP | S57+ |
| 2026-05-29-s88-pc-classification-design.md | Design clasificación pc | S88 |
| 2026-05-30-clon-mirova-por-sensor-design.md | Design clon por sensor | S90 |
| 2026-05-30-display-cirrus-artifact-suppression-design.md | Supresión display cirrus (adoptada; candidata migrar a algoritmo A72) | S90 |
| 2026-05-30-display-diffuse-field-artifact-design.md | Display campo difuso (superseded por frente MODIS) | S90+ |
| 2026-05-31-f5-coldfield-magnitude-design.md | Design F5' campo frío | S95 |
| 2026-06-02-detection-anchor-crater-design.md | Design ancla al cráter (promovido) | S98 |
| 2026-06-03-test1-magnitude-compactness-design.md | Design magnitud/compacidad Test1 (ctxpeak adoptado) | S100 |
| 2026-06-06-viirs-nadir-ctxpeak-interaction-design.md | Design A/B 3 brazos nadir/ctxpeak | S103 |

## REVISAR (clasificación pendiente)

- F52B_SINGLE_PIXEL_MODE.md — estado del modo single-pixel no confirmado
- F_S81_B_BACKLOG_PATH_ABC_GATES.md — "backlog" sugiere items quizá vivos
- R3_RESIDUAL_BY_PATH.md — análisis residual por path; ¿método vivo o snapshot?
- VILLARRICA_DETECTION_HISTORY.md — historia detecciones; ¿referencia viva?
- VILLARRICA_VIIRS375_OVERDETECTION.md — ¿resuelto o frente latente (A68)?
- superpowers/plans/2026-05-30-daytime-modis-detection.md — daytime MODIS flag-OFF, A/B pendiente
- superpowers/specs/2026-05-30-daytime-modis-detection-design.md — ídem, frente pausado no cerrado

## Notas de mantención anteriores a S241

> Creado S105 (AUDIT_S105 acción P1). Clasifica SIN mover (limpieza física pospuesta).
> Regla: al crear un doc nuevo, agregarlo acá. Al cerrar un frente, mover su entrada a HISTÓRICO.
>
> **Puesto al día S123 (2026-08-09)** tras 18 sesiones sin mantención: este índice declaraba
> AUDIT_S105 como "última auditoría vigente" mientras existían 6 auditorías integrales
> posteriores, y ~25 docs S106-S123 no figuraban. Si vas a agregar un doc, agrega también
> su fila acá **en la misma sesión**, la regla de arriba es vieja, lo que falló es cumplirla.
>
> **S133**: volvió a fallar. Los seis docs de `s133/` y los dos de `s132/` se agregaron sólo
> al revisar si se había cruzado contra los propios documentos del proyecto.
> Escribir el doc y no indexarlo es la forma habitual del olvido: el doc existe, pero para
> una sesión fría no existe.
