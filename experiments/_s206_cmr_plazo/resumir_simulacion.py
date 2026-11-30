"""S206: tabla main contra rama de los escenarios de producción del simulador de la ronda 6 (simular_lance.py)."""
import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
base = r"D:/vrp-trabajo/temporales/s206/r6c105/sim/run_%s/simular_lance.salida.json"
d = {v: {p["name"]: p for p in json.load(open(base % v, encoding="utf-8"))["production"]} for v in ("main", "rama")}
print("escenario | main min | rama min | CMR main | CMR rama | pasadas pareadas main | rama | fallas main | rama")
for n in d["main"]:
    a, b = d["main"][n], d["rama"][n]
    print(f"{n} | {a['minutes']:.1f} | {b['minutes']:.1f} | {a['counts'].get('CMR_SEARCH', 0)} | {b['counts'].get('CMR_SEARCH', 0)} | "
          f"{sum(a['paired_passes'].values())} | {sum(b['paired_passes'].values())} | {a['coverage_failures']} | {b['coverage_failures']}")
