# Resultado de la prueba de las reglas de MIROVA para los 42 volcanes preliminares (S251, 2026-12-29)

Regla escrita antes de bajar una imagen: rama `s251-prueba-preliminares`, `experiments/_s251_prueba_preliminares/PREREGISTRO.md`, commit 5f253e6a0. Juzgada sin cambiarla.

## A. Siete volcanes que MIROVA publica y que no se usaron para hallar las reglas (run 52568130440)

Ubinas, Misti, Sabancaya, Cotopaxi, Tungurahua, Sangay y Reventador, medidos como un preliminar. 192 de 193 imágenes; la que falta (2023-09-30 06:00) no está en el catálogo de NASA.

| Regla | Aciertos antes y después | Gana | Pierde | Veredicto |
|---|---|---|---|---|
| Caja de 2,5 km, franja nueva | 0 a 16 de 23 | 16 | 0 | CUMPLE |
| Caja, donde no debía cambiar | 114 a 117 de 120 | 3 | 0 | CUMPLE |
| Fondo desde el sur | 80 a 96 de 99 | 16 | 0 | CUMPLE |
| Banda 32 en MODIS, de noche | 46 a 51 de 55 | 5 | 0 | SIN DATO (pedía 6 cambios) |

Ninguna alerta de 1 MW o más perdida y ningún volcán con pérdidas. La banda 32 ya había cumplido en los 11 (run 52463650024: gana 19, pierde 1).

## B. Los 42, cuatro noches (run 52572812979)

2026-11-29, 11-30, 12-12 y 12-25: 480 pasadas de VIIRS 375, 488 de VIIRS 750 y 287 de MODIS. Con y sin las reglas sobre el mismo recorte: 0 encendidas nuevas, 0 apagadas y 0 cifras distintas. **CUMPLE.**
Las reglas sí actúan (en MODIS se mueven los umbrales), pero en esas noches ninguna decide. La cifra coincide con la que midió GitHub.

## Lo que no quedó resuelto

Si el punto del catálogo cae lejos del cráter activo, un foco débil no se ve. Con la zona sensible agrandada a 10 km, en esas cuatro noches un solo volcán repite calor fuera de la caja en dos noches (Parinacota, 8 km al
oeste y 5 al norte), y por azar se espera 0,4. Cuatro noches ven un foco como el de Tupungatito o Cordón Caulle la mitad de las veces; doce, 95 de cada 100. SIN DATO volcán por volcán.
