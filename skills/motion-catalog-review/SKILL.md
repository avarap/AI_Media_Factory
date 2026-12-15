---
name: motion-catalog-review
description: Pre-validar lotes de ejercicios V3, recoger aprobaciones humanas y promover solo clips aprobados al estudio o a Shorts.
---
# Motion catalog review

- **Automatizable (pre-validación técnica):** verificar `SHA256SUMS`, `ffprobe` (resolución, fps, duración, codecs) y decodificación completa (`ffmpeg -v error -xerror`) antes de pedir revisión humana.
- **No automatizable (revisión humana obligatoria):** comprobar técnica del ejercicio, agarre, oclusiones, foco muscular ilustrativo en ambos personajes y si los gestos unilaterales cubren ambos lados.
- **Promoción al estudio:** solo los movimientos marcados como aprobados pasan a la biblioteca activa del estudio (`MuscleInFrames`). Registrar qué clips requieren corrección o variantes.
- **Uso en Shorts:** nunca publicar clips crudos de revisión como Shorts. Empaquetar únicamente movimientos aprobados con gancho en los primeros 2 s, narración, subtítulos, música licenciada y puente al vídeo largo.
- **Recordatorios:** si quedan clips sin revisar, episodios en `DRAFT`/`REVIEW` o licencias en `pending`, avisar explícitamente al usuario con la lista pendiente.
