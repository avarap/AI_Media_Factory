# Evidencia de ejecución — 2026-12-14

Commit del renderer: e5fa8481c1fd7b927351ac46034a347dc016d044.

Prueba en entorno Linux de ChatGPT, no GEEKOM ni Docker. Se copiaron render.py y tests/test_render.py desde el contenido de la rama y se verificaron hashes Git de ambos archivos contra el árbol remoto:
- render.py: 1e6794544ef41a49097363f116e370d2cc0d4d37
- tests/test_render.py: 8a9794ddad650cd474601874ac9f35564c1bc393

Pillow 12.3.0, FFmpeg/ffprobe y fuente DejaVu Sans disponibles.

Comandos:
    python -m unittest discover -s tests -v
    /usr/bin/time -f 'elapsed=%e maxrss=%M KB' python render.py --output /mnt/data/fitness_curl_demo.mp4
    ffprobe -v error -show_entries stream=codec_name,width,height,avg_frame_rate,nb_frames:format=duration,size -of json /mnt/data/fitness_curl_demo.mp4

Resultados: 3 tests OK (0,053 s); render OK (10,41 s; RSS máximo 210968 KB según time); H264, 720x1280, 24 fps, 720 frames, 30,000 s, 430948 bytes. Sin audio. Estos tiempos no predicen el GEEKOM.
Pendiente: build Docker, prueba GEEKOM, inspección visual completa y revisión técnica/biomecánica. El MP4 es un prototipo NO PUBLICABLE.
