# -*- coding: utf-8 -*-
"""La latencia del tablero no puede depender de una lista de despliegues truncada en silencio (S223).

POR QUÉ. `experiments/_s196_latencia/latencia.py --bajar-pages` baja los despliegues de `pages-deploy.yml` para saber
cuándo cada dato llegó al sitio. La API de GitHub entrega como máximo 1000 runs por búsqueda filtrada, los más nuevos
primero: en una ventana larga se pierden los más antiguos sin aviso y `publicado()` les asigna un despliegue muy
posterior, inflando la latencia del tablero. Estas pruebas simulan la API sin red (más de 1000 despliegues) y exigen
que la lista llegue completa, o que el script salga con error en vez de seguir callado.
"""
import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("latencia_s196", RAIZ / "experiments" / "_s196_latencia" / "latencia.py")
lat = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lat)

TOPE_API = 1000
HOY = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)


def _runs_simulados(n_dias=30, por_dia=50):
    """`por_dia` despliegues exitosos por día UTC, los `n_dias` días hasta HOY (inclusive)."""
    runs, rid = [], 1
    d0 = (HOY - timedelta(days=n_dias - 1)).replace(hour=0, minute=0)
    for k in range(n_dias):
        for j in range(por_dia):
            c = d0 + timedelta(days=k, minutes=j * 25)
            if c > HOY:
                break
            runs.append({"id": rid, "created_at": c.strftime("%Y-%m-%dT%H:%M:%SZ"),
                         "updated_at": (c + timedelta(minutes=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                         "conclusion": "success", "head_sha": f"{rid:040x}"})
            rid += 1
    return runs


class _ApiSimulada:
    """Imita `gh api .../pages-deploy.yml/runs`: filtro `created`, más nuevos primero, tope de 1000 por búsqueda."""

    def __init__(self, runs, tope=TOPE_API):
        self.runs, self.tope, self.llamadas = runs, tope, 0

    def _filtrar(self, filtro):
        if filtro.startswith(">="):
            lim = filtro[2:]
            return [r for r in self.runs if r["created_at"][:10] >= lim]
        return [r for r in self.runs if r["created_at"][:10] == filtro]

    def __call__(self, args, **kw):
        assert args[:2] == ["gh", "api"], args
        self.llamadas += 1
        campos = dict(args[i + 1].split("=", 1) for i, a in enumerate(args) if a == "-f")
        q = args[args.index("-q") + 1] if "-q" in args else ""
        sel = sorted(self._filtrar(campos.get("created", ">=0000")), key=lambda r: r["created_at"], reverse=True)
        if q.strip() == ".total_count":
            out = f"{len(sel)}\n"
        else:
            out = "".join(json.dumps(r) + "\n" for r in sel[:self.tope])
        return subprocess.CompletedProcess(args, 0, stdout=out, stderr="")


def test_mas_de_1000_despliegues_llegan_todos(monkeypatch, tmp_path):
    runs = _runs_simulados()                       # 30 días x 50 = 1500 despliegues
    assert len(runs) > TOPE_API
    api = _ApiSimulada(runs)
    monkeypatch.setattr(lat.subprocess, "run", api)
    desde = (HOY - timedelta(days=28)).replace(hour=0, minute=0)
    bajados = lat.bajar_pages(desde, tmp_path / "pages_runs.json", hoy=HOY)
    esperados = {r["id"] for r in runs if r["created_at"][:10] >= (desde - timedelta(days=1)).strftime("%Y-%m-%d")}
    assert len(esperados) > TOPE_API
    assert {r["id"] for r in bajados} == esperados
    assert len(bajados) == len(esperados)          # sin duplicados
    guardado = json.loads((tmp_path / "pages_runs.json").read_text(encoding="utf-8"))
    assert len(guardado) == len(esperados)


def test_un_dia_truncado_sale_con_error(monkeypatch, tmp_path):
    """Si aun por día la API devuelve menos que su total_count, el script se detiene, no sigue callado."""
    runs = _runs_simulados(n_dias=3, por_dia=50)
    monkeypatch.setattr(lat.subprocess, "run", _ApiSimulada(runs, tope=20))
    with pytest.raises(SystemExit):
        lat.bajar_pages(HOY - timedelta(days=1), tmp_path / "pages_runs.json", hoy=HOY)


def test_lista_guardada_que_no_cubre_la_ventana_es_error():
    """Un pages_runs.json viejo (o bajado con el código anterior) que empieza después de la ventana fue truncado."""
    runs = _runs_simulados(n_dias=10, por_dia=50)
    desde = HOY - timedelta(days=20)
    with pytest.raises(SystemExit):
        lat.verificar_cobertura_pages(runs, desde)
    lat.verificar_cobertura_pages(runs, HOY - timedelta(days=5))     # cubre: no dice nada


class _ApiQueCrece(_ApiSimulada):
    """Entre la consulta del total y la de las filas aparece un despliegue nuevo del día en curso (verificador de #1343)."""

    def __call__(self, args, **kw):
        q = args[args.index("-q") + 1] if "-q" in args else ""
        r = super().__call__(args, **kw)
        if q.strip() == ".total_count":
            ultimo = max(self.runs, key=lambda x: x["id"])
            c = HOY.strftime("%Y-%m-%dT%H:%M:%SZ")
            self.runs.append(dict(ultimo, id=ultimo["id"] + 1, created_at=c, updated_at=c))
        return r


def test_despliegue_nuevo_entre_consultas_no_es_truncacion(monkeypatch, tmp_path):
    """Un despliegue creado entre la consulta del total y la de las filas da más filas que el total: no es truncación
    (la truncación siempre da menos) y no debe cortar la medición."""
    runs = _runs_simulados(n_dias=3, por_dia=20)
    monkeypatch.setattr(lat.subprocess, "run", _ApiQueCrece(runs))
    bajados = lat.bajar_pages(HOY - timedelta(days=1), tmp_path / "pages_runs.json", hoy=HOY)
    assert len({r["id"] for r in bajados}) == len(bajados)
