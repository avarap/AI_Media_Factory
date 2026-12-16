# Empieza en enero · 2027

Dos sesiones de iniciación y cuatro explicaciones verticales en español. La primera vuelta comienza en 02:00 y acaba en 06:00. El objetivo inicial es probar esa vuelta y decidir si continuar. El montaje ofrece dos vueltas más, descansos con vista del siguiente ejercicio y vuelta a la calma.

| Pieza | Material | Contenido |
|---|---|---|
| piernas | Silla estable sin ruedas | Sentarse y levantarse, talones de pie, sentadilla y talones sentado |
| brazos | Mancuernas ligeras y pared | Martillo, extensión en pared, curl de bíceps y extensión posterior |
| silla | Silla | Usar el asiento como referencia para la sentadilla |
| talones | Silla y apoyo | Dos posiciones para elevar los talones |
| agarre | Mancuernas | Diferencia entre el curl convencional y el martillo |
| pared | Pared | Ajustar la inclinación durante la extensión de tríceps |

## Reproducción privada

Usar la imagen de montaje de GEEKOM con Python, FFmpeg, Pillow, Kokoro y DejaVu Sans. Montar esta carpeta en `/src`, la biblioteca de voces y placas en `/library`, motion en `/motion_plates` y motion/reviews en `/reviews`, todo en lectura. Solo la carpeta de trabajo **nueva y vacía** en `/work` y el directorio temporal de pronunciación necesitan escritura. Definir `PYTHONPATH=/app:/src`. Ejecutar sin red.

```sh
python -B /src/series.py
python -B /src/picture.py piernas brazos silla talones agarre pared
python -B /src/sound.py piernas brazos silla talones agarre pared
python -B /src/finish.py piernas brazos silla talones agarre pared
```

La banda instrumental se sintetiza en NumPy sin muestras externas. Piernas usa 128 BPM y brazos 132 BPM. Cada carpeta conserva por separado voz, música, señales, mezcla y maestro mudo. Para modificar solo el sonido, copiar los originales a otra carpeta de trabajo, repetir sonido y empaquetado y comprobar la huella de imagen. Para cambiar el texto narrado se debe rehacer también la composición de los subtítulos.

Las exportaciones de `package` son borradores. El código de producción no sube vídeos. En GEEKOM las copias de revisión están en `MuscleInFrames/Entrenamientos/Enero-2027` dentro de Filebrowser. Consultar los recibos de n8n y comprobar el canal antes de repetir una operación. La revisión de técnica, audio y aprobación final para publicación pública sigue pendiente por huella.
