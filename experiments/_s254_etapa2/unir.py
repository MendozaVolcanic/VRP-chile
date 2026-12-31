"""S254: corre experiments/_s180_reemplazo_via/unir_trozos.py aceptando el perfil _s172_retro_s251, que ahí no está declarado."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_s180_reemplazo_via"))
import unir_trozos as U  # noqa: E402

U.PERFILES = (*U.PERFILES, "_s172_retro_s251")
sys.exit(U.main())
