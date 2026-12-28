# -*- coding: utf-8 -*-
"""S238 (hallazgos 1 y 2 del verificador de #1430): dos procesos que escriben el mismo volcán no se borran nada.

POR QUÉ. data/cobertura/<volcán>.json dice qué pasadas del satélite no se pudieron medir. Es lo que separa «el volcán está
tranquilo» de «esa noche nadie pudo mirar». El NRT, los barridos y la sombra escriben ese archivo; si dos lo hacen a la vez,
`git pull --rebase -X theirs` lo mezclaba como texto y quedaba sólo la versión del que subía último: las marcas del otro
desaparecían y esa noche se leía como calma.

QUÉ EXIGE. (1) Con dos repos locales y los bloques REALES de los flujos, en las dos órdenes, no se pierde ninguna entrada.
(2) Lo que un proceso resolvió (midió la pasada) no revive. (3) La lista `sin_record` y `primera_hora` (PR #1440 a #1442) se
conservan, y todo funciona aunque todavía no existan. (4) Una cobertura ilegible nunca bloquea las pasadas medidas.
(5) Ningún flujo que escribe estos archivos sube sin pasar por la unión.
"""
from __future__ import annotations

import ast
import importlib.util
import itertools
import json
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_dos_escritores_s236 import RECS, ROOT, V, WF, Juguete, _git, con_bash  # noqa: E402

RUTA = f"data/cobertura/{V}.json"
AQUA, N20 = "MODIS_AQUA", "VIIRS_NOAA20"


def _mod(nombre):
    spec = importlib.util.spec_from_file_location(nombre, ROOT / "scripts" / f"{nombre}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _falla(fecha, plat, *minutos, motivo="pasadas_no_medidas", desde="2026-12-24T01:00:00Z", etapa="descarga"):
    return {"fecha": fecha, "plataforma": plat, "motivo": motivo,
            "pasadas": [{"minuto": f"{fecha} {m}" if m else None, "etapa": etapa} for m in minutos], "desde_utc": desde}


def _sr(minuto, plat, motivo="borde", desde="2026-12-24T01:00:00Z"):
    return {"minuto": minuto, "plataforma": plat, "motivo": motivo, "desde_utc": desde}


def _cob(no_medidas=(), cerrados=None, sin_noche=None, hora="2026-12-24T00:00:00Z", **k):
    return {"volcan": V, "esquema": 1, "actualizado_utc": hora, "ventana_dias": 30,
            "no_medidas": sorted(no_medidas, key=lambda i: (i["fecha"], i["plataforma"]), reverse=True),
            "dias_cerrados": cerrados or {}, "sin_pasada_nocturna": sin_noche or {}, **k}


def _texto(d):
    return json.dumps(d, ensure_ascii=False, indent=1) + "\n"


def _poner(clon, d):
    p = clon / RUTA
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((d if isinstance(d, str) else _texto(d)).encode("utf-8"))


# Cada vía que escribe data/cobertura, y lo que hay que dejar listo antes del bloque de commit.
VIAS = {"nrt": "", "parcial": "", "huecos": "", "huecos_sombra": "", "cobertura_sombra": f"echo {V} > publicados.txt\n"}


@pytest.fixture
def choque(tmp_path, monkeypatch):
    import test_dos_escritores_s236 as base
    monkeypatch.setitem(base.RUTAS, "cobertura_sombra", ("cobertura-sombra-34.yml", "publicar", "sombra_34"))

    def hacer(via, base_cob, otro, propio, records=(RECS[:58], RECS[:59], RECS[:58])):
        j = Juguete(tmp_path, via, records[0])
        _poner(j.otro, base_cob)
        j.subir(j.otro, "cobertura base")
        _git(j.yo, "pull", "-q", "origin", "main")
        if records[1] != records[0]:
            j.escribir(j.otro, records[1], "2026-12-24T01:00:00Z")
        _poner(j.otro, otro)
        j.subir(j.otro, "otro proceso")
        if records[2] != records[0]:
            j.escribir(j.yo, records[2], "2026-12-24T02:00:00Z")
        _poner(j.yo, propio)
        r = j.correr(VIAS[via])
        return j, r, json.loads(_git(j.remoto, "show", f"main:{RUTA}"))
    return hacer


# El NRT no pudo buscar el 24; el barrido no pudo bajar una pasada del 5. Las dos marcas quedan pegadas en el archivo.
NRT = _falla("2026-12-24", N20, motivo="busqueda_fallida")
BARRIDO = _falla("2026-12-05", AQUA, "07:40", "07:45")


@con_bash
@pytest.mark.parametrize("via", list(VIAS))
@pytest.mark.parametrize("orden", ["primero el barrido", "primero el NRT"])
def test_no_se_pierde_ninguna_marca_en_las_dos_ordenes(choque, via, orden):
    otro, propio = (BARRIDO, NRT) if orden == "primero el barrido" else (NRT, BARRIDO)
    j, r, d = choque(via, _cob(), _cob([otro], hora="2026-12-24T01:00:00Z"), _cob([propio], hora="2026-12-24T02:00:00Z"))
    assert r.returncode == 0, r.stdout + r.stderr
    assert d == _cob([NRT, BARRIDO], hora="2026-12-24T02:00:00Z")
    assert _git(j.remoto, "show", f"main:{RUTA}") == _texto(d), "el formato es el de cobertura_publicada.py"
    assert j.publicado() == RECS[:59], "la pasada del otro sigue"


@con_bash
@pytest.mark.parametrize("orden", [0, 1])
def test_sin_record_y_primera_hora_se_conservan(choque, orden):
    """La forma de los PR #1440 a #1442."""
    a = _cob([BARRIDO], primera_hora={AQUA: {"2026-12-05 07:40": "2026-12-06T01:00:00Z", "2026-12-05 07:45": "2026-12-07T01:00:00Z"}},
             sin_record=[_sr("2026-12-06 07:10", AQUA)])
    b = _cob([_falla("2026-12-24", N20, "05:06")], primera_hora={N20: {"2026-12-24 05:06": "2026-12-24T09:00:00Z"}},
             sin_record=[_sr("2026-12-23 06:00", N20, "otro")])
    vacia = _cob(primera_hora={}, sin_record=[])
    _, r, d = choque("huecos", vacia, *((a, b) if orden else (b, a)))
    assert r.returncode == 0, r.stdout + r.stderr
    assert d["no_medidas"] == [*b["no_medidas"], *a["no_medidas"]]
    assert d["primera_hora"] == {**a["primera_hora"], **b["primera_hora"]}
    assert d["sin_record"] == [*b["sin_record"], *a["sin_record"]]


@con_bash
@pytest.mark.parametrize("rota", ["propia no, remota sí", "ninguna base", "se lee y no se puede unir"])
def test_una_cobertura_ilegible_no_bloquea_las_pasadas(choque, rota):
    mala = '{"volcan": "Lascar", "no_medidas": ['
    base, otro = {"propia no, remota sí": (_cob(), mala), "ninguna base": (mala, _cob([BARRIDO])),
                  "se lee y no se puede unir": (_cob(), _cob(cerrados=["no es un objeto"]))}[rota]
    j, r, d = choque("nrt", base, otro, _cob([NRT]), records=(RECS[:57], RECS[:58], RECS[:57] + [RECS[58]]))
    assert r.returncode == 0, r.stdout + r.stderr
    assert j.publicado() == RECS[:59]
    assert NRT in d["no_medidas"] and (BARRIDO in d["no_medidas"]) == (rota == "ninguna base")
    assert "::warning::" in r.stdout


@con_bash
def test_si_los_records_fallan_no_queda_nada_a_medias(choque):
    """La cobertura se puede unir y los records no: no se sube nada y el índice queda limpio para el intento siguiente."""
    j = None
    with pytest.raises(AssertionError, match="fin"):
        import test_dos_escritores_s236 as base
        orig = base.Juguete.escribir

        def roto(self, clon, records, updated, ruta=None):
            orig(self, clon, records, updated, ruta)
            if updated == "2026-12-24T01:00:00Z":
                (clon / self.ruta).write_bytes((clon / self.ruta).read_bytes()[:-40])
        base.Juguete.escribir = roto
        try:
            j, r, d = choque("nrt", _cob(), _cob([BARRIDO]), _cob([NRT]), records=(RECS[:57], RECS[:58], RECS[:59]))
        finally:
            base.Juguete.escribir = orig
        assert r.returncode != 0 and d == _cob([BARRIDO])
        assert "index contains uncommitted" not in r.stderr and "unstaged" not in r.stderr, r.stderr
        assert _git(j.yo, "status", "--porcelain", "--untracked-files=no") == ""
        raise AssertionError("fin")


# ── la unión sola: qué manda en cada caso ──
@pytest.fixture(scope="module")
def u():
    return _mod("unir_cobertura").unir


def _dos(u, base, a, b):
    """La unión en las dos órdenes; en estos casos no puede depender de quién sube último."""
    x, y = u(base, a, b), u(base, b, a)
    assert x == y
    return x


def test_lo_medido_por_uno_no_revive(u):
    base = _cob([NRT, BARRIDO])
    d = _dos(u, base, _cob([BARRIDO], cerrados={"2026-12-24": [N20]}), _cob([NRT, BARRIDO], cerrados={"2026-12-23": [N20]}))
    assert d["no_medidas"] == [BARRIDO] and d["dias_cerrados"] == {"2026-12-23": [N20], "2026-12-24": [N20]}


def test_dos_pasadas_del_mismo_dia_y_satelite(u):
    """El mismo día y plataforma: uno midió las 07:40, el otro no pudo con las 07:50. Quedan las 07:45 y las 07:50."""
    base = _cob([_falla("2026-12-05", AQUA, "07:40", "07:45")])
    a = _cob([_falla("2026-12-05", AQUA, "07:45")])
    b = _cob([_falla("2026-12-05", AQUA, "07:40", "07:45", "07:50")])
    assert _dos(u, base, a, b)["no_medidas"] == [_falla("2026-12-05", AQUA, "07:45", "07:50")]


def test_busqueda_y_pasada_del_mismo_dia_se_juntan_con_la_hora_mas_antigua(u):
    a = _falla("2026-12-24", N20, motivo="busqueda_fallida", desde="2026-12-24T03:00:00Z")
    b = _falla("2026-12-24", N20, "05:06", desde="2026-12-24T02:00:00Z")
    assert _dos(u, _cob(), _cob([a]), _cob([b]))["no_medidas"] == [
        _falla("2026-12-24", N20, "05:06", motivo="busqueda_fallida", desde="2026-12-24T02:00:00Z")]


def test_dia_medido_entero_no_lo_reabre_una_busqueda_caida_pero_si_una_pasada(u):
    """La regla de cobertura_publicada.py (S199 y S210), igual en las dos órdenes."""
    cerrado = _cob(cerrados={"2026-12-24": [N20]})
    assert _dos(u, _cob(), cerrado, _cob([NRT]))["no_medidas"] == []
    con = _falla("2026-12-24", N20, "05:06", None, motivo="busqueda_fallida")
    assert _dos(u, _cob(), cerrado, _cob([con]))["no_medidas"] == [_falla("2026-12-24", N20, "05:06")]


def test_pasada_de_borde_no_vuelve_a_no_medida_y_otra_si(u):
    m, h = "2026-12-05 07:40", "2026-12-01T00:00:00Z"
    falla = _cob([_falla("2026-12-05", AQUA, "07:40")], primera_hora={AQUA: {m: "2026-12-24T01:00:00Z"}}, sin_record=[])
    vacia = _cob(primera_hora={}, sin_record=[])
    d = _dos(u, vacia, falla, _cob(primera_hora={}, sin_record=[_sr(m, AQUA, "borde", h)]))
    assert d["no_medidas"] == [] and d["primera_hora"] == {} and d["sin_record"] == [_sr(m, AQUA, "borde", h)]
    d = _dos(u, vacia, falla, _cob(primera_hora={}, sin_record=[_sr(m, AQUA, "sin_explicacion", h)]))
    assert d["no_medidas"] == falla["no_medidas"] and d["sin_record"] == [] and d["primera_hora"] == {AQUA: {m: h}}


def test_primera_hora_de_la_misma_pasada_es_la_mas_antigua(u):
    a, b = (_cob([_falla("2026-12-05", AQUA, "07:40")], primera_hora={AQUA: {"2026-12-05 07:40": h}}, sin_record=[])
            for h in ("2026-12-08T00:00:00Z", "2026-12-06T00:00:00Z"))
    assert _dos(u, _cob(primera_hora={}, sin_record=[]), a, b)["primera_hora"] == b["primera_hora"]


def test_motivo_explicado_gana_y_queda_la_primera_hora(u):
    m = "2026-12-05 07:40"
    vacia = _cob(primera_hora={}, sin_record=[])
    a = _cob(primera_hora={}, sin_record=[_sr(m, AQUA, "sin_explicacion", "2026-12-06T00:00:00Z")])
    b = _cob(primera_hora={}, sin_record=[_sr(m, AQUA, "borde", "2026-12-08T00:00:00Z")])
    assert _dos(u, vacia, a, b)["sin_record"] == [_sr(m, AQUA, "borde", "2026-12-06T00:00:00Z")]


def test_si_uno_la_quita_y_el_otro_la_cambia_la_marca_se_queda(u):
    m = "2026-12-05 07:40"
    base = _cob([_falla("2026-12-05", AQUA, "07:45")], primera_hora={}, sin_record=[_sr(m, AQUA, "sin_explicacion")])
    b = _cob([_falla("2026-12-05", AQUA, "07:45", etapa="procesamiento")], primera_hora={}, sin_record=[_sr(m, AQUA, "borde")])
    d = _dos(u, base, _cob(primera_hora={}, sin_record=[]), b)
    assert d["sin_record"] == b["sin_record"] and d["no_medidas"] == b["no_medidas"]
    assert d["primera_hora"] == {AQUA: {"2026-12-05 07:45": "2026-12-24T01:00:00Z"}}, "sin hora propia vale la del día"


def test_marca_de_noche_sin_pasada_solo_en_dias_cerrados(u):
    base = _cob(cerrados={"2026-12-04": [AQUA]}, sin_noche={"2026-12-04": [AQUA]})
    a = _cob(cerrados={"2026-12-04": [AQUA], "2026-12-05": [AQUA]}, sin_noche={"2026-12-04": [AQUA], "2026-12-05": [AQUA]})
    b = _cob(cerrados={"2026-12-04": [AQUA, N20]})      # llegó la pasada nocturna del 4
    d = _dos(u, base, a, b)
    assert d["sin_pasada_nocturna"] == {"2026-12-05": [AQUA]}
    assert d["dias_cerrados"] == {"2026-12-04": [AQUA, N20], "2026-12-05": [AQUA]}
    # Uno sacó el día 4 por antiguo y el otro recién le puso la marca: sin día cerrado no hay marca.
    base = _cob(cerrados={"2026-12-04": [AQUA]})
    assert _dos(u, base, _cob(), _cob(cerrados={"2026-12-04": [AQUA]}, sin_noche={"2026-12-04": [AQUA]}))["sin_pasada_nocturna"] == {}


@pytest.mark.parametrize("con_lista", itertools.product([False, True], repeat=3))
def test_transicion_un_proceso_con_el_codigo_viejo_no_borra_la_lista(u, con_lista):
    """Un trabajo que partió antes del merge escribe el archivo sin las listas nuevas: eso no es «ya no falta»."""
    nuevo = {"primera_hora": {}, "sin_record": [_sr("2026-12-05 07:40", AQUA)]}
    base, a, b = (_cob([BARRIDO], **(nuevo if c else {})) for c in con_lista)
    d = _dos(u, base, a, b)
    assert ("sin_record" in d) == any(con_lista)
    assert d.get("sin_record", []) == (nuevo["sin_record"] if any(con_lista) else [])
    if any(con_lista):
        assert set(d["primera_hora"][AQUA]) == {"2026-12-05 07:40", "2026-12-05 07:45"} or d["sin_record"]


def test_azar_ninguna_entrada_desaparece_sin_que_alguien_la_resolviera(u):
    """2.000 choques al azar contra una cuenta hecha aparte: toda marca puesta por uno de los dos está al final, salvo que
    el otro la haya resuelto, que el día esté medido entero (búsqueda) o que la pasada sea de borde."""
    rnd = random.Random(238)
    dias = ["2026-12-05", "2026-12-06", "2026-12-24"]
    movidas = 0

    def estado():
        fallas, srs, horas = [], [], {}
        for f, p in itertools.product(dias, (AQUA, N20)):
            ms = [m for m in ("05:00", "06:00", "07:00") if rnd.random() < .35]
            busq = rnd.random() < .25
            if ms or busq:
                fallas.append(_falla(f, p, *ms, motivo="busqueda_fallida" if busq else "pasadas_no_medidas"))
                for m in ms:
                    horas.setdefault(p, {})[f"{f} {m}"] = "2026-12-24T01:00:00Z"
            srs += [_sr(f"{f} {m}", p, rnd.choice(["borde", "otro", "sin_explicacion"]))
                    for m in ("05:00", "06:00", "07:00") if m not in ms and rnd.random() < .3]
        buscadas = {(i["fecha"], i["plataforma"]) for i in fallas if i["motivo"] == "busqueda_fallida"}
        cerr = {f: ps for f in dias if (ps := [p for p in (AQUA, N20) if (f, p) not in buscadas and rnd.random() < .4])}
        return _cob(fallas, cerr, primera_hora=horas, sin_record=sorted(srs, key=lambda x: (x["minuto"], x["plataforma"]), reverse=True))

    def marcas(e):
        b = {("busqueda", i["fecha"], i["plataforma"]) for i in e["no_medidas"] if i["motivo"] == "busqueda_fallida"}
        n = {("pasada", i["plataforma"], p["minuto"]) for i in e["no_medidas"] for p in i["pasadas"]}
        s = {("pasada", x["plataforma"], x["minuto"]) for x in e["sin_record"]}
        return b, n, s

    for _ in range(2000):
        base, a, b = estado(), estado(), estado()
        d = u(base, a, b)
        (bb, bn, bs), (ab, an, as_), (rb, rn, rs), (db, dn, ds) = map(marcas, (base, a, b, d))
        cerrados = {("busqueda", f, p) for f, ps in d["dias_cerrados"].items() for p in ps}
        assert (((ab - bb) | (rb - bb)) - cerrados) <= db
        nuevas = (an - bn) | (rn - bn) | (as_ - bs) | (rs - bs)
        assert nuevas <= dn | ds and not dn & ds
        assert db | dn | ds <= ab | rb | an | rn | as_ | rs, "nada inventado"
        assert not ((bb - ab) & (bb - rb)) & db and not db & cerrados
        assert not (bb & rb - ab) & db, "resuelta aquí e igual en el otro: no revive"
        assert {(p, m) for p, ms in d["primera_hora"].items() for m in ms} == {(p, m) for _, p, m in dn}
        assert u(d, d, d) == d and u(base, a, base) == a and u(base, base, b) == b
        movidas += bool(nuevas)
    assert movidas > 1500


def test_la_union_conoce_todo_lo_que_escribe_cobertura_publicada():
    """Una lista nueva en el archivo obliga a decir aquí cómo se une: si no, volvería a ganar el último."""
    cp, uc = _mod("cobertura_publicada"), _mod("unir_cobertura")
    e = cp.actualizar(None, {}, V, datetime(2026, 12, 24, tzinfo=timezone.utc), records=[])
    listas = {k for k, v in e.items() if isinstance(v, (list, dict))}
    assert {"no_medidas", "dias_cerrados", "sin_pasada_nocturna"} <= listas <= set(uc.CONOCIDAS), listas


def test_los_archivos_publicados_pasan_sin_cambiar_un_byte(u):
    for p in sorted((ROOT / "data/cobertura").glob("*.json")):
        t = p.read_bytes().decode("utf-8").replace("\r\n", "\n")
        d = json.loads(t)
        assert _texto(u({}, d, {})) == t, p.name


# ── los flujos ──
# Lo que sube algo al repositorio sin unir pasadas, y qué agrega. Todo lo demás tiene que unir antes de subir.
SUBEN_OTRA_COSA = {
    "aplicar-reemplazo.yml:aplicar": "reemplazo completo a mano, rehecho sobre main en cada intento, con su inventario de alertas",
    "audit-weekly.yml:audit": "data/audit_continuous", "aviso-protegidas.yml:avisar": "data/audit_continuous",
    "comparacion-via-k.yml:comparar": "data/audit_continuous", "vigilancia-sombra.yml:vigilar": "data/audit_continuous",
    "experimental-diario.yml:process": "data/experimental_v2, que nadie más escribe; sólo a mano",
    "laboratorio-nhi.yml:serie": "data/laboratorio_nhi", "laboratorio-nhi.yml:indice": "data/laboratorio_nhi",
    "laboratorio-nhi.yml:noche": "data/laboratorio_noche", "swir-diario.yml:swir": "data/swir",
    "sectores-laboratorio.yml:serie": "frontend/experimental/areas",
    "sync-mirova-csv.yml:sync": "las tablas de MIROVA, rehechas sobre main en cada intento",
    "reproc-chunked.yml:merge": "a mano; relee main y une con merge_chunk_stores.py en cada intento",
    "reproc-s120-eq16-villarrica.yml:reproc": "carpeta de un experimento", "reproc-s124-ndc-focus.yml:reproc": "carpeta de un experimento",
    "reproc-s124-villarrica-op-ab.yml:merge": "carpeta de un experimento",
    "reproc-s146-ab-sin-test1.yml:recolectar": "rama propia", "reproc-s151-ab-diurno.yml:recolectar": "rama propia",
    "reproc-s190-ab-diurno-via.yml:recolectar": "rama propia", "reproc-s195-lab-barrido.yml:recolectar": "rama propia",
    "reproc-s196-lab-piso.yml:recolectar": "rama propia",
}
# «git push» escrito en un paso, en un guion o como lista de argumentos de Python o JavaScript.
SUBE = re.compile(r"""\bgit\b["'\s,\[\]]+(?:-[\w-]+[=\s"',]+(?:[^\s"',-][^\s"',]*["',\s]+)?)*push\b""")
CON_UNION = re.compile(r'git rebase -X theirs --onto FETCH_HEAD "\$PROPIO\^" && python scripts/validar_tras_rebase\.py "\$PROPIO" && SUBI=\$\(git rev-parse HEAD\) && git push')
_sin_comentarios = lambda t: re.sub(r"(?m)^\s*(#|//).*$", "", t)


def censo(raiz):
    """({quién sube uniendo pasadas}, {quién sube sin unir}, {acciones de terceros}) de los flujos y guiones de `raiz`."""
    unen, otros, terceros = set(), set(), set()
    for f in sorted((raiz / ".github/workflows").glob("*.y*ml")):
        for j, d in yaml.safe_load(f.read_text(encoding="utf-8"))["jobs"].items():
            for p in [d, *d.get("steps", [])]:
                if "uses" in p and not p["uses"].startswith("actions/"):
                    terceros.add(f"{f.name}:{j}: {p['uses']}")
                run = _sin_comentarios(p.get("run") or "")
                if SUBE.search(run):
                    (unen if CON_UNION.search(run) and len(SUBE.findall(run)) == 1 else otros).add(f"{f.name}:{j}")
    for f in sorted(p for c in ("scripts", "swir", "pipeline") for p in (raiz / c).rglob("*") if p.suffix in (".sh", ".py", ".js")):
        t = f.read_text(encoding="utf-8")
        if f.suffix == ".py":            # sólo código: un docstring que nombra el comando no sube nada
            t = "\n".join(ast.unparse(n) for n in _llamadas(ast.parse(t)))
        t = _sin_comentarios(t)
        if SUBE.search(t):
            (unen if CON_UNION.search(t) else otros).add(f.relative_to(raiz).as_posix())
    return unen, otros, terceros


def _llamadas(arbol):
    return [n for n in ast.walk(arbol) if isinstance(n, (ast.Call, ast.List, ast.Tuple))]


def test_nada_nuevo_sube_al_repositorio_sin_unir_pasadas_o_declararse():
    """S245 (R19-A-12, aprobado por Nicolás el 2026-12-27). POR QUÉ: la prueba de abajo reconoce a un escritor por cómo pide la
    mezcla; escrito de otra forma, un proceso nuevo podía borrar la pasada que otro acababa de subir y nada fallaba. Aquí se
    mira lo que ninguno puede evitar, subir: todo el que sube une las pasadas o está declarado arriba con lo que escribe."""
    unen, otros, terceros = censo(ROOT)
    assert unen == {"nrt.yml:process", "barrido-huecos.yml:process", "barrido-huecos.yml:sombra", "barrido-nrt-standard.yml:reprocesar",
                    "sombra-34.yml:process", "backfill-tier-a.yml:backfill", "backfill-geometry.yml:geometry",
                    "cobertura-sombra-34.yml:publicar", "scripts/publicar_parcial_nrt.sh"}
    assert otros == set(SUBEN_OTRA_COSA), "si escribe records tiene que unir (validar_tras_rebase.py); si no, declararlo arriba"
    assert not terceros, "una acción de terceros puede subir por su cuenta"
    # y lo declarado sigue siendo verdad: sólo éstos agregan una carpeta de pasadas, o una que no se sabe cuál es
    toca = re.compile(r"git add[^\n;]*(data/(mirova_equivalent|mirova|sombra_34|cobertura)\b(?!_)|data/[\"']?\$|\s-A data\b|\s\.(\s|$)|--all|-A\s*$)")
    agregan = set()
    for clave in SUBEN_OTRA_COSA:
        flujo, trabajo = clave.split(":")
        pasos = yaml.safe_load((WF / flujo).read_text(encoding="utf-8"))["jobs"][trabajo]["steps"]
        if any(toca.search(_sin_comentarios(p.get("run") or "").replace("\\\n", " ")) for p in pasos):
            agregan.add(clave)
    assert agregan == {"aplicar-reemplazo.yml:aplicar", "sync-mirova-csv.yml:sync", "reproc-chunked.yml:merge"}


VIEJO = 'git add "data/sombra_34/X.json"; git commit -m x; git pull --rebase -X theirs origin main && git push'


@pytest.mark.parametrize("ruta, texto", [
    ("f.yml", VIEJO), ("f.yml", VIEJO.replace("-X theirs", "-Xtheirs")), ("f.yml", VIEJO.replace("-X theirs", "--strategy-option=theirs")),
    ("f.yml", VIEJO.replace("-X theirs", "-s recursive -Xtheirs")), ("f.yml", VIEJO.replace('"data/sombra_34/X.json"', "-A data")),
    ("f.yml", VIEJO.replace("data/sombra_34", "$CARPETA")), ("f.yml", "git commit -am x; git -C . push origin HEAD:main"),
    ("f.yml", "for i in 1 2; do git push && break; git pull; done"),
    ("s.sh", VIEJO), ("s.py", 'import subprocess\nsubprocess.run(["git", "push", "origin"], check=True)\n'),
    ("s.py", 'import os\nos.system("git -C x push")\n'), ("s.js", "execSync('git push')")])
def test_el_censo_ve_un_escritor_nuevo_escrito_de_otra_forma(tmp_path, ruta, texto):
    carpeta = tmp_path / (".github/workflows" if ruta == "f.yml" else "scripts")
    carpeta.mkdir(parents=True)
    (carpeta / ruta).write_text(yaml.safe_dump({"jobs": {"j": {"steps": [{"run": texto}]}}}) if ruta == "f.yml" else texto, encoding="utf-8")
    assert censo(tmp_path) == (set(), {"f.yml:j" if ruta == "f.yml" else "scripts/" + ruta}, set())


def test_el_censo_no_ve_lo_que_no_sube(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts/s.py").write_text('"""Antes de git push."""\n# git push\nprint(1)\n', encoding="utf-8")
    (tmp_path / "scripts/s.sh").write_text("# git push\ngit fetch origin\n", encoding="utf-8")
    assert censo(tmp_path) == (set(), set(), set())


def test_todo_flujo_que_escribe_estos_archivos_une_antes_de_subir():
    """Mira qué agrega cada flujo, no una lista de nombres: uno nuevo que olvide la unión falla aquí."""
    sucio = re.compile(r"git add[^\n]*data/(mirova_equivalent|experimental|mirova|sombra_34|cobertura|\$\{\{ matrix\.carpeta \}\})/")
    vistos, mal = set(), []
    textos = [(f"{f.name}:{j}:{p.get('name')}", p.get("run") or "") for f in sorted(WF.glob("*.yml"))
              for j, d in yaml.safe_load(f.read_text(encoding="utf-8"))["jobs"].items() for p in d.get("steps", [])]
    textos.append(("publicar_parcial_nrt.sh::", (ROOT / "scripts/publicar_parcial_nrt.sh").read_text(encoding="utf-8")))
    for nombre, run in textos:
        if not sucio.search(run) or "-X theirs" not in re.sub(r"(?m)^\s*#.*$", "", run):
            continue
        vistos.add(nombre.split(":")[0])
        if not re.search(r'git fetch --no-tags --depth=1 origin main && \{ \[ "\$\(git rev-parse FETCH_HEAD\)" != "\$SUBI" \] \|\| exit 0; \} && git reset -q --keep "\$PROPIO" && git rebase -X theirs --onto FETCH_HEAD "\$PROPIO\^" && python scripts/validar_tras_rebase\.py "\$PROPIO" && SUBI=\$\(git rev-parse HEAD\) && git push', run):
            mal.append(nombre)
    assert not mal, mal
    assert vistos >= {"nrt.yml", "barrido-huecos.yml", "barrido-nrt-standard.yml", "sombra-34.yml", "backfill-tier-a.yml",
                      "backfill-geometry.yml", "cobertura-sombra-34.yml", "publicar_parcial_nrt.sh"}, vistos
