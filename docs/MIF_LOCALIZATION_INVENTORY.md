# Inventario previo a localizar el catálogo (18/12/2026)

Herramienta offline, sin dependencias externas, solo lectura. Complementa el piloto de traducción y la PR #35; no ejecuta workflows, no accede a YouTube, no escribe en PostgreSQL, no presupone publicaciones ni modifica originales.

En GEEKOM, desde una copia revisada de esta rama:

```bash
ROOT=/srv/projects/ai-media-factory
python3 -m factory.localization_inventory \
  --video-root "$ROOT/filebrowser/MuscleInFrames/Entrenamientos" \
  --production-root "$ROOT/production" \
  > "$HOME/mif-localization-inventory.json"
```

Para otros directorios de exportación, ejecutar otra vez con la raíz real; no asumir que `Ejercicios` o `Animaciones` corresponden a Shorts publicados. El JSON contiene rutas relativas e identificadores de archivos internos: conservar localmente y compartir solo un resumen sanitizado. La redirección es responsabilidad del operador; elegir otro nombre si ya hay un informe que conservar.

## Interpretación

- `review_matched_assets`: vídeo fuente idéntico byte a byte (SHA-256), SRT español disponible y un candidato de música/señales. Aun así revisar duración, composición, derechos, correspondencia con el vídeo publicado y voz.
- `review_ambiguous_stems`: vídeo coincidente y SRT disponible, pero no se ha seleccionado un par inequívoco de música y efectos.
- `missing_source_assets`: coincide vídeo pero falta el SRT o un stem inequívoco.
- `ambiguous_video_matches`: varias carpetas de producción contienen copia idéntica; elegir manualmente.
- `review_srt_matches`: solo coincide el SRT español. No es evidencia suficiente para seleccionar automáticamente el audio.
- `no_matching_workspace`: recuperar proyecto fuente o comprobar otro directorio.

Escanea MP4 en la raíz de vídeos y espacios de producción con música o señales reconocibles; inspecciona el directorio de trabajo y su subdirectorio inmediato `package`. Reconoce archivos existentes por extensión, no verifica contenido audiovisual ni licencias, no infiere estado de publicación. Para `cero01/work/*` y `enero27-v1/work/*`, los mezcladores originales versionados usan `timer.wav`; el inventario lo selecciona como candidato y conserva `chimes.wav` en la lista de alternativas. No extrapolar a Reto-21 sin confirmar su receta. La coincidencia del vídeo se calcula por tamaño y luego SHA-256; no se seleccionan automáticamente candidatos por nombres semejantes. Un archivo localizado es solo un candidato, puede ser un borrador no subido. Se ignoran symlinks. No se guarda ningún inventario real en Git.

## Siguiente
Toni/Hermes: ejecutar inventario real sin modificaciones en GEEKOM y devolver recuentos, candidatos ambiguos y carencias. Añadir correspondencias verificadas entre IDs de YouTube y fuentes al catálogo de localización, después integrar trabajos por idioma en cola y n8n. Mantener revisión humana; no usar la coincidencia como aprobación.

## Evidencia
Cinco pruebas Python con archivos sintéticos: coincidencia exacta y descarte por SHA, subtítulos como indicio, duplicados, stems incompletos, symlinks y separación de raíces. No se han leído archivos reales del servidor.
