---
name: modular-video-production
description: Preparar o modificar Shorts V3 por capas, elegir cuándo reutilizar renders, cambiar idioma, fondo, rótulos, subtítulos o audio y validar el resultado.
---
# Producción modular

Consultar [el flujo local](../../channels/MuscleInFrames/blender/V3.md). Identificar personaje, movimiento, idioma y último maestro verificado antes de reconstruir nada.

| Cambio | Etapa mínima |
|---|---|
| Música, volumen o voz de igual duración y texto | sound desde el maestro mudo y la voz limpia |
| Texto narrado o idioma | Ajustar guion y tiempos, sintetizar voz, recomponer rótulos y subtítulos, mezclar |
| Fondo, cronómetro o subtítulos integrados | picture desde las placas RGBA y después sound |
| Solo subtítulos externos | Sustituir SRT y validar contra la voz |
| Cámara de agarre | Renderizar hand en un directorio de prueba, conservar body si coincide la acción |
| Geometría o movimiento | Renderizar las cámaras afectadas y recomponer derivados |

Conservar separados los originales, las placas por personaje y pose, las voces por idioma, el tema y su licencia, JSON de tiempos, SRT, maestro mudo y exportaciones. Escribir nombres nuevos. Los vídeos antiguos incluyen el crédito de Cipher en los píxeles. Al cambiar de tema partir del maestro modular sin créditos fijos.

Contrastar el SHA-256 del flujo H.264 entre maestro y exportaciones de solo audio. Revisar sincronía y niveles, licencias y técnica. Conservar el estado DRAFT hasta aprobación humana.
