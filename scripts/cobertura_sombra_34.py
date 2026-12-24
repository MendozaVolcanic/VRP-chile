# ════════════════════════════════════════════════════════════════════
# FICHA SDA · cobertura_sombra_34.py  ·  SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Que una pasada que la sombra de los preliminares no pudo medir quede escrita en data/ y el tablero
#                 la muestre como «no medida», igual que en los 11 del NRT (S199, F6-112).
# Lógica        : Toma, de una corrida de sombra-34.yml, el cobertura.json de cada volcán cuyo paso «Commit sombra
#                 data» terminó bien (el último intento) y lo pasa por scripts/cobertura_publicada.py con los records
#                 de data/sombra_34/<volcán>.json.
# Modelo/método : Reglas deterministicas (registro de cobertura). Sin aprendizaje automatico.
# Datos entrada : Artefactos sombra34-<volcán>-intento-<n>/cobertura.json (token tachado), lista de jobs de la corrida
#                 (API de Actions), data/sombra_34/<volcán>.json (sólo sensor y fecha). SIN datos personales.
# Variables     : volcán, intento, conclusión del paso de commit; las de cobertura_publicada.py.
# Limitaciones  : No cambia ninguna deteccion ni ningun valor publicado. Una corrida de medición (`medir`) no
#                 publica (no escribe records y podría cerrar días). Lo no medido que sale de la ventana de 8 días de
#                 la sombra lo recupera el barrido de los domingos (de 9 a 30 días atrás, job `sombra` de
#                 barrido-huecos.yml, desde #1215); lo que queda fuera de esos 30 días no se recupera.
# Refs/datos    : Auditoría integral S213, hallazgo F-805 (experiments/_s213_audit/vf/VEREDICTO.md). Entrenamiento:
#                 No aplica (sin ML). Ficha: docs/FICHA_SDA_VRP_CHILE.md
# ════════════════════════════════════════════════════════════════════
"""S214 (auditoría integral S213, F-805): la cobertura de la sombra de los preliminares, publicada para el tablero.

POR QUÉ. Desde S199 el NRT de los 11 escribe data/cobertura/<volcán>.json y el tablero dice «no medido» cuando NASA no
respondió o una pasada no se pudo bajar o leer. La sombra de los 42 preliminares guardaba la misma información sólo como
artefacto de Actions (cobertura.json, 90 días) y el tablero no la pintaba: en los 42 una caída de NASA se leía como una
noche sin anomalía. Decisión de Nicolás de S180: los preliminares tienen la misma funcionalidad que los 11.

POR QUÉ APARTE DE sombra-34.yml. Lo corre .github/workflows/cobertura-sombra-34.yml al terminar cada corrida de la
sombra, en un solo commit para los 42. sombra-34.yml se prueba paso a paso contra el molde de la sombra de los 11
(tests/test_sombra_34_s172.py); un paso nuevo ahí rompería ese contrato.

QUÉ PUBLICA. Sólo los volcanes cuyo paso «Commit sombra data» terminó en `success`: en esos los records ya están en main
y lo que la corrida midió se puede cruzar con ellos. Una corrida `medir` salta ese paso (no escribe records) y no
publica. S235: de un volcán cuyo pipeline cayó se publica sólo lo que dejó escrito como no medido (solo_deudas), sin
cerrar ningún día. De cada volcán se toma el artefacto del último intento. Los nombres se aceptan sólo si son un volcán con su
archivo en data/sombra_34/ (nada de rutas raras desde un nombre de artefacto).

Uso (cobertura-sombra-34.yml):

    python scripts/cobertura_sombra_34.py --jobs jobs.jsonl --artefactos artefactos --lista publicados.txt

`jobs.jsonl`: una línea JSON por job, `{"name": "process (Antuco)", "steps": [{"name", "conclusion"}]}` (salida de
`gh api --paginate .../runs/<id>/jobs --jq '.jobs[] | {name, steps: [.steps[] | {name, conclusion}]}'`).
Prueba: tests/test_cobertura_preliminares_s214.py.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cobertura_publicada  # noqa: E402

PASO_COMMIT = "Commit sombra data"
JOB = re.compile(r"^process \(([A-Za-z0-9]+)\)$")
ARTEFACTO = re.compile(r"^sombra34-([A-Za-z0-9]+)-intento-(\d+)$")


def volcanes_commiteados(lineas) -> set:
    """Volcanes cuyo job terminó el paso de commit en `success`."""
    out = set()
    for ln in lineas:
        ln = ln.strip()
        if not ln:
            continue
        job = json.loads(ln)
        m = JOB.match(str(job.get("name") or ""))
        if not m:
            continue
        if any(s.get("name") == PASO_COMMIT and s.get("conclusion") == "success" for s in job.get("steps") or []):
            out.add(m.group(1))
    return out


def pipelines_caidos(lineas) -> set:
    """Volcanes con algún paso en `failure` y sin commit: su pipeline (o su instalación) cayó. Una corrida de medición
    salta el commit sin que nada falle y no entra."""
    out = set()
    for ln in filter(None, (x.strip() for x in lineas)):
        job = json.loads(ln)
        m, pasos = JOB.match(str(job.get("name") or "")), job.get("steps") or []
        if m and any(s.get("conclusion") == "failure" for s in pasos):
            out.add(m.group(1))
    return out - volcanes_commiteados(lineas)


def legible(ruta: Path) -> bool:
    """¿El cobertura.json trae la lista de búsquedas de la corrida? (run_pipeline.py la escribe siempre, desde S199)."""
    try:
        d = json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(d, dict) and isinstance(d.get("busquedas"), list)


def solo_deudas(cobertura: dict) -> dict:
    """La cobertura de un volcán cuyo pipeline cayó, reducida a lo que NO midió.

    POR QUÉ: sus records no llegaron a main, así que nada de esa corrida puede cerrar un día ni borrar una pasada
    pendiente. Quedan las fallas, las incidencias y las búsquedas de esos mismos día y plataforma, sin `ofrecidas`
    (una pasada que no se ofreció no se da por medida)."""
    fallas, incid = cobertura.get("fallas") or [], cobertura.get("incidencias") or []
    con_deuda = {(x.get("volcan"), x.get("fecha"), x.get("plataforma")) for x in fallas + [
        i for i in incid if i.get("tipo") in cobertura_publicada.ETAPA_DE_INCIDENCIA] + [
        b for b in cobertura["busquedas"] if not b.get("ok")]}
    return {**cobertura, "busquedas": [{**b, "ofrecidas": []} for b in cobertura["busquedas"]
                                       if (b.get("volcan"), b.get("fecha"), b.get("plataforma")) in con_deuda]}


def coberturas(artefactos: Path) -> dict:
    """{volcán: ruta del cobertura.json del último intento}."""
    mejor: dict = {}
    for d in sorted(Path(artefactos).iterdir()) if Path(artefactos).is_dir() else []:
        m = ARTEFACTO.match(d.name)
        f = d / "cobertura.json"
        if not m or not f.is_file():
            continue
        v, n = m.group(1), int(m.group(2))
        if v not in mejor or n > mejor[v][0]:
            mejor[v] = (n, f)
    return {v: f for v, (n, f) in mejor.items()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--jobs", required=True, help="una línea JSON por job de la corrida de sombra-34.yml")
    ap.add_argument("--artefactos", required=True, help="carpeta con sombra34-<volcán>-intento-<n>/cobertura.json")
    ap.add_argument("--raiz", default=str(RAIZ), help="raíz del repo (pruebas)")
    ap.add_argument("--lista", default=None, help="archivo donde anotar los volcanes publicados, uno por línea")
    ap.add_argument("--ahora", default=None, help="AAAA-MM-DDTHH:MM:SSZ (pruebas)")
    a = ap.parse_args(argv)

    raiz = Path(a.raiz)
    lineas = Path(a.jobs).read_text(encoding="utf-8").splitlines()
    commiteados, caidos = volcanes_commiteados(lineas), pipelines_caidos(lineas)
    if caidos:   # su corrida ya quedó roja en la sombra; aquí sólo se nombra a quién no se le actualizó la cobertura
        print(f"::warning title=Cobertura sin actualizar::cayó el pipeline de {len(caidos)} volcanes: "
              f"{', '.join(sorted(caidos))}. De ellos se publica sólo lo que dejaron escrito como no medido.")
    cobs = coberturas(Path(a.artefactos))
    publicados, errores = [], []
    for v in sorted(set(cobs) | commiteados):
        if v in caidos and v in cobs and legible(cobs[v]):
            # S235 (V18-A1-703): el pipeline cayó, pero alcanzó a decir qué no midió. Eso se publica; nada se cierra.
            ruta = cobs[v].with_name("deudas.json")
            ruta.write_text(json.dumps(solo_deudas(json.loads(cobs[v].read_text(encoding="utf-8")))), encoding="utf-8")
            cobs[v] = ruta
        elif v not in commiteados:
            print(f"{v}: su commit no terminó bien (o fue una corrida de medición); no se publica su cobertura.")
            continue
        # S235 (auditoría de Codex, ronda 18, A-02) POR QUÉ es un error y no un aviso: los datos del volcán ya se
        # publicaron, pero no lo que faltó medir. Con la corrida en verde ese volcán seguía mostrando la cobertura
        # anterior y una pasada perdida se leía como una noche sin anomalía. La vigilancia de cadencia sólo cuenta verdes,
        # así que si se repite 36 h abre su issue. Los demás volcanes se publican igual.
        # Prueba: tests/test_cobertura_y_barrido_vigilados_r18_s235.py.
        if v not in cobs or not legible(cobs[v]):
            print(f"::error::{v}: su cobertura.json {'no se puede leer' if v in cobs else 'no vino en la corrida'}; "
                  f"data/cobertura/{v}.json no cambia.")
            errores.append(v)
            continue
        records = raiz / "data" / "sombra_34" / f"{v}.json"
        if not records.is_file():
            print(f"{v}: no es un volcán de la sombra (no existe {records}); se ignora.")
            continue
        args = ["--entrada", str(cobs[v]), "--volcan", v, "--archivo", str(raiz / "data" / "cobertura" / f"{v}.json"),
                "--records", str(records)] + (["--ahora", a.ahora] if a.ahora else [])
        try:
            rc = cobertura_publicada.main(args)
        except Exception as e:   # un volcán no puede dejar sin publicar a los demás
            print(f"::warning::{v}: cobertura_publicada falló ({type(e).__name__}: {e})")
            rc = 1
        (publicados if rc == 0 else errores).append(v)
    if a.lista:
        # newline="\n": el workflow lo lee con `read -r`, que con un \r al final del nombre no encontraría el archivo.
        Path(a.lista).write_text("".join(v + "\n" for v in publicados), encoding="utf-8", newline="\n")
    print(f"Cobertura de la sombra: {len(publicados)} volcanes revisados, {len(errores)} con error"
          + (f" ({', '.join(errores)})" if errores else "") + ".")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
