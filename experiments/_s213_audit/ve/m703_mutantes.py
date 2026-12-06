# m703: mutantes de store.py (base e956bd923) contra los archivos de prueba de store, SIN copiar el árbol:
# se inyecta pipeline.store mutado en sys.modules y se corre pytest sobre la instantánea main de s213-audit (sólo lectura).
# Q1: si el mutante estuviera vivo (ninguna prueba lo mata), pytest daría exit 0: se ve. Control positivo: M_CTRL (apagar _baja_de_via) debe fallar.
# Q2: instrumento muerto = el mutante no se aplicó: se verifica que el texto cambió (assert) y que el módulo cargado es el mutado.
import sys, importlib.util, types, io, os
S=r"D:\vrp-trabajo\temporales\s213-audit\main"
nombre=sys.argv[1]
src=open(S+r"\pipeline\store.py",encoding="utf-8").read()
MUT={
 "BASE": [],
 "M1_clave_sin_sensor": [('key = (record.get("datetime_utc"), record.get("sensor"))','key = (record.get("datetime_utc"), None)')],
 "M4_nrt_sobre_nrt": [('            and record.get("product_version") == "standard"\n','            and record.get("product_version") in ("standard", "nrt")\n')],
 "M5_standard_sobre_standard": [('existing.get("product_version") == "nrt"\n            and record','existing.get("product_version") in ("nrt", "standard")\n            and record')],
 "M_CTRL_baja_de_via_apagado": [('and record.get("via_codigo_mirova") is not True)','and False)')],
}
for a,b in MUT[nombre]:
    assert src.count(a)>=1, ("mutación no aplicada", a)
    src=src.replace(a,b,1)
sys.path.insert(0,S); os.chdir(S)
import pipeline
spec=importlib.util.spec_from_loader("pipeline.store",loader=None)
mod=importlib.util.module_from_spec(spec); mod.__file__=S+r"\pipeline\store.py"
exec(compile(src,mod.__file__,"exec"),mod.__dict__)
sys.modules["pipeline.store"]=mod; pipeline.store=mod
import pytest
archivos=["tests/test_store_a46_coherence_s113.py","tests/test_store_append_record.py","tests/test_store_cluster_rescue_f47.py","tests/test_store_eruption_filter_bug.py","tests/test_store_geo_class.py","tests/test_store_max_cluster_pixels_f52a.py","tests/test_store_r8fu103_standard_no_voltea_s210.py","tests/test_store_reemplazo_r8fu101_s209.py","tests/test_store_regla_d_edge.py","tests/test_store_sanity_cap_s124.py","tests/test_first_processed_utc_s150.py","tests/test_marca_regimen_s151.py","tests/test_merge_chunk_stores.py"]
import glob
if os.environ.get("TODOS"):
    sub=("append_record","pipeline.store","from pipeline import store")
    archivos=[f.replace(chr(92),"/").replace(S.replace(chr(92),"/")+"/","") for f in glob.glob(S+r"	ests\*.py") if any(k in open(f,encoding="utf-8",errors="ignore").read() for k in sub) and "arnes" not in f]
if os.environ.get("ARCH"): archivos=os.environ["ARCH"].split(",")
rc=pytest.main(["-q","-x" if False else "-q","-p","no:cacheprovider","--basetemp",r"D:\vrp-trabajo\temporales\s213-audit\ve\bt_"+nombre,"--tb=line","-W","ignore"]+archivos)
print("MUTANTE",nombre,"pytest_exit",int(rc),"modulo_mutado",mod.__dict__.get("__file__"))
