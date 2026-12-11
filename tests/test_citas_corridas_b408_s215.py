"""B-408 (auditoría S213): citas `archivo:línea` de documentos vivos que apuntaban a una línea que ya no tenía lo que
la frase nombra. Cada caso fija la cita por su texto en el documento y exige que la línea citada HOY contenga el
ancla: el texto de código que la frase describe.

POR QUÉ. El código crece y las citas quedan atrás (regla A101): `scripts/remapear_citas.py` sólo remapea las citas
`archivo:N` de los documentos que tiene en su lista y sólo cuando alguien lo corre; las «(l. N)» sueltas, MISSION.md
y los comentarios de `pipeline/` quedaban fuera. Una cita corrida cuesta tiempo y puede llevar a creer que una línea
hace otra cosa. Si un cambio de código vuelve a correr una de estas, la prueba lo dice; se arregla con
`python scripts/remapear_citas.py <archivo> --docs <doc>` (o a mano si la línea se editó).

Las cuatro citas que viven en comentarios de `pipeline/process_*.py` y `pipeline/store.py` (A45: esos archivos no se
tocan sin tag defensivo y sí de Nicolás) quedan como xfail estricto: documentan la deriva y avisan cuando se corrijan.
"""
import re
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
DIV = "docs/MIROVA_DIVERGENCES.md"
MIS = "docs/MISSION.md"
PM = "pipeline/process_modis.py"
PV = "pipeline/process_viirs.py"
PVM = "pipeline/process_viirs_mod.py"
DC = "pipeline/detection_context.py"
CERO_BT = "bt_path_hot = np.zeros_like(bt_path_hot"

# (documento, regex con 1 o 2 grupos: línea inicial y final opcional, archivo citado, ancla que debe estar en el rango)
CASOS = [
    (DIV, r"default de `profile\.py:(\d+)`", "pipeline/profile.py", "ENABLE_UNSUITABLE_FILTERS_267_273: bool"),
    # Ya correcta antes de S215: la línea 104 es la compuerta `far` (el instrumento de la auditoría buscaba el
    # nombre `mirovaEqVrp` en ella). Queda como control de que la prueba no exige el nombre equivocado.
    (DIV, r"`audit_metrics\.py:(\d+)` lo anula", "pipeline/audit_metrics.py", "if dc and dc != 'summit':"),
    (DIV, r"`mirovaEqVrp` \(`frontend/index\.html:(\d+)`", "frontend/index.html", "function mirovaEqVrp("),
    (DIV, r"1-3 km, `test1_integrated\.py:(\d+),\d+,\d+`", "pipeline/test1_integrated.py", "roi_mask = (dist <= roi_km)"),
    (DIV, r"1-3 km, `test1_integrated\.py:\d+,(\d+),\d+`", "pipeline/test1_integrated.py", "np.median(L_bg_vals)"),
    (DIV, r"1-3 km, `test1_integrated\.py:\d+,\d+,(\d+)`", "pipeline/test1_integrated.py", "excess_roi = np.maximum"),
    (DIV, r"\(`frontend/index\.html:(\d+)-(\d+)`, el comentario «S106 ancla honesta»", "frontend/index.html",
     "S106 ancla honesta"),
    (DIV, r"\*\*Segunda cara\*\* \(`detection_context\.py:(\d+)-(\d+)` vs", DC, "return active_mask | newly_active"),
    (DIV, r"\*\*Segunda cara\*\* \(`detection_context\.py:\d+-\d+` vs `:(\d+)-(\d+)`", DC, "& gate_bt"),
    (DIV, r"\(`second_pass_adjacent`, `detection_context\.py:(\d+)`\)", DC, "def second_pass_adjacent("),
    (DIV, r"K1 se calcula \(`process_modis\.py:(\d+)-(\d+)`\)", PM, "nti_path_hot = ("),
    (DIV, r"entra a `combine_hot_paths` \(l\. (\d+)\)", PM, "combine_hot_paths("),
    (DIV, r"`hot_mask_2d = fp_hot` \(l\. (\d+)\) lo pisa", PM, "hot_mask_2d = fp_hot"),
    (DIV, r"`test1_mask=None` \(l\. (\d+)-(\d+)\)", PM, "_test1_mask_for_fp = ("),
    (DIV, r"Igual en `process_viirs\.py` \((\d+)-(\d+), \d+, \d+\)", PV, "nti_path_hot = ("),
    (DIV, r"Igual en `process_viirs\.py` \(\d+-\d+, (\d+), \d+\)", PV, "combine_hot_paths("),
    (DIV, r"Igual en `process_viirs\.py` \(\d+-\d+, \d+, (\d+)\)", PV, "hot_mask_2d = fp_hot"),
    (DIV, r"y `process_viirs_mod\.py` \((\d+)-(\d+), \d+, \d+\)\. Control", PVM, "nti_path_hot = ("),
    (DIV, r"y `process_viirs_mod\.py` \(\d+-\d+, (\d+), \d+\)\. Control", PVM, "combine_hot_paths("),
    (DIV, r"y `process_viirs_mod\.py` \(\d+-\d+, \d+, (\d+)\)\. Control", PVM, "hot_mask_2d = fp_hot"),
    (DIV, r"`rad\[dn > 32767\] = NaN` \(`process_modis\.py:(\d+)-(\d+)`\)", PM, "rad[dn > INVALID_SI_THRESHOLD] = np.nan"),
    # S219 (F1-306): el guard pasó de «BT > 500 K» al rango válido del archivo; la frase y el ancla cambian con él.
    (DIV, r"guard secundario a NaN fuera del rango válido del archivo \(l\. (\d+);", PM,
     "bt_mir = np.where(fuera_del_rango_valido("),
    (DIV, r"en `merge_mir_bands` \(l\. (\d+)-(\d+)\)", PM, "np.where(np.isnan(rad21), rad22, rad21)"),
    (DIV, r"sobre el anillo \(`detection_context\.py:(\d+)`", DC, "np.median(bg_vals)"),
    (DIV, r"`process_modis\.py:(\d+)-(\d+)`, \d+; `process_viirs_mod\.py:\d+`, sin alternativa", PM, "compute_bg_stats("),
    (DIV, r"`process_modis\.py:\d+-\d+`, (\d+); `process_viirs_mod\.py:\d+`, sin alternativa", PM,
     "L_bg_global = float(C1"),
    (DIV, r"`process_viirs_mod\.py:(\d+)`, sin alternativa en M-band", PVM,
     "L_bg_rad = bt_to_spectral_radiance(np.float64(t_bg)"),
    (DIV, r"Lastarria; `process_modis\.py:(\d+)-(\d+)`\)", PM, "compute_local_background("),
    (DIV, r"recortado a 0 \(`process_modis\.py:(\d+)`\)", PM, "delta_L = np.maximum(hotpix_rad - L_bg, 0.0)"),
    (DIV, r"`_select_thresholds` \(`process_modis\.py:(\d+)-(\d+)`\)", PM, "def _select_thresholds("),
    (DIV, r"`run_pipeline\.py:(\d+)-(\d+)`, `store\.py", "scripts/run_pipeline.py", "SKIP daytime"),
    (DIV, r"`run_pipeline\.py:\d+-\d+`, `store\.py:(\d+)-(\d+)`", "pipeline/store.py", "dt_utc.timetuple().tm_yday"),
    (DIV, r"`process_viirs\.py:(\d+)` la pone en cero", PV, CERO_BT),
    (DIV, r"\(lo mismo en `process_modis\.py:(\d+)` y", PM, CERO_BT),
    (DIV, r"`process_viirs_mod\.py:(\d+)`\), así que el `true` del YAML", PVM, CERO_BT),
    (MIS, r"\(`process_viirs\.py:(\d+)-(\d+)`, `process_modis\.py:\d+-\d+`, `process_viirs_mod", PV,
     "Regla D Test 1-priority"),
    (MIS, r"`process_modis\.py:(\d+)-(\d+)`, `process_viirs_mod\.py:\d+`; líneas", PM, "portar Regla D Test 1-priority"),
    (MIS, r"`process_viirs_mod\.py:(\d+)`; líneas actualizadas", PVM, "test1_hotspot_dist_km"),
    (MIS, r"`ENABLE_TEST1_PRIORITY_WEAK_CLUSTER` \(`process_viirs\.py:(\d+)`\)", PV, "ENABLE_TEST1_PRIORITY_WEAK_CLUSTER"),
    (MIS, r"`_apply_vrp_floor` \(`pipeline/store\.py:(\d+)-(\d+)`\)", "pipeline/store.py", "def _apply_vrp_floor("),
    (MIS, r"y se llama en `store\.py:(\d+)`", "pipeline/store.py", "_apply_vrp_floor(record)"),
    ("pipeline/path_d_cap.py", r"process_modis\.py:(\d+)\+:\d+", PM, "> PATH_D_ONLY_CAP_MW"),
    ("pipeline/path_d_cap.py", r"process_modis\.py:\d+\+:(\d+)", PM, "> PATH_D_ONLY_CAP_MW"),
]

# A45: comentarios dentro de archivos que este PR no puede tocar. Deriva medida en S215 (B-408).
A45 = [
    (PV, r"\(process_modis\.py:(\d+),\d+\)", PM, "CLOUD_MASK_BT_K"),
    (PVM, r"replicar `compute_local_background` block de process_viirs\.py:(\d+)", PV, "compute_local_background"),
    (PVM, r"para no correr la cita `process_viirs_mod\.py:(\d+)`", PVM, "def _parse_datetime("),
    ("pipeline/store.py", r"`isSummitDetection` \(index\.html:(\d+)\)", "frontend/index.html", "function isSummitDetection("),
]


def _leer(ruta):
    return (RAIZ / ruta).read_text(encoding="utf-8")


def _verificar(doc, patron, archivo, ancla):
    hallados = list(re.finditer(patron, _leer(doc)))
    assert len(hallados) == 1, f"{doc}: el patrón {patron!r} aparece {len(hallados)} veces (debe ser 1)"
    m = hallados[0]
    ini = int(m.group(1))
    fin = int(m.group(2)) if m.lastindex and m.lastindex >= 2 else ini
    lineas = _leer(archivo).split("\n")
    assert 1 <= ini <= fin <= len(lineas), f"{doc} cita {archivo}:{ini}-{fin}, fuera del archivo ({len(lineas)} líneas)"
    rango = lineas[ini - 1:fin]
    assert any(ancla in l for l in rango), (
        f"{doc} cita {archivo}:{ini}-{fin} y ahí no está «{ancla}»; hoy está en "
        f"{[i + 1 for i, l in enumerate(lineas) if ancla in l][:5]}"
    )


@pytest.mark.parametrize("doc,patron,archivo,ancla", CASOS, ids=[f"{c[0].split('/')[-1]}:{c[3][:30]}" for c in CASOS])
def test_cita_apunta_a_lo_que_la_frase_nombra(doc, patron, archivo, ancla):
    _verificar(doc, patron, archivo, ancla)


@pytest.mark.xfail(strict=True, reason="A45: cita en comentario de pipeline/process_*.py o store.py, corrida (B-408)")
@pytest.mark.parametrize("doc,patron,archivo,ancla", A45, ids=[f"{c[0].split('/')[-1]}:{c[3][:30]}" for c in A45])
def test_cita_a45_sigue_corrida(doc, patron, archivo, ancla):
    _verificar(doc, patron, archivo, ancla)


def test_control_una_cita_corrida_se_detecta(tmp_path, monkeypatch):
    # Control positivo: el mismo verificador da rojo si la cita apunta a otra línea.
    (tmp_path / "doc.md").write_text("ver `x.py:2`", encoding="utf-8")
    (tmp_path / "x.py").write_text("a = 1\nb = 2\ndef f():\n", encoding="utf-8")
    monkeypatch.setattr(sys.modules[__name__], "RAIZ", tmp_path)
    with pytest.raises(AssertionError):
        _verificar("doc.md", r"`x\.py:(\d+)`", "x.py", "def f(")
    _verificar("doc.md", r"`x\.py:(\d+)`", "x.py", "b = 2")
