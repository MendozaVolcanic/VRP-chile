# -*- coding: utf-8 -*-
# ════════════════════════════════════════════════════════════════════════
# FICHA SDA · scripts/aviso_turno.py · SDA: VRP Chile (clon MIROVA), aviso · ID: VRP-CL
# Función       : Avisar por un issue de GitHub (correo) cuando un volcán supera 2 MW tras 7 días sin superarlos. PRUEBA.
# Decisión que apoya: ninguna todavía. Primera etapa, sólo para el dueño del repo; no es una alerta oficial.
# Datos ENTRADA : data/mirova_equivalent/ (los 11 volcanes con MIROVA), data/mirova_reference/, los issues con su etiqueta.
#                 SIN datos personales.
# Salida        : issues. No escribe datos ni cambia la detección, los niveles ni el tablero.
# ════════════════════════════════════════════════════════════════════════
"""S237: aviso al turno, primera etapa. Aprobado por Nicolás el 2026-12-25.

POR QUÉ ESTA REGLA. Lo que importa a quien está de turno es el cambio: un volcán que llevaba una semana bajo 2 MW y los
supera. Los días siguientes de la misma actividad ya se saben. Medido sobre lo publicado del 2026-01-11 al 2026-12-23: con un
correo por volcán y día habrían sido 142, y 26 a 31 al mes con Nevados de Chillán en erupción; con esta regla, 15. Con 2 MW el
inicio de Chillán (2026-09-28, 2,6 MW) sale la primera noche; con 5 MW, un día después.

QUÉ ES «SUPERAR». Una pasada que el tablero publica (el mismo predicado de frontend/index.html, corrido en node por
banco_paridad) con 2 MW o más, de cualquiera de los tres sensores, de día o de noche. Los días son fechas UTC y entre las dos
pasadas tiene que haber 7 días completos sin ninguna.

POR QUÉ NO SE REPITE. Lo ya avisado vive en los propios issues, en una marca invisible con la hora de la pasada y la última vez
que el volcán superó el umbral (`ultimo`). Esa hora sólo avanza: si el record pasa de NRT a Standard y cambia de potencia, se
corre un minuto o desaparece, lo visto sigue visto. Si no se puede leer la lista de issues no se crea nada y la corrida cae:
un aviso atrasado una hora es mejor que uno repetido cada hora. Si falla crear o corregir un issue, los demás volcanes se
atienden igual, la corrida termina en rojo y lo que faltó se reintenta en la siguiente.

UN DATO QUE FALTA NO ES CALMA. Si un volcán no tiene medidas recientes de VIIRS 375 m y de 750 m, o su archivo no se puede
leer, se abre UN issue «sin datos», que se cierra solo al recuperarse, y cada aviso dice de qué volcanes no se sabe. MODIS no
abre issue: con un solo satélite pasa hasta 61 h sin medir en condiciones normales; se dice en el resumen. Los días sin
ninguna medida VIIRS entre dos pasadas tampoco son silencio comprobado: el aviso sale igual y dice cuántos fueron.

Prueba: tests/test_aviso_turno_s237.py. Flujo: .github/workflows/aviso-turno.yml.
Uso: python scripts/aviso_turno.py [--en-seco]
"""
import argparse
import contextlib
import functools
import json
import math
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "scripts"))
import auto_audit_weekly as aa  # noqa: E402
import banco_paridad as bp  # noqa: E402  el predicado del tablero, una sola implementación
import clase_mirova as cm  # noqa: E402

UTC = timezone.utc
UMBRAL_MW = 2.0            # aprobado por Nicolás el 2026-12-25
DIAS_SILENCIO = 7          # días completos sin superar el umbral para que vuelva a ser novedad
VENTANA_DIAS = 60          # historia que se relee en cada corrida
# Lo anterior a esta fecha no se avisa: es actividad que ya estaba cuando se encendió. Después no hay plazo: si el NRT o este
# flujo se detienen semanas, la novedad sale al volver, dicha como dato que llegó tarde.
ENCENDIDO = datetime(2026, 12, 25, tzinfo=UTC)
# Mayor hueco normal entre pasadas medidas de cada VIIRS en los 11 (2026-09-02 al 2026-12-24): 12,6 h; la entrega de NASA
# agrega unas horas. MODIS (sólo Aqua desde el 2026-12-02): 61,2 h.
MAX_H = {"VIIRS375": 24, "VIIRS750": 24, "MODIS": 72}
ESPERA_MIROVA = timedelta(hours=48)
FUTURO = timedelta(hours=1)
VOLCANES = tuple(aa.VOLS)
ETIQUETA, ETIQUETA_CIEGO = "aviso-turno", "aviso-turno-sin-datos"
NOMBRE_SENSOR = {"MODIS": "MODIS", "VIIRS750": "VIIRS 750 m", "VIIRS375": "VIIRS 375 m"}
SATELITE = {"SNPP": "Suomi NPP", "NOAA20": "NOAA-20", "NOAA21": "NOAA-21", "AQUA": "Aqua", "TERRA": "Terra"}
TABLERO = "https://mendozavolcanic.github.io/VRP-chile/index.html?volcano="
PRUEBA = "**Esto es una prueba. No es una alerta oficial y no cambia el nivel de ningún volcán.**"
NO_CALMA = "Sin datos no significa calma: no se sabe qué pasa en esos volcanes."
_MARCA = re.compile(r"<!-- aviso-turno (\{.*?\}) -->")
_TITULO = re.compile(r"aviso al turno: (?P<nombre>.+?), [\d,]+ MW \(.*?(?P<t>\d{4}-\d{2}-\d{2} \d{2}:\d{2}) UTC\)")
FMT = "%Y-%m-%d %H:%M"


def _dt(s):
    if len(s) != 16 or s[10] != " ":
        raise ValueError(f"no es una hora AAAA-MM-DD HH:MM: {s!r}")
    return datetime.fromisoformat(s).replace(tzinfo=UTC)


@functools.lru_cache(maxsize=1)
def _coords():
    return aa._coords_por_volcan()


def _mw(x):
    return f"{x:.1f}".replace(".", ",").removesuffix(",0")


def nombres():
    """{clave: nombre visible} de la lista del tablero."""
    src = (RAIZ / "frontend" / "volcanes.js").read_text(encoding="utf-8")
    d = dict(re.findall(r'name:\s*"(\w+)",\s*display:\s*"([^"]+)"', src))
    return {v: d.get(v, v) for v in VOLCANES}


# ------------------------------------------------------------------ lectura de lo publicado
def _finito(x):
    if isinstance(x, float):
        return math.isfinite(x)
    if isinstance(x, dict):
        return all(_finito(v) for v in x.values())
    if isinstance(x, list):
        return all(_finito(v) for v in x)
    return True


def leer_volcan(ruta, desde, ahora):
    """(records legibles, problemas, última medida por sensor, días con medida VIIRS). Un archivo ilegible no detiene a los demás."""
    ultima, medidos = dict.fromkeys(MAX_H), set()
    try:
        with open(ruta, encoding="utf-8") as f:
            records = json.load(f)["records"]
        if not isinstance(records, list):
            raise TypeError("records no es una lista")
    except (OSError, ValueError, KeyError, TypeError) as e:
        return [], [f"no se pudo leer su archivo ({type(e).__name__})"], ultima, medidos
    buenos, ilegibles = [], 0
    for r in records:
        try:
            t = _dt(r["datetime_utc"])
            b = bp.bucket(r.get("sensor"))
        except (KeyError, ValueError, TypeError, AttributeError):
            # Con el día legible y viejo ya no esconde nada nuevo; sin él, puede ser de hoy.
            dia = str(r.get("datetime_utc") if isinstance(r, dict) else "")[:10]
            viejo = re.fullmatch(r"20\d\d-[01]\d-[0-3]\d", dia) and dia < f"{ahora - timedelta(hours=max(MAX_H.values())):%Y-%m-%d}"
            ilegibles += not viejo
            continue
        if b is None or t < desde or t > ahora + FUTURO:
            continue
        pc, px = r.get("primary_cluster"), r.get("anomaly_pixels") or []
        raro = not (pc is None or isinstance(pc, dict)) or not (isinstance(px, list) and all(isinstance(x, dict) for x in px))
        if raro or not _finito({k: r.get(k) for k in bp.CAMPOS_JS}):
            ilegibles += t >= ahora - timedelta(hours=MAX_H[b])   # uno viejo ya no esconde nada nuevo
            continue
        buenos.append(r)
        if not bp.es_escena_invalida(r):
            ultima[b] = max(ultima[b] or t, t)
            if b != "MODIS":
                medidos.add(t.date())
    problemas = [f"{ilegibles} records recientes ilegibles"] if ilegibles else []
    viirs = ("VIIRS375", "VIIRS750")
    if all(ultima[b] is None for b in viirs):
        problemas.append("sin ninguna medida VIIRS en la ventana")
    else:
        for b in viirs:
            if ultima[b] is None:
                problemas.append(f"sin ninguna medida {NOMBRE_SENSOR[b]}")
            elif ahora - ultima[b] > timedelta(hours=MAX_H[b]):
                problemas.append(f"última medida {NOMBRE_SENSOR[b]} hace {(ahora - ultima[b]).total_seconds() / 3600:.0f} h "
                                 f"({ultima[b]:%Y-%m-%d %H:%M} UTC)")
    return buenos, problemas, ultima, medidos


@contextlib.contextmanager
def _dia_encendido():
    """En toda la ventana el día ya se publica (desde el 2026-09-01): se fija para no releer los 11 archivos en cada corrida."""
    antes = dict(aa._INICIO_DIA_MODIS), dict(aa._INICIO_DIA_VIIRS)
    aa.fijar_inicio_dia_modis(datetime(2026, 9, 1, tzinfo=UTC))
    aa.fijar_inicio_dia_viirs(datetime(2026, 9, 1, tzinfo=UTC))
    try:
        yield
    finally:
        for d, a in zip((aa._INICIO_DIA_MODIS, aa._INICIO_DIA_VIIRS), antes):
            d.clear()
            d.update(a)


def leer(data, ahora, dias=VENTANA_DIAS):
    """({volcán: [pasadas publicadas sobre el umbral, por hora]}, {volcán: problemas}, {volcán: última medida por sensor}, {volcán: días
    con alguna medida VIIRS})."""
    desde = ahora - timedelta(days=dias)
    problemas, ultimas, medidos = {}, {}, {}
    with tempfile.TemporaryDirectory() as tmp:
        for v in VOLCANES:
            buenos, problemas[v], ultimas[v], medidos[v] = leer_volcan(Path(data) / f"{v}.json", desde, ahora)
            (Path(tmp) / f"{v}.json").write_text(json.dumps({"records": buenos}), encoding="utf-8")
        with _dia_encendido():
            recs = bp.cargar_nuestros(_coords(), bp.inner_desde_html(),
                                      (f"{desde:%Y-%m-%d}", f"{ahora + FUTURO:%Y-%m-%d}"), data=tmp)
    sobre = {v: [] for v in VOLCANES}
    for r in recs:
        if r["pub"] and r["disp"] >= UMBRAL_MW:
            sobre[r["vol"]].append({"t": r["dt"], "b": r["b"], "sensor": r["sensor"], "mw": r["disp"]})
    for v in sobre:
        sobre[v].sort(key=lambda p: (p["t"], -p["mw"], p["b"]))
    return sobre, problemas, ultimas, medidos


# ------------------------------------------------------------------ la regla
def novedades(pasadas, ultimo=None):
    """(pasadas que son novedad, última hora sobre el umbral). `ultimo` es lo ya visto: lo anterior a esa hora no cuenta."""
    out = []
    for p in pasadas:
        if ultimo is not None and p["t"] <= ultimo:
            continue
        if ultimo is None or (p["t"].date() - ultimo.date()).days > DIAS_SILENCIO:
            out.append({**p, "dias": None if ultimo is None else (p["t"].date() - ultimo.date()).days - 1})
        ultimo = p["t"]
    return out, ultimo


# ------------------------------------------------------------------ MIROVA en la misma pasada
def dice_mirova(volcan, b, t, filas, ahora, previo=None):
    """`previo`: lo que ya decía el issue. Una corrida sin tabla, o sin esa fila (la referencia se lee sólo VENTANA_DIAS atrás), no
    puede borrar lo que MIROVA ya había dicho."""
    if filas is None:
        return previo or "no se pudo consultar su tabla al avisar."
    cerca = [f for f in filas if f["volcano"] == volcan and f["sensor_bucket"] == b
             and abs((cm._instante(f["fecha_utc"]).replace(tzinfo=UTC) - t).total_seconds()) <= cm.VENTANA_S]
    if not cerca and previo and not previo.startswith(("pendiente", "no se pudo", "no tiene")):
        return previo
    if not cerca:
        if ahora - t < ESPERA_MIROVA:
            return "pendiente, esa pasada todavía no está en su tabla."
        return f"no tiene esa pasada en su tabla {ESPERA_MIROVA.total_seconds() / 3600:.0f} h después; no la confirma ni la descarta."
    p = cm.resumir_pasadas(cerca, canal="union", regla_minimas="original")[0]
    if p.estado == "alerta":
        return f"también la publicó, con {_mw(p.vrp_mw or 0.0)} MW."
    if p.estado == "fp":
        return "vio calor en esa pasada, pero lejos del cráter."
    if p.estado == "sin_geometria":
        return "muestra potencia en su imagen, sin distancia al cráter; no alcanza para confirmarla."
    if p.estado == "rutina":
        return "miró esa pasada y no publicó anomalía."
    return "tiene esa pasada, con un registro que no se reconoce."


# ------------------------------------------------------------------ texto del issue
def _marca(m):
    return f"<!-- aviso-turno {json.dumps(m, ensure_ascii=False)} -->"


def titulo(m, nom):
    return (f"PRUEBA, aviso al turno: {nom[m['volcan']]}, {_mw(m['mw'])} MW "
            f"({NOMBRE_SENSOR[m['b']]}, {m['t']} UTC)")


def cuerpo(m, nom):
    t, visto = _dt(m["t"]), _dt(m["visto"])
    plat = next((n for k, n in SATELITE.items() if k in (m["sensor"] or "")), m["sensor"])
    de_dia = aa._solar_elevation(*_coords()[m["volcan"]], t) > 0
    luz = "de día: el Sol reflejado en nieve, nube o roca puede parecer calor" if de_dia else "de noche"
    tramo = m["dias"] if m["dias"] is not None else VENTANA_DIAS
    antes = f"Es la primera pasada de {_mw(UMBRAL_MW)} MW o más que vemos en {tramo} días."
    if m["sin_medir"]:
        antes += (f" En {m['sin_medir']} de esos días no hubo ninguna medida VIIRS: pudo superarlo sin que se viera, y no es "
                  "seguro que la actividad sea nueva.")
    atraso = (visto - t).days
    lineas = [PRUEBA, "", f"- **Volcán:** {nom[m['volcan']]}",
              f"- **Hora de la pasada:** {m['t']} UTC ({t.astimezone(ZoneInfo('America/Santiago')):%H:%M} en Chile), {luz}",
              f"- **Sensor:** {NOMBRE_SENSOR[m['b']]}, satélite {plat}", f"- **Potencia al avisar:** {_mw(m['mw'])} MW",
              f"- **MIROVA:** {m['mirova']}", "", antes]
    if atraso >= 1:
        lineas.append(f"**El dato llegó tarde:** la pasada fue hace {atraso} {'día' if atraso == 1 else 'días'} cuando se avisó.")
    if m["ciegos"]:
        lineas += ["", f"**Sin datos al día al avisar:** {', '.join(nom.get(v, v) for v in m['ciegos'])}. {NO_CALMA}"]
    lineas += ["", f"No habrá otro correo de este volcán mientras siga activo: vuelve a avisar tras {DIAS_SILENCIO} días completos bajo "
               f"{_mw(UMBRAL_MW)} MW. El valor puede cambiar cuando NASA entrega el dato definitivo.",
               "", f"[Ver el volcán en el tablero]({TABLERO}{m['volcan']})", "", _marca(m)]
    return "\n".join(lineas)


def leer_marca(issue, nom):
    """La marca del issue; si alguien la borró al editarlo, lo que diga el título (sin ella no se reescribe el cuerpo)."""
    for texto in _MARCA.findall(issue.get("body") or ""):
        try:
            m = json.loads(texto)
            _dt(m["t"]), _dt(m["ultimo"]), _dt(m["visto"])
            if m["volcan"] in VOLCANES and m["b"] in NOMBRE_SENSOR and isinstance(m["mw"], (int, float)) and "dias" in m \
                    and isinstance(m["ciegos"], list) and "sensor" in m \
                    and isinstance(m["sin_medir"], int) and isinstance(m["mirova"], str):
                return m, True
        except (ValueError, KeyError, TypeError):
            pass
    x = _TITULO.search(issue.get("title") or "")
    vol = next((v for v, n in nom.items() if x and n == x["nombre"]), None)
    return ({"volcan": vol, "t": x["t"], "ultimo": x["t"]}, False) if vol else (None, False)


# ------------------------------------------------------------------ una corrida
def correr(gh, ahora, data=None, filas=None, en_seco=False, encendido=ENCENDIDO):
    data = bp.DATA if data is None else data
    nom = nombres()
    previos = {}
    for i in gh.listar(ETIQUETA):          # si falla, cae aquí: sin saber qué se avisó no se crea nada
        m, entera = leer_marca(i, nom)
        if m is None:
            print(f"::warning::el issue #{i['number']} tiene la etiqueta {ETIQUETA} y no se entiende de qué volcán es")
            continue
        previos.setdefault(m["volcan"], []).append((i, m, entera))
    sobre, problemas, ultimas, medidos = leer(data, ahora)
    ciegos = [v for v in VOLCANES if problemas[v]]
    avisados, sin_avisar, fallas, editar = [], [], [], []
    for v in VOLCANES:
        visto = max((_dt(m["ultimo"]) for _, m, _ in previos.get(v, [])), default=None)
        nuevas, ultimo = novedades(sobre[v], visto)
        # Lo que pasó antes de la ventana no se leyó. Si nada visto antes lo cubre, la primera pasada de los primeros días de la
        # ventana puede ser la continuación de una actividad de meses: no se puede decir que sea nueva.
        inicio = ahora - timedelta(days=VENTANA_DIAS)
        if visto is None or visto < inicio:
            nuevas = [p for p in nuevas if (p["t"].date() - inicio.date()).days > DIAS_SILENCIO]
        for p in nuevas:
            texto = f"{nom[v]} {_mw(p['mw'])} MW {NOMBRE_SENSOR[p['b']]} {p['t']:%Y-%m-%d %H:%M} UTC"
            if visto is None and p["t"] < encendido:
                sin_avisar.append(texto)
                continue
            tramo = [p["t"].date() - timedelta(days=k + 1) for k in range(VENTANA_DIAS if p["dias"] is None else p["dias"])]
            tramo = [d for d in tramo if d > (ahora - timedelta(days=VENTANA_DIAS)).date()]   # lo de antes no se leyó
            # `ultimo` nace en la propia pasada, no en la última de la ventana: si falla crear una segunda novedad del mismo
            # volcán, la corrida siguiente todavía la ve como nueva.
            m = {"volcan": v, "t": p["t"].strftime(FMT), "b": p["b"], "sensor": p["sensor"], "mw": round(p["mw"], 3),
                 "dias": p["dias"], "sin_medir": sum(d not in medidos[v] for d in tramo), "ultimo": p["t"].strftime(FMT),
                 "visto": ahora.strftime(FMT), "ciegos": [c for c in ciegos if c != v],
                 "mirova": dice_mirova(v, p["b"], p["t"], filas, ahora)}
            if not en_seco:
                try:
                    gh.crear(titulo(m, nom), cuerpo(m, nom), ETIQUETA)
                except Exception as e:  # noqa: BLE001  un volcán no puede dejar sin aviso a los demás
                    fallas.append(f"no se pudo crear el aviso de {texto}: {type(e).__name__}: {str(e)[:200]}")
                    break            # las novedades siguientes de este volcán esperan, en orden, a la próxima corrida
            avisados.append(texto)
        # Lo avisado antes: avanza `ultimo` y pone al día lo que dice MIROVA. Editar un issue no manda correo.
        # Con una novedad recién creada (o fallida) el estado lo lleva ella: el issue anterior no avanza.
        enteros = [(i, m) for i, m, entera in previos.get(v, []) if entera]
        if enteros and not en_seco:
            i, m = max(enteros, key=lambda x: x[1]["t"])
            nuevo = {**m, "mirova": dice_mirova(v, m["b"], _dt(m["t"]), filas, ahora, m["mirova"])}
            if not nuevas:
                nuevo["ultimo"] = max(_dt(m["ultimo"]), ultimo or _dt(m["ultimo"])).strftime(FMT)
            texto = cuerpo(nuevo, nom)
            if texto != (i["body"] or "").replace("\r\n", "\n"):
                editar.append((i["number"], texto))
    # Los avisos nuevos y el «sin datos» van antes que las correcciones, y cada paso falla por separado.
    if not en_seco:
        pasos = [("poner al día el issue «sin datos»", lambda: _issue_sin_datos(gh, ciegos, problemas, nom))]
        pasos += [(f"corregir el issue #{n}", functools.partial(gh.editar, n, t)) for n, t in editar]
        for que, paso in pasos:
            try:
                paso()
            except Exception as e:  # noqa: BLE001
                fallas.append(f"no se pudo {que}: {type(e).__name__}: {str(e)[:200]}")
    lineas = [f"Aviso al turno (prueba), {ahora:%Y-%m-%d %H:%M} UTC: {len(avisados)} novedades desde {_mw(UMBRAL_MW)} MW.",
              f"{len(VOLCANES) - len(ciegos)} de {len(VOLCANES)} volcanes con datos al día."]
    lineas += [f"- NOVEDAD: {a}" for a in avisados]
    lineas += [f"- FALLA, se reintenta en la próxima corrida: {f}" for f in fallas]
    lineas += [f"- Actividad anterior al encendido, no se avisa: {a}" for a in sin_avisar]
    lineas += [f"- {nom[v]}: sin datos al día ({'; '.join(problemas[v])})." for v in ciegos]
    if ciegos:
        lineas.append(NO_CALMA)
    viejos = [nom[v] for v in VOLCANES if ultimas[v]["MODIS"] is None or ahora - ultimas[v]["MODIS"] > timedelta(hours=MAX_H["MODIS"])]
    if viejos:
        lineas.append(f"- MODIS sin medidas en {MAX_H['MODIS']} h: {', '.join(viejos)}.")
    if filas is None:
        lineas.append("- No se pudo consultar la tabla de MIROVA en esta corrida.")
    return {"codigo": int(bool(fallas)), "avisados": avisados, "sin_avisar": sin_avisar, "ciegos": ciegos, "resumen": "\n".join(lineas)}


def _issue_sin_datos(gh, ciegos, problemas, nom):
    abiertos = [i for i in gh.listar(ETIQUETA_CIEGO) if i["state"].upper() == "OPEN"]
    if not ciegos:
        for i in abiertos:
            gh.cerrar(i["number"], "Los 11 volcanes vuelven a tener datos al día. Se cierra solo.")
        return
    # Sin horas que cambien en cada corrida: el cuerpo se reescribe sólo si cambia qué volcán o qué le falta.
    detalle = [f"- **{nom[v]}:** {'; '.join(re.sub(r' hace [0-9]+ h', '', p) for p in problemas[v])}" for v in ciegos]
    texto = "\n".join([PRUEBA, "", f"El aviso al turno no puede mirar {len(ciegos)} de {len(VOLCANES)} volcanes. {NO_CALMA}", "", *detalle, "",
                       "Se cierra solo cuando vuelvan los datos."])
    if not abiertos:
        gh.crear("PRUEBA, aviso al turno: volcanes sin datos al día", texto, ETIQUETA_CIEGO)
        return
    antes = (abiertos[0]["body"] or "").replace("\r\n", "\n")
    if texto == antes:
        return
    nuevos = [nom[v] for v in ciegos if f"**{nom[v]}:**" not in antes]
    gh.editar(abiertos[0]["number"], texto)      # primero: si falla, el comentario se repetiría en cada corrida
    if nuevos:                     # editar no manda correo: un volcán más sin datos se dice con un comentario
        gh.comentar(abiertos[0]["number"], f"También sin datos al día: {', '.join(nuevos)}. {NO_CALMA}")


# ------------------------------------------------------------------ GitHub y línea de comandos
class GitHub:
    """`gh` con el token del flujo. Lista por la API REST: `gh issue list --label` pasa por la búsqueda de GitHub, que se indexa
    con atraso, y un aviso recién creado podría no aparecer y repetirse (verificador de #1443, H1)."""

    @staticmethod
    def _gh(*args, entrada=None):
        r = subprocess.run(["gh", *args], input=entrada, capture_output=True, text=True, encoding="utf-8", timeout=120)
        if r.returncode:
            raise RuntimeError(f"gh {' '.join(args[:2])}: {r.stderr.strip()[-300:]}")
        return r.stdout

    def listar(self, etiqueta):
        o = self._gh("api", "--paginate", f"repos/{{owner}}/{{repo}}/issues?labels={etiqueta}&state=all&per_page=100",
                     "--jq", ".[] | select(.pull_request | not) | {number, title, body, state} | tojson")
        return [json.loads(ln) for ln in o.splitlines() if ln.strip()]

    def crear(self, titulo_, cuerpo_, etiqueta):
        self._gh("issue", "create", "--title", titulo_, "--label", etiqueta, "--body-file", "-", entrada=cuerpo_)

    def editar(self, n, cuerpo_):
        self._gh("issue", "edit", str(n), "--body-file", "-", entrada=cuerpo_)

    def comentar(self, n, texto):
        self._gh("issue", "comment", str(n), "--body-file", "-", entrada=texto)

    def cerrar(self, n, comentario):
        self._gh("issue", "close", str(n), "--comment", comentario)


def filas_mirova(ahora):
    """Filas de la referencia de los últimos 60 días, o None si no se puede leer o no trae ninguna de las últimas 48 h."""
    try:
        from referencia_mirova_unificada import cargar_referencia_unificada
        desde = f"{ahora - timedelta(days=VENTANA_DIAS):%Y-%m-%d}"
        filas = [f for f in cargar_referencia_unificada() if f["fecha_utc"][:10] >= desde]
    except (OSError, ValueError, KeyError) as e:
        print(f"::warning::no se pudo leer la referencia de MIROVA: {type(e).__name__}: {e}")
        return None
    return filas if any(f["fecha_utc"][:16] >= (ahora - ESPERA_MIROVA).strftime(FMT) for f in filas) else None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--en-seco", action="store_true", help="calcula y muestra; no crea ni edita issues")
    a = ap.parse_args(argv)
    ahora = datetime.now(UTC)
    r = correr(GitHub(), ahora, filas=filas_mirova(ahora), en_seco=a.en_seco)
    print(r["resumen"])
    return r["codigo"]


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
