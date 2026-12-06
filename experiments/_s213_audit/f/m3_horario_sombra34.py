"""M3 (auditoría S213, frente F): a qué hora llegan de verdad los datos de la sombra de los 34, día por día.

Fuente: los commits «Sombra 34 <volcán> <fecha>» de data/sombra_34/ en la base e956bd923
(m3_commits_sombra34_e956bd923.txt, de `git log --format='%cI|%s' e956bd923 -- data/sombra_34/`).
Agrupa los commits en corridas (un hueco de más de 2 h entre commits separa corridas) y da por corrida: hora del primer
y último commit, cuántos volcanes escribió. Después mide el mayor hueco entre corridas, que es lo que la vigilancia de 48 h
tiene que tolerar.

Pregunta 1: si la sombra no corriera un día, ¿lo vería? Sí: el día aparece sin corrida y el hueco entre corridas crece.
Pregunta 2: si el instrumento estuviera muerto (archivo vacío), imprime 0 corridas, que no se confunde con «todo bien».
Límite: una corrida que no commiteó nada (todos «sin cambios») no deja commit y aquí no se ve.
"""
import sys
import io
from collections import Counter
from datetime import datetime, timedelta

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

filas = []
for ln in open(sys.argv[1], encoding="utf-8"):
    t, s = ln.rstrip("\n").split("|", 1)
    filas.append((datetime.fromisoformat(t), s.split()[2]))
filas.sort()
print("commits:", len(filas))
corridas = []
for t, v in filas:
    if corridas and t - corridas[-1]["fin"] <= timedelta(hours=2):
        corridas[-1]["fin"] = t
        corridas[-1]["vol"].add(v)
    else:
        corridas.append({"ini": t, "fin": t, "vol": {v}})
print("corridas:", len(corridas))
for c in corridas:
    print(f"  {c['ini']:%Y-%m-%d %H:%M} a {c['fin']:%H:%M} UTC, {len(c['vol'])} volcanes")
huecos = [(corridas[i + 1]["ini"] - corridas[i]["fin"], corridas[i]["fin"], corridas[i + 1]["ini"])
          for i in range(len(corridas) - 1)]
huecos.sort(reverse=True)
print("mayores huecos entre corridas:")
for h, a, b in huecos[:6]:
    print(f"  {h.total_seconds() / 3600:.1f} h, de {a:%Y-%m-%d %H:%M} a {b:%Y-%m-%d %H:%M}")
por_dia = Counter(c["ini"].date() for c in corridas)
d = corridas[0]["ini"].date()
sin = []
while d <= corridas[-1]["ini"].date():
    if por_dia[d] == 0:
        sin.append(str(d))
    d += timedelta(days=1)
print("días UTC sin ninguna corrida que commiteara:", sin or "ninguno")
horas = sorted(c["ini"].hour + c["ini"].minute / 60 for c in corridas)
print("hora UTC de inicio (primer commit), mínima, mediana, máxima: %.1f %.1f %.1f" % (
    horas[0], horas[len(horas) // 2], horas[-1]))
print("corridas que empiezan después de las 20 UTC: %d de %d" % (sum(1 for h in horas if h >= 20), len(horas)))
