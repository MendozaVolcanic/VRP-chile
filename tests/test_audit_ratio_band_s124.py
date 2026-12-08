# -*- coding: utf-8 -*-
"""La auditoría debe juzgar la MEDIANA con la banda estricta, no con la floja.

POR QUÉ (S124): `~memory/reference_paridad_mirova_umbrales.md` define DOS bandas
distintas y por una buena razón física:

  - **Una detección individual**: [0,5 – 2,0]. MIROVA declara ±30 % de error en
    el método MIR; si ambos instrumentos tienen ese error, el ratio de una noche
    puntual fluctúa naturalmente entre 0,54 y 1,85.
  - **La mediana de un volcán**: [0,7 – 1,4]. Textual: *"más estricto que
    individual porque mide tendencia central, no outliers puntuales. Mediana
    2.0 = sesgo sistemático, no ruido"*.

`auto_audit_weekly.py` aplicaba la banda floja a la mediana — 4× de ancho donde
el criterio propio pide 2×. Con eso, dos selecciones de cluster que difieren 17 %
(0,71 vs 0,83 global) "pasaban" las dos, y cuatro volcanes sub-reportando 35-50 %
quedaban invisibles.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.auto_audit_weekly import (RATIO_BAND_INDIVIDUAL,  # noqa: E402
                                       RATIO_BAND_MEDIAN,
                                       evaluar_ratio_mediano)


def test_las_dos_bandas_existen_y_la_de_mediana_es_mas_estricta():
    assert RATIO_BAND_MEDIAN == (0.7, 1.4)
    assert RATIO_BAND_INDIVIDUAL == (0.5, 2.0)
    lo_m, hi_m = RATIO_BAND_MEDIAN
    lo_i, hi_i = RATIO_BAND_INDIVIDUAL
    assert lo_i < lo_m and hi_m < hi_i, "la de mediana debe estar contenida"


@pytest.mark.parametrize("ratio,esperado", [
    (1.00, None),      # paridad
    (0.70, None),      # borde inferior inclusive
    (1.40, None),      # borde superior inclusive
    (0.62, "sub"),     # Lascar medido S124 — antes pasaba con la banda floja
    (0.61, "sub"),     # Isluga medido S124
    (0.36, "sub"),     # Llaima medido S124
    (1.57, "sobre"),   # sobre-estimación
    (4.86, "sobre"),   # Villarrica congelada pre-flip
])
def test_veredicto_por_ratio(ratio, esperado):
    v = evaluar_ratio_mediano("Villarrica", ratio, n_noches=50)
    if esperado is None:
        assert v is None, f"{ratio} debería estar en banda"
    else:
        assert v is not None and esperado in v.lower()


def test_los_casos_que_la_banda_floja_dejaba_pasar():
    """El corazón del bug: 0,62 y 0,61 pasaban [0,5-2,0] y no debían."""
    for ratio in (0.62, 0.61):
        assert RATIO_BAND_INDIVIDUAL[0] <= ratio <= RATIO_BAND_INDIVIDUAL[1]
        assert evaluar_ratio_mediano("Villarrica", ratio, n_noches=50) is not None


def test_n_insuficiente_no_flaggea():
    """Llaima tiene n=2 en la ventana S124: no es concluyente."""
    assert evaluar_ratio_mediano("Llaima", 0.36, n_noches=2) is None


def test_sobre_estimar_lastarria_se_reporta():
    """[SUPERADO en S215 por R5FCD-107, texto conservado: «Lastarria sub-banda es el cat-b Lazufre conocido
    (AUDIT_S119 §2.3)», y la prueba exigía None para 0,47 con n=95.] La sub-banda ahora se reporta (ver
    test_sin_excepcion_de_sub_banda_s215); sobre-estimar se reportaba y se sigue reportando."""
    assert evaluar_ratio_mediano("Lastarria", 2.5, n_noches=95) is not None


def test_el_flag_referencia_el_hallazgo_para_no_leerse_como_regresion():
    v = evaluar_ratio_mediano("Villarrica", 0.62, n_noches=50)
    assert "S124" in v, "el flag debe apuntar al hallazgo documentado"


@pytest.mark.parametrize("volcan,ratio,n", [("Lascar", 0.435, 43), ("Isluga", 0.54, 52), ("Lastarria", 0.47, 95)])
def test_sin_excepcion_de_sub_banda_s215(volcan, ratio, n):
    """S215 (auditoría de Codex, ronda 5, R5FCD-107). POR QUÉ: la excepción de S141 (Láscar e Isluga) y la de AUDIT_S119
    (Lastarria) callaban la sub-banda de esos tres volcanes. Con la vía su magnitud volvió a la banda (corrida semanal
    del 2026-12-07: 0,997, 1,0 y 0,978 en V375), así que la excepción ya sólo callaría una caída nueva. Quitarla no abre
    aviso hoy (0 flags nuevos en las cuatro corridas semanales del 2026-11-16 al 2026-12-07, medido con
    D:/vrp-trabajo/temporales/s215/s215-vigentes/pr3/medir_sin_excepcion.py). Mismos valores que exigían None antes
    (issue #661 y AUDIT_S119): ahora se reportan como sub-estima, con y sin sensor.
    [SUPERADO en S215, texto conservado de test_lascar_e_isluga_sub_banda_son_conocidos_hasta_la_fase_1: «S141
    (decisión Nicolás, 2026-09-14): la magnitud baja de Láscar e Isluga es el déficit de régimen débil de S124 que la
    Fase 1 del plan de paridad ataca. Salió en el issue semanal las cuatro semanas seguidas (#511, #568, #603, #661)
    por lo mismo, y un issue que repite lo ya sabido deja de leerse y tapa una regresión real. Valores del issue
    #661.»]"""
    for sensor in (None, "VIIRS375"):
        v = evaluar_ratio_mediano(volcan, ratio, n_noches=n, sensor=sensor)
        assert v is not None and "SUB-estima" in v and volcan in v, (volcan, sensor, v)
    # Sobre-estimar sigue reportándose, y en banda o con n chico sigue sin aviso.
    assert evaluar_ratio_mediano(volcan, 1.6, n_noches=n) is not None
    assert evaluar_ratio_mediano(volcan, 0.997, n_noches=n) is None
    assert evaluar_ratio_mediano(volcan, ratio, n_noches=2) is None


def test_docstring_del_modulo_no_afirma_la_excepcion_s215():
    """S215 (verificador limpio de #1240, A113): el docstring del módulo decía que Lastarria estaba exceptuada y que la
    banda de magnitud era [0.5, 2.0]. Fuera de los tramos marcados SUPERADO (texto conservado), no lo dice."""
    import re
    import scripts.auto_audit_weekly as A
    vigente = re.sub(r"\[SUPERADO.*?»\]", "", A.__doc__, flags=re.S)
    assert "Lastarria" not in vigente and "Excepción documentada" not in vigente, vigente
    assert "[0.7, 1.4]" in vigente and "[0.5, 2.0]" not in vigente, vigente
