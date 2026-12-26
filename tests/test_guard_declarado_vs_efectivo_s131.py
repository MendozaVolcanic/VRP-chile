# -*- coding: utf-8 -*-
"""Guards S131 — «lo declarado coincide con lo efectivo» (regla B del protocolo de auditoría).

POR QUÉ. La auditoría S131 (docs/s131/agentes/DECLARADO_VS_EFECTIVO.md) midió 16 afirmaciones
FALSAS y 13 OBSOLETAS en los documentos vinculantes. Corregir el texto sin dejar un guard tiene
vida media de pocas sesiones (S127 corrigió A6 sin test; cuatro sesiones después había otras
cuatro citas drifteadas). Cada test de acá cierra un hallazgo por MEDICIÓN, no por prosa.

Principio de diseño: cuatro guards (G1, G2, G4, G6) DERIVAN la verdad del código en vez de fijar
una lista esperada — una lista copiada envejece, una condición derivada no. Los otros fijan
invariantes, no inventarios.

Prototipo original: experiments/_s131_audit/declarado_vs_efectivo/02_guards_propuestos.py.
"""
import glob
import json
import os
import re
import subprocess
import sys

import pytest
import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _leer(rel):
    return open(os.path.join(ROOT, rel), encoding="utf-8", errors="replace").read()


@pytest.fixture(scope="module")
def flags_operacionales():
    """Flags ENABLE_* del perfil operacional, leídos de `pipeline.profile` (nunca del YAML, A89)."""
    code = ("import json,pipeline.profile as p;"
            "print(json.dumps({k:getattr(p,k) for k in dir(p) if k.startswith('ENABLE_')}))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=ROOT,
                         env={**os.environ, "VRP_PROFILE": "mirova_equivalent"})
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_g1_productos_nasa_declarados_existen_en_fetch():
    """Ningún documento publicable ni cabecera FICHA nombra un producto NASA que fetch.py no descarga.
    Cierra F1/F10: la ficha legal decía MOD14/MYD14 (producto de incendios)."""
    productos = set(re.findall(r'"short_name":\s*"([A-Z0-9_]+)"', _leer("pipeline/fetch.py")))
    assert productos, "fetch.py sin short_name: el guard no puede derivar la lista"
    vigilados = ["docs/FICHA_SDA_VRP_CHILE.md", "README.md"] + [
        os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, "pipeline", "*.py"))]
    malos = []
    for f in vigilados:
        for cand in set(re.findall(r"\b(M[OY]D\d{2}[A-Z0-9]*)\b", _leer(f))):
            if cand not in productos and not cand.startswith(("MOD021", "MYD021", "MOD03", "MYD03")):
                # La FICHA puede NEGAR explícitamente el producto ("no consume ... MOD14")
                if f.endswith("FICHA_SDA_VRP_CHILE.md") and re.search(
                        r"no consume[^.]*" + cand, _leer(f)):
                    continue
                malos.append((f, cand))
    assert not malos, f"productos declarados que fetch.py no pide: {malos}"


def test_g2_mitigaciones_declaradas_en_ficha_estan_encendidas(flags_operacionales):
    """Toda mitigación que la FICHA declara como activa tiene su flag encendido en producción.
    Cierra F2/F3: «zonas de exclusión» y «mitigado normalizando por NTI» con los flags en False."""
    ficha = _leer("docs/FICHA_SDA_VRP_CHILE.md")
    ini = ficha.index("Evaluaciones de impacto")
    # Sólo el ítem de la ficha, no el historial de versiones (que cita el texto viejo por historia).
    fin = ficha.find("\n- **", ini + 1)
    bloque = ficha[ini:fin if fin > 0 else ini + 4000]
    mapa = {
        "zonas de exclusi": "ENABLE_EXCLUDE_ZONES",
        "mitigado normalizando por": "ENABLE_TEST1_NTI_INTEGRAL",
    }
    mal = [(frase, flag) for frase, flag in mapa.items()
           if frase in bloque and not flags_operacionales.get(flag, False)]
    assert not mal, f"la FICHA declara mitigaciones cuyo flag está apagado: {mal}"


def test_g3_sello_del_piso_implica_vrp_cero():
    """Invariante de store.py:117-121: `diag_vrp_floor_mw` se escribe junto con `vrp_mw = 0.0`.
    Un reproceso parcial (S130) restauró la magnitud y dejó el sello pegado en 1.635 records;
    S132 los limpió (tag `pre-s131-data-hygiene`) y desde entonces el guard corre en verde."""
    viol = tot = 0
    for f in glob.glob(os.path.join(ROOT, "data", "mirova_equivalent", "*.json")):
        d = json.load(open(f, encoding="utf-8"))
        for r in d.get("records", d):
            if r.get("diag_vrp_floor_mw") is not None:
                tot += 1
                if (r.get("vrp_mw") or 0) > 0:
                    viol += 1
    assert viol == 0, f"{viol} de {tot} records sellados por el piso tienen vrp_mw > 0"


def test_g4_pusher_a_main_tiene_push_main_o_retry():
    """Todo workflow que hace `git push` tiene `group: push-main` O su propio bucle de reintento.
    Mide la condición, no la lista de nombres (CLAUDE.md decía «6 workflows / 3 excepciones»)."""
    mal = []
    for f in sorted(glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml"))):
        txt = open(f, encoding="utf-8").read()
        if "git push" not in txt:
            continue
        grupo = (yaml.safe_load(txt).get("concurrency") or {}).get("group")
        retry = bool(re.search(r"for attempt in .*\n(?:.*\n){0,6}.*git push", txt))
        if grupo != "push-main" and not retry:
            mal.append(os.path.basename(f))
    assert not mal, f"pushean a main sin push-main ni retry: {mal}"


def test_g5_clave_on_quoted_en_todos_los_workflows():
    """A43 (Norway problem): `on` debe parsear como string, no como True."""
    mal = [os.path.basename(f) for f in glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml"))
           if "on" not in yaml.safe_load(open(f, encoding="utf-8"))]
    assert not mal, f"'on' sin comillas (parsea como bool): {mal}"


def test_g6_index_lista_la_auditoria_mas_reciente():
    """docs/INDEX.md nombra la AUDIT_S<N>.md de mayor N presente en el directorio.
    Cuarta vez que se redescubre «INDEX congelado»; este guard es la única forma de que no haya quinta."""
    auds = [int(m.group(1)) for m in
            (re.search(r"AUDIT_S(\d+)", os.path.basename(f))
             for f in glob.glob(os.path.join(ROOT, "docs", "AUDIT_S*.md"))) if m]
    ultima = f"AUDIT_S{max(auds)}"
    assert ultima in _leer("docs/INDEX.md"), f"la última auditoría es {ultima} y no figura en docs/INDEX.md"


def test_g7_campo_con_flag_productor_apagado_queda_en_cero(flags_operacionales):
    """Un campo del schema no trae valor > 0 mientras su flag productor está OFF.
    Instancia: `vrp_tir_mw` con ENABLE_VRP_TIR_OUTPUT=False (README lo listaba como feature activa).
    Los 28 records de abril-2026 que lo violaban se limpiaron en S132."""
    if flags_operacionales.get("ENABLE_VRP_TIR_OUTPUT", True):
        pytest.skip("ENABLE_VRP_TIR_OUTPUT encendido: el invariante no aplica")
    nz = []
    for f in glob.glob(os.path.join(ROOT, "data", "mirova_equivalent", "*.json")):
        d = json.load(open(f, encoding="utf-8"))
        nz += [(os.path.basename(f), r["datetime_utc"]) for r in d.get("records", d)
               if (r.get("vrp_tir_mw") or 0) > 0]
    assert not nz, f"{len(nz)} records con vrp_tir_mw > 0 y el flag apagado, p.ej. {nz[:3]}"


# Contrato explícito, no heurística: cada cita file:line que CLAUDE.md usa como evidencia.
# S173: desde que CLAUDE.md es la versión corta, estas citas viven en docs/CLAUDE_HISTORIA.md
# (copia íntegra del CLAUDE.md viejo); el contrato sigue siendo el mismo y G8b lee los dos.
# Al insertar líneas en pipeline/ hay que correr estos números Y los de CLAUDE.md: el guard
# atrapa el desfase, pero la lista es el contrato y se actualiza a mano (S135: +1 en los tres
# procesadores al cablear `conditioned=` en las 9 llamadas a second_pass_adjacent).
# OJO: esta lista es un espejo MANUAL de las citas `file:line` de CLAUDE.md. Si insertas
# lineas en un archivo citado, hay que corregir CLAUDE.md **y** esta lista: el guard no la
# deriva del documento (S136 lo aprendio agregando un flag que corrio tres citas en 1).
CITAS_CLAUDE_MD = [
    # S161: 234 -> 252 y 244 -> 262, +18 por la cabecera FICHA de run_pipeline.py.
    # S190: 262 -> 263, +1 por la foto de incidencias antes de process_modis.calculate_vrp (H07).
    ("scripts/run_pipeline.py", 252, "get_detection_anchor"),
    ("scripts/run_pipeline.py", 263, "local_kernel_bg"),
    ("pipeline/geo_utils.py", 29, "get_grid_center"),
    # S151: 1473 -> 1483, +10 por la marca A113 sobre el tope D9 (tarea 0.3 del loop, sólo comentario).
    # V31.1: 1483 -> 1493, +10 por la marca de MIROVA sin distancia (helpers de estilo y tooltip).
    # S151: 1493 -> 1578, +85 por las alertas diurnas de MIROVA con sol (helpers, modo del tooltip, loader).
    # S153: 1578 -> 1594, +16 por el selector de noche o rango (script periodo.js, estilos, controles y estado).
    # S153: 1594 -> 1595, +1 por el script cambio_detector.js (marca de la adopción de K) en la cabecera.
    # S180: 1595 -> 1600, +5 por la exención de la vía en f5CoreMagnitude (tests/test_f5_no_recorta_via_s180.py).
    # S186: 1600 -> 1714, +114 por el desempeño en vivo del modal «Acerca de» (b.4, lee data/audit_continuous/latest.json).
    # S199 (R4FEF-109): 1788 -> 1817, +29 por leerJSON (falla de carga por archivo) y la falla en loadVolcano.
    # S208 (R7C-105): 1817 -> 1829, +12 por el plazo de lectura de leerJSON (fetchConPlazo y su comentario POR QUÉ).
    # S208 (H1 del verificador del PR #1171): 1829 -> 1834, +5 por el comentario y el plazo de 300 s de la historia completa.
    # S221: 1834 -> 1771, -63 por mover VOLCANOES_ALL y VOLCANOES a frontend/volcanes.js (compartido con mosaico.html).
    # S223 (parte 7 de #1337): 1771 -> 1807, +36 por el recuadro «Cuando el sensor se satura» del modal «Acerca de» y la
    # cifra de MIROVA de la pasada en enrichWithMirovaConfirmation.
    ("frontend/index.html", 1706, "isValidDetection"),
    # S151: predicado del tope D9, citado en la marca S151 de A23.
    # S164: 1056 -> 1094, +1 por el import de ENABLE_MODIS_CODIGO_MIROVA y +37 por el bloque de la vía «código MIROVA».
    # S165: 1094 -> 1185 (+91): imports y cabecera FICHA de los flags MxD03, sus funciones nuevas y su cableado.
    # S165 (V165-03): 1185 -> 1191 (+6): kwarg al_sin_dato, su docstring y su llamada.
    ("pipeline/process_modis.py", 1217, "_path_d_cap_active"),
    # S140: corridas por el import de product_version (8b) y por el fondo persistido (T7).
    ("pipeline/process_viirs.py", 83, "FLAG_DNS"),
    # S149: +1 en los tres procesadores por el import de roi1_summit_mask (A118, la caja al segundo pase).
    # S162: +1 en process_viirs_mod.py por el import de ENABLE_V750_CODIGO_MIROVA (la vía «código MIROVA»).
    ("pipeline/process_viirs_mod.py", 470, "Villarrica/PP/Lastarria/Chaiten/PCC"),
    # S165: 213 -> 214, +1 en process_viirs.py por el import de ENABLE_V375_CODIGO_MIROVA (la vía de VIIRS 375).
    ("pipeline/process_viirs.py", 214, "compute_test1_nti"),
    # S147: 59 -> 62, la cabecera FICHA crecio al retirar la cita bibliografica de D30.
    # S165: 62 -> 64, la cabecera FICHA nombra los tres flags MxD03 apagados.
    ("pipeline/process_modis.py", 64, "compute_test1_mir"),
    ("pipeline/process_viirs_mod.py", 167, "compute_test1_mir"),
    ("scripts/build_c2ab_windows.py", 64, "registro_vrp_ocr.csv"),
]


def test_g8b_toda_linea_citada_en_claude_md_existe_en_su_archivo():
    """Ninguna cita `archivo.py:N` de CLAUDE.md apunta más allá del final del archivo.

    POR QUÉ, y cuál es su alcance real. G8 (abajo) verifica que la línea del CONTRATO apunte
    al token correcto dentro del archivo de código, pero no lee CLAUDE.md. En S135, al insertar
    una línea en los tres procesadores, se actualizaron el código y el contrato y CI quedó en
    verde mientras CLAUDE.md citaba las líneas viejas: el guard pasaba por la razón equivocada,
    que es la familia de A92.

    Este test cierra sólo la parte que se puede cerrar sin falsos positivos: que la línea
    exista. **No** detecta el desplazamiento de una o dos líneas, que es el caso de S135 y el
    más común, porque la línea vieja sigue existiendo; para eso está el contrato de G8, que hay
    que actualizar a mano. Y no puede exigir que el contrato y CLAUDE.md coincidan número a
    número, porque el documento cita a propósito líneas históricas junto a las vigentes
    («era 208 antes de S135»), que es información deliberada y no drift.

    Se declara así, con su límite escrito, en vez de dejar un guard que parece cubrir más de lo
    que cubre.
    """
    # S173: CLAUDE.md pasó a versión corta y las citas archivo:línea quedaron en la historia;
    # se leen los dos para que el guard siga midiendo las mismas citas.
    md = "\n".join(_leer(rel) for rel in ("CLAUDE.md", "docs/CLAUDE_HISTORIA.md"))
    n_lineas = {}
    fallos = []
    for base, num in re.findall(r"([A-Za-z0-9_]+\.(?:py|html|yaml|yml|md)):(\d+)", md):
        num = int(num)
        if base not in n_lineas:
            hallados = [os.path.join(dp, f)
                        for dp, _dn, fn in os.walk(ROOT)
                        for f in fn
                        if f == base and ".git" not in dp and "node_modules" not in dp]
            if not hallados:
                n_lineas[base] = None
                continue
            n_lineas[base] = max(len(open(h, encoding="utf-8", errors="replace").read().splitlines())
                                 for h in hallados)
        tope = n_lineas[base]
        if tope is not None and num > tope:
            fallos.append(f"CLAUDE.md cita {base}:{num} pero el archivo tiene {tope} líneas")
    assert not fallos, "citas que apuntan fuera del archivo:\n  " + "\n  ".join(sorted(set(fallos)))


@pytest.mark.parametrize("archivo,linea,token", CITAS_CLAUDE_MD)
def test_g8_citas_file_line_de_claude_md_apuntan_bien(archivo, linea, token):
    """Una cita `file:line` de CLAUDE.md sigue apuntando al símbolo que nombra.
    S127 corrigió A6 sin este test; cuatro sesiones después había cuatro citas drifteadas."""
    lineas = _leer(archivo).splitlines()
    assert linea <= len(lineas), f"{archivo} tiene {len(lineas)} líneas, la cita dice {linea}"
    assert token in lineas[linea - 1], f"{archivo}:{linea} ya no contiene {token!r}: {lineas[linea - 1].strip()[:90]}"
