"""S221: resumen del piso B sobre las escenas reales ya registradas en data/swir/ (flujo diario, sin bajar nada).

POR QUÉ: medir el piso B en escenas reales con y sin calor. Se lee lo que publicó el flujo diario (registro
swir-escenas-v1), por volcán y plataforma: escenas medidas, escenas con alerta del piso A, escenas con píxeles
térmicos del piso B en SWIR1 o SWIR2, cuántos de esos píxeles quedaron marcados por Planck y la radiancia sumada.

Uso: python experiments/_s221_piso_b/resumen_registro.py [RAIZ_DATA_SWIR]
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]


def main():
    base = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "data" / "swir"
    print(f"{'volcan':22s} {'sensor':6s} {'esc':>4s} {'conB':>4s} {'A>0':>4s} {'B>0':>4s} {'Bsin':>4s} "
          f"{'pixB':>5s} {'dud':>4s} {'S1max':>8s} {'S2max':>8s}  fechas con B>0 (pixA/pixS1/pixS2/dud)")
    for arch in sorted(base.glob("*/escenas.json")):
        d = json.loads(arch.read_text(encoding="utf-8"))
        grupos = defaultdict(list)
        for e in d["escenas"]:
            sensor = "S2" if str(e.get("plataforma", "")).startswith("Sentinel") else "L8/9"
            grupos[sensor].append(e)
        for sensor, es in sorted(grupos.items()):
            con_b = [e for e in es if e.get("piso_b") and e["piso_b"].get("swir1") is not None]
            a_pos = [e for e in es if (e.get("piso_a") or {}).get("n_pix_alerta")]
            b_pos, sin_marca, pix_b, dud, s1max, s2max, fechas = [], [], 0, 0, 0.0, 0.0, []
            for e in con_b:
                b = e["piso_b"]
                n1 = b["swir1"]["n_pix"] or 0
                n2 = b["swir2"]["n_pix"] or 0
                if n1 or n2:
                    b_pos.append(e)
                    nd = b.get("n_pix_dudosos_planck") or 0
                    # Cota: píxeles térmicos en alguna banda >= max(n1, n2); los dudosos son un subconjunto.
                    if nd < max(n1, n2):
                        sin_marca.append(e)
                    pix_b += max(n1, n2)
                    dud += nd
                    s1max = max(s1max, b["swir1"]["radiancia_w_m2_sr_um"] or 0)
                    s2max = max(s2max, b["swir2"]["radiancia_w_m2_sr_um"] or 0)
                    fechas.append(f"{e['fecha_utc'][:10]}({e['piso_a']['n_pix_alerta']}/{n1}/{n2}/{nd})")
            print(f"{d['volcan']:22s} {sensor:6s} {len(es):4d} {len(con_b):4d} {len(a_pos):4d} {len(b_pos):4d} "
                  f"{len(sin_marca):4d} {pix_b:5d} {dud:4d} {s1max:8.1f} {s2max:8.1f}  {' '.join(fechas)}")
    print("\nesc: escenas registradas; conB: con piso B medido; A>0: piso A con alerta; B>0: piso B con algún píxel "
          "térmico en SWIR1 o SWIR2; Bsin: de ésas, con algún píxel sin marca de Planck (cota: dudosos < max(n1, n2)); "
          "pixB: suma de max(n1, n2); dud: suma de dudosos; S1max y S2max: radiancia máxima en W m-2 sr-1 um-1.")


if __name__ == "__main__":
    main()
