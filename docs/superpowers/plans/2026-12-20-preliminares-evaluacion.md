# Preliminares: decir en el tablero qué es cada detección (plan de implementación)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** que un geólogo que mira uno de los 42 volcanes preliminares sepa, sin leer un informe, si lo que el tablero
publica ahí es calor volcánico respaldado, agua, incendio o una detección suelta que no se distingue del ruido.

**Architecture:** sólo presentación. Un módulo nuevo `frontend/evaluacion_preliminares.js` guarda, por volcán, la
evaluación de la auditoría S230 (clase y texto); `index.html` y `mosaico.html` la muestran bajo el rótulo «Preliminar».
Las fases 2 y 3 agregan marcas por detección (sin réplica en la noche; VIIRS 750 sin la banda de 375 m). Nada toca
`pipeline/` ni cambia un valor publicado: A45 no aplica.

**Tech Stack:** JavaScript del tablero (sin dependencias), pruebas con pytest que ejecutan el JS con node (patrón de
`tests/test_mosaico_53_s221.py`).

**Por qué (el fenómeno antes que el código).** La auditoría S230 revisó las 629 detecciones que el tablero publica en
«Solo cráter» para los 42 preliminares (2025-02-15 a 2026-12-19): 170 tienen la firma de un foco volcánico real (una
fuente fija y débil junto a la cumbre que se ve más cuando el satélite pasa encima), todas en Irruputuncu y Guallatiri;
74 caen sobre lagos (Laguna del Maule, Carrán-Los Venados); el resto son bordes del barrido (satélite mirando muy de lado,
un solo píxel) o detecciones aisladas que no se repiten y que la imagen de Sentinel-2 no respalda. El detector es el de
MIROVA y no se toca: lo que falta es que la página diga qué es cada cosa. Fuentes:
`C:\vrp-trabajo\temporales\s230\auditoria_42\INFORME.md` y `C:\vrp-trabajo\temporales\s230\optico\INFORME.md`.

**Qué decide el dueño antes de empezar (no lo decide quien implementa):**
- Los textos de la tabla de la Tarea 1 (los de abajo son la propuesta).
- Si la fase 2 reemplaza el orden actual de la barra «Últimas detecciones», aprobado el 2026-12-14 (S225) y fijado por
  `tests/test_barra_ultimas_detecciones_s225.py`. Este plan NO cambia ese orden: sólo agrega marcas.
- La regla de posición en Guallatiri (decisión 4 del informe S230) queda fuera de este plan.

---

## Archivos

- Crear: `frontend/evaluacion_preliminares.js`: tabla volcán → {clase, corto, largo} y `evaluacionDe(nombre)`.
- Modificar: `frontend/index.html` (cargar el módulo; mostrar `corto` bajo el rótulo en la tarjeta, línea ~3173, y en el
  globo del mapa, `globoPreliminar`, línea ~2173).
- Modificar: `frontend/mosaico.html` (cargar el módulo; mostrar `corto` junto a `mc-preliminar`, línea ~1477).
- Crear: `tests/test_evaluacion_preliminares_s230.py`.
- Fase 2: modificar `frontend/index.html` (`ultimasDeteccionesBarra`, línea ~2180) y crear
  `tests/test_preliminares_sin_replica_s230.py`.
- Fase 3: crear `scripts/build_banda_i_v750.py` (dato precalculado al desplegar) y su prueba.

---

### Task 1: módulo con la evaluación por volcán

**Files:**
- Create: `frontend/evaluacion_preliminares.js`
- Test: `tests/test_evaluacion_preliminares_s230.py`

- [ ] **Step 1: escribir la prueba que falla**

```python
# -*- coding: utf-8 -*-
"""S230: evaluación de la auditoría por volcán preliminar, mostrada bajo el rótulo «Preliminar».

QUÉ FIJA: (1) todo volcán preliminar de frontend/volcanes.js tiene evaluación (los no listados caen en «aislada»);
(2) Irruputuncu y Guallatiri son los únicos con calor volcánico respaldado; (3) ningún volcán con MIROVA tiene
evaluación; (4) los textos no tienen guiones largos ni la palabra retirada.
"""
import json, re, subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FRONT = RAIZ / "frontend"


def _node(js):
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _todas():
    return _node(
        "const E = require(" + json.dumps(str(FRONT / "evaluacion_preliminares.js")) + ");"
        "const {VOLCANOES_ALL} = require(" + json.dumps(str(FRONT / "volcanes.js")) + ");"
        "process.stdout.write(JSON.stringify(VOLCANOES_ALL.map(v => [v.name, v.fuente || null, E.evaluacionDe(v)])));")


def test_todo_preliminar_tiene_evaluacion_y_los_once_no():
    for nombre, fuente, ev in _todas():
        if fuente == "sombra_34":
            assert ev and ev["clase"] in ("volcanico", "agua", "incendio_lejano", "fuente_dudosa", "aislada"), nombre
        else:
            assert ev is None, nombre


def test_solo_irruputuncu_y_guallatiri_respaldados():
    respaldados = sorted(n for n, f, ev in _todas() if ev and ev["clase"] == "volcanico")
    assert respaldados == ["Guallatiri", "Irruputuncu"]


def test_textos_limpios():
    src = (FRONT / "evaluacion_preliminares.js").read_text(encoding="utf-8")
    assert "\u2014" not in src and "\u2013" not in src
    assert not re.search(r"\bpico\b", src, re.I)
```

- [ ] **Step 2: correrla y ver que falla**

Run: `python -m pytest -q tests/test_evaluacion_preliminares_s230.py`
Expected: FAIL (no existe `frontend/evaluacion_preliminares.js`).

- [ ] **Step 3: escribir el módulo**

```javascript
// S230: qué es lo que el tablero publica en cada volcán preliminar, según la auditoría del 2026-12-20
// (C:\vrp-trabajo\temporales\s230\auditoria_42\INFORME.md y ...\optico\INFORME.md, con verificador limpio).
// POR QUÉ: el detector es el de MIROVA y no se toca; en los volcanes sin MIROVA no hay contra qué comparar, y un
// geólogo no tiene cómo saber si un punto es una fumarola, un lago tibio o una detección suelta. Sólo display: no
// cambia ningún valor publicado. Se revisa cuando se repita la auditoría. Prueba: tests/test_evaluacion_preliminares_s230.py
(function (raiz) {
  const TEXTOS = {
    volcanico: { corto: "Calor volcánico respaldado", largo: "Fuente fija y débil (unos 0,03 MW) junto a la cumbre, vista durante 22 meses y más clara cuando el satélite pasa encima: así se comporta una fumarola. Lo demás que se publique aquí se mira con la misma cautela que en el resto." },
    agua: { corto: "Lo del cráter es un lago", largo: "Casi todas las detecciones de cráter caen sobre agua (lago): de noche el agua queda más tibia que la roca vecina y el detector la marca. No es calor volcánico." },
    incendio_lejano: { corto: "Lejanas: incendios", largo: "Las detecciones lejanas de verano son incendios forestales (frentes de fuego y humo en Sentinel-2). Las de cráter no tienen respaldo." },
    fuente_dudosa: { corto: "Fuente repetida, sin confirmar", largo: "Hay un punto que se repite, pero se ve igual o más cuando el satélite mira de lado, que es más propio de un artefacto que de un foco. Falta confirmarlo en terreno." },
    aislada: { corto: "Detecciones sueltas", largo: "Lo publicado aquí son detecciones aisladas o de borde de barrido: no se repiten en otra pasada de la noche ni dejan rastro en la imagen de día. No se distinguen del ruido del detector." },
  };
  const CLASE = {
    Irruputuncu: "volcanico", Guallatiri: "volcanico",
    LagunaDelMaule: "agua", CarranLosVenados: "agua",
    NevadoDeLongavi: "incendio_lejano",
    Callaqui: "fuente_dudosa", Ollague: "fuente_dudosa", MochoChoshuenco: "fuente_dudosa",
  };
  function evaluacionDe(v) {
    if (!v || v.fuente !== "sombra_34") return null;
    const clase = CLASE[v.name] || "aislada";
    return Object.assign({ clase }, TEXTOS[clase]);
  }
  const api = { TEXTOS, CLASE, evaluacionDe };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else raiz.EvaluacionPreliminares = api;
})(typeof window !== "undefined" ? window : this);
```

- [ ] **Step 4: correr la prueba**

Run: `python -m pytest -q tests/test_evaluacion_preliminares_s230.py`
Expected: 3 passed.

- [ ] **Step 5: commit**

```bash
git add frontend/evaluacion_preliminares.js tests/test_evaluacion_preliminares_s230.py
git commit -m "Preliminares: evaluación de la auditoría S230 por volcán (módulo y prueba)"
```

### Task 2: mostrarla en la tarjeta, el globo y el mosaico

**Files:**
- Modify: `frontend/index.html` (tarjeta ~3173, `globoPreliminar` ~2173, carga del script en la línea 12)
- Modify: `frontend/mosaico.html` (~1477, carga del script en la línea 23)
- Test: `tests/test_evaluacion_preliminares_s230.py` (agregar)

- [ ] **Step 1: agregar las pruebas que fallan**

```python
def test_las_paginas_cargan_el_modulo_y_lo_muestran():
    idx = (FRONT / "index.html").read_text(encoding="utf-8")
    mos = (FRONT / "mosaico.html").read_text(encoding="utf-8")
    for s in (idx, mos):
        assert '<script src="evaluacion_preliminares.js"></script>' in s
        assert "EvaluacionPreliminares.evaluacionDe(" in s
    assert "vc-evaluacion" in idx and "mc-evaluacion" in mos
```

- [ ] **Step 2: ver que falla**

Run: `python -m pytest -q tests/test_evaluacion_preliminares_s230.py -k paginas`
Expected: FAIL.

- [ ] **Step 3: implementar**

En `frontend/index.html`, al final de la línea 12 (misma línea, por el guard G8 de citas `archivo:línea`):
`<script src="evaluacion_preliminares.js"></script>`. En la tarjeta, después de `nameDiv.appendChild(tag);`:

```javascript
      const ev = typeof EvaluacionPreliminares !== "undefined" ? EvaluacionPreliminares.evaluacionDe(v) : null;   // S230
      if (ev) { const e = el("div", "vc-evaluacion vc-ev-" + ev.clase); e.textContent = ev.corto; e.title = ev.largo; nameDiv.appendChild(e); }
```

En `globoPreliminar(v)`, agregar `ev.corto` en cursiva después del rótulo. En `frontend/mosaico.html`, línea 23, el mismo
`<script>`, y después de la línea 1477:

```javascript
    const ev = esPreliminar(v) && typeof EvaluacionPreliminares !== "undefined" ? EvaluacionPreliminares.evaluacionDe(v) : null;   // S230
    if (ev) metrics.appendChild(el("div", { className: "mc-evaluacion mc-ev-" + ev.clase, textContent: ev.corto, title: ev.largo }));
```

CSS (en las dos páginas): `.vc-evaluacion, .mc-evaluacion { font-size: .72rem; opacity: .9 }` y color verde para
`*-ev-volcanico`, celeste para `*-ev-agua`, gris para `*-ev-aislada`.

- [ ] **Step 4: correr las pruebas del tablero**

Run: `python -m pytest -q tests/test_evaluacion_preliminares_s230.py tests/test_tablero_preliminares_s191.py tests/test_mosaico_53_s221.py tests/test_barra_ultimas_detecciones_s225.py`
Expected: todo verde.

- [ ] **Step 5: mirarlo en el navegador** (servidor local con `data/` de main, como en S230: junction de `frontend` y `data`)
y tomar captura de Irruputuncu, Laguna del Maule y San Pedro en index y mosaico.

- [ ] **Step 6: commit, PR, verificador limpio en otro modelo, ficha al mergear y medir los .js en el sitio.**

### Task 3 (fase 2): marcar las detecciones sin réplica en la noche

Por qué: de las 36 publicadas de 1 MW o más, sólo una se repite en otra pasada de la misma noche. Un foco real dura
horas; un artefacto, una pasada. Marca «sin réplica» en la barra y el globo cuando ninguna otra pasada de la misma
noche (fecha UTC menos 12 h) y del mismo volcán tiene detección a 1 km o menos. No cambia el orden aprobado en S225.

- [ ] Prueba con node sobre `ultimasDeteccionesBarra` y una función nueva `sinReplica(det, recordsDeLaNoche)`: dos
  records de la misma noche a 0,4 km → sin marca; uno solo → marca; uno a 3 km → marca.
- [ ] Implementar, correr, mirar en navegador, PR con verificador limpio.

### Task 4 (fase 3): VIIRS 750 sin la banda de 375 m

Por qué: 51 de 60 publicadas de VIIRS 750 no las ve la banda de 375 m del mismo paso, que es más fina; es la firma de
un artefacto de la banda M. Requiere parear records V750 y V375 del mismo satélite y minuto: se precalcula al desplegar
(`scripts/build_banda_i_v750.py`, como `build_serie_json.py`) y el tablero sólo lee una marca. Plan aparte cuando el
dueño apruebe la fase.

---

## Self-review

- Cobertura: decisiones 1 (rótulo, aquí como comentario), 2 (marcas, sin tocar el orden aprobado) y 3 (VIIRS 750) del
  informe S230 tienen tarea; 4 (Guallatiri, D8'), 5 (Longaví con FIRMS) y 6 (OVDAS) quedan fuera a propósito.
- Sin marcadores pendientes en la Tarea 1 y 2; las fases 2 y 3 se detallan cuando el dueño apruebe la fase 1.
