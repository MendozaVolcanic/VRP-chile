# S221: efecto de agrandar el círculo del campo fumarólico 1 de Lastarria (centro -25,1548, -68,5215) sobre los
# píxeles nocturnos alertados de Lastarria, con el cráter del laboratorio en 1,6 km (dist_km de la vía) y precedencia
# cráter antes que geotermia. Entrada: pixeles.csv.gz que escribe experiments/_s194_areas/particion.py --salida DIR
# (sólo se usan lat, lon, dist_km, noche); la salida no depende del radio del campo en la configuración.
# Uso: python experiments/_s222_lastarria_campo/radio_campo.py DIR/pixeles.csv.gz > radio_campo_salida.txt
# S222: se trajo al repo para el PR que agranda el campo a 0,9 km (antes vivía fuera, en el temporal de S221).
import sys
import numpy as np, pandas as pd
p = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "D:/vrp-trabajo/temporales/s221/areas/particion_out/pixeles.csv.gz")
p = p[p.volcan == "Lastarria"].copy()
R = 6371.0088
la0, lo0 = np.radians(-25.1548), np.radians(-68.5215)
la, lo = np.radians(p.lat), np.radians(p.lon)
a = np.sin((la - la0) / 2) ** 2 + np.cos(la0) * np.cos(la) * np.sin((lo - lo0) / 2) ** 2
p["d_campo"] = 2 * R * np.arcsin(np.sqrt(a))
fuera_crater = p.dist_km > 1.6
print("píxeles Lastarria", len(p), "fuera del cráter 1,6 km", int(fuera_crater.sum()))
for r in (0.5, 0.7, 0.8, 0.9, 1.0, 1.2):
    geo = fuera_crater & (p.d_campo <= r)
    resto = fuera_crater & ~geo
    print(f"campo {r:.1f} km: geotermia {int(geo.sum())} px / {p[geo].noche.nunique()} noches;"
          f" fuera de cráter y campo {int(resto.sum())} px / {p[resto].noche.nunique()} noches;"
          f" de esos, a <2 km del campo {int((resto & (p.d_campo < 2)).sum())}")
