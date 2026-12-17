# Prueba 03 · pliegue de la mano derecha

17 diciembre 2026. Revisión aislada sobre la escena de la PR #27, commit 5f62279. La línea está presente al mostrar el color base sin iluminación. Se localizan cinco puntos del surco mediante rayos de la cámara Grip en el fotograma 101. La máscara GripCrease.R sigue la malla y aplica una corrección gradual de los tonos oscuros. El nodo Grip • crease recovery permite desactivar el efecto. Se conserva la separación entre dedos.

Desde la raíz con out/curl-meshy02/Meshy-Curl-02.blend y los PNG originales disponibles. Usar una salida nueva. No sobrescribe la escena acabada.

~~~powershell
$lab='channels/MuscleInFrames/blender/experiments/curl_meshy03'
$b='C:/Tools/blender-5.3.1-windows-x64/blender.exe'
& $b --background --factory-startup --disable-autoexec --python-exit-code 1 --python "$lab/curl.py" -- diagnose
& $b --background --factory-startup --disable-autoexec --python-exit-code 1 --python "$lab/curl.py" -- proof
& $b --background --factory-startup --disable-autoexec --python-exit-code 1 --python "$lab/curl.py" -- render
& $b --background --factory-startup --disable-autoexec --python-exit-code 1 --python "$lab/verify.py"
python "$lab/encode.py"
~~~

## Handoff

Atlantis local, Blender 5.3.1, Cycles CUDA RTX 4080 y reducción de ruido por GPU. Verificadas las dos escenas reabiertas, mismas posiciones evaluadas del personaje y la pesa, encuadre y ganancia del bíceps en 168 fotogramas. No se repitió la detección de colisiones de la PR #27. Los 14 archivos previos controlados conservaron su SHA256. MP4 vertical 7 s y comparativa de agarre 3,5 s a 24 fps decodificados por completo en out/curl-meshy03. Sin CI, GEEKOM, publicación ni servicios de pago. Toni revisará el aspecto en movimiento. La máscara depende del archivo exacto de entrada.
