# V5 masculino · estudio 02

Variante independiente a partir de la escena masculina de la PR #22. La referencia de identidad es hombre.png de la PR #21. Se conserva la base MPFB y su licencia documentada en el directorio superior.

Desde la raíz, con Python 3.11, bpy 4.5.3 y NumPy 1.26.4 del entorno V5, escoger un directorio de salida distinto al original y sin retoques manuales. La ejecución sustituye los resultados dentro de dicho directorio.

~~~powershell
$src = 'channels/MuscleInFrames/blender/v5/male02'
python "$src/refine.py" out/v5/male.blend out/v5-male02
python "$src/check.py" out/v5-male02
~~~

Abrir MIF-Male-02.blend. Las cámaras Front, Profile, Back y Portrait se guardan en la escena. La clave Athletic silhouette regula la forma del cuerpo. El pelo y el calzado tienen geometría propia. La ropa y la barba usan atributos de la superficie. Los ajustes de muñecas y tobillos están en la pose de presentación. Revisar la toma al transferir animaciones que sustituyan esa pose.

## Handoff · 17 diciembre 2026

Windows local, Blender Cycles CPU. Render de las cuatro cámaras a 800 × 1200. check.py reabre la escena y comprueba la malla, los pesos, los 163 huesos y el desplazamiento y retorno de la muñeca derecha. Genera Flex.png con la máscara naranja y Turnaround.png con las tres vistas en memoria. Los archivos pesados quedan en out. Sin CI, despliegue ni GEEKOM. Sin cambios en V3 ni en el generador del prototipo.

Pendiente revisar con Toni el parecido del rostro y el volumen del cabello, y validar agarres y deformación en movimiento antes de incorporar la variante a producción.
