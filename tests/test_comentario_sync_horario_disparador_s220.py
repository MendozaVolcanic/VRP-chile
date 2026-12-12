# -*- coding: utf-8 -*-
"""Guard S220 (auditoría S219, F2-204): la cabecera de sync-mirova-csv.yml no describe como vigente el horario viejo
del disparador externo del NRT.

POR QUÉ. Desde el 2026-12-09 18:10 UTC cron-job.org despacha el NRT cada hora las 24 h (antes, de 01:10 a 12:10 UTC).
La cabecera del sync decía que el disparador corría «cada hora de 01:10 a 12:10 UTC» y que el cron del sync era la red
«fuera de esa ventana»; quien la lee cree que las horas 13 a 00 no tienen NRT. Es sólo un comentario: el YAML cargado
no cambia (se comprobó contra main al abrir el PR).
"""
from pathlib import Path

WF = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "sync-mirova-csv.yml"


def _cabecera() -> str:
    lineas = WF.read_text(encoding="utf-8").splitlines()
    return " ".join(l.lstrip("#").strip() for l in lineas if l.startswith("#"))


def test_cabecera_dice_el_horario_de_24_h_desde_el_9_de_diciembre():
    c = _cabecera()
    assert "las 24 h desde el 2026-12-09 18:10 UTC" in c
    assert "cada hora de 01:10 a 12:10 UTC), que es justo" not in c
    assert "red de seguridad fuera de esa ventana" not in c
