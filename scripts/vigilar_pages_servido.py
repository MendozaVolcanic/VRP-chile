# -*- coding: utf-8 -*-
"""Compara lo que sirve GitHub Pages con el artefacto que se acaba de desplegar (S223).

POR QUÉ. El 2026-12-13 el despliegue 49152348836 de `pages-deploy.yml` terminó en verde y el sitio sirvió con HTTP
200 y 0 bytes seis archivos .js (periodo.js, cumbre.js, crater_no_medido.js, descargas.js, grilla_preliminares.js y
cese_plataformas.js, ETag «6b1ef0b3-0»). El tablero quedó en «Cargando datos» y nada avisó. El artefacto de esa
corrida no traía ningún archivo vacío (periodo.js con 6608 bytes): la falla fue al servir. El redespliegue
49154364863 no la arregló, sólo cambió qué archivos salían vacíos (index.html, mosaico.html, cobertura.js, JSON del
tablero), y el mismo archivo con el mismo ETag llegó completo a las 19:31 y vacío a las 19:38 UTC: el origen de Pages
fue inconsistente. Un despliegue verde no prueba que el sitio sirva bien.

QUÉ SE MIRA.
- Cada .js, .html y .css de primer nivel del artefacto (y de experimental/, S245): se baja entero y tiene que ser idéntico (SHA-256).
- Cada .json de las carpetas que lee el tablero (data/mirova_equivalent, data/mirova, data/alerts, data/cobertura, data/serie,
  data/archivo), la serie de cada área del laboratorio NHI (data/laboratorio_nhi) y los JSON sueltos que lee
  (data/marcas_preliminares.json; S238, V16-A3-702: también latest.json y comparacion_via_k.json de
  data/audit_continuous, los únicos de esa carpeta que pide una página): se pide sólo la cabecera (HEAD) y no puede
  llegar con error ni con largo 0. No se baja entero porque algunos pesan más de 15 MB y se revisan cientos por pasada.
  S231 (R16FAD-108): data/archivo (archivo.html, #1381) y data/marcas_preliminares.json (marcas de los preliminares en
  index.html, #1380) se agregaron al sitio sin entrar a esta lista; servidos vacíos, la revisión quedaba en verde sin
  pedirlos. Prueba: tests/test_vigilar_pages_nuevos_json_r16_s231.py.
  S231 (ronda 17 de Codex, C-06): además el largo SIN COMPRIMIR tiene que ser el del artefacto. Antes bastaba que no
  fuera 0, y un JSON cortado, una versión vieja de otro tamaño o una página de error servida con 200 pasaban. Como
  con gzip el `Content-Length` es el comprimido (Fui.json: 365 contra 4255 sin comprimir, medido en el sitio), si la
  respuesta viene comprimida se pide una segunda cabecera con `Accept-Encoding: identity`. No atrapa un contenido
  distinto del mismo largo, ni una variante gzip cortada pero no vacía si la sin comprimir está bien (el largo se
  compara en la variante `identity`, que el navegador no pide). Prueba: tests/test_vigilar_pages_largo_r17_s231.py.
  POR QUÉ SE SALTA UN ARCHIVO MÁS NUEVO: los JSON del tablero cambian con cada commit del NRT y hay despliegues cada
  pocos minutos; en 21 de 62 revisiones verdes llegó otro despliegue mientras corrían (verificador de #1406). Su JSON
  tiene otro largo con todo derecho. Si el `Last-Modified` servido es posterior al fin del job `deploy` revisado
  (`--desplegado-hasta`) más `HOLGURA_POSTERIOR_S`, el archivo ya es de un despliegue posterior: no se compara su largo
  (sí que no llegue vacío), se cuenta en `json_posteriores` y lo revisa la revisión de ese despliegue. Pages pone
  `Last-Modified` al desplegar (medido en 64 cabeceras: 10:19:35 a 10:20:03 con el job `deploy` terminado a las
  10:20:09 del 2026-12-22; el tar del artefacto traía 10:18:49). La holgura de 60 s cubre una réplica que sincronice
  tarde; un despliegue siguiente no puede quedar dentro porque antes construye unos 2 minutos.
- S245 (R19-B-09, aprobado por Nicolás el 2026-12-27): el laboratorio, experimental/ entero (páginas y guiones por contenido, sus
  JSON por largo) y lo que lee de data/: la serie de cada área del NHI y del térmico, y la serie y el estado de la ficha
  nocturna. POR QUÉ: si el sitio sirve vacío noche.js, la ficha queda en «Cargando la ficha.» y quien la abre no sabe si el
  volcán estuvo quieto o si la página se rompió; antes nadie recibía aviso. Fuera: los recortes PNG (más de 10.000, uno por
  toma; el que falta se ve en su cuadro) y data/experimental_v2 (serie detenida). Prueba:
  tests/test_vigilar_pages_laboratorio_s245.py.
- S238 (V16-C-701, aprobado por Nicolás el 2026-12-25): lo que el despliegue TENÍA que armar y no está en el artefacto
  (las marcas, el índice del archivo, y el archivo, la serie y el reciente de cada volcán). POR QUÉ: esos pasos avisan y
  siguen, para no dejar al sitio sin publicar; como la lista de arriba sale del artefacto, lo que no se armó no se
  revisaba y el volcán o las marcas desaparecían en verde. Los volcanes salen de volcanes.js, lo que el tablero muestra;
  si no se pueden leer también es problema. Prueba: tests/test_sitio_faltantes_acta16_s238.py.
Se pide con `Accept-Encoding: gzip`, como un navegador (Pages varía por esa cabecera), y se compara lo descomprimido.

POR QUÉ SIN PARÁMETRO ANTI CACHÉ Y CON ESPERA. El CDN de Pages ignora el query string en su clave de caché (un
`?a=<azar>` da HIT con Age de varios minutos) y guarda cada archivo 10 minutos (`Cache-Control: max-age=600`). Así
que no hay forma de pedirle al origen: tras un despliegue, durante 600 s el CDN puede servir legítimamente la versión
anterior. La primera pasada espera `--espera-inicial-s` (660 s por omisión); antes de eso una diferencia no prueba
nada.

PASADAS. Cada pasada revisa todo de nuevo y el veredicto es «ok» sólo con dos pasadas seguidas sin ningún problema.
La falla del 2026-12-13 fue intermitente (otro juego de archivos vacíos en cada pedido): con «cada archivo salió bien
alguna vez» habría pasado por verde. Si se acaban las pasadas sin dos limpias seguidas, es problema todo lo que falló
en las últimas tres. LÍMITE: como la caché dura 600 s y las pasadas van cada 120 s, no son muestras independientes
del origen: miden lo que el CDN entrega en ese momento desde el nodo que atiende al runner (lo que ve un usuario de
esa zona) más las entradas que se renuevan durante la revisión. Un vacío que aparezca sólo en otro nodo, o después de
la revisión, no se ve; lo verá la revisión del despliegue siguiente si sigue ahí.

SIN DATO NO ES VERDE. Si el artefacto no trae index.html o ningún .js de primer nivel, no se baja nada y se sale con
código 2: un control que no miró nada no puede decir que todo está bien.

Salida: 0 todo bien, 1 algún archivo mal, 2 sin dato. Escribe el resultado en JSON (--json-out) para que el workflow
arme el issue. Sólo biblioteca estándar.
"""
import argparse
import email.utils
import gzip
import hashlib
import json
import re
import sys
import tarfile
import time
import urllib.error
import urllib.request
import zlib

EXTENSIONES = (".js", ".html", ".css")
HOLGURA_POSTERIOR_S = 60
CARPETAS_JSON = ("data/mirova_equivalent", "data/mirova", "data/alerts", "data/cobertura", "data/serie", "data/archivo")
# S247: los lee el programa que llena la base de OVDAS; si faltan, la base se queda sin pasadas nuevas y nadie lo nota.
OVDAS = tuple("data/ovdas/" + n for n in ("estado.json", "vrp_reciente.csv", "vrp_historia.csv", "preliminares_reciente.csv", "preliminares_historia.csv"))
JSON_SUELTOS = ("data/marcas_preliminares.json", "data/audit_continuous/latest.json",
                "data/audit_continuous/comparacion_via_k.json", "data/laboratorio_nhi/indice.json") + OVDAS
SERIE_LABORATORIO = re.compile(r"data/laboratorio_\w+/[^/]+/(serie|estado)\.json|experimental/.+\.(json|geojson)")
FALTA = "no está en el artefacto: el despliegue no lo armó (ver los avisos de su paso «Prepare Pages artifact»)"
AGENTE = "vrp-chile-vigilancia-pages"


def huella(datos, tipo="completo"):
    """Tamaño y SHA-256 de un contenido; `tipo` dice cómo se revisa (completo: idéntico; no_vacio: largo distinto de 0
    e igual al del artefacto, sin comprimir)."""
    return {"bytes": len(datos), "sha256": hashlib.sha256(datos).hexdigest(), "tipo": tipo}


def _tipo(nombre, carpetas_json):
    if ("/" not in nombre or nombre.startswith("experimental/")) and nombre.endswith(EXTENSIONES):
        return "completo"
    if nombre in JSON_SUELTOS or SERIE_LABORATORIO.fullmatch(nombre):
        return "no_vacio"
    carpeta, _, archivo = nombre.rpartition("/")
    if carpeta in carpetas_json and archivo.endswith(".json"):
        return "no_vacio"
    return None


def manifiesto_desde_tar(ruta_tar, carpetas_json=CARPETAS_JSON):
    """Archivos a revisar del artifact.tar de upload-pages-artifact, con su huella y su tipo de revisión."""
    manifiesto = {}
    with tarfile.open(ruta_tar, "r") as t:
        for miembro in t.getmembers():
            if not miembro.isfile():
                continue
            nombre = miembro.name[2:] if miembro.name.startswith("./") else miembro.name
            tipo = _tipo(nombre, carpetas_json)
            if tipo == "completo":
                manifiesto[nombre] = huella(t.extractfile(miembro).read(), tipo)
            elif tipo:
                # Sólo el largo: no hace falta leer (ni hashear) JSON de 15 MB que se revisan por cabecera.
                manifiesto[nombre] = {"bytes": miembro.size, "sha256": None, "tipo": tipo}
    return manifiesto


def volcanes_del_tablero(texto):
    """{volcán: tiene MIROVA} de volcanes.js, como arma VOLCANOES; {} si no se entiende."""
    texto = re.sub(r"(?m)(?<!:)//.*$", "", texto)
    fuera = re.search(r"VOLCANOES_ALL\.filter\(v => !\[([^\]]*)\]\.includes\(v\.name\)\)", texto)
    if not fuera:
        return {}
    fuera = set(re.findall(r'"(\w+)"', fuera.group(1)))
    entradas = list(re.finditer(r'\{\s*name:\s*"(\w+)"[^{}]*\}', texto))
    if len(entradas) != len(re.findall(r"\bname:", texto)):   # una entrada escrita de otra forma se perdería sin aviso
        return {}
    return {m.group(1): bool(re.search(r"\bhasMirova:\s*true\b", m.group(0))) for m in entradas if m.group(1) not in fuera}


def exigidos(volcanes):
    """Lo que pages-deploy.yml arma y una página lee: tiene que estar en el artefacto."""
    return (["data/marcas_preliminares.json", "data/archivo/indice.json"] + list(OVDAS) +
            ["data/%s/%s.json" % (c, v) for v in volcanes for c in ("archivo", "serie")] +
            ["data/mirova_equivalent/%s_recent.json" % v for v, mirova in volcanes.items() if mirova])


def faltantes(ruta_tar, manifiesto):
    """[{archivo, detalle}] de lo exigido que no viene en el artefacto."""
    texto, sin_leer = "", []
    if "data/ovdas/estado.json" in manifiesto:   # S247: los CSV salen igual si un volcán no se pudo leer, y sin esto nadie lo nota
        with tarfile.open(ruta_tar, "r") as t:
            for miembro in t:
                if miembro.isfile() and miembro.name in ("data/ovdas/estado.json", "./data/ovdas/estado.json"):
                    try:
                        sin_leer = json.loads(t.extractfile(miembro).read()).get("sin_dato") or []
                    except (ValueError, AttributeError):
                        sin_leer = ["estado.json ilegible"]
                    break
    if "volcanes.js" in manifiesto:
        with tarfile.open(ruta_tar, "r") as t:
            for miembro in t:
                if miembro.isfile() and miembro.name in ("volcanes.js", "./volcanes.js"):
                    texto = t.extractfile(miembro).read().decode("utf-8", "replace")
                    break
    volcanes = volcanes_del_tablero(texto)
    out = [{"archivo": n, "detalle": FALTA} for n in exigidos(volcanes) if n not in manifiesto]
    if sin_leer:
        out.append({"archivo": "data/ovdas/estado.json", "detalle": "la base de OVDAS queda sin: " + ", ".join(map(str, sin_leer))})
    if not any(volcanes.values()) or all(volcanes.values()):
        out.append({"archivo": "volcanes.js", "detalle": "no se pudo leer la lista de volcanes del tablero: no se sabe qué archivos exigir"})
    return out


def direccion(base, nombre):
    """URL del archivo, sin parámetros (el CDN los ignora en su caché)."""
    return base.rstrip("/") + "/" + nombre


def decodificar(cuerpo, codificacion):
    """Descomprime como lo haría el navegador."""
    if codificacion and codificacion.lower() == "gzip":
        return gzip.decompress(cuerpo)
    if codificacion and codificacion.lower() == "deflate":
        return zlib.decompress(cuerpo)
    return cuerpo


def _epoch(texto):
    """Fecha HTTP o ISO 8601 a segundos; None si no se entiende."""
    if not texto:
        return None
    try:
        return email.utils.parsedate_to_datetime(texto).timestamp()
    except (TypeError, ValueError, IndexError):
        pass
    try:
        from datetime import datetime
        return datetime.fromisoformat(texto.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def es_posterior(respuesta, desplegado_hasta):
    """El archivo servido es de un despliegue posterior al revisado (S231, verificadores de #1406)."""
    return (desplegado_hasta is not None and respuesta.get("modificado") is not None and
            respuesta["modificado"] > desplegado_hasta + HOLGURA_POSTERIOR_S)


def revisar(esperado, respuesta, desplegado_hasta=None):
    """Devuelve None si la respuesta sirve, o el texto del problema.

    `respuesta` trae "status" y "error", más "cuerpo" (bytes, ya descomprimido) o "largo" (int, para no_vacio: lo que
    recibe el navegador), "largo_real" (int, el largo sin comprimir; S231, C-06) y "modificado" (Last-Modified en
    segundos). `desplegado_hasta`: fin del job deploy revisado, en segundos; un archivo servido modificado después es
    de un despliegue posterior y no se le compara el largo.
    """
    if respuesta.get("error"):
        return "sin respuesta: %s" % respuesta["error"]
    if respuesta.get("status") != 200:
        return "HTTP %s" % respuesta.get("status")
    cuerpo = respuesta.get("cuerpo")
    largo = len(cuerpo) if cuerpo is not None else respuesta.get("largo")
    if not largo and esperado["bytes"] == 0:
        return None
    if not largo:
        return "HTTP 200 con 0 bytes (el artefacto trae %d)" % esperado["bytes"]
    if esperado["tipo"] == "completo" and hashlib.sha256(cuerpo).hexdigest() != esperado["sha256"]:
        return "contenido distinto al artefacto: %d bytes servidos, %d en el artefacto" % (len(cuerpo), esperado["bytes"])
    if esperado["tipo"] == "no_vacio":
        real = len(cuerpo) if cuerpo is not None else respuesta.get("largo_real")
        posterior = es_posterior(respuesta, desplegado_hasta)
        if real is not None and real != esperado["bytes"] and not posterior:
            return "largo distinto al artefacto: %d bytes servidos sin comprimir, %d en el artefacto" % (
                real, esperado["bytes"])
    return None


def vigilar(manifiesto, bajar, intentos, espera_s, espera_inicial_s=0.0, dormir=time.sleep, log=print,
            pasadas_limpias=2, desplegado_hasta=None, faltan=()):
    """Revisa todo el manifiesto en pasadas y decide ok, mal o sin_dato.

    `bajar(nombre, tipo, intento)` devuelve la respuesta (ver `revisar`); se inyecta para probar sin red.
    `faltan` (ver `faltantes`): con algo exigido ausente el veredicto es «mal» aunque todo lo demás se sirva bien.
    """
    def ausentes(n):
        return [dict(f, pasadas_mal=n) for f in faltan]
    if "index.html" not in manifiesto or not any("/" not in n and n.endswith(".js") for n in manifiesto):
        return {"estado": "sin_dato", "problemas": [], "intentos": 0, "revisados": len(manifiesto),
                "motivo": "el artefacto no trae index.html o ningún .js de primer nivel"}
    if espera_inicial_s:
        log("espero %.0f s a que venza la caché del CDN" % espera_inicial_s)
        dormir(espera_inicial_s)
    nombres = sorted(manifiesto)
    malas_por_pasada = []
    ultimo = {}
    seguidas = 0
    hechos = 0
    posteriores = 0
    for intento in range(intentos):
        hechos = intento + 1
        malas = set()
        posteriores = 0
        for nombre in nombres:
            respuesta = bajar(nombre, manifiesto[nombre]["tipo"], intento)
            if manifiesto[nombre]["tipo"] == "no_vacio" and es_posterior(respuesta, desplegado_hasta):
                posteriores += 1
            problema = revisar(manifiesto[nombre], respuesta, desplegado_hasta)
            if problema:
                ultimo[nombre] = problema
                malas.add(nombre)
        malas_por_pasada.append(malas)
        seguidas = seguidas + 1 if not malas else 0
        log("pasada %d de %d: %d de %d archivos mal; %d JSON ya de un despliegue posterior (largo sin comparar)" % (
            hechos, intentos, len(malas), len(nombres), posteriores))
        if seguidas >= pasadas_limpias:
            return {"estado": "mal" if faltan else "ok", "problemas": ausentes(hechos), "intentos": hechos, "revisados": len(nombres),
                    "json_posteriores": posteriores}
        if intento < intentos - 1:
            dormir(espera_s)
    recientes = set().union(*malas_por_pasada[-3:])
    problemas = ausentes(hechos) + [
        {"archivo": n, "detalle": ultimo[n], "pasadas_mal": sum(n in s for s in malas_por_pasada)} for n in nombres if n in recientes]
    return {"estado": "mal", "problemas": problemas, "intentos": hechos, "revisados": len(nombres),
            "json_posteriores": posteriores}


def codigo_salida(resultado):
    return {"ok": 0, "mal": 1}.get(resultado["estado"], 2)


def bajar_de_la_red(base, timeout_s=60):
    """Descarga real con urllib, pidiendo gzip como un navegador. no_vacio: HEAD y Content-Length (GET si falta)."""
    def pedir(url, metodo, codificacion="gzip"):
        req = urllib.request.Request(url, method=metodo,
                                     headers={"User-Agent": AGENTE, "Accept-Encoding": codificacion})
        return urllib.request.urlopen(req, timeout=timeout_s)

    def bajar(nombre, tipo, intento):
        url = direccion(base, nombre)
        try:
            if tipo == "no_vacio":
                with pedir(url, "HEAD") as r:
                    largo = r.headers.get("Content-Length")
                    comprimido = (r.headers.get("Content-Encoding") or "identity").lower() != "identity"
                    status = r.status
                    modificado = _epoch(r.headers.get("Last-Modified"))
                if largo is not None and not comprimido:
                    return {"status": status, "largo": int(largo), "largo_real": int(largo), "modificado": modificado,
                            "error": None}
                if largo is not None and status == 200 and int(largo) > 0:
                    # S231 (C-06): el largo comprimido no se compara con el artefacto; se pide el sin comprimir.
                    with pedir(url, "HEAD", "identity") as r2:
                        real = r2.headers.get("Content-Length")
                        enc2 = (r2.headers.get("Content-Encoding") or "identity").lower()
                        # La fecha de la misma variante cuyo largo se compara (verificador de #1406, H3).
                        modificado = _epoch(r2.headers.get("Last-Modified")) or modificado
                    if real is not None and enc2 == "identity":
                        return {"status": status, "largo": int(largo), "largo_real": int(real),
                                "modificado": modificado, "error": None}
                elif largo is not None:
                    return {"status": status, "largo": int(largo), "largo_real": None, "error": None}
            with pedir(url, "GET") as r:
                cuerpo = decodificar(r.read(), r.headers.get("Content-Encoding"))
                return {"status": r.status, "cuerpo": cuerpo, "modificado": _epoch(r.headers.get("Last-Modified")),
                        "error": None}
        except urllib.error.HTTPError as e:
            return {"status": e.code, "largo": 0, "error": None}
        except Exception as e:  # noqa: BLE001 (red caída, timeout, gzip roto: todo es «sin respuesta»)
            return {"status": None, "error": "%s: %s" % (type(e).__name__, e)}
    return bajar


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--tar", required=True, help="artifact.tar del despliegue (artefacto github-pages)")
    p.add_argument("--base-url", required=True, help="raíz del sitio, p. ej. https://usuario.github.io/repo/")
    p.add_argument("--espera-inicial-s", type=float, default=660.0, help="más que el max-age=600 del CDN")
    p.add_argument("--intentos", type=int, default=4)
    p.add_argument("--espera-s", type=float, default=120.0)
    p.add_argument("--json-out", default=None)
    p.add_argument("--desplegado-hasta", default=None,
                   help="fin del job deploy revisado (ISO 8601); un JSON servido modificado después no se compara")
    a = p.parse_args(argv)

    try:
        manifiesto = manifiesto_desde_tar(a.tar)
        faltan = faltantes(a.tar, manifiesto)
    except (OSError, tarfile.TarError) as e:
        manifiesto, faltan = {}, []
        print("no pude leer el artefacto: %s" % e, flush=True)
    completos = sum(v["tipo"] == "completo" for v in manifiesto.values())
    print("a revisar: %d de primer nivel y del laboratorio (contenido) y %d JSON (largo)" % (
        completos, len(manifiesto) - completos), flush=True)
    hasta = _epoch(a.desplegado_hasta)
    print("fin del despliegue revisado: %s" % (a.desplegado_hasta or "sin dato (se compara el largo de todo)"), flush=True)
    resultado = vigilar(manifiesto, bajar_de_la_red(a.base_url), a.intentos, a.espera_s, a.espera_inicial_s,
                        log=lambda s: print(s, flush=True), desplegado_hasta=hasta, faltan=faltan)
    for prob in resultado["problemas"]:
        print("MAL %s: %s (mal en %d de %d pasadas)" % (prob["archivo"], prob["detalle"], prob["pasadas_mal"],
                                                        resultado["intentos"]), flush=True)
    print("estado: %s" % resultado["estado"], flush=True)
    if a.json_out:
        with open(a.json_out, "w", encoding="utf-8") as f:
            json.dump(resultado, f, ensure_ascii=False, indent=1)
    return codigo_salida(resultado)


def _main_seguro():
    """Una excepción inesperada es «sin dato» (2), no «mal» (1): el workflow arma el issue con el JSON de salida."""
    try:
        return main()
    except Exception:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        return 2


if __name__ == "__main__":
    sys.exit(_main_seguro())
