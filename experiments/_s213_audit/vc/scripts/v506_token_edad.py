# v506: comportamiento de scripts/token_edad.py con entradas SINTETICAS (nunca el secreto real). Importa el modulo de la base.
# P1: si el aviso estuviera roto, ¿se vería? Con JWT sintetico a +5 dias debe dar 'renovar'. P2: instrumento muerto = todo da 'desconocido'.
import sys,json,base64,importlib.util
from datetime import datetime,timedelta,timezone
spec=importlib.util.spec_from_file_location("te","D:/vrp-trabajo/temporales/s213-audit/main/scripts/token_edad.py");te=importlib.util.module_from_spec(spec);spec.loader.exec_module(te)
def b(o): return base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip("=")
def jwt(exp): return b({"alg":"HS256"})+"."+b({"exp":exp})+".sig"
ahora=datetime.now(timezone.utc)
casos={
 "JWT a +5 dias (control +)":jwt(int((ahora+timedelta(days=5)).timestamp())),
 "JWT a +30 dias":jwt(int((ahora+timedelta(days=30)).timestamp())),
 "JWT vencido hace 1 dia":jwt(int((ahora-timedelta(days=1)).timestamp())),
 "secreto ausente (vacio)":"",
 "token opaco (no JWT)":"abcdef0123456789",
 "JWT con exp en milisegundos":jwt(int((ahora+timedelta(days=30)).timestamp()*1000)),
 "JWT sin exp":b({"alg":"x"})+"."+b({"sub":"u"})+".sig",
 "JWT con exp como texto ISO":b({"alg":"x"})+"."+b({"exp":"2027-01-01"})+".sig",
}
for k,v in casos.items():
    try: r=te.estado_token(v,ahora)
    except Exception as e: r="EXCEPCION "+type(e).__name__+": "+str(e)[:80]
    print("%-34s -> %s"%(k,r))
