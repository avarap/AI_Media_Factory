# Flexión de pared · piloto privado · 17/12/2026

MIF-pilot-001, variante vertical de la rutina de 440 s. DRAFT. YouTube ctOxSeOg41k, canal Muscle In Frames, private, processed, processing succeeded. No repetir subida. Sin aprobación técnica profesional ni autorización para hacer público. El archivo local dura 20 s, la API indicó PT21S.

## Ejecución reproducible

1. Usar un directorio de trabajo exclusivo bajo el volumen compartido de shorts, propiedad del usuario del worker y legible por n8n. Conservar los entregables anteriores en otro directorio. Copiar el JSON de estado de Hermes como draft.json, config/hermes/wall-short.json como recipe.json y factory/wall_short.py como render.py. Verificar coincidencia de ID, movimiento y gancho. Solo cubre wall y las 37 placas femeninas V3.
2. En la copia de trabajo del operador n8n, la rama manual usa el directorio del piloto. Para otro trabajo ajustar las rutas al directorio nuevo. La plantilla infra/workflows/n8n/hermes-render-branch.json se conserva para recuperación. Sustituir __JOB_DIR__ y __HEADER_AUTH_ID__ en privado, reutilizar la rama manual, no crear un workflow por pieza. No incluye YouTube. No activar subidas en el cron.
3. Preparar el worker temporal en GEEKOM. JOB y LIBRARY son rutas absolutas locales al directorio exclusivo y a la biblioteca autorizada v3-7ede7e48. El modelo está en la biblioteca, no se descarga. El proceso espera hasta 300 s un WAV nuevo.

```sh
docker run --rm --network none --read-only --user 1000:1000 --cpus=5 --memory=5g \
  --tmpfs /tmp:exec,size=128m -e HOME=/tmp -e PYTHONPATH=/app -e WAIT_FOR_N8N=1 \
  -w /work -v "$JOB:/work" -v "$LIBRARY:/library:ro" --entrypoint python amf-longform:v1 render.py
```

4. Ejecutar el disparador manual mientras el worker espera. n8n valida el contrato, usa el gancho y el título, solicita la voz y escribe test.wav. POST /generate devuelve WAV aunque OpenAPI anuncie JSON. El worker genera local-test.mp4 con la frase de prueba y short.mp4 con locución completa independiente. FFmpeg decodifica ambos antes de escribir qa.json. n8n espera 45 s y verifica el informe. Si expira, comprobar el informe y la ejecución antes de volver a sintetizar. No usar simultáneamente el mismo directorio. No hay un worker de render permanente ni claim distribuido para esta rama.
5. Revisar imagen y audio, comparar hash y confirmar privacidad por separado. La versión activa del cron no cambia. La subida puntual se realizó manualmente desde el borrador n8n tras autorización y se dejó desconectada y deshabilitada. No importar referencias privadas de OAuth ni programar la subida.

## Evidencia

- n8n 208 y GEEKOM. Entrada VoiceStudio 0.5.7 sin clonación. [OmniVoice](https://huggingface.co/k2-fsa/OmniVoice) tiene pesos CC-BY-NC, prueba interna excluida del archivo subido. Voz final [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) ef_dora, tres tonos sintetizados, sin música. Composición original sobre placas locales. Subtítulos integrados y archivo SRT separado.
- FFmpeg y ffprobe, H.264 yuv420p 1080×1920, 480 cuadros a 24 fps, AAC 48 kHz. Decodificación completa, -17,2 LUFS y pico real -2,0 dB. Revisión de ocho muestras visuales y escucha completa. Se corrigió el conteo con tonos en 12, 13 y 14 s. Sin cambios en ComfyUI ni nuevos renders de Blender.
- SHA-256 local, GEEKOM y n8n coincidente 3b83f011836d9c56543b1b88d2397db01e4476f35621ab778e77ec5195fa71df. Consulta previa de 25 vídeos sin título duplicado. Ejecuciones 212 comprobación, 213 subida única sin notificaciones y 214 confirmación de privacidad y procesamiento. Copia archivada fuera de Git.
