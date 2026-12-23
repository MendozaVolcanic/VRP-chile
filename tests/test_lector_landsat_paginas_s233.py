"""S233: la búsqueda de escenas Landsat en USGS M2M trae todas las páginas.

POR QUÉ: scene-search devuelve como máximo maxResults (1000) escenas, contando las nocturnas. En Nevados de Chillán,
de 2020 a 2026, hay más de 1000 y la API devolvía sólo las más nuevas: la serie Landsat empezaba el 2022-01-15 sin
ningún aviso. Ahora se pide página tras página (startingNumber) hasta totalHits.

Pregunta del instrumento: con el código anterior, ¿falla? Sí: la primera prueba recibe 1000 de 2300 escenas.
"""
import pytest

from swir import lector_landsat as ll


class _Falso(ll.ClienteM2M):
    def __init__(self, total, por_pagina=1000, sin_total=False):
        self.total, self.por_pagina, self.sin_total, self.pedidos = total, por_pagina, sin_total, []

    def _post(self, endpoint, cuerpo):
        assert endpoint == "scene-search"
        ini = cuerpo.get("startingNumber", 1)
        self.pedidos.append(ini)
        n = max(0, min(cuerpo["maxResults"], self.por_pagina, self.total - ini + 1))
        d = {"results": [{"entityId": f"E{ini + k}"} for k in range(n)], "recordsReturned": n, "startingNumber": ini}
        if not self.sin_total:
            d["totalHits"] = self.total
            d["nextRecord"] = ini + n
        return d


def test_trae_todas_las_paginas():
    cli = _Falso(2300)
    r = cli.buscar_escenas(-71.5, -37.0, -71.3, -36.8, "2020-01-01", "2026-12-22")
    assert len(r) == 2300 and len({x["entityId"] for x in r}) == 2300
    assert cli.pedidos == [1, 1001, 2001]


def test_una_pagina_basta():
    cli = _Falso(392)
    assert len(cli.buscar_escenas(0, 0, 1, 1, "2022-09-01", "2026-12-22")) == 392 and cli.pedidos == [1]


def test_pagina_llena_sin_total_falla_en_voz_alta():
    """Si la API no dice cuántas hay y llega una página llena, no se puede saber si faltan: error, no serie corta."""
    cli = _Falso(1500, sin_total=True)
    with pytest.raises(RuntimeError, match="totalHits"):
        cli.buscar_escenas(0, 0, 1, 1, "2020-01-01", "2026-12-22")


class _Roto(_Falso):
    """Página 2 vacía, nula o con nextRecord que no avanza (verificador del PR)."""
    def __init__(self, modo):
        super().__init__(2300); self.modo = modo

    def _post(self, endpoint, cuerpo):
        ini = cuerpo.get("startingNumber", 1)
        if ini > 1 and self.modo == "vacia":
            self.pedidos.append(ini); return {"results": [], "recordsReturned": 0, "totalHits": 2300, "nextRecord": ini}
        if ini > 1 and self.modo == "nula":
            self.pedidos.append(ini); return None
        d = super()._post(endpoint, cuerpo)
        if self.modo == "no_avanza":
            d["nextRecord"] = 1
        return d


@pytest.mark.parametrize("modo", ["vacia", "nula", "no_avanza"])
def test_pagina_rota_falla_en_voz_alta(modo):
    """Si la API corta antes de totalHits, la búsqueda no puede devolver una serie corta como si estuviera completa."""
    cli = _Roto(modo)
    with pytest.raises(RuntimeError):
        cli.buscar_escenas(0, 0, 1, 1, "2020-01-01", "2026-12-22")
    assert len(cli.pedidos) <= 3


def test_primera_respuesta_nula_falla():
    class _Nula(_Falso):
        def _post(self, endpoint, cuerpo):
            return None
    with pytest.raises(RuntimeError):
        _Nula(0).buscar_escenas(0, 0, 1, 1, "2020-01-01", "2026-12-22")
