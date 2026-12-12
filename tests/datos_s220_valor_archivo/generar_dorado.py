# -*- coding: utf-8 -*-
"""Genera dorado_base_fd3b48482.json: el record de calcular_vrp_granulo ANTES de S220 (código de origin/main
fd3b48482, base del PR del campo vrp_mw_valor_archivo) sobre el recorte real de Nevados de Chillán 2026-12-03 19:42
UTC, VIIRS 375, flag enable_v375_saturadas_al_techo encendido y miniatura encendida.

POR QUÉ un dorado de la base y no del código nuevo: la prueba quiere fijar que la segunda corrida (la del valor del
archivo) no deja rastro en nada del record ni en la miniatura; un dorado tomado del mismo código que se prueba no
caería si esa corrida alterara algo (verificador de #1315). La miniatura se guarda con su imagen u8 comprimida
(zlib, base64) para compararla con tolerancia.

Uso (desde un árbol con el código de la base, p. ej. git archive fd3b48482 pipeline tests/... | tar -x):
  python generar_dorado.py <raiz_del_arbol> <carpeta_temporal> <salida.json>
"""
import base64
import json
import sys
import zlib
from pathlib import Path

import numpy as np

def normalizar(rec):
    """Record a JSON comparable: sin processed_utc; la miniatura con su u8 comprimida."""
    rec = dict(rec)
    rec.pop("processed_utc", None)
    mini = rec.pop("_miniatura", None)
    out = json.loads(json.dumps(rec, default=float))
    if mini is not None:
        u8 = np.ascontiguousarray(mini["u8"], dtype=np.uint8)
        resto = {k: v for k, v in mini.items() if k != "u8"}
        out["_miniatura"] = json.loads(json.dumps(resto, default=lambda o: o.tolist() if hasattr(o, "tolist")
                                                  else float(o)))
        out["_miniatura"]["u8_forma"] = list(u8.shape)
        out["_miniatura"]["u8_zlib_b64"] = base64.b64encode(zlib.compress(u8.tobytes(), 9)).decode("ascii")
    return out


def main():
    raiz, tmp, salida = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    sys.path.insert(0, str(raiz))
    sys.path.insert(0, str(raiz / "tests"))
    from pipeline import mirova_v750_codigo as MV
    from pipeline import profile as PERFIL
    import test_v375_saturadas_al_techo_s217 as S217
    assert Path(MV.__file__).resolve().is_relative_to(raiz.resolve()), MV.__file__
    tmp.mkdir(parents=True, exist_ok=True)
    MV.GENERAR_MINIATURA = True
    setattr(PERFIL, S217.FLAG, True)
    l1b, geo = S217._l1b_real(tmp)
    rec = normalizar(S217._correr(l1b, geo, familia="VIIRS375"))
    json.dump(rec, open(salida, "w", encoding="utf-8"), sort_keys=True, ensure_ascii=False, indent=1)
    print("claves", len(rec), "vrp_mw", rec["vrp_mw"])


if __name__ == "__main__":
    main()
