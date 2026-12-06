// VG G-901: aplica CraterNoMedido.fondoNoEstimado (frontend/crater_no_medido.js, base) a los records REALES publicados con alertados.
// Denominador: records con primary_cluster no nulo de data/mirova_equivalent en e956bd923 (45 archivos). Control positivo: debe marcar los L_bk=0 conocidos (13).
const { execFileSync } = require("child_process");
const C = require("D:/vrp-trabajo/temporales/s213-audit/main/frontend/crater_no_medido.js");
const REPO = "C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile", B = "e956bd92364a2f460b7097304c1cad1003b9fc8d";
const lista = execFileSync("git", ["ls-tree", "--name-only", B, "data/mirova_equivalent/"], { cwd: REPO }).toString().split("\n").filter(x => x.endsWith(".json"));
const fam = s => (s || "").startsWith("MODIS") ? "MODIS" : (s || "").endsWith("_750") ? "V750" : "V375";
const T = {};
for (const f of lista) {
  const j = JSON.parse(execFileSync("git", ["show", B + ":" + f], { cwd: REPO, maxBuffer: 1 << 29 }).toString());
  for (const r of j.records) {
    if (!r.primary_cluster) continue;
    const k = fam(r.sensor); T[k] = T[k] || { alertados: 0, marcados: 0, inferidos: 0, total: 0, parcial: 0 };
    T[k].alertados++;
    const m = C.fondoNoEstimado(r);
    if (m) { T[k].marcados++; if (m.inferido) T[k].inferidos++; if (m.total && m.n >= m.total) T[k].total++; else T[k].parcial++; }
  }
}
console.log(JSON.stringify(T, null, 1));
