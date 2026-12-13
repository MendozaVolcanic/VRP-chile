import numpy as np, json
AQ = "D:/vrp-trabajo/temporales/s221/busqueda_ciega_v2"
for v in ("Lastarria", "Copahue"):
    Z = np.load(f"{AQ}/ciega2_{v}_celdas.npz"); J = json.load(open(f"{AQ}/ciega2_{v}_resumen.json")); T = J["umbral_T"]
    a = Z["analiz"]; S = Z["S"]
    tierra = a & ~Z["agua_m"]
    print(f"{v}: T {T:.3f}; max S celdas analizables fuera de agua y margen {np.nanmax(S[tierra]):.3f}; max S analizables {np.nanmax(S[a]):.3f}; T / max S tierra = {T / np.nanmax(S[tierra]):.2f}")
    print(f"   N analizables {int(a.sum())}; celdas con R>0 en el nulo {np.mean(Z['R'][Z['nulo']] > 0):.3f}; sigma robusta {1.4826 * J['mad_S_nulo']:.3f}; T - mediana = {T - J['mediana_S_nulo']:.3f} = {(T - J['mediana_S_nulo']) / (1.4826 * J['mad_S_nulo']):.2f} sigma")
    print(f"   niveles del nulo (celdas por nivel 1..4):", [int((Z['nulo'] & (Z['nivel'] == k)).sum()) for k in range(1, 5)], "candidatas por nivel (autor): 0,0,0,0")
