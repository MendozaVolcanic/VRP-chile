"""Maqueta en un solo archivo: el visor NHI de hoy, con los datos NHI del sitio publicado y el panel térmico agregado."""
from comun import *
import json
F = RAIZ / "frontend/experimental"; sal = Path(sys.argv[1])
h = (F / "nhi.html").read_text(encoding="utf-8")
js = (F / "nhi.js").read_text(encoding="utf-8").replace('"../data/laboratorio_nhi/"', '"https://mendozavolcanic.github.io/VRP-chile/data/laboratorio_nhi/"')
assert "github.io" in js and js.rstrip().endswith("iniciar();")
js = js.rstrip()[:-len("iniciar();")]
C = json.loads((RAIZ / "data/laboratorio_termico/comparacion.json").read_text(encoding="utf-8"))
s = {i: json.loads((RAIZ / f"data/laboratorio_termico/{i}/serie.json").read_text(encoding="utf-8")) for i in IDS}
for i in IDS: s[i]["comparacion"] = C[i]
panel = (Path(__file__).parent / "termico_panel.js").read_text(encoding="utf-8").replace('"use strict";\n', "", 1)
blo = f"<script>{(F / 'nhi_extra.js').read_text(encoding='utf-8')}</script>\n<script>window.TERMICO={json.dumps(s, ensure_ascii=False)};</script>\n<script>{js}\n{panel}\niniciar();</script>"
a = '<script src="nhi_extra.js"></script>\n<script src="nhi.js"></script>'
assert h.count(a) == 1
h = h.replace(a, blo).replace("<header>", '<div style="background:#ffd54f;color:#1a1a2e;padding:6px 22px;font-size:.8rem"><b>MAQUETA (27-12-2026), no publicada.</b> Lo nuevo son los gráficos (d) y (e).</div>\n<header>', 1)
sal.write_text(h, encoding="utf-8"); print(sal, len(h) // 1024, "KB")
