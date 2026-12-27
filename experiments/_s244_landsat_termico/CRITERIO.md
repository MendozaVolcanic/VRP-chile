# Criterio para leer la serie térmica de Landsat en tres cráteres (S244, 2026-12-27)

Escrito antes de calcular la temperatura de ningún cráter ni de ningún control. **Lo que ya se sabía al escribirlo:** el
mínimo, la mediana y el máximo de la ventana de 10 km de 38 tomas de Nevados de Chillán (visor Chillan-Landsat-Termico),
donde se ve lava desde mediados de octubre de 2026, y los estudios de Villarrica (S232) y Cordón Caulle (S240).

## Qué se mide
- Temperatura de brillo de la banda 10 (10,9 µm), de día y de noche. No es temperatura de superficie: USGS no la produce de
  noche, y así las dos series llevan la misma magnitud. El píxel nativo es de 100 m: un foco chico se mezcla con su entorno.
- **Cráter:** máximo dentro del círculo del laboratorio NHI (`config/laboratorio_nhi.yaml`).
- **Entorno:** la temperatura que tendría el terreno a la altura del cráter, según una recta con la altura ajustada entre 1 y
  5 km. De día se agrega cuánto sol recibe cada ladera.
- **Diferencia:** cráter menos entorno.
- **Controles:** ocho círculos del mismo radio, sin calor conocido, elegidos sólo con el relieve: los más parecidos en altura y
  pendiente entre 1,5 y 5 km. Se tratan igual que el cráter. El más parecido es el control principal.
- **Señal:** diferencia del cráter menos la mediana de las diferencias de los ocho controles.

## Tomas despejadas
- De día: a lo más 10 % de nube, cirro o borde de nube (QA_PIXEL bits 3, 2 y 1) a 500 m o menos del borde del círculo, y al
  menos la mitad del anillo despejado. La sombra y la nieve se anotan y no descartan (la sombra se confunde con lava).
- De noche QA_PIXEL no sirve: la regla sellada en S232, la temperatura baja 5 °C o más por km y la corona no está fría.

## Veredicto, por volcán y por separado de día y de noche
1. Menos de 10 tomas despejadas: **no se puede decir**.
2. **Resalta** si el cráter supera a los ocho controles en 80 % o más de las tomas despejadas (al azar, 11 %).
3. **El control se mueve como el cráter** si la correlación de rangos entre la diferencia del cráter y la mediana de los
   controles es 0,5 o más en valor absoluto.
4. **Ruido:** cada control se compara con la mediana de los otros siete; el ruido es el valor que no supera el 95 % de sus
   desvíos respecto de su propia mediana.
5. **Sirve para vigilar cambios** si no se cumple 3 y además se vería apagarse (señal mediana mayor que el ruido) o se vio
   encenderse (señal máxima menos la mediana mayor que 3 veces el ruido). El cambio mínimo creíble es el ruido.

La comparación con el NHI y con el VRP es descriptiva y no entra en el veredicto.
