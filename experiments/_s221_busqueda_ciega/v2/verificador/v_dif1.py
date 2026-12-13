import numpy as np, sys
volcan = sys.argv[1]; AQ = "D:/vrp-trabajo/temporales/s221/busqueda_ciega_v2"
Z = np.load(f"{AQ}/ciega2_{volcan}_celdas.npz"); M = np.load(f"{AQ}/verificador/v_masks_{volcan}.npz")
d = np.flatnonzero(M["nctrl"] != Z["nctrl"])
print("celdas nctrl distinto:", len(d), " dif (propio-autor): min", (M["nctrl"][d]-Z["nctrl"][d]).min(), "max", (M["nctrl"][d]-Z["nctrl"][d]).max())
print("  de ellas con nctrl autor == 300:", int((Z["nctrl"][d]==300).sum()), " con propio == 300:", int((M["nctrl"][d]==300).sum()))
print("  ejemplos (c, propio, autor, nivel):", [(int(x), int(M["nctrl"][x]), int(Z["nctrl"][x]), int(Z["nivel"][x])) for x in d[:12]])
an = Z["analiz"]
nulo_p = an & M["nulogeo"] & ~M["AG"]
dn = np.flatnonzero(nulo_p != Z["nulo"])
n = int(Z["n"])
print("nulo difiere en", [(int(x), "propio" if nulo_p[x] else "autor", int(x // n), int(x % n)) for x in dn])
print("elegibles propio", int(M["eleg"].sum()))
