# -*- coding: utf-8 -*-
"""Mutaciones del evaluador S220: cada una es una copia con un cambio; la prueba tiene que caer en todas.

POR QUÉ. Una prueba verde no dice que vigile algo (A116). M0 es el cargador sellado del primer intento (el defecto
R6FN-102: filtro del perfil activo); M1 a M3 rompen el arreglo de otras maneras; M4 y M5 rompen la vara. Se corre sin
la prueba del sello (atraparía todo por construcción). Salida: mutar_salida.txt, al lado.

Uso: python experiments/_s220_lab_swir/mutar.py <carpeta_temporal>
"""
import os
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ROOT = AQUI.parents[1]
FUENTE = (AQUI / "evaluar_swir.py").read_text(encoding="utf-8")
FILTRO = "            if not es_nocturna(coords[vol][0], coords[vol][1], dt):\n"
MUTACIONES = {
    "M0 cargador sellado (filtro del perfil activo, el defecto)": (
        FILTRO, "            sys.path.insert(0, str(ROOT / 'scripts'))\n            import banco_paridad as _bp\n"
                "            if _bp.es_pasada_diurna_descartada(b, coords[vol][0], coords[vol][1], dt):\n"),
    "M1 regla de noche sólo para VIIRS (MODIS de día pasa)": (
        FILTRO, "            if b != 'MODIS' and not es_nocturna(coords[vol][0], coords[vol][1], dt):\n"),
    "M2 regla de noche sólo para MODIS (VIIRS de día pasa)": (
        FILTRO, "            if b == 'MODIS' and not es_nocturna(coords[vol][0], coords[vol][1], dt):\n"),
    "M3 regla invertida": (FILTRO, "            if es_nocturna(coords[vol][0], coords[vol][1], dt):\n"),
    "M4 FALSA sin exigir que el disco quepa en la caja": (
        "            eleg |= disco_en_caja(la, lo, r_km, esc)\n", "            eleg |= True\n"),
    "M5 una fecha de escenas para varias noches": (
        "            if por_fecha.get(f) and f not in usadas[u[\"vol\"]]:\n", "            if por_fecha.get(f):\n"),
    # S220: las que el verificador de #1304 dejó vivas (V3, V4, V7 a V13) y las de los arreglos g1 y g4.
    "V3 C3 siempre pasa": ('    return {"por_volcan": out, "pasa": pasa}\n', '    return {"por_volcan": out, "pasa": True}\n'),
    "V4 CUMPLE sin exigir la mitad": ('    if r["p"] < ALFA and r["prop"] >= PROP_MIN_CONFIRMADAS:\n',
                                      '    if r["p"] < ALFA:\n'),
    "V7 J_MIN 8 a 1": ("J_MIN = 8 ", "J_MIN = 1 "),
    "V8 sensibilidad mínima 0,5 a 0": ("SENS_MIN = 0.5 ", "SENS_MIN = 0.0 "),
    "V9 N_MIN_SENS 5 a 0": ("N_MIN_SENS = 5 ", "N_MIN_SENS = 0 "),
    "V10 C1 siempre pasa": ('            "pasa": frac is not None and frac <= MAX_FRAC_NULO_SIGNIFICATIVO}',
                            '            "pasa": True}'),
    "V11 nube ignorada": ("and nube is not None and nube <= MAX_FRAC_NUBE)", "and True)"),
    "V12 margen 0,5 a 0": ("MARGEN_KM = 0.5 ", "MARGEN_KM = 0.0 "),
    "V13 fecha límite ignorada": ("    if a.fin > FECHA_LIMITE:\n", "    if False:\n"),
    "G1 escena sucia con calor vuelve a confirmar": ("np.where(eleg & conf, CONFIRMADA", "np.where(conf, CONFIRMADA"),
    "G4 evaluar sin regla de parada": ('        if not res["analizar"]:\n', '        if False:\n'),
}


def main():
    tmp = Path(sys.argv[1])
    tmp.mkdir(parents=True, exist_ok=True)
    lineas = []
    for nombre, (a, b) in MUTACIONES.items():
        assert FUENTE.count(a) == 1, nombre
        # La copia vive al lado del original (el evaluador ubica la raíz del repo por su propia ruta) y se borra.
        ruta = AQUI / ("_mut_%s.py" % nombre.split()[0])
        ruta.write_text(FUENTE.replace(a, b), encoding="utf-8")
        env = dict(os.environ, EVALUAR_SWIR_PATH=str(ruta))
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--basetemp",
                            str(tmp / ("bt_" + nombre.split()[0])), "-k", "not sello",
                            str(ROOT / "tests" / "test_lab_swir_segundo_intento_s220.py")],
                           cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        ruta.unlink()
        resumen = [x for x in r.stdout.splitlines() if " passed" in x or " failed" in x or "error" in x.lower()][-1:]
        fallas = [x.split("::")[-1].split(" ")[0] for x in r.stdout.splitlines() if x.startswith("FAILED")]
        lineas.append("%s -> %s | %s | caen: %s" % (nombre, "MUERTA" if r.returncode else "VIVA",
                                                    resumen[0] if resumen else "?", ", ".join(fallas)))
        print(lineas[-1], flush=True)
    vivas = sum(" VIVA " in x for x in lineas)
    lineas.append("total %d, muertas %d, vivas %d" % (len(lineas), len(lineas) - vivas, vivas))
    print(lineas[-1])
    (AQUI / "mutar_salida.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
