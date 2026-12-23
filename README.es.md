# VRP Chile

[English](README.md) · [Tablero](https://mendozavolcanic.github.io/VRP-chile/) · [Guía de carpetas](docs/GUIA_CARPETAS.md)

VRP Chile mide el calor que liberan los volcanes chilenos, en megawatts, con imágenes satelitales de NASA, pocas horas después de cada pasada. Es una implementación
basada en el método **MIROVA**, con datos MODIS y VIIRS y un tablero público.

## Crédito: esto se construye sobre MIROVA

El método es de [MIROVA](https://www.mirovaweb.it/) (Middle InfraRed Observation of Volcanic Activity), creado por **Diego Coppola** y colaboradores en la
Universidad de Turín, Italia. MIROVA es nuestra referencia.

| De MIROVA | Agregado por este proyecto |
|---|---|
| El método de detección y sus umbrales ([Coppola et al., 2016](https://doi.org/10.1144/SP426.5); [Campus et al., 2022](https://doi.org/10.3390/s22051713)) | La descarga de datos de NASA y el paso de cada imagen a la grilla fija que MIROVA usa en ese volcán |
| El código de VIIRS 750 m, [publicado por Coppola en OSF](https://doi.org/10.17605/OSF.IO/ZM62W) con licencia MIT. Lo tradujimos a Python en [`pipeline/mirova_v750_codigo.py`](pipeline/mirova_v750_codigo.py) | **Nuestra extensión de ese código a VIIRS 375 m y MODIS.** MIROVA no ha publicado código para ellos. Nuestros supuestos principales: que valen los umbrales de detección de VIIRS 750 m, y qué zona alrededor de cada cráter se trata como sensible |
| La grilla de cada volcán y el archivo público con que comparamos | El tablero, las revisiones automáticas y las vistas experimentales, rotuladas como tales |

Este proyecto no está afiliado a MIROVA, y MIROVA no lo ha revisado. Cualquier error es nuestro. Para los resultados de MIROVA, usa
[mirovaweb.it](https://www.mirovaweb.it/).

## Qué cubre

- **11 volcanes que MIROVA también sigue**, actualizados durante el día: Isluga, Láscar, Lastarria, Tupungatito, Planchón-Peteroa, Nevados de Chillán, Copahue, Llaima,
  Villarrica, Puyehue-Cordón Caulle y Chaitén.
- **Otros 42 volcanes chilenos**, actualizados a diario y mostrados como preliminares: no tenemos valores de MIROVA con que compararlos.
- **Satélites en uso:** Aqua (MODIS, 1 km), NOAA-20 y NOAA-21 (VIIRS, 375 m y 750 m). Los datos de Suomi NPP terminaron el 2 de noviembre de 2026 y los de Terra, el 1 de diciembre de 2026.

## Cuánto coincide con MIROVA

Pasadas de satélite sobre los 11 volcanes del 22 de octubre al 21 de diciembre de 2026, contando sólo alertas cercanas al cráter:

| Sensor | De noche: alertas de MIROVA que también publicamos | De día: alertas de MIROVA que también publicamos | Publicamos y MIROVA no informó calor en esa fecha |
|---|---|---|---|
| VIIRS 375 m | 98,6 % de 424 pasadas | 96,4 % de 55 pasadas | 13 de 1.257 pasadas |
| VIIRS 750 m | 98,1 % de 156 pasadas | 95,8 % de 48 pasadas | 1 de 2.111 pasadas |
| MODIS | 97,2 % de 71 pasadas | 80,0 % de 20 pasadas | 0 de 308 pasadas |

Las dos primeras columnas salen de [`experiments/_s232_portada/`](experiments/_s232_portada/), y la última, de día y de noche juntos y desde el 3 de noviembre (VIIRS) o el 2 de diciembre (MODIS), de la [auditoría semanal del 21 de diciembre](https://github.com/MendozaVolcanic/VRP-chile/blob/75bbee0a350af08c0894f2649e50745855baae4f/data/audit_continuous/latest.json). Cuando los dos detectan calor, la potencia típica (mediana) queda a menos de 3 % de la de MIROVA en cada volcán y sensor con al menos 10 noches. Las alertas de MIROVA de 0,05 MW o menos
cuentan como «sin calor». Los valores de MIROVA salen de sus páginas públicas, en parte leídos desde imágenes, así que pueden traer errores de lectura. La
[última auditoría](data/audit_continuous/latest.json) se reemplaza cada semana.

**La fórmula sola:** aplicada a las radiancias del archivo de MIROVA (48.360 registros de 10 de estos volcanes; Tupungatito no está), entrega la potencia de MIROVA, con 0,17 % de tolerancia, en todos
los registros de MODIS y VIIRS 375 m, y en el 99,0 % de los de VIIRS 750 m. Los otros 26 se observaron con ángulos sobre 50°, donde el archivo guarda valores menores. Esto prueba la fórmula, no la detección. Se comprueba con
[`scripts/verificar_coeficientes_osf.py`](scripts/verificar_coeficientes_osf.py).

## Límites

- **De día es más débil.** Del 22 de octubre al 21 de diciembre, MIROVA publicó 434 alertas de 1 MW o más en estos volcanes y se nos escaparon 9. Ocho fueron pasadas diurnas en Nevados de Chillán (3 a 10 MW), donde
  sí publicamos otra pasada de la misma fecha. La otra fue una pasada nocturna en Chaitén (1,07 MW), que se perdió por completo.
- Las nubes tapan el calor. Una noche sin detecciones no prueba que el volcán esté tranquilo.
- Una detección puede ser un incendio u otra fuente caliente, no el volcán.
- Las diferencias conocidas con MIROVA están en [`docs/MIROVA_DIVERGENCES.md`](docs/MIROVA_DIVERGENCES.md).
- Es un apoyo a la vigilancia volcánica. No es una alerta oficial.

## Cómo correrlo

Necesitas Python 3.11, Git y una cuenta gratuita de [NASA Earthdata](https://urs.earthdata.nasa.gov/). La historia completa es grande (unos 14 GB), así que baja sólo el código:

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/MendozaVolcanic/VRP-chile
cd VRP-chile
git sparse-checkout set pipeline scripts docs tests experiments/_s158_d17_diseno experiments/_s158_audit_r2/oraculo
pip install -r requirements.txt pytest
```

Prueba la traducción del código de MIROVA contra su ejemplo publicado (no requiere cuenta de NASA):

```bash
python -m pytest tests/test_mirova_v750_codigo_s162.py
```

Procesa un volcán y una fecha. Antes, copia `.env.example` como `.env` y agrega tu token de Earthdata:

```bash
python scripts/run_pipeline.py --volcano Villarrica --date 2026-12-20
```

El resultado queda en `data/mirova_equivalent/Villarrica.json`. Sólo hace falta el token; borra las líneas de usuario y clave.

Si `pip install` falla en `pyhdf` (se usa sólo para MODIS), corre antes `conda install -c conda-forge pyhdf` y repite.

## Dónde está cada cosa

| Buscas | Anda a |
|---|---|
| El código de MIROVA traducido | [`pipeline/mirova_v750_codigo.py`](pipeline/mirova_v750_codigo.py) |
| Los resultados por volcán | [`data/mirova_equivalent/`](data/mirova_equivalent/) |
| Qué contiene cada carpeta | [`docs/GUIA_CARPETAS.md`](docs/GUIA_CARPETAS.md) |
| Cómo funciona el sistema y su historial de versiones | [`docs/FICHA_SDA_VRP_CHILE.md`](docs/FICHA_SDA_VRP_CHILE.md) |

## Citar y reutilizar

- **Cita primero a MIROVA:** [Coppola et al. (2016)](https://doi.org/10.1144/SP426.5), [Campus et al. (2022)](https://doi.org/10.3390/s22051713) y el
  [código de MIROVA](https://doi.org/10.17605/OSF.IO/ZM62W). Después, este proyecto con [`CITATION.cff`](CITATION.cff) («Cite this repository» en GitHub).
- **Nuestro código** es AGPL-3.0-or-later. **Nuestros datos y documentos** son CC BY 4.0.
- **El material de MIROVA no es nuestro y no lo licenciamos.** Su código conserva la licencia MIT. Las tablas, imágenes y mapas copiados de su sitio para comparar siguen las
  [condiciones de MIROVA](https://www.mirovaweb.it/NRT/credits.php): uso no comercial, con atribución, y límites para modificarlos o transformarlos. Algunas de nuestras tablas se extrajeron de sus páginas y ese uso no está confirmado con MIROVA. [`NOTICE`](NOTICE) detalla
  todas las fuentes.

## Contacto

Nicolás Mendoza, geólogo de SERNAGEOMIN (Servicio Nacional de Geología y Minería). Para preguntas o correcciones, [abre un issue](https://github.com/MendozaVolcanic/VRP-chile/issues). Para preguntas sobre MIROVA,
usa el contacto de [su sitio](https://www.mirovaweb.it/NRT/credits.php).
