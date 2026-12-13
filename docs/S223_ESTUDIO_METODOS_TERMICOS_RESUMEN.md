# Resumen de una página: ¿es MIROVA el mejor método térmico satelital para Chile?

Estudio completo, con páginas y DOI: [`S223_ESTUDIO_METODOS_TERMICOS.md`](S223_ESTUDIO_METODOS_TERMICOS.md) (S223, 2026-12-13).

**El fenómeno.** Un foco volcánico ocupa casi siempre una fracción mínima del píxel. Cada banda ve otra temperatura:
el infrarrojo de onda corta (SWIR) sólo lo muy caliente y de día; el infrarrojo medio (MIR, 4 µm) lo caliente, sobre
unos 600 K, aunque sea diminuto; el térmico (TIR, 11 µm) lo tibio, como fumarolas y lagos de cráter. Ningún método ve
todo (Coppola 2025, p. 332, 333 y 358).

**Qué hace MIROVA y por qué conviene mantenerlo.** Combina el índice NTI (MIR contra TIR) con el contraste de cada
píxel contra sus vecinos, y mide la potencia con la VRP MIR de Wooster, que no necesita conocer la temperatura ni el
área del foco. Frente a las otras familias:

- **Umbral fijo (MODVOLC):** casi sin falsas alarmas, pero renuncia por diseño a lo débil (Wright et al. 2002); en
  Latinoamérica sus alertas se limitan en general a erupciones (Reath et al. 2019b).
- **Contextual puro (VAST, probado sólo con AVHRR):** ve más, con unos 21 % de falsas, y marca flancos tibios junto a
  cumbres nevadas (Steffke y Harris 2011).
- **Temporal (RST):** los autores de la comparación de 2011 concluyen que «probablemente» rindió mejor (en el domo de
  Augustine, con fondo frío), aunque su tabla resumen deja a MODVOLC sobre MODIS arriba (64 contra 59 % de
  correctas); exige años de archivo y geolocalización sub-píxel (Steffke y Harris 2011).
- **Productos de fuego de NASA (FIRMS):** en Láscar ven la mitad que MIROVA y detectan poco bajo 5 MW (Campus et al.
  2022). Su FRP es la misma física que la VRP, con los mismos coeficientes.

MIROVA tiene unos 10 % de omisiones y 5 % de falsas (Coppola et al. 2016), lo usan 15 a 17 observatorios (Pritchard
et al. 2022; Coppola et al. 2020) y fue elegido sobre MODVOLC en la base latinoamericana de ASTER (Reath et al.
2019a). VRP Chile lo reproduce con un recall de 93,7 a 98,2 % contra la tabla de MIROVA, sin perder alertas
protegidas (`experiments/_s183_comparacion/`).

**Lo que MIROVA no ve.** El calor bajo unos 600 K. En Latinoamérica, 46 de 88 volcanes con calor visible para ASTER
nunca alcanzan una temperatura detectable por sensores de clase MODIS (Reath et al. 2019a). VRP Chile ya lo midió en
Las Sopas: hay un exceso persistente bajo el umbral que producción no publica. También confirmó que bajar el umbral
MIR compra falsas alarmas sin que se haya podido demostrar que anticipe a MIROVA: a lo más una noche, en un episodio
(D30; estudio de anticipación S221).

**Recomendación**

| Mantener en producción | Agregar en experimental | No vale la pena como detector |
|---|---|---|
| La vía MIROVA en MODIS, VIIRS 750 y VIIRS 375, con VRP MIR. Vigilar la saturación de I4 (D38) y los cráteres profundos a cenit alto. | 1. TIRVolcH y VRP TIR sobre VIIRS I5 nocturno (grupo MIROVA; 0,5 K de sensibilidad, ±35 % en potencia; sin casos chilenos aún). 2. Capa SWIR diurna como localizador y vara (ya en curso). 3. Medir el ruido de la Anomalía Magnética del Atlántico Sur en VIIRS I4 nocturno, que cubre Chile. 4 y 5, con baja prioridad: referencia temporal tipo RST y tendencia de años de Girona et al. (2021). | NTI fijo (MODVOLC); FIRMS como alertas (sí como contraste de magnitud); NHI como compuerta (tasa basal local de 12 a 49 % según volcán); método de Dozier; aprendizaje automático publicado (validación dentro de los mismos volcanes; HotLINK compara contra una MIROVA reimplementada). |

**SIN DATO:**

- Ningún método alternativo tiene casos chilenos validados, salvo Sentinel-2 en Villarrica y Láscar (98 y 97 % de
  detección por imagen, 0 falsas; Massimetti et al. 2020).
- El ruido de la Anomalía Magnética del Atlántico Sur en nuestras alertas nocturnas de VIIRS 375 m.
- GOES para seguir erupciones en los Andes.
- El costo en dinero de cualquier sistema.
- Cinco artículos de acceso cerrado: Dozier, HOTVOLC y los fundadores de RST.
- La temperatura mínima de validez de la VRP MIR, que el propio grupo MIROVA da como 200 °C, 500 K o 600 K según el
  artículo.
