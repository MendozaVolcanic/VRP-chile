# Bloque de arranque S251 (escrito por S250, 2026-12-29 09:40 UTC)

S250 partió el 29-dic 02:46 UTC. Bitácora con horas: `C:\vrp-trabajo\temporales\s250\NOTA_VIVA.md`. **Verificar todo antes de creerlo.** Rutas cortas: `C:\vrp-trabajo\temporales\`.

## a. En una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| Pruebas selladas | leídas las cuatro | `s250\p375_eval.txt`, `p375b_eval.txt`, `pcaja_eval.txt`, `pmodis_eval.txt` |
| Reglas en main, apagadas en producción | v1.452 y v1.453 | PR 1531 y 1533, D42 a D47 |
| Encenderlas en producción | **PR 1534 en borrador, CI verde, verificador: se puede mergear** | el modo automático de la app bloqueó el merge: falta el sí expreso de Nicolás |
| Etapa 1, 1-sep al 28-dic, con las reglas definitivas | **corriendo**, run 52479162580, tag `s250-historia-etapa1-b`, 21 trabajos | a las 11:36 UTC: 7 de 21 listos (3 en rojo), 6 corriendo; fin estimado hacia las 18 UTC |
| Piloto de imágenes compartidas | igual al flujo de siempre en 121 de 121 | runs 52470516829 y 52477476561 |
| Recortes de cada pasada | se guardan 90 días; misma cifra en 121 de 121 | `scripts/recortes_via.py` |

## b. Qué cumplió, en pasadas que no se habían usado

| Regla | Gana / pierde | Veredicto |
|---|---|---|
| VIIRS 375, saturada a 367 K | 9 / 0 | CUMPLE |
| VIIRS 375 de día, 20 desviaciones lejos y 15 cerca | 240 / 1 | CUMPLE |
| VIIRS 375 de día, contraste mínimo 0,04 | 24 / 0 | CUMPLE |
| VIIRS 375, caja de 14 x 14 | 32 / 0 (381 de 383 iguales al archivo) | CUMPLE, vale desde 2022 |
| VIIRS 375, caja de Cordón Caulle | 11 / 0, y 6 / 0 en 2024 y 2025 | CUMPLE |
| VIIRS 375, caja de 7 km en Chaitén y Copahue | 0 / 0 | SIN DATO, apagada |
| VIIRS 375 y 750, fondo con la fila 1 al sur | 750: 32 / 0; 375: 34 / 0 | CONFIRMADO, sin prueba sellada en GitHub |
| MODIS, banda 32 híbrida | noche 19 / 1; día 1 / 0; 2024 y 2025 también | CUMPLE |
| MODIS, caja 7 x 7 en Copahue | 50 / 2 | CUMPLE |
| MODIS, caja 7 x 7 en Chaitén | 5 / 0, pero enciende una noche quieta | NO CUMPLE, fuera |

VIIRS 375 de día: dan la cifra de MIROVA 340 de 362 alertas (hoy 77). Techo y umbrales de día no se pudieron juzgar en 2024 y 2025.

## c. Cola

1. **Sí de Nicolás para el PR 1534.** Falta ponerle la ficha: v1.454 (la fila está en el cuerpo del PR) y dos párrafos viejos (línea 25, funcionamiento; línea 35, dice 4,65933). Tag previo antes de mergear. No mergear con el NRT corriendo.
2. **Etapa 1.** Cada trabajo se corta solo a los 155 minutos: puede dejar días incompletos, que se relanzan con el mismo tag cuando termine la corrida (una sola a la vez). Un trabajo en rojo igual entrega sus días completos. Al terminar:
   `bash s250\procesar_e1.sh 52479162580` y `bash s250\procesar_e1b.sh 52479162580 1e586ef90f4019d2d03cb0e5ed3fa82ef3390fbd,SHA_LOCAL [MAX_SIN_PAR MAX_AGREGADOS]` (SHA_LOCAL es el HEAD del worktree `s250-recortes`, con que se miden las rápidas de Aqua). Trabaja en copia, `s250\e1\des`.
   Luego `experiments/_s249_historia/comparar_mirova.py --antes s250\e1\pub --despues s250\e1\des --tabla s250\e1\cons.csv --desde 2026-09-01 --hasta 2026-12-28 --autocontrol`. Regla: `REGLA_ETAPA1.md`.
   **Suomi NPP va en fila aparte:** no llega a 80 % y no tiene arreglo (sección d).
3. **Reemplazar lo publicado:** sólo con el sí expreso de Nicolás, con el resultado a la vista. Con el 1534 mergeado antes, para que no haya dos métodos. El tramo entre el 28-dic y el merge se recalcula aparte.
4. Etapas 2, 3 y 4 con el mismo flujo, una a la vez.
5. `scripts/cola_historia.py:40` todavía usa el método anterior: cambiarlo antes de reanudar la cola (sigue pausada).
6. La línea gris de cambio de método desaparece a los 100 días si no se reemplaza la historia, y `series.html` no la dibuja.
7. **30-dic: lectura sellada de la demora de MODIS de día**, por un agente que no haya leído `s246\causas.txt`; no abrir antes `latencia_14dic_salida.txt` ni `latencia_salida.txt`.

8. **Revisar el plan** (pedido de Nicolás, 2026-12-29): con las reglas nuevas, rehacer la cuenta de qué falta para la paridad por sensor, turno y volcán, con la etapa 1 a la vista, y decidir si toca otra auditoría (leer antes `GUIA_MAESTRA_AUDITORIAS.md`) o qué skill sirve. Candidatos: las encendidas y calladas que queden en la etapa 1, Aqua en vivo, y los métodos heredados de 750 que nunca se midieron aparte en MODIS y 375 (D36).

## d. Hallazgos

- CONFIRMADO: MIROVA arma su matriz de sur a norte (D47). Su `Distancia_km` es la celda alertada más lejana del centro: sirve como segundo dato para juzgar.
- CONFIRMADO: en VIIRS 375 MIROVA no corta por reflejo solar; sin el corte, 7 de 7 dan su cifra y distancia. Son reflejos lejanos: S250 no los publica.
- Suomi NPP (sin verificador): MIROVA usa la posición rápida de LANCE, que NASA ya borró. Brecha sólo de historia (terminó el 2-nov). Queda probar la geolocalización de NOAA, que se borra a los 91 días; se espera que no sirva. `s250\snpp\INFORME.md`.
- MODIS de día con vara de noche (sin verificador): MIROVA lo decide por imagen completa y ocurre cuando el volcán cae en las primeras 630 líneas. No adoptable: recupera 4 y enciende 9. `s250\lat_dianoche\INFORME.md`.
- SIN EXPLICAR: Chillán 28-nov 19:36 (V375), Chillán 9 y 14-nov 00:55 (MODIS a 61 grados), Láscar 4-jun 01:20. `s250\resid\INFORME.md`.

## e. Decisiones de Nicolás

| # | Pregunta | Recomendación |
|---|---|---|
| 1 | ¿Mergeo el PR 1534, que enciende las reglas en producción? | Sí |
| 2 | ¿Reemplazo septiembre a diciembre, si cumple su regla? | Sí, después del 1 |
| 3 | Chaitén MODIS, caja de 7 x 7: gana 5, no pierde, enciende una noche de 0,33 MW | Dejarla fuera |
| 4 | Reflejos solares | No publicarlos |

Siguen las de la sección d del bloque S250 (5 a 7). **Sólo él puede revocar el token de GitHub de `settings.json`.**

## f. Lecciones

1. Una corrida de GitHub en cola sin trabajos puede despertar (52473668190, a los 36 minutos): nunca ignorarla. El PR 1535 se cerró por eso. REGLA GENERAL.
2. Guardar el recorte de lo que se baja: la próxima regla se mide sin NASA. REGLA GENERAL.
3. Una sospecha vieja anotada en el catálogo (S185) era la causa: releer las sospechas al hallar un patrón. REGLA GENERAL.
4. Una prueba SIN DATO por falta de casos se resuelve eligiendo pasadas que distingan, con datos de la fuente y no nuestros. REGLA GENERAL.
5. Una sesión iniciada por otra no puede abrir sesiones si Nicolás escribe por acceso remoto: usar agentes.

**Reglas:** sección h de `tasks/BLOQUE_ARRANQUE_S247.md`. Worktrees de S250: `s250-reglas`, `s250-recortes` (lo usa la etapa 1), `s250-encender-viirs`, `s250-fantasma`, `s250-prueba-v375b`, `s250-prueba-caja`. Borrables: `s250\rec1`, `rec2`, `piloto`.

## g. Prompt para retomar

```
Título: S251 VRP Chile: coordinadora del loop
Eres S251, coordinadora del loop de VRP Chile y única que mergea. Carpeta: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile.
Lo primero: get_session("self"); si no estás en el primer nivel, detach_session("self").
Lee tasks/BLOQUE_ARRANQUE_S251.md (rama loop/activo) y contrástalo con el remoto. Sigue la sección c en orden. Encender en producción y reemplazar lo publicado piden el sí expreso de Nicolás.
Archiva S250 si nada suyo corre.
```
