# Diez movimientos para revisión · V3

El lote vive en `/srv/projects/ai-media-factory/motion/batch10` de GEEKOM. El estudio y la biblioteca activa no consumen estos archivos. La guía de color es ilustrativa. La sesión de revisión compara las dos anatomías en paralelo, sin voz, música ni reloj de entrenamiento.

| Clip | Acción | Comprobar al revisar |
|---|---|---|
| 01 | Curl | Agarre supino, posición del codo y muñeca |
| 02 | Martillo | Agarre neutro y recorrido de antebrazo |
| 03 | Extensión posterior | Estabilidad del brazo y separación con la cadera |
| 04 | Elevación frontal | Altura final y simetría de las manos |
| 05 | Press de suelo | Apoyo de espalda y codos, trayectoria vertical |
| 06 | Peso muerto rumano | Bisagra de cadera, rodillas y distancia a las pesas |
| 07 | Zancada atrás | Cambio de pierna, apoyo delantero y paso posterior |
| 08 | Gemelos | Contacto del antepié al elevar el talón |
| 09 | Bird dog | Manos, rodillas y extensión de extremidades opuestas |
| 10 | Marcha | Coordinación cruzada y alternancia de apoyos |

## Reproducción en un directorio nuevo

Usar una carpeta de trabajo vacía con subcarpetas `src`, `preview` y `full`. Dentro de src copiar batch10.py, cycles_config.py y v3 desde blender. Copiar review10.py y check_batch10.py desde v3/validation al directorio de trabajo. Se necesita la imagen de [Blender 4.5.6 del piloto](../MOTION_LIBRARY.md) y la imagen local de montaje. El montaje lee únicamente este lote.

```bash
set -eu
docker run --rm --name amf-batch10 --user 1000:1000 --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=512m --cap-drop ALL --security-opt no-new-privileges --cpus=12 --memory=5g --pids-limit=256 -e HOME=/tmp -e BACKEND=CPU -e PREVIEW=1 -v "$PWD/src:/src:ro" -v "$PWD/preview:/out" amf-blender:4.5.6-cpu -t 12 -P /src/batch10.py
# Revisar las poses y corregir cualquier desajuste antes de continuar.
docker run --rm --name amf-batch10 --user 1000:1000 --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=512m --cap-drop ALL --security-opt no-new-privileges --cpus=12 --memory=5g --pids-limit=256 -e HOME=/tmp -e BACKEND=CPU -v "$PWD/src:/src:ro" -v "$PWD/full:/out" amf-blender:4.5.6-cpu -t 12 -P /src/batch10.py
docker run --rm --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=512m --cap-drop ALL --user 1000:1000 --cpus=4 --memory=2g -e HOME=/tmp -v "$PWD/full:/full:ro" -v "$PWD/check_batch10.py:/check.py:ro" amf-blender:4.5.6-cpu -t 4 -P /check.py >check.log 2>&1 || { tail -12 check.log; exit 1; }
docker run --rm -i --network none --read-only --cap-drop ALL --user 1000:1000 --cpus=4 --memory=2g -v "$PWD:/batch" -w /batch --entrypoint python amf-workouts:8633fe95d5c9 -B review10.py
sha256sum --quiet -c review/plates.sha256
```

Las escenas usan 24 fps. En los gestos bilaterales se guardan las poses 0–36 y se invierte el recorrido sin duplicar extremos. La zancada y el bird dog añaden 73–108 para el lado contrario. La marcha añade 27–39 tras las poses 0–13. El montaje repite dos veces los gestos bilaterales y tres ciclos de marcha. Cada clip contiene ambos personajes. El vídeo conjunto concatena los diez clips sin recodificarlos.

Las comprobaciones de continuidad del esqueleto no evalúan fuerzas, seguridad clínica ni todas las colisiones de las mallas. Antes de publicar, registrar la aprobación visual y la revisión técnica profesional por versión.
