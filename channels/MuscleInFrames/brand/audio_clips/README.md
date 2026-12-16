# Clips de audio de VoiceStudio (`brand/audio_clips/`)

Este directorio almacena los clips de locución pre-renderizados y ajustados desde **VoiceStudio** para las frases estructurales reutilizables entre rutinas de **Muscle In Frames**.

## Formato recomendado

- **Contenedor / Códec**: WAV PCM (`pcm_s16le` o `pcm_s24le`)
- **Frecuencia de muestreo**: `44100 Hz` o `48000 Hz`
- **Canales**: Mono (preferido para locución) o Estéreo
- **Sonoridad objetivo**: Normalizado a **`-16 LUFS`** (True Peak `<= -1.5 dBTP`) para mantener consistencia con el pipeline de mezcla en FFmpeg.

> Si un archivo listado en `brand/channel_voice.json` no existe en este directorio, el ensamblador hace *fallback* automático a Kokoro TTS (`tts_clips/<id>.wav`).

## Clips estructurales esperados

| Archivo | Uso en la plantilla (`channel_voice.json`) |
|---|---|
| `hook_intro.wav` | Gancho inicial (00:00): 15 minutos, sin saltos y a tu ritmo |
| `hook_first_round.wav` | Meta inicial: completar la primera vuelta de 4 minutos |
| `calentamiento_inicio.wav` | Inicio del calentamiento articular (00:32) |
| `calentamiento_movilidad.wav` | Movilidad de brazos y respiración en el calentamiento |
| `calentamiento_formato.wav` | Explicación del formato 36 s trabajo / 24 s descanso y seguridad |
| `calentamiento_cuenta_atras.wav` | Cuenta atrás en `112.0 s` antes de la Vuelta 1 |
| `vuelta1_resaltado_v3.wav` | Referencia al resaltado muscular V3 en pantalla |
| `vuelta1_control_ritmo.wav` | Recordatorio de técnica limpia y control frente a velocidad |
| `vuelta1_fin_descanso.wav` | Cierre de la primera vuelta e hidratación |
| `descanso_24s.wav` | Descanso estándar de 24 segundos |
| `descanso_24s_hombros.wav` | Descanso con foco en relajar hombros y aliento |
| `descanso_respiracion.wav` | Descanso con respiración nasal y exhalación lenta |
| `vuelta2_segunda_camara.wav` | Referencia al segundo ángulo de cámara en Vuelta 2 |
| `vuelta2_respiracion_fluida.wav` | Foco en respiración continua durante el esfuerzo |
| `vuelta2_fin_descanso.wav` | Transición entre Vuelta 2 y Vuelta 3 |
| `vuelta3_cierre_control.wav` | Adaptación de recorrido ante fatiga en Vuelta 3 |
| `vuelta3_mitad_final.wav` | Ánimo en la recta final de Vuelta 3 |
| `vuelta3_recta_final.wav` | Últimos segundos de trabajo de la sesión |
| `vuelta3_fin_trabajo.wav` | Celebración al completar las tres vueltas |
| `vuelta_calma_inicio.wav` | Inicio de la vuelta a la calma (14:00) |
| `vuelta_calma_relajacion.wav` | Relajación de cuello, hombros y respiración |
| `vuelta_calma_reflexion.wav` | Invitación a guardar la sesión para repetirla |
| `cta_final.wav` | Llamada a la acción final hacia la siguiente rutina |
