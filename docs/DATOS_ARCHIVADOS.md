# Datos archivados

Salidas de experimentos cerrados que se sacaron de `data/` el 2026-12-26 (S241, aprobado por Nicolás el 2026-12-26). Ningún
programa vivo, página ni prueba las lee. No se borró nada de la historia: siguen completas en el tag
`pre-s241-datos-archivados`.

## Cómo recuperar una carpeta

Desde la raíz del repositorio. Cambia `_s125_cloudmask_on` por la que necesites:

```bash
git fetch origin tag pre-s241-datos-archivados
git checkout pre-s241-datos-archivados -- data/_s125_cloudmask_on
```

La carpeta vuelve a su lugar y queda preparada para commit. Si sólo la quieres mirar, no la subas; para dejar todo como estaba:
`git rm -r -q -f data/_s125_cloudmask_on`.

Para sacarla fuera del repositorio, sin tocarlo (Git Bash; la carpeta de destino tiene que existir):

```bash
git archive pre-s241-datos-archivados data/_s125_cloudmask_on | tar -x -C /c/ruta/de/destino
```

## Qué se archivó

22 carpetas, 150 archivos, 600,6 MB sin comprimir.

| Carpeta | MB | Archivos | Qué era |
|---|---|---|---|
| `data/_f70_a/` | 34,2 | 11 | Prueba de la grilla de MIROVA (F70), brazo A: sólo la grilla |
| `data/_f70_b/` | 34,5 | 11 | Prueba de la grilla de MIROVA (F70), brazo B: grilla y fondo de vecinos en todos los volcanes |
| `data/_s124_kernelbg_ab/` | 18,4 | 6 | Fondo de la potencia: vecinos inmediatos contra anillo de 5 a 25 km |
| `data/_s124_villarrica_op_ab/` | 28,1 | 1 | Villarrica con el mismo algoritmo que los otros diez |
| `data/_s125_cloudmask_off/` | 9,4 | 3 | Máscara de nube de VIIRS 375 m: apagada |
| `data/_s125_cloudmask_on/` | 8,0 | 3 | Máscara de nube de VIIRS 375 m: encendida a 260 K |
| `data/_s125_mag_a/` | 13,2 | 4 | Magnitud, brazo A: fondo de la corona con los dos recortes |
| `data/_s125_mag_b/` | 13,1 | 4 | Magnitud, brazo B: sin los dos recortes, fondo regional |
| `data/_s125_mag_c/` | 13,1 | 4 | Magnitud, brazo C: fondo de la corona sin recortes |
| `data/_s125_mag_control/` | 13,2 | 4 | Magnitud, control |
| `data/_s125_viirs_e/` | 17,2 | 4 | Potencia baja en VIIRS 375 m, brazo E: sin filtro contextual |
| `data/_s125_viirs_f/` | 13,2 | 4 | Potencia baja en VIIRS 375 m, brazo F: sin anillo intermedio |
| `data/_s125_viirs_g/` | 17,0 | 4 | Potencia baja en VIIRS 375 m, brazo G: sin los dos |
| `data/_s126_corona_ctxoff/` | 25,2 | 5 | Fondo de la corona en VIIRS 375 m, sin filtro contextual |
| `data/_s126_corona_off/` | 17,3 | 5 | Fondo de la corona en VIIRS 375 m: control |
| `data/_s126_corona_on/` | 17,3 | 5 | Fondo de la corona en VIIRS 375 m: encendido |
| `data/_s129_ab_bgmag/` | 20,6 | 5 | Píxeles calientes fuera del fondo de la magnitud (`enable_test1_k1_bg_exclude`) |
| `data/_s129_ab_control/` | 20,6 | 5 | Control de los dos anteriores |
| `data/_s129_ab_pool/` | 20,6 | 5 | Píxeles calientes fuera del grupo de comparación (`enable_test1_k1_retire_from_hot_mask`) |
| `data/experimental/` | 84,2 | 45 | Serie vieja del laboratorio, con la configuración anterior a S124; la vigente es `data/experimental_v2/` |
| `data/experimental_ndc_focus/` | 1,2 | 1 | Laboratorio de Nevados de Chillán con piso de 0,005 MW |
| `data/_s154_reproc_k_historico/` | 161,3 | 11 | Historia de los 11 volcanes (2025-02-15 a 2026-09-17) con el detector K, anterior al vigente. Es la única copia separada de esa historia |

## Qué deja de correr sin ellas

Los guiones de `experiments/` que analizaron esos estudios (`_s124_*`, `_s125_magnitud`, `_s126_*`, `_s154_reproc_k`,
`_s157_prereg_d25` y `_s158_reemplazo`). Para repetir uno, recupera antes su carpeta. Las conclusiones y las tablas siguen en
`experiments/` y `docs/`.

## Qué se quedó

- `data/experimental_v2/`: la muestra la página del laboratorio.
- `data/_c0_residuales/` y `data/_k_residuales_via/`: registros que un reemplazo de la historia sacó de la serie publicada.
- `data/_s99_test1_eq16/`: la lee `frontend/experimental/beyond-mirova.html`.
