# VRP Chile

[Español](README.es.md) · [Dashboard](https://mendozavolcanic.github.io/VRP-chile/) · [Folder guide](docs/GUIA_CARPETAS.md)

VRP Chile measures the heat released by Chilean volcanoes, in megawatts, from NASA satellite images, a few hours after each pass. It is an implementation
based on the **MIROVA** method, using MODIS and VIIRS data, with a public dashboard.

## Credit: this is built on MIROVA

The method belongs to [MIROVA](https://www.mirovaweb.it/) (Middle InfraRed Observation of Volcanic Activity), created by **Diego Coppola** and
colleagues at the University of Turin, Italy. MIROVA is our reference.

| From MIROVA | Added by this project |
|---|---|
| The detection method and its thresholds ([Coppola et al., 2016](https://doi.org/10.1144/SP426.5); [Campus et al., 2022](https://doi.org/10.3390/s22051713)) | Download of NASA data, and resampling of each image to MIROVA's fixed grid for that volcano |
| The VIIRS 750 m code, [published by Coppola on OSF](https://doi.org/10.17605/OSF.IO/ZM62W) under the MIT license. We translated it to Python in [`pipeline/mirova_v750_codigo.py`](pipeline/mirova_v750_codigo.py) | **Our own extension of that code to VIIRS 375 m and MODIS.** MIROVA has not published code for them. Our main assumptions: the detection thresholds of VIIRS 750 m also apply, and which area around each crater is treated as sensitive |
| The grid of each volcano and the public archive we compare against | The dashboard, the automatic checks, and experimental views labelled as such |

This project is not affiliated with MIROVA, and MIROVA has not reviewed it. Any error here is ours. For MIROVA's own results, use
[mirovaweb.it](https://www.mirovaweb.it/).

## What it covers

- **11 volcanoes that MIROVA also follows**, updated through the day: Isluga, Láscar, Lastarria, Tupungatito, Planchón-Peteroa, Nevados de Chillán, Copahue,
  Llaima, Villarrica, Puyehue-Cordón Caulle and Chaitén.
- **42 more Chilean volcanoes**, updated daily and shown as preliminary: we have no MIROVA values to compare them with.
- **Satellites in use:** Aqua (MODIS, 1 km), NOAA-20 and NOAA-21 (VIIRS, 375 m and 750 m). Data from Suomi NPP ended on 2 November 2026 and from Terra on 1 December 2026.

## How well it matches MIROVA

Satellite passes over the 11 volcanoes from 22 October to 21 December 2026, counting only alerts near the crater:

| Sensor | Night: MIROVA alerts we also published | Day: MIROVA alerts we also published | We published, MIROVA reported no heat on that date |
|---|---|---|---|
| VIIRS 375 m | 98.6% of 424 passes | 96.4% of 55 passes | 13 of 1,257 passes |
| VIIRS 750 m | 98.1% of 156 passes | 95.8% of 48 passes | 1 of 2,111 passes |
| MODIS | 97.2% of 71 passes | 80.0% of 20 passes | 0 of 308 passes |

The first two columns come from [`experiments/_s232_portada/`](experiments/_s232_portada/), and the last one, day and night together and starting on 3 November (VIIRS) or 2 December (MODIS), from the [weekly audit of 21 December](https://github.com/MendozaVolcanic/VRP-chile/blob/75bbee0a350af08c0894f2649e50745855baae4f/data/audit_continuous/latest.json). When both detect heat, the typical (median) power is within 3% of MIROVA's for every volcano and sensor with at least 10 nights. MIROVA alerts of 0.05 MW or less count
as "no heat". MIROVA's values come from its public pages, partly read from images, so they can contain reading errors. The [latest audit](data/audit_continuous/latest.json)
is replaced every week.

**The formula alone:** applied to the radiances in MIROVA's archive (48,360 records for 10 of these volcanoes; Tupungatito is not in it), it returns MIROVA's power within 0.17% for all
MODIS and VIIRS 375 m records and 99.0% of VIIRS 750 m records. The other 26 were seen at angles above 50°, where the archive holds lower values. This tests the formula, not the detection. Check it with
[`scripts/verificar_coeficientes_osf.py`](scripts/verificar_coeficientes_osf.py).

## Limits

- **Daytime is weaker.** From 22 October to 21 December MIROVA published 434 alerts of 1 MW or more for these volcanoes and we missed 9. Eight were daytime passes at Nevados de Chillán (3 to 10 MW), where
  another pass of the same date was published. The other was a night pass at Chaitén (1.07 MW), missed entirely.
- Clouds hide heat. A night without detections is not proof of a quiet volcano.
- A detection can be a fire or another hot source, not the volcano.
- Known differences with MIROVA are listed in [`docs/MIROVA_DIVERGENCES.md`](docs/MIROVA_DIVERGENCES.md) (in Spanish).
- It supports volcano monitoring. It is not an official alert.

## Run it

You need Python 3.11, Git and a free [NASA Earthdata](https://urs.earthdata.nasa.gov/) account. The full history is large (about 14 GB), so download only the code:

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/MendozaVolcanic/VRP-chile
cd VRP-chile
git sparse-checkout set pipeline scripts docs tests experiments/_s158_d17_diseno experiments/_s158_audit_r2/oraculo
pip install -r requirements.txt pytest
```

Test the translation of the MIROVA code against its published example (no NASA account needed):

```bash
python -m pytest tests/test_mirova_v750_codigo_s162.py
```

Process one volcano and one date. First copy `.env.example` to `.env` and add your Earthdata token:

```bash
python scripts/run_pipeline.py --volcano Villarrica --date 2026-12-20
```

The result is written to `data/mirova_equivalent/Villarrica.json`. Only the token is needed; leave the user name and password lines out.

If `pip install` fails on `pyhdf` (used only for MODIS), run `conda install -c conda-forge pyhdf` first and repeat.

## Find your way

| Looking for | Go to |
|---|---|
| The translated MIROVA code | [`pipeline/mirova_v750_codigo.py`](pipeline/mirova_v750_codigo.py) |
| Results per volcano | [`data/mirova_equivalent/`](data/mirova_equivalent/) |
| What each folder contains | [`docs/GUIA_CARPETAS.md`](docs/GUIA_CARPETAS.md) |
| How the system works and its version history (in Spanish) | [`docs/FICHA_SDA_VRP_CHILE.md`](docs/FICHA_SDA_VRP_CHILE.md) |

Most internal documents and code comments are in Spanish.

## Cite and reuse

- **Cite MIROVA first:** [Coppola et al. (2016)](https://doi.org/10.1144/SP426.5), [Campus et al. (2022)](https://doi.org/10.3390/s22051713) and the
  [MIROVA code](https://doi.org/10.17605/OSF.IO/ZM62W). Then cite this project with [`CITATION.cff`](CITATION.cff) ("Cite this repository" on GitHub).
- **Our code** is AGPL-3.0-or-later. **Our data and documents** are CC BY 4.0.
- **MIROVA material is not ours to license.** Its code keeps the MIT license. The tables, images and maps copied from its website for comparison follow
  [MIROVA's terms](https://www.mirovaweb.it/NRT/credits.php): non-commercial use, with attribution, and limits on altering or transforming them. Some of our tables were extracted from its pages, and that use
  has not been confirmed with MIROVA. [`NOTICE`](NOTICE) (in Spanish) lists every source.

## Contact

Nicolás Mendoza, geologist at SERNAGEOMIN (Chile's geology and mining service). For questions or corrections, [open an issue](https://github.com/MendozaVolcanic/VRP-chile/issues). For questions about MIROVA
itself, use the contact on [its website](https://www.mirovaweb.it/NRT/credits.php).
