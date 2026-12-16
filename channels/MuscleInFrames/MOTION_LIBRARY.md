# Biblioteca de movimiento V3 en GEEKOM

## Inventario del 15 de diciembre de 2026

El [catálogo](motion_catalog.csv) reúne 70 movimientos para entrenamiento en casa. Se aprobaron los primeros 60 y se añadieron los [ejercicios 61–70](blender/NEXT_BATCH.md) para revisión privada. Cada fila identifica un movimiento, sus nombres en ES y EN, el grupo principal y el material previsto. `opcional` indica el objetivo de ofrecer variantes con y sin carga. La columna `placas_activas` enumera las carpetas de la entrega inicial v3-7ede7e48. El Estudio consulta las aprobaciones actuales en `final-approved.json`.

| Movimiento | Mujer V3 | Hombre V3 |
|---|---|---|
| Sentadilla | Sin peso | Sin peso |
| Flexión de pared | Sin peso | Sin peso |
| Puente | Sin peso | Sin peso |
| Remo | Sin peso | Ambas variantes |
| Elevación lateral | Sin peso | Con mancuernas |
| Press | Sin peso | Con mancuernas |

Hay 13 secuencias de 37 imágenes RGBA de 768 px. El curl V3 tiene un generador independiente para Shorts y requiere adaptación al formato horizontal. Los primeros tres generadores bilaterales reproducibles en el piloto son sentadilla, elevación lateral y press. Las placas de remo, pared y puente se conservan aunque sus generadores no forman parte de phase6.py. El calentamiento gráfico queda separado de la biblioteca 3D.

## Piloto aislado

Base de trabajo en GEEKOM `/srv/projects/ai-media-factory/motion/pilot-01`. El contenedor se ejecuta bajo demanda y sin red. Los scripts de Blender se montan en solo lectura. El proceso de montaje tampoco necesita acceso a la API, tokens, PostgreSQL o n8n.

Para repetir, crear un directorio nuevo bajo `motion/` junto a pilot-01 con subdirectorios vacíos `out` y `full`. Copiar allí Dockerfile, src, motion_catalog.csv y geekom_pilot.py desde el piloto. Usar el usuario de servicio con UID 1000. Ejecutar desde esa carpeta en el servidor.

```bash
set -eu
docker build -t amf-blender:4.5.6-cpu .
docker run --rm --name amf-motion-pilot --user 1000:1000 --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=512m --cap-drop ALL --security-opt no-new-privileges --cpus=6 --memory=5g --pids-limit=256 -e HOME=/tmp -e BACKEND=CPU -e PREVIEW=1 -v "$PWD/src:/src:ro" -v "$PWD/out:/out" amf-blender:4.5.6-cpu -t 6 -P /src/phase6.py
docker run --rm --name amf-motion-pilot --user 1000:1000 --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=512m --cap-drop ALL --security-opt no-new-privileges --cpus=6 --memory=5g --pids-limit=256 -e HOME=/tmp -e BACKEND=CPU -v "$PWD/src:/src:ro" -v "$PWD/full:/out" amf-blender:4.5.6-cpu -t 6 -P /src/phase6.py
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --cpus=3 --memory=1g --user 1000:1000 -v "$PWD:/pilot" -v "$PWD/../../library/releases/v3-7ede7e48/plates:/plates:ro" --entrypoint python amf-workouts:8633fe95d5c9 -B /pilot/geekom_pilot.py
sha256sum --quiet -c SHA256SUMS
ffprobe -v error -count_frames -show_entries stream=codec_name,pix_fmt,nb_read_frames,duration pilot.mp4
```

Para aislar un movimiento en Blender se admite `-e MOVE=squat`, `lateral` o `press`. El validador del piloto completo espera las tres acciones. El montaje de revisión recorre las poses 0 a 36 y vuelve de 35 a 1 a 24 fps. Solo usar este método para gestos simétricos en el tiempo. Para marcha, alternancia o desplazamientos, animar un ciclo completo y comprobar el enlace entre repeticiones.

## Criterios para incorporar un movimiento

1. Confirmar nivel, material y apoyo. Preparar inicio, trayectoria, respiración, ritmo, errores, adaptación y señales de parada en ambos idiomas.
2. Compartir la acción entre ambos personajes. Revisar apoyos, manos, recorrido, oclusiones y resaltado en poses clave antes del lote.
3. Renderizar en carpeta independiente. Verificar encuadre, continuidad, alfa, resolución y hashes. Revisar el ciclo y la miniatura.
4. Revisar con un profesional antes de publicar. Registrar responsable, fecha y versión. No activar movimientos solo por aparecer en el CSV.
5. Versionar la biblioteca y probar la API, la galería y el montaje antes de cambiar el estudio activo. Mantener la versión anterior disponible.
