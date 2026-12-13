# Uso (desde la raíz del repo): python experiments/_s194_areas/mutaciones_s221.py
# Mutaciones (A116) sobre particion.py y radios_laboratorio.py: cada una debe hacer fallar alguna prueba.
import subprocess, sys
from pathlib import Path
PA = Path("experiments/_s194_areas/particion.py"); RA = Path("scripts/radios_laboratorio.py")
SE = Path("experiments/_s221_series/series.py")
M = [
 (PA, 'self.crater_km = float(c.get("radio_crater_km", self.inner_km))', 'self.crater_km = self.inner_km', "cráter ignora radio_crater_km"),
 (PA, 'return "geotermia", cerca, self.campos[i]["nombre"]', 'return "agua", cerca, self.campos[i]["nombre"]', "geotermia rotulada agua"),
 (PA, 'return "geotermia", cerca, self.campos[i]["nombre"]', 'return "geotermia", cerca, None', "sin nombre de campo"),
 (PA, 'if self.bosque_de(lat, lon) is not None:\n            return "vegetacion"', 'if False:\n            return "vegetacion"', "sin vegetación"),
 (PA, 'if math.hypot(x - f["x"], y - f["y"]) <= f["r"]:', 'if math.hypot(x - f["x"], y - f["y"]) <= 2 * f["r"]:', "radio del campo doble"),
 (PA, 'if dist_km <= self.crater_km:\n            return "crater"', 'if dist_km <= self.crater_km and self.campo_de(lat, lon) is None:\n            return "crater"', "geotermia antes que cráter"),
 (PA, 'cerca = cerca or self._cerca_campo(lat, lon, h)', 'cerca = cerca', "borde de campo ignorado"),
 (PA, '        i = self.campo_de(lat, lon)\n        if i is not None:\n            return "geotermia", cerca, self.campos[i]["nombre"]\n        cerca = cerca or (self.agua and self._cerca_agua(lat, lon, h))\n        if self.lago_de(lat, lon) is not None:\n            return "agua", cerca, None',
  '        cerca = cerca or (self.agua and self._cerca_agua(lat, lon, h))\n        if self.lago_de(lat, lon) is not None:\n            return "agua", cerca, None\n        i = self.campo_de(lat, lon)\n        if i is not None:\n            return "geotermia", cerca, self.campos[i]["nombre"]', "agua antes que geotermia"),
 (PA, '        if self.lago_de(lat, lon) is not None:\n            return "agua", cerca, None\n        cerca = cerca or (bool(self.bosques) and _cerca_seg(self._seg_bosque, *self.a_km(lat, lon), h))\n        if self.bosque_de(lat, lon) is not None:\n            return "vegetacion", cerca, None',
  '        if self.bosque_de(lat, lon) is not None:\n            return "vegetacion", cerca, None\n        if self.lago_de(lat, lon) is not None:\n            return "agua", cerca, None', "vegetación antes que agua"),
 (PA, '        cerca = cerca or abs(dist_km - self.flanco_km) < h\n        return ("flanco"', '        return ("flanco"', "borde de flanco ignorado"),
 (PA, 'self.kx = KM_LON_EQ * math.cos(math.radians(self.lat0))', 'self.kx = KM_LON_EQ', "longitud sin coseno"),
 (PA, 'cerca = cerca or (bool(self.bosques) and _cerca_seg(self._seg_bosque, *self.a_km(lat, lon), h))', 'cerca = cerca', "borde de vegetación ignorado"),
 (PA, 'cerca = cerca or (self.agua and self._cerca_agua(lat, lon, h))', 'cerca = cerca', "borde de agua ignorado"),
 (SE, 'i = int((t - t0).total_seconds() + 1800) // 3600', 'i = int(round((t - t0).total_seconds() / 3600))', "hora ERA5 con round()"),
 (SE, '    if o["nubladas"] == o["validas"]:\n        return "nublada"', '    if o["nubladas"] >= 1:\n        return "nublada"', "nublada con una pasada"),
 (RA, '    return float(c) if c is not None else inner.get(nombre)', '    return inner.get(nombre)', "pestaña con el radio interno de MIROVA"),
 (PA, 'self.crater_km = float(c.get("radio_crater_km", self.inner_km))', 'self.crater_km = float(self.inner_km if self.volcan != "PuyehueCordonCaulle" else c["radio_crater_km"])', "cráter propio sólo en Cordón Caulle"),
]
PRUEBAS = ["tests/test_particion_areas_s221.py", "tests/test_particion_areas_s194.py", "tests/test_lab_radios_s220.py",
           "tests/test_series_sectores_s221.py"]
muertas = 0
for f, a, b, nombre in M:
    orig = f.read_text(encoding="utf-8")
    assert orig.count(a) == 1, (nombre, orig.count(a))
    f.write_text(orig.replace(a, b), encoding="utf-8", newline="")
    try:
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", *PRUEBAS], capture_output=True, text=True, encoding="utf-8", errors="replace")
    finally:
        f.write_text(orig, encoding="utf-8", newline="")
    ok = r.returncode != 0
    muertas += ok
    print(("MUERTA " if ok else "VIVA   ") + nombre + " | " + (r.stdout.strip().splitlines() or [""])[-1])
print(f"{muertas} de {len(M)} muertas")
