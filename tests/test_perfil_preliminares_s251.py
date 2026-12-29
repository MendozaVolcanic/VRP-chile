# -*- coding: utf-8 -*-
"""S251: perfil de prueba para medir los 42 volcanes preliminares con las reglas de MIROVA de S250, y desde su lectura, el que se publica.

EL FENÓMENO. MIROVA no publica esos 42 volcanes, así que no hay cifra con qué comprobar ahí las reglas que mejoraron a los 11. La prueba
(rama s251-prueba-preliminares) los mide de noche con y sin ellas. Para eso hace falta un perfil que las lleve y que no pueda escribir
en la carpeta publicada.

QUÉ VIGILA. (1) El perfil de prueba y el de los 42 son iguales salvo nombre y carpeta. (2) Qué reglas rigen de verdad en los 42: ninguna
hecha para un volcán. (3) El reproceso lo acepta sólo en los 42. (4) Lo que se probó es lo que se publica."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
for d in (".", "experiments/_s172_retro_paquete", "experiments/_s180_reemplazo_via", "experiments/_s249_historia"):
    sys.path.insert(0, str(RAIZ / d))
import plan_trozos_historia as PH  # noqa: E402

import pipeline.profile as PERFIL  # noqa: E402
import pipeline.reglas_mirova as RG  # noqa: E402

PRUEBA, HOY = "_s172_retro_prelim_s251", "sombra_34"
FAMILIAS = ("VIIRS375", "VIIRS750", "MODIS")
REGLAS = {"ENABLE_V375_SATURADAS_AL_TECHO", "ENABLE_V375_TECHO_367K", "ENABLE_V375_CAJA_CENTRO", "ENABLE_V375_CAJA_CAULLE",
          "ENABLE_V375_DIA_20_15", "ENABLE_V375_PISO_DIA_004", "ENABLE_VIIRS_FONDO_DESDE_SUR", "MODIS_BANDA32_NOCHE",
          "MODIS_BANDA32_DIA", "ENABLE_MODIS_CAJA_PROPIA"}


def constantes(perfil):
    codigo = ("import json, pipeline.profile as p; f = lambda v: sorted(map(str, v)) if isinstance(v, (set, frozenset)) else "
              "repr(v); print('@@' + json.dumps({k: f(v) for k, v in vars(p).items() if k.isupper()}))")
    r = subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, env=dict(os.environ, VRP_PROFILE=perfil),
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads([x for x in r.stdout.splitlines() if x.startswith("@@")][0][2:])


def vigentes(perfil, mp, volcan, familia, dia):
    mp.setenv("VRP_PROFILE", perfil)
    return RG.vigentes(RG.de_thresholds(PERFIL._load_profile()["thresholds"]), familia, volcan, dia)


def test_el_perfil_con_que_se_probo_es_el_que_se_publica():
    """Lo que juzgó la prueba (runs 52568130440 y 52572812979) es, constante por constante, lo que corren los 42."""
    a, b = constantes(HOY), constantes(PRUEBA)
    assert {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)} == {"PROFILE_NAME", "DATA_SUBDIR"}
    v = constantes("sombra_codigo_mirova")      # control: contra la sombra retirada, que quedó fija, se ven las reglas
    assert {k for k in v.keys() | b.keys() if v.get(k) != b.get(k)} == REGLAS | {"PROFILE_NAME", "DATA_SUBDIR"}
    assert b["DATA_SUBDIR"] == repr(PRUEBA)
    assert b["ENABLE_DAYTIME_VIIRS"] == b["ENABLE_DAYTIME_MODIS"] == "False"      # en los 42 no se publica el día


def test_en_los_42_rigen_solo_las_reglas_generales(monkeypatch):
    espera = {"VIIRS375": ["v375_caja_2500m", "v375_techo_367k", "viirs_fondo_desde_sur"], "VIIRS750": ["viirs_fondo_desde_sur"],
              "MODIS": ["modis_banda32_hibrida"]}
    assert len(PH.LOS_34) >= 42
    for v in PH.LOS_34:
        assert {f: vigentes(PRUEBA, monkeypatch, v, f, 0) for f in FAMILIAS} == espera, v
    # control: la comparación sí ve una caja hecha para un volcán
    assert vigentes(PRUEBA, monkeypatch, "Copahue", "MODIS", 0) != espera["MODIS"]


def test_el_flujo_de_los_42_corre_su_perfil_y_no_el_de_prueba():
    flujo = yaml.safe_load((RAIZ / ".github" / "workflows" / "sombra-34.yml").read_text(encoding="utf-8"))
    assert PRUEBA not in json.dumps(flujo, default=str) and "--profile sombra_34" in json.dumps(flujo, default=str)


def test_el_reproceso_lo_acepta_solo_en_los_42():
    jobs, saltados = PH.planificar(PRUEBA, "Calbuco,Socompa", "2026-11-29:2026-11-30")
    assert {j["vol"] for j in jobs} == {"Calbuco", "Socompa"} and saltados == []
    for vols in ("Lascar", "Calbuco,Lascar"):
        with pytest.raises(SystemExit):
            PH.planificar(PRUEBA, vols, "2026-11-29:2026-11-30")


def test_su_salida_no_puede_reemplazar_lo_publicado():
    """El unidor y el reemplazo de la historia tienen su lista de perfiles; éste no está. Encenderlo en lo publicado es otra decisión."""
    import aplicar_historia
    import unir_trozos
    assert "_s172_retro_s250" in unir_trozos.PERFILES and "_s172_retro_s250" in aplicar_historia.PERFILES      # control
    assert PRUEBA not in unir_trozos.PERFILES and PRUEBA not in aplicar_historia.PERFILES
