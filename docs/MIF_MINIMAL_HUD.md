# HUD mínimo multilingüe — Desde cero (18/12/2026)

Toni pide reducir los textos visuales. Se ha identificado el compositor real de la edición en el commit 5a83c8e, `channels/MuscleInFrames/editions/desde_cero/film.py`. No es el generador genérico longform.

## Diseño piloto
- Eliminar «Desde cero», «Cámara A/B», los nombres/indicaciones fijos de ejercicio, los textos de fase y las etiquetas «Bloque/Restante». Mantener solo marca, iconos, cuenta de ronda/ejercicio, los dos temporizadores y progreso global.
- Separar descanso (Ⅱ) de demostración siguiente (Ⅱ →) y actividad (▶); flechas de calentamiento/vuelta a la calma; verificar comprensión sin sonido y sin depender solo del color.
- Dos personajes ampliados y centrados, área inferior reservada para SRT opcional. Conservar todas las instrucciones, advertencias, tiempos y nombres ya contenidos en voz/subtítulos. No reescribir los cues ni alterar el reloj.
- SRT externo en lugar de subtítulos impresos. No eliminar la opción de subtítulos accesibles. Preparar traducciones como pistas independientes. YouTube no cambia los píxeles por idioma; no duplicar vídeos ya publicados.
- Shorts intactos (ganchos y textos tienen otra función). Modo legacy intacto. Piloto opt-in; no asumir que es la configuración final de todos los largos.

## Prueba GEEKOM (sin modificar archivos originales)
Usar el contenedor e imagen originales de la edición, con las monturas aprobadas: /work debe ser production/cero01/work, /work/b las placas de cámara B, catálogo/placas/reviews en las rutas existentes. No montar credenciales. Mantener el PYTHONPATH original con edición desde_cero, utilidades de enero y raíz del canal/repo. En el contenedor, desde el checkout de esta rama, ejecutar el script film.py con:

```bash
python /ruta/al/repo/channels/MuscleInFrames/editions/desde_cero/film.py full \
  --minimal-hud --source-dir /work/full --output-dir /work/full-minimal-preview
```

Sustituir la ruta del script por la real del contenedor. El destino debe ser inexistente; el modo copia timing.json y voice.srt, recompone los bucles desde las placas ya existentes y un master mudo sin subtítulos incrustados. No invoca Blender. No tocar /work/full. El master antiguo no se reutiliza porque contiene textos. Dentro de /work (o en host usando rutas equivalentes), multiplexar para revisar con audio ES:

```bash
ffmpeg -n -i /work/full-minimal-preview/master.mp4 \
  -i /work/full/mix.m4a -map 0:v:0 -map 1:a:0 -c copy \
  /work/full-minimal-preview/review-es.mp4
```

Validar que la mezcla ES corresponde a la misma rutina y 900 s antes del mux. Probar EN v3 solo después si interesa. Revisar visualmente todas las fases, imágenes enteras, cronómetros, pausas, cues en TV y móvil, audio/derechos; no publicar. Conservar el SRT `voice.srt` y después generar pistas externas según idioma.

## Evidencia
4/4 Python `python -m unittest discover -s tests -p 'test_desde_cero*.py' -v`; render de 16 s con FFmpeg 7.1.6 real y placas sintéticas simuladas en scratch, 384 cuadros, 720p, decode final, timings intactos, no texto español incrustado en ASS, archivo original protegido y rechazo de destino existente. No prueba visual/reconstrucción real de GEEKOM. Revisión humana y prueba de activos reales pendientes; mantener PR DRAFT, no desplegar ni publicar.
