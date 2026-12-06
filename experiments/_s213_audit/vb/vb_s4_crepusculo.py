# vb_s4_crepusculo.py (verificador B, S213). Hallazgo 415: pasadas MODIS con solar_zenith_deg < 90 y datetime < 2026-11-21
# fuera de la ventana del barrido/NRT (o sea publicadas "antes del encendido"). Imprime por record: dayflag, umbrales u_*,
# motivo_vacio, vrp, regimen. Tambien mide el control (pasadas MODIS con cenit entre 90 y 90.5: deben ser dayflag 0)
# y la fraccion de records MODIS sin cenit (SIN DATO para este instrumento).
# P1: si el .m aplicara umbrales de noche a estas 5, u_nti1 seria 0.02 y s1=10 (de dia es u_nti2=0.02). Se mira u_nti2 y u_eti2.
# P2: un record con motivo_vacio no es "sin alerta medida"; se imprime motivo_vacio.
import json, sys, glob, os, collections
base = sys.argv[1]
n_sin = 0; n_mod = 0; ctrl = collections.Counter()
for f in sorted(glob.glob(os.path.join(base, "data", "mirova_equivalent", "*.json"))):
    d = json.load(open(f, encoding="utf-8")); v = d["volcano"]
    for r in d["records"]:
        s = r.get("sensor", "")
        if not s.upper().startswith("MODIS"): continue
        n_mod += 1
        sz = r.get("solar_zenith_deg")
        if sz is None: n_sin += 1; continue
        dg = (r.get("diag_codigo_mirova") or {}).get("dayflag")
        if 90 <= sz < 90.5: ctrl[("90-90.5", dg)] += 1
        if sz < 90 and r["datetime_utc"] < "2026-10-31":
            dg_ = r.get("diag_codigo_mirova") or {}
            s1 = ((dg_.get("s1") or {}).get("pasada1") or {})
            print(v, s, r["datetime_utc"], "sz", sz, "dayflag", dg, "u_nti1", s1.get("u_nti1"), "u_nti2", s1.get("u_nti2"),
                  "u_eti1", s1.get("u_eti1"), "u_eti2", s1.get("u_eti2"), "motivo_vacio", dg_.get("motivo_vacio"),
                  "vrp", r.get("vrp_mw"), "first_proc", r.get("first_processed_utc"), "perfil", (r.get("regimen") or {}).get("perfil"),
                  "via", r.get("via_codigo_mirova"))
print("control cenit 90-90.5 -> dayflag:", dict(ctrl))
print("MODIS total", n_mod, "sin solar_zenith_deg", n_sin)
