---
name: audio-licensing
description: Crear audio original con Suno, voz, subtítulos y registro de derechos comerciales.
---
# Audio and licensing

- En V3 conservar WAV mono limpio por guion y voz, JSON de tiempos y SRT. Para Kokoro local registrar versión, voz, idioma, pesos y procedencia. Revisar pronunciación en cada idioma y ajustar los tiempos si cambia el texto.
- Usar [sound](../../channels/MuscleInFrames/blender/V3.md) para mezclar música con la voz original. El crédito acompaña a cada exportación y a su descripción. Al cambiar música revisar también los créditos antiguos integrados en imagen.
- Medir LUFS y pico real en el AAC final. Como referencia de estos Shorts usar −16 LUFS y margen de pico de 1 dB. Comprobar el principio, la transición entre repeticiones y el final.

- Crear música instrumental por mood, BPM, energía, estructura y uso, sin imitar artistas ni canciones existentes. Para fitness priorizar ritmo constante y espacio para narración.
- Suno: verificar términos oficiales aplicables al plan y a la fecha de generación. No asumir que una pista gratuita se licencia retroactivamente por pagar después. No comprar ni generar mediante cuenta del usuario sin autorización.
- Guardar por pista identificador, prompt, fecha, proveedor, plan activo al generar, términos/justificante, restricciones, archivo y SHA256. Usar ruta local para justificantes sensibles; no publicar recibos en Git.
- No usar voces clonadas sin permiso; comprobar condiciones de TTS y conservar procedencia. Música y efectos deben permitir el uso comercial previsto.
- Mezclar voz por encima de música; evitar clipping, saltos y loops audibles. Revisar subtítulos y pronunciación española; comprobar sincronía y niveles.
- Si falta prueba de derechos, bloquear publicación; usar silencio para prototipo o audio debidamente autorizado.

Entregable: manifiesto de audio, archivos locales, niveles medidos y estado de revisión. Consultar https://suno.com/terms y https://help.suno.com/ .
