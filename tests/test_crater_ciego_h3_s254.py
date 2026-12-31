# -*- coding: utf-8 -*-
"""S254 (H3, aprobado por Nicolás el 2026-12-31): una pasada ciega (0 MW con el cráter sin dato) no borra ni tapa una alerta."""
import copy,sys,os,importlib.util,pytest
from pipeline import store
def r(ver="nrt",vrp=5.0,sensor="MODIS_TERRA",ciega=False,motivo=None):
    return dict(datetime_utc="2026-12-24 02:15",sensor=sensor,product_version=ver,granule=ver+".hdf",via_codigo_mirova=True,n_anomalous_pixels=3 if vrp else 0,vrp_mw=vrp,distance_class="summit" if vrp else None,hotspot_dist_km=0.5,
      diag_codigo_mirova=dict(motivo_vacio=motivo,crater_sin_posicion=ciega,px_mir_hueco_crater=0),primary_cluster=dict(vrp_mw=vrp,centroid_dist_km=0.5) if vrp else None)
@pytest.fixture
def app(tmp_path,monkeypatch):
    monkeypatch.setattr(store,"DATA_DIR",tmp_path)
    def put(x,**k):
        store.append_record("caso",copy.deepcopy(x),**k);return store.get_records("caso")[0]
    return put
S=("MODIS_TERRA","MODIS_AQUA","VIIRS_NOAA20","VIIRS_NOAA20_750")
@pytest.mark.parametrize("s",S)
def test_ciega_definitiva_no_borra_alerta(app,s):
    app(r(vrp=5.,sensor=s));assert app(r("standard",0,s,ciega=True))["vrp_mw"]==5.
@pytest.mark.parametrize("s",S)
def test_ciega_rapida_no_tapa_alerta_definitiva(app,s):
    app(r(vrp=0,sensor=s,ciega=True));assert app(r("standard",4.,s))["vrp_mw"]==4.
@pytest.mark.parametrize("s",S)
def test_ciega_rapida_cede_ante_definitiva_que_si_vio(app,s):
    app(r(vrp=0,sensor=s,ciega=True));assert app(r("standard",0,s))["product_version"]=="standard"
@pytest.mark.parametrize("s",S)
def test_la_que_si_vio_en_0_sigue_mandando(app,s):   # R8FU-103: no cambia
    app(r(vrp=0,sensor=s));assert app(r("standard",4.,s))["vrp_mw"]==0
spec=importlib.util.spec_from_file_location("ap","experiments/_s249_historia/aplicar_historia.py");ap=importlib.util.module_from_spec(spec);sys.modules["ap"]=ap;spec.loader.exec_module(ap)
def par(pub,nue,rap=(),monkeypatch=None):
    monkeypatch.setattr(ap,"metodo_nuevo",lambda x,*a,**k:x.get("_m")==1);monkeypatch.setattr(ap,"reglas_ajenas",lambda *a,**k:[])
    n=[dict(x,_m=1,regimen=dict(perfil=ap.PERFIL)) for x in nue];q=[dict(x,_m=1,regimen=dict(perfil=ap.PERFIL)) for x in rap]
    return ap.reemplazar(dict(volcano="Lascar",records=[pub]),dict(records=n),q,"2026-12-01","2026-12-28")
def test_historia_ciega_no_pisa_alerta(monkeypatch):
    s,i=par(r("standard",5.),[r("standard",0,ciega=True)],monkeypatch=monkeypatch);assert s["records"][0]["vrp_mw"]==5. and len(i["alerta_conservada_por_no_medida"])==1
def test_historia_rapida_ciega_no_desplaza_definitiva_con_alerta(monkeypatch):
    s,i=par(r("standard",0,"MODIS_AQUA"),[r("standard",5.,"MODIS_AQUA")],[r("nrt",0,"MODIS_AQUA",ciega=True)],monkeypatch=monkeypatch);assert s["records"][0]["vrp_mw"]==5.
def test_historia_la_que_si_vio_en_0_reemplaza(monkeypatch):
    s,i=par(r("standard",5.),[r("standard",0)],monkeypatch=monkeypatch);assert s["records"][0]["vrp_mw"]==0


def test_historia_una_rapida_ciega_publicada_cede_ante_la_definitiva_con_alerta(monkeypatch):
    s, i = par(r("nrt", 0, "MODIS_AQUA", ciega=True), [r("standard", 5., "MODIS_AQUA")], monkeypatch=monkeypatch)
    assert s["records"][0]["vrp_mw"] == 5.


def test_crater_ciego_por_hueco_en_la_banda_y_no_por_escena_no_medida():
    x = r(vrp=0)
    x["diag_codigo_mirova"]["px_mir_hueco_crater"] = 3
    assert store.crater_ciego(x)
    x["diag_codigo_mirova"]["motivo_vacio"] = "sunglint"
    assert not store.crater_ciego(x)
