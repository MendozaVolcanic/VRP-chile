# Verificador: sitios del nulo que el metodo marcaria con el umbral mas alto que aun admite al control (K1 con ese t, K2, K3), con sus marcas.
import sys, numpy as np
from scipy import ndimage
volcan, t = sys.argv[1], float(sys.argv[2]); AQ = "D:/vrp-trabajo/temporales/s221/busqueda_ciega_v2"
Z = np.load(f"{AQ}/ciega2_{volcan}_celdas.npz"); n = int(Z["n"])
S, R = Z["S"], Z["R"]; c = Z["analiz"] & (S > t) & (R > 0) & ~Z["agua"]
lab, nl = ndimage.label(c.reshape(n, n), structure=np.ones((3, 3), int)); lab = lab.ravel()
print(f"{volcan}, t = {t}: sitios totales {nl}; con celda nula:")
for k in range(1, nl + 1):
    cel = np.flatnonzero(lab == k)
    if not Z["nulo"][cel].any(): continue
    pk = cel[np.argmax(S[cel])]
    print(f"  maximo ({pk//n},{pk%n}) lat {Z['lat'][pk]:.4f} lon {Z['lon'][pk]:.4f} celdas {len(cel)} S {S[pk]:.2f} R {R[pk]:+.2f} m4 {Z['M4'][pk]:+.2f} m5 {Z['M5'][pk]:+.2f} elev {Z['elev'][pk]:.0f} m pend {Z['pend'][pk]:.0f} deg orient {Z['orient'][pk]:.0f} nivel {int(Z['nivel'][pk])} bosque {bool(Z['bosque'][pk])} margenAgua {bool(Z['agua_m'][pk])}")
