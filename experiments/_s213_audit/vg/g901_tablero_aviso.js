// VG G-901: ¿avisa el tablero (frontend/crater_no_medido.js de la base) cuando la potencia suma alertados sin fondo?
// Pregunta 1: si el aviso estuviera roto, el caso con clave (positivo) devolvería null: se ve. Pregunta 2: control negativo (asf=0) debe dar null.
const C = require("D:/vrp-trabajo/temporales/s213-audit/main/frontend/crater_no_medido.js");
const base = (diag, extra) => Object.assign({ via_codigo_mirova: true, n_anomalous_pixels: 5, diag_codigo_mirova: Object.assign({ motivo_vacio: null }, diag) }, extra || {});
const casos = {
  "parcial con clave 2 de 5 (positivo)": base({ alertados_sin_fondo: 2, L_bk: 1.0 }),
  "total con clave 5 de 5": base({ alertados_sin_fondo: 5, L_bk: 0 }),
  "con clave 0 (negativo)": base({ alertados_sin_fondo: 0, L_bk: 1.0 }),
  "viejo sin clave, L_bk=0 con alertados (inferido)": base({ L_bk: 0 }),
  "viejo sin clave, parcial (L_bk>0): invisible": base({ L_bk: 1.0 }),
  "MODIS total: motivo_vacio fondo_no_estimado": base({ alertados_sin_fondo: 5, motivo_vacio: "fondo_no_estimado" }),
};
for (const [k, r] of Object.entries(casos)) {
  const f = C.fondoNoEstimado(r);
  console.log(k.padEnd(52), JSON.stringify(f), f ? "| " + C.textoFondo(f) : "");
}
