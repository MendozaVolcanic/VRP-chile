# -*- coding: utf-8 -*-
"""S251: rehacer una parte de la historia desde los recortes guardados (scripts/rehacer_desde_recortes.py).

POR QUÉ. El recorte ahorra bajar de nuevo la imagen, pero no puede mejorar lo que pasó: una pasada que falta, o un recorte que no se
puede leer, tiene que quedar como un día sin completar y nunca como una noche tranquila. Y una corrida de medición, hecha con el
cuadro corrido a propósito, no puede confundirse con un reproceso.

Los recortes son pasadas reales de Isluga y Copahue (tests/datos_s251_recorte). La entrega original se arma aquí.
"""
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
for _d in (REPO, REPO / "tests", REPO / "experiments" / "_s249_compartida", REPO / "experiments" / "_s249_historia",
           REPO / "experiments" / "_s180_reemplazo_via"):
    sys.path.insert(0, str(_d))
import aplicar_historia as A  # noqa: E402
import pipeline.mirova_v750_codigo as MV  # noqa: E402
import pipeline.profile as PERFIL  # noqa: E402
import pipeline.reglas_mirova as RG  # noqa: E402
import pipeline.store as store  # noqa: E402
import scripts.recortes_via as RV  # noqa: E402
import scripts.rehacer_desde_recortes as R  # noqa: E402
import scripts.run_pipeline as rp  # noqa: E402
import separar_trozos as S  # noqa: E402
import test_reglas_mirova_s250 as T  # noqa: E402
import unir_trozos as U  # noqa: E402

DATOS = REPO / "tests" / "datos_s251_recorte"
NUEVO, S250 = "_s172_retro_s251", "_s172_retro_s250"
TERRA, N21 = "MOD021KM.A2026255.1325.061.2026256013522.hdf", "VJ202MOD.A2026262.0542.021.2026262100159.nc"
D1, D2 = "2026-09-12", "2026-09-19"
ORIGINAL = "compartido-2-2026-09-12_2026-09-19-intento-1"


@pytest.fixture
def con_perfil(monkeypatch):
    """Deja el proceso como si hubiera partido con ese perfil (los perfiles de reproceso sólo difieren en las reglas)."""
    def poner(nombre):
        monkeypatch.setenv("VRP_PROFILE", nombre)
        t = PERFIL._load_profile()["thresholds"]
        for k, v in vars(RG.de_thresholds(t)).items():
            monkeypatch.setattr(PERFIL, k, v)
        monkeypatch.setattr(PERFIL, "PROFILE_NAME", nombre)
        monkeypatch.setattr(store, "PROFILE_NAME", nombre)
    return poner


@pytest.fixture
def trozo(tmp_path):
    """(recortes, original): dos días de Isluga, completos."""
    rec = tmp_path / "recortes"
    shutil.copytree(DATOS / "Isluga", rec / "Isluga")
    orig = tmp_path / "corrida" / ORIGINAL
    orig.mkdir(parents=True)
    escribir(orig, {D1: ("completo", []), D2: ("completo", [])},
             [("2026-09-12 13:25", "MODIS_TERRA", TERRA), ("2026-09-19 05:42", "VIIRS_NOAA21_750", N21)])
    return rec, orig


def escribir(orig, dias, pasadas):
    (orig / "resumen.json").write_text(json.dumps({"perfil": S250, "terminado": True, "volcanes": {
        "Isluga": {d: {"estado": e, "motivos": m} for d, (e, m) in dias.items()}}}), encoding="utf-8")
    (orig / "Isluga.json").write_text(json.dumps({"volcano": "Isluga", "records": [
        {"datetime_utc": t, "sensor": s, "granule": g} for t, s, g in pasadas]}), encoding="utf-8")


def correr(trozo, tmp_path, perfil=NUEVO, **k):
    rec, orig = trozo
    codigo = R.rehacer(perfil, k.pop("recortes", rec), orig, tmp_path / "salida", **k)
    d, = [x for x in (tmp_path / "salida").iterdir() if not x.name.startswith("registro-")]
    res = json.loads((d / "resumen.json").read_text(encoding="utf-8"))
    ruta = d / "Isluga.json"
    recs = {(r["datetime_utc"], r["sensor"]): r for r in json.loads(ruta.read_text(encoding="utf-8"))["records"]} if ruta.exists() else {}
    return codigo, d, res, recs


P1, P2 = ("2026-09-12 13:25", "MODIS_TERRA"), ("2026-09-19 05:42", "VIIRS_NOAA21_750")


# ------------------------------------------------------------------------------------------------ mide lo mismo que la vía
@pytest.mark.parametrize("perfil,mw", [(S250, (2.477, 1.198)), (NUEVO, (2.079, 1.198))])
def test_da_el_record_de_la_via_con_el_perfil_pedido(trozo, tmp_path, con_perfil, perfil, mw):
    con_perfil(perfil)
    codigo, d, res, recs = correr(trozo, tmp_path, perfil)
    assert codigo == 0 and d.name == ORIGINAL and res["perfil"] == perfil and res["terminado"] is True and "medicion" not in res
    assert {x["estado"] for x in res["volcanes"]["Isluga"].values()} == {"completo"}
    assert (recs[P1]["vrp_mw"], recs[P2]["vrp_mw"]) == mw
    for clave, g in ((P1, TERRA), (P2, N21)):
        r = recs[clave]
        ruta, = (DATOS / "Isluga").glob(f"*__{g}.npz")
        directo = RV.medir(ruta, T.V["Isluga"], clave[1])
        directo = json.loads(json.dumps(directo))        # nada cambia al pasar por process_date; el almacén sólo agrega claves
        cumulo = directo.pop("primary_cluster")
        assert {k: r[k] for k in directo} == directo and {k: r["primary_cluster"][k] for k in cumulo} == cumulo
        assert r["granule"] == g and r["product_version"] == "standard" and r["regimen"]["perfil"] == perfil


def test_modis_recibe_la_linea_en_que_parte_el_recorte(trozo, tmp_path, con_perfil, monkeypatch):
    """Sin ella los barridos de diez detectores quedarían corridos y se borrarían otras filas."""
    con_perfil(NUEVO)
    vistos, orig = [], MV.filas_repetidas_modis
    monkeypatch.setattr(MV, "filas_repetidas_modis", lambda la, l0=0: vistos.append(l0) or orig(la, l0))
    correr(trozo, tmp_path)
    ruta, = (DATOS / "Isluga").glob("MODIS__*.npz")
    esperada = int(RV.np.load(ruta)["linea0"])
    assert vistos == [esperada] and esperada % 10 != 0


def test_del_zip_sin_descomprimir_a_disco_da_lo_mismo(trozo, tmp_path, con_perfil):
    con_perfil(NUEVO)
    z = tmp_path / "recortes-2.zip"
    with zipfile.ZipFile(z, "w") as zf:
        for p in (trozo[0] / "Isluga").iterdir():
            zf.write(p, f"Isluga/{p.name}")
    _, _, res, recs = correr(trozo, tmp_path, recortes=z)
    assert recs[P1]["vrp_mw"] == 2.079 and res["desde_recortes"]["recortes"] == "recortes-2.zip"
    assert not [p for p in (tmp_path / "salida").rglob("*.npz")]


def test_al_salir_todo_queda_como_estaba_y_no_se_toca_la_red(trozo, tmp_path, con_perfil, monkeypatch):
    con_perfil(NUEVO)
    nombres = [(MV, n) for n in ("calcular_vrp_granulo", "leer_radiancia_l1b", "leer_radiancia_modis", "leer_geo_l1b", "leer_geo_mxd03",
                                 "cuadro_grilla")] + [(rp.fetch, "fetch_for_volcano"), (rp, "_sin_record"), (rp, "TMP_DIR"), (store, "DATA_DIR"),
                                                      (store, "_marca_regimen")]
    antes = [getattr(m, n) for m, n in nombres]

    def red(*a, **k):
        raise AssertionError("pidió algo a NASA")
    for n in ("auth", "search_granules", "download_granules"):
        monkeypatch.setattr(rp.fetch, n, red)
    assert correr(trozo, tmp_path, margen=0.002)[0] == 0
    assert [getattr(m, n) for m, n in nombres] == antes


# ------------------------------------------------------------------------------------------------ lo que falta no se inventa
def test_un_recorte_que_falta_deja_el_dia_incompleto(trozo, tmp_path, con_perfil):
    con_perfil(NUEVO)
    next((trozo[0] / "Isluga").glob("MODIS__*")).unlink()
    codigo, _, res, recs = correr(trozo, tmp_path)
    dia = res["volcanes"]["Isluga"][D1]
    assert codigo == 3 and dia["estado"] == "incompleto" and "no está el recorte" in dia["motivos"][0] and P1 not in recs
    assert res["volcanes"]["Isluga"][D2]["estado"] == "completo" and recs[P2]["vrp_mw"] == 1.198


def test_un_recorte_que_no_se_lee_deja_el_dia_incompleto(trozo, tmp_path, con_perfil):
    con_perfil(NUEVO)
    next((trozo[0] / "Isluga").glob("VIIRS750__*")).write_bytes(b"cortado")
    codigo, _, res, _ = correr(trozo, tmp_path)
    assert codigo == 3 and res["volcanes"]["Isluga"][D2]["estado"] == "incompleto" and res["volcanes"]["Isluga"][D1]["estado"] == "completo"


def test_una_pasada_del_original_que_aqui_no_sale_deja_el_dia_incompleto(trozo, tmp_path, con_perfil, monkeypatch):
    con_perfil(NUEVO)
    real = MV.calcular_vrp_granulo
    monkeypatch.setattr(MV, "calcular_vrp_granulo", lambda *a, **k: None if k.get("familia") == "MODIS" else real(*a, **k))
    _, _, res, _ = correr(trozo, tmp_path)
    d = res["volcanes"]["Isluga"][D1]
    assert d["estado"] == "incompleto" and "MODIS_TERRA 2026-09-12 13:25" in d["motivos"][0]


def test_una_imagen_que_no_cubre_el_volcan_no_hace_leer_posiciones_ni_pedir_la_vecina(trozo, tmp_path, con_perfil, monkeypatch):
    """La vía la descarta sin record, igual que en el original: el día sigue completo. Averiguar por qué relee el archivo, que aquí
    está vacío, y en los volcanes sin MIROVA le pide a NASA el de al lado."""
    from scripts import borde_pasada
    con_perfil(NUEVO)
    real = MV.calcular_vrp_granulo
    monkeypatch.setattr(MV, "calcular_vrp_granulo", lambda *a, **k: None if k.get("familia") == "MODIS" else real(*a, **k))
    monkeypatch.setattr(borde_pasada, "motivo", lambda *a, **k: (_ for _ in ()).throw(AssertionError("releyó las posiciones")))
    shutil.copy(next((trozo[0] / "Isluga").glob("MODIS__*")), trozo[0] / "Isluga" / f"MODIS__{TERRA.replace('A2026255', 'A2026262')}.npz")
    escribir(trozo[1], {D2: ("completo", [])}, [("2026-09-19 05:42", "VIIRS_NOAA21_750", N21)])
    codigo, _, res, _ = correr(trozo, tmp_path)
    assert codigo == 0 and res["volcanes"]["Isluga"][D2] == {"estado": "completo", "motivos": []}


@pytest.mark.parametrize("estado", ["incompleto", "sin_intentar"])
def test_lo_que_el_original_no_completo_sigue_sin_completar_con_su_motivo(trozo, tmp_path, con_perfil, estado):
    con_perfil(NUEVO)
    escribir(trozo[1], {D1: (estado, ["descarga VIIRS_SNPP: cortada"]), D2: ("completo", [])},
             [("2026-09-12 13:25", "MODIS_TERRA", TERRA), ("2026-09-19 05:42", "VIIRS_NOAA21_750", N21)])
    codigo, _, res, _ = correr(trozo, tmp_path)
    d = res["volcanes"]["Isluga"][D1]
    assert codigo == 3 and d["estado"] == estado and "descarga VIIRS_SNPP: cortada" in d["motivos"][0]


def test_un_dia_sin_ningun_record_no_es_completo(trozo, tmp_path, con_perfil):
    con_perfil(NUEVO)
    escribir(trozo[1], {"2026-09-13": ("completo", [])}, [])
    _, _, res, _ = correr(trozo, tmp_path)
    assert res["volcanes"]["Isluga"]["2026-09-13"] == {"estado": "incompleto", "motivos": ["ningún record en todo el día"]}


# ------------------------------------------------------------------------------------------------ quién lo consume
def _separar(corrida, tmp_path, perfil):
    out = tmp_path / "separado"
    return S.separar([corrida], out, perfil, "Isluga", f"{D1}:{D1},{D2}:{D2}"), out


def test_el_separador_de_trozos_lo_acepta_y_deja_fuera_lo_incompleto(trozo, tmp_path, con_perfil):
    con_perfil(NUEVO)
    next((trozo[0] / "Isluga").glob("MODIS__*")).unlink()
    correr(trozo, tmp_path)
    faltan, out = _separar(tmp_path / "salida", tmp_path, NUEVO)
    assert faltan == {"Isluga": [D1]} and [p.name for p in out.iterdir()] == [f"trozo-Isluga-2-{D2}_{D2}-intento-1"]


@pytest.mark.parametrize("perfil,mw", [(S250, 2.477), (NUEVO, 2.079)])
def test_la_cadena_entera_rehacer_separar_unir_y_aplicar(trozo, tmp_path, con_perfil, perfil, mw):
    """POR QUÉ entera y por la línea de comandos: cada paso tiene su propia lista de perfiles aceptados, y con uno que no conozca el
    perfil la historia recalculada no se puede aplicar. Las pruebas de cada paso por separado no lo ven."""
    con_perfil(perfil)
    escribir(trozo[1], {D1: ("completo", [])}, [("2026-09-12 13:25", "MODIS_TERRA", TERRA)])      # un solo día: el reemplazo no acepta huecos
    correr(trozo, tmp_path, perfil)
    separado = tmp_path / "separado"
    assert S.separar([tmp_path / "salida"], separado, perfil, "Isluga", f"{D1}:{D1}") == {}
    union, datos, inf = tmp_path / "union", tmp_path / "datos", tmp_path / "aplicar.json"

    def orden(guion, *a):
        s = subprocess.run([sys.executable, str(REPO / "experiments" / guion), *map(str, a)], cwd=REPO, capture_output=True, text=True, encoding="utf-8",
                           env=dict(os.environ, VRP_PROFILE="mirova_equivalent", PYTHONIOENCODING="utf-8"))
        assert s.returncode == 0, s.stderr[-600:]
    orden("_s180_reemplazo_via/unir_trozos.py", "--perfil", perfil, "--salida", union, "--informe", union / "informe_union.json", separado)
    r, = [x for x in A._gz(union / "Isluga.json.gz")["records"] if x["sensor"] == P1[1]]
    viejo = {k: v for k, v in r.items() if k != "diag_codigo_mirova"} | {
        "vrp_mw": 9.9, "diag_codigo_mirova": {k: v for k, v in r["diag_codigo_mirova"].items() if k != "reglas_mirova"}}
    datos.mkdir()
    (datos / "Isluga.json").write_text(json.dumps({"volcano": "Isluga", "records": [viejo]}), encoding="utf-8")
    orden("_s249_historia/aplicar_historia.py", "--datos", datos, "--union", union, "--desde", D1, "--hasta", D1, "--perfil", perfil,
          "--volcanes", "Isluga", "--codigo-sha", r["regimen"]["codigo_sha"], "--sin-rapidas", "--informe", inf, "--aplicar")
    assert json.loads(inf.read_text(encoding="utf-8"))["aplicado"] is True
    publicado, = json.loads((datos / "Isluga.json").read_text(encoding="utf-8"))["records"]
    assert publicado["vrp_mw"] == mw and publicado["diag_codigo_mirova"]["reglas_mirova"] == r["diag_codigo_mirova"]["reglas_mirova"]


def test_sin_el_archivo_del_volcan_en_el_original_se_rehusa(trozo, tmp_path, con_perfil):
    """POR QUÉ: con el archivo borrado y un recorte menos, el día salía completo con una pasada menos y nadie lo veía."""
    con_perfil(NUEVO)
    (trozo[1] / "Isluga.json").unlink()
    next((trozo[0] / "Isluga").glob("MODIS__*")).unlink()
    with pytest.raises(R.MalUso, match="Isluga.*falta su archivo"):
        correr(trozo, tmp_path)
    assert not (tmp_path / "salida").exists()
    # un volcán sin ningún día completo no tenía nada que perder: sigue incompleto, con su motivo
    escribir(trozo[1], {D1: ("incompleto", ["ningún record en todo el día"])}, [])
    (trozo[1] / "Isluga.json").unlink()
    codigo, _, res, _ = correr(trozo, tmp_path)
    assert codigo == 3 and res["volcanes"]["Isluga"][D1]["estado"] == "incompleto"


def test_todas_las_listas_de_la_cadena_conocen_el_perfil():
    import plan_trozos_historia as PT
    assert all(NUEVO in x for x in (PERFIL.VALID_PROFILES, U.PERFILES, A.PERFILES, PT.PERFILES_11))


def test_una_medicion_con_margen_no_se_puede_tomar_por_un_reproceso(trozo, tmp_path, con_perfil, monkeypatch):
    con_perfil(NUEVO)
    monkeypatch.setattr(PERFIL, "ENABLE_V750_RECORTE_CUADRO", True)      # la pasada que el margen mueve es de VIIRS 750
    codigo, d, res, recs = correr(trozo, tmp_path, margen=0.002)
    assert codigo == 0 and res["medicion"]["margen_cuadro_grados"] == 0.002 and "NO es un reproceso" in res["medicion"]["aviso"]
    assert recs[P2]["vrp_mw"] != 1.356, "el margen tiene que hacer algo"
    # cinco cerrojos: carpeta, perfil del resumen, estado del día, perfil del record y marca de la regla
    medicion = "medicion_margen_0.002_de_" + NUEVO
    assert not S.PAT.match(d.name) and res["perfil"] == medicion and medicion not in PERFIL.VALID_PROFILES
    assert {x["estado"] for x in res["volcanes"]["Isluga"].values()} == {"medicion"}
    r = recs[P2]
    assert r["regimen"]["perfil"] == medicion and r["diag_codigo_mirova"]["reglas_mirova"] == ["recorte_cuadro_grilla_margen_0.002", "viirs_fondo_desde_sur"]
    assert not A.metodo_nuevo(r, "Isluga", NUEVO) and not A.metodo_nuevo(r, "Isluga", S250)
    assert _separar(tmp_path / "salida", tmp_path, NUEVO)[0] == {"Isluga": [D1, D2]}
    d.rename(d.parent / ORIGINAL)                       # aunque alguien cambie el nombre de la carpeta
    shutil.rmtree(tmp_path / "separado", ignore_errors=True)
    with pytest.raises(S.Rehusado, match="es del perfil"):
        _separar(tmp_path / "salida", tmp_path, NUEVO)


# ------------------------------------------------------------------------------------------------ mal uso
def test_no_mezcla_dos_corridas_ni_acepta_otra_carpeta_como_original(trozo, tmp_path, con_perfil):
    con_perfil(NUEVO)
    correr(trozo, tmp_path, volcanes=["Isluga"])
    with pytest.raises(R.MalUso, match="ya existe"):
        correr(trozo, tmp_path)
    with pytest.raises(R.MalUso, match="no es una entrega"):
        R.rehacer(NUEVO, trozo[0], trozo[0], tmp_path / "otra")
    with pytest.raises(R.MalUso, match="Villarrica"):
        R.rehacer(NUEVO, trozo[0], trozo[1], tmp_path / "otra", volcanes=["Villarrica"])


def _cli(trozo, tmp_path, *extra, perfil=NUEVO, limpio=True):
    codigo = f"import sys, scripts.rehacer_desde_recortes as R; R.arbol_limpio = lambda: {limpio}; sys.exit(R.main(sys.argv[1:]))"
    return subprocess.run([sys.executable, "-c", codigo, "--profile", perfil, "--recortes", str(trozo[0]), "--original", str(trozo[1]),
                           "--salida", str(tmp_path / "salida"), *extra], cwd=REPO, capture_output=True, text=True, encoding="utf-8",
                          env=dict(os.environ, PYTHONIOENCODING="utf-8"))


def test_por_linea_de_comandos_con_dos_procesos(trozo, tmp_path):
    s = _cli(trozo, tmp_path, "--procesos", "2")
    assert s.returncode == 0, s.stdout + s.stderr
    res = json.loads((tmp_path / "salida" / ORIGINAL / "resumen.json").read_text(encoding="utf-8"))
    assert res["perfil"] == NUEVO and {x["estado"] for x in res["volcanes"]["Isluga"].values()} == {"completo"}


@pytest.mark.parametrize("extra,k,dice", [
    ((), {"perfil": "mirova_equivalent"}, "no empieza por"), ((), {"perfil": "_s172_retro_k"}, "no mide los tres sensores"),
    (("--margen-cuadro", "0.002"), {"perfil": S250}, "con el recorte al cuadro encendido"), (("--margen-cuadro", "0"), {}, "distinto de cero"),
    ((), {"limpio": False}, "cambios sin commit")], ids=["perfil publicado", "guardia K", "margen sin recorte", "margen cero", "arbol sucio"])
def test_se_rehusa(trozo, tmp_path, extra, k, dice):
    s = _cli(trozo, tmp_path, *extra, **k)
    assert s.returncode == 2 and dice in s.stderr and not (tmp_path / "salida").exists()


def test_los_nombres_de_archivo_se_traducen_como_los_busca_el_pipeline():
    assert R.nombre_geo(TERRA) == "MOD03.A2026255.1325.061.2026256013522.hdf"
    assert R.nombre_geo("VNP02IMG_NRT.A2026262.0542.nc") == "VNP03IMG_NRT.A2026262.0542.nc" and R.plataforma("VNP02IMG_NRT.A2026262.0542.nc") == "VIIRS_SNPP"
    assert R.dia_de("VJ102MOD.A2026001.0000.x.nc") == "2026-01-01"
    from scripts.controles_datos_publicados import PREFIJOS
    assert R.PLATAFORMAS == PREFIJOS
