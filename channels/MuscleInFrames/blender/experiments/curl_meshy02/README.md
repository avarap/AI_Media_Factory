# Meshy + V5 · prueba de curl 02

Variante local de MIF-Male-V5.blend, rig de 54 huesos de la PR #26. Entrada verificada por SHA256 antes de aplicar el ajuste de contacto. Requiere el archivo local original en out/male-v5-final. El generador rechaza sobrescribir su estudio terminado. Para repetir, utilizar un directorio de trabajo nuevo con copia del original y rutas absolutas para los scripts.

~~~powershell
$src = (Resolve-Path channels/MuscleInFrames/blender/experiments/curl_meshy02).Path
$blender = 'C:/Tools/blender-5.3.1-windows-x64/blender.exe'
& $blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python "$src/curl.py" -- render
& $blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python "$src/audit.py"
python "$src/encode.py"
~~~

encode.py usa imageio-ffmpeg. Sin el argumento render, curl.py genera el .blend y el informe de colisiones para revisar la escena. El intervalo de la prueba es de 84 fotogramas por plano. El segundo plano repite exactamente la trayectoria con cámara de detalle. Los parámetros del ciclo y del resaltado se controlan en pose.json.

## Handoff · 17 diciembre 2026

Base 75016e2. Ejecución local en Atlantis, Blender 5.3.1, Cycles CUDA RTX 4080. MCP, producción, n8n y GEEKOM no intervienen en el render. Sin CI comprobada. Cambios exclusivos de esta variante.

- Reajustados eje y posición de la pesa en el espacio de la mano. Separación de discos, meñique, protección del mango y suavizado local del codo. La superficie de protección Contact es auxiliar y queda oculta en el render.
- El bíceps derecho usa los atributos anatómicos de la PR #26 con fibras, gradiente y ganancia animada. Es una ilustración sin valor de medición fisiológica.
- En 168 muestras, cero cruces de triángulos entre mancuerna y personaje. La superficie de la mano quedó a 15,77 mm como mínimo del eje muestreado frente a un radio de 15,5 mm. No se detectó desplazamiento del pivote del codo. La cámara conservó más de 13 % de margen sobre la pesa.
- Reapertura y reproducción local independiente de los controles con el mismo SHA256 de checks.json. Se comprueba la pose en instantes discretos. No se comprueba la presión de agarre ni toda autointersección de dedos. Revisar visualmente el pliegue del meñique antes de elegir el plano definitivo. Sin publicación ni aprobación profesional.
