# Revisión privada de los 60 movimientos V3

El orden sigue [el catálogo de movimientos](../motion_catalog.csv). Cada ejercicio presenta los dos personajes a la vez. El color naranja indica la zona de interés aproximada. Los clips están preparados para revisar aspectos visuales, sin cuenta atrás, narración ni música. Las repeticiones son cortas y algunos gestos unilaterales muestran un solo lado. La versión de entrenamiento necesita revisión de técnica, alternativas y tiempos por lado.

## Dónde está cada pieza

En GEEKOM, la raíz de trabajo es `/srv/projects/ai-media-factory/motion`. Se mantienen separados los recursos del estudio y los de revisión.

| Carpeta | Contenido |
|---|---|
| pilot-01/full | Sentadilla, elevación lateral y press de hombros del piloto CPU |
| batch10/full | [Primer lote](BATCH10.md), 20 escenas Blender con placas de 768 px |
| catalog/full | 44 movimientos adicionales, dos escenas por movimiento, placas de 576 px para revisión |
| catalog/fix1/full | Tomas definitivas de plancha de rodillas, abducción lateral y apertura de rodillas |
| catalog/fix2/full | Tomas definitivas de plancha lateral y paso lateral |
| catalog/screening | Índice HTML local, miniaturas, 60 vídeos, diez recopilaciones y vídeo general |
| catalog | CSV, scripts de comprobación, registros y ZIP de revisión |

Los otros tres movimientos son los originales de pared, remo sin carga y puente de la versión v3-7ede7e48, montada en solo lectura. Se aprovechan sus placas finales. Los archivos de Blender de esos tres ejercicios no se encuentran en la biblioteca activa. El catálogo incluye una versión de cada ejercicio y no todas las opciones de material.

## Reproducción del lote adicional

Crear otra carpeta de trabajo, al mismo nivel que catalog. Crear subcarpetas vacías full, preview y src. Dentro de src copiar library.py, cycles_config.py y v3 del directorio blender. En la raíz de trabajo copiar motion_catalog.csv, check60.py, review10.py, review60.py, review60.html y package60.py. Usar las mismas imágenes de GEEKOM. Estos comandos se ejecutan desde la nueva carpeta y no requieren acceso a la API ni a PostgreSQL.

```bash
set -eu
docker run --rm --name amf-library --user 1000:1000 --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=512m --cap-drop ALL --security-opt no-new-privileges --cpus=12 --memory=5g --pids-limit=256 -e HOME=/tmp -e BACKEND=CPU -e PREVIEW=1 -v "$PWD/src:/src:ro" -v "$PWD/preview:/out" amf-blender:4.5.6-cpu -t 12 -P /src/library.py
# Revisar preview antes de lanzar el render. ONLY admite identificadores separados por espacios.
docker run --rm --name amf-library --user 1000:1000 --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=512m --cap-drop ALL --security-opt no-new-privileges --cpus=12 --memory=5g --pids-limit=256 -e HOME=/tmp -e BACKEND=CPU -v "$PWD/src:/src:ro" -v "$PWD/full:/out" amf-blender:4.5.6-cpu -t 12 -P /src/library.py
docker run --rm --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=512m --cap-drop ALL --user 1000:1000 --cpus=3 --memory=2g -e HOME=/tmp -v "$PWD/full:/full:ro" -v "$PWD/src:/src:ro" -v "$PWD/check60.py:/check.py:ro" amf-blender:4.5.6-cpu -t 3 -P /check.py
docker run --rm -i --network none --read-only --cap-drop ALL --user 1000:1000 --cpus=4 --memory=2g -v "$PWD:/batch" -v "$PWD/../../library/releases/v3-7ede7e48/plates:/plates:ro" -v "$PWD/../pilot-01/full:/pilot:ro" -v "$PWD/../batch10:/ten:ro" -w /batch --entrypoint python amf-workouts:8633fe95d5c9 -B review60.py
docker run --rm -i --network none --read-only --cap-drop ALL --user 1000:1000 --cpus=4 --memory=2g -v "$PWD:/batch" -v "$PWD/../../library/releases/v3-7ede7e48/plates:/plates:ro" -v "$PWD/../pilot-01/full:/pilot:ro" -v "$PWD/../batch10:/ten:ro" -w /batch --entrypoint python amf-workouts:8633fe95d5c9 -B package60.py
(cd screening && sha256sum --quiet -c SHA256SUMS)
```

El control de escenas reabre los .blend sin ejecutar scripts incrustados. Comprueba los 21 huesos, la presencia de las máscaras animadas, los accesorios de carga, la continuidad de las articulaciones muestreadas y la coincidencia entre ambos personajes. El montaje comprueba el canal alfa y los límites del encuadre de las placas, la resolución de salida, la cadencia y el número de fotogramas decodificados.

Si se corrige una acción, renderizarla en una carpeta nueva con ONLY. Para cada acción el montaje da prioridad a las carpetas fix1/full, fix2/full y sucesivas en orden lexicográfico descendente. Vuelve a codificar los clips corregidos y conserva los demás. Para una reconstrucción completa usar un directorio nuevo. Las correcciones de este pase ya están en el código del repositorio.

## Revisión antes de activar

El 17 quedó aprobado en la **REV. 7**. La pierna inferior permanece flexionada sobre la esterilla y la superior extendida. Usar `ONLY="external_rotation"` con el render y `check60.py`, y añadir `--revision 7` al comando de montaje en una carpeta de salida nueva.

Para repetir el [lote 61–70](NEXT_BATCH.md), usar `ONLY="forward_step chest_open heel_touch floor_crunch bridge_march goblet_squat shrug cross_hammer lateral_front seated_lateral"` con el render y la verificación, y `--revision 1` con `review_takes.py`. El montaje histórico de los primeros 60 se mantiene separado.

La **REV. 6** de GEEKOM devuelve 17, 23 y 39 a **Revisión → Pendientes**. El 17 muestra la esterilla y el brazo inferior. El 23 indica un segundo de subida, dos de pausa y uno de bajada. El 39 muestra la cabeza apoyada en la mano y el codo sobre la esterilla.

En 39, 46, 49 y 53 se elige derecho o izquierdo. El lado indica, respectivamente, la pierna elevada, el antebrazo apoyado, la mano que sostiene la pesa y el pie de apoyo. Ambos vídeos comparten valoración, nota y etiquetas. La comparativa de la REV. 3 es histórica.

Las tomas derechas usan la ruta habitual y las izquierdas se guardan en `full/<movimiento>/left/<personaje>` y `screening/left/<archivo>.mp4`. La interfaz solicita la toma con `?side=R` o `?side=L`. Ambas se conservan al aprobar, con sus respectivas huellas en el manifiesto final. El selector solo afecta a la revisión. El montaje largo sigue leyendo la toma principal.

Para repetir la REV. 6 se usa `ONLY="external_rotation iso_curl hip_abduction"` en el render y en `check60.py`. En el contenedor de composición, montar las placas y el código en solo lectura y utilizar una salida vacía.

```bash
python -B /src/v3/validation/review_takes.py /catalog/motion_catalog.csv /full /out
(cd /out && sha256sum --quiet -c SHA256SUMS)
```

El panel privado muestra el GIF de la ficha seleccionada con su atribución. Una referencia parcial solo ilustra el aspecto que especifica el texto. Las indicaciones de equipo, músculos y ejecución de la ficha externa pueden diferir de V3. El contraste con el GIF se realiza manualmente. Para editar las escenas usamos los personajes propios, las notas de revisión y las instrucciones de texto. Mantener el material gráfico externo fuera de los renderizados y de la generación con IA.

Para repetir el montaje con borradores aislados de 24 fps, indicar los mismos movimientos en `ONLY` al renderizar y al ejecutar `check60.py`. Montar el catálogo y las placas en solo lectura y usar una salida nueva. El comparador admite originales de 96 fotogramas de 1280 × 720 y ciclos de ida y vuelta con placas 00–24 más 48–72 si alternan. No admite movimientos circulares ni los ciclos de 36 fotogramas por mitad.

```bash
python -B /src/v3/validation/compare_v3.py /catalog/motion_catalog.csv /catalog/screening /draft/full /out/Comparativa-V3-09.mp4
ffmpeg -nostdin -v error -xerror -i /out/Comparativa-V3-09.mp4 -f null -
```

En el montaje del 15 de diciembre la fila superior es el original y la inferior es la propuesta. Cada bloque dura cuatro segundos. El orden es curl concentrado, curl con resistencia manual, press cerrado en el suelo, abducción de lado, abducción en cuadrupedia, plancha de rodillas, plancha lateral de rodillas, basculación pélvica y marcha con carga unilateral.

### Índice estático del lote inicial

Abrir index.html con los MP4 y poses.jpg en la misma carpeta. Comprobar el apoyo de manos, pies y muebles, posibles intersecciones, recorrido, oclusiones y legibilidad de la zona muscular. Anotar ejercicio, lado, segundo y personaje al solicitar correcciones. Para la incorporación posterior faltan la aprobación visual del usuario, la validación profesional, las variantes y el montaje de entrenamiento. Nada en el índice envía datos ni activa trabajos de producción.
