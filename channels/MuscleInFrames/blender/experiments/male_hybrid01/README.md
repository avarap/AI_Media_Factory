# Copias híbridas del personaje masculino · 17 diciembre 2026

Prueba local con Blender 4.5.3, Python 3.11 y NumPy 1.26.4 del entorno V5. El directorio out debe contener v5/male.blend y male-mv01/male.ply. Usar una salida hybrid01 sin ediciones manuales. Los nombres de archivo de salida son fijos y las repeticiones los sustituyen. El segundo argumento indica la ruta local del GLB de textura aportado por el usuario. No se distribuye con el código.

~~~powershell
$src='channels/MuscleInFrames/blender/experiments/male_hybrid01'
python "$src/bind.py" out - MV01
python "$src/bind.py" out $textureGlb Meshy
python "$src/review.py" out/hybrid01
python "$src/roundtrip.py" out/hybrid01
~~~

El esqueleto de partida se conserva, incluidas las matrices de reposo y las relaciones padre e hijo. La asignación de pesos es específica para estas dos siluetas y la pose inicial del prototipo. Se comprueba que la reconstrucción en pose inicial difiera menos de 0,02 mm del objetivo ajustado. La prueba incluye un movimiento diagnóstico del codo derecho sin carga, con retorno al fotograma 49. Los 163 huesos están presentes. Solo una parte controla directamente la superficie. Los dedos siguen la muñeca, sin agarre articulado. No se transfieren las máscaras musculares del material V5.

## Handoff

Atlantis local CPU, sin gasto externo. Comprobados pesos normalizados, jerarquía, matrices, movimiento y retorno. En la región de prueba el mayor aumento de longitud de una arista fue 2,5 mm en MV01 y 20,2 mm en Meshy. Son mallas de densidad distinta. Reimportados ambos GLB con materiales, movimiento y 163 huesos. El exportador indicó que las texturas combinadas de Meshy comparten el primer muestreador. Verificar el acabado en el reproductor de destino. El GLB animado aportado contiene otro rig de 34 articulaciones y tres clips que se excluyen de la comparación.

Resultados locales en out/hybrid01. Comparación de 48 fotogramas a 24 fps repetida tres veces y decodificada en FFmpeg. Ocho originales verificados por SHA256. Sin CI ni GEEKOM. No publicar. Pendiente elegir acabado, ajustar pesos de manos, axilas y codos, recuperar resaltado y validar otros movimientos y condiciones de uso de Meshy antes de producción.
