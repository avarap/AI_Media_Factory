---
name: publishing-qa
description: Aplicar controles de calidad y políticas de YouTube antes de una publicación manual.
---
# Publishing QA

- Por cada combinación de personaje e idioma cotejar narración, rótulos, SRT, miniatura y metadatos de idioma. Si solo cambió el audio, comparar la huella del flujo de vídeo con la del maestro mudo.
- Validar ambos flujos con ffprobe y decodificación completa. Confirmar que el crédito y la licencia corresponden a la pista actual, incluso si se reutilizó una imagen anterior. Revisar el manifiesto DRAFT y asociar las aprobaciones al hash de la exportación final.

- Verificar condiciones vigentes del YPP y políticas con fuentes oficiales: https://support.google.com/youtube/answer/72851 y https://support.google.com/youtube/answer/1311392 . Registrar fecha, región, requisitos y cambios confirmados; no asumir que un anuncio futuro es efectivo.
- Confirmar originalidad y valor añadido de cada pieza. Evitar producción repetitiva, reclamaciones engañosas, material no autorizado y metadatos manipuladores.
- Revisar si hace falta declaración de contenido alterado o sintético, conforme a https://support.google.com/youtube/answer/14328491 .
- Comprobar guion, técnica del ejercicio, render, audio, licencias, título, miniatura y subtítulos; todas las revisiones deben corresponder al mismo hash del video. Verificar coherencia de idioma entre voz, rótulos, subtítulos, título y miniatura.
- Validar el gate programático (`factory/qa.py`: `evaluate_ready_gate`) antes de pasar cualquier episodio de `DRAFT`/`REVIEW` a `READY`.
- Preparar paquete de publicación: MP4, miniatura, título, descripción, subtítulos, manifiesto de procedencia y checklist. Estado inicial: DRAFT. No publicar automáticamente sin autorización.
- Separar elegibilidad, solicitud, aprobación y monetización efectiva. No garantizar fechas ni ingresos.

Cualquier revisión pendiente o licencia dudosa bloquea READY. La aprobación humana es obligatoria. Si hay piezas en `DRAFT`/`REVIEW` o licencias `pending`, recordar al usuario las aprobaciones pendientes antes de avanzar.
