# Montaje de 15 minutos en Atlantis

Desde la raíz del repositorio. La imagen de montaje usa CPU, FFmpeg, Liberation Sans, Pillow y Kokoro en español. No requiere Blender ni conecta con la API, PostgreSQL, n8n o GEEKOM. El contenedor solo necesita una biblioteca ya preparada y un directorio de resultados.

## Preparar la biblioteca una vez

En PowerShell, definir $origen con la carpeta de producción original que contiene short, phase6-muscles, hombros y fullbody-v3. El importador requiere Python 3.11 o posterior. Copia únicamente los recursos enumerados en library.py. No sobrescribe bibliotecas.

    python -B channels/MuscleInFrames/longform/library.py "$origen" out/longform/library
    New-Item -ItemType Directory -Force out/longform/runs
    docker --context desktop-linux build -f infra/docker/Dockerfile.longform -t amf-longform:v1 .

Las 481 placas son 13 series de 37 PNG. El fichero library.json registra sus SHA-256 junto con los de Cipher y los dos archivos de Kokoro. Los hashes de música y modelo se cotejan con los originales. Las placas se verifican contra el inventario generado en la importación. Conservar su huella por separado. Mantener la biblioteca fuera de Git y de la imagen. Se puede trasladar completa sin recrear las rutas de Windows.

## Generar ambas sesiones

    $opciones = @('--rm','--network','none','--cpus','6','--memory','4g','--user','1000:1000','--read-only',
        '--tmpfs','/tmp:rw,exec,nosuid,nodev,size=512m','-e','HOME=/tmp',
        '--mount',"type=bind,source=$PWD/out/longform/library,target=/library,readonly",
        '--mount',"type=bind,source=$PWD/out/longform/runs,target=/out")
    foreach ($sesion in 'hombros','fullbody') {
        $id = [guid]::NewGuid().ToString('N')
        docker --context desktop-linux run @opciones amf-longform:v1 $sesion --output "/out/$sesion-$id"
        if ($LASTEXITCODE -ne 0) { throw "Falló $sesion" }
    }

Ejemplo equivalente en un host Linux de pruebas con los dos directorios ya preparados y permisos de escritura del usuario local en runs.

    docker build -f infra/docker/Dockerfile.longform -t amf-longform:v1 .
    docker run --rm --network none --cpus 6 --memory 4g --user "$(id -u):$(id -g)" --read-only \
      --tmpfs /tmp:rw,exec,nosuid,nodev,size=512m -e HOME=/tmp \
      -v "$PWD/out/longform/library:/library:ro" -v "$PWD/out/longform/runs:/out" \
      amf-longform:v1 fullbody --output /out/fullbody-001

eSpeak carga una copia temporal de su biblioteca compartida. Por eso se permite ejecución en la memoria temporal privada. El acceso a Internet solo se necesita para construir la imagen con sus dependencias.

## Qué revisar

- recipes/*.json contiene el guion y los bloques. Los pilotos duran 900 segundos y comparten una introducción de 30 segundos y trabajo entre 05:30 y 13:30. Los límites de avisos y fundidos son específicos de este formato.
- timeline.json conserva la receta exacta. voice.wav, chimes.wav y voice.srt se generan localmente. titles.ass incluye rótulos, subtítulos, progreso y cronómetros.
- master.mp4 conserva el vídeo sin audio. El cierre incluye el crédito de Cipher en pantalla. Para otro tema, revisar también el cierre y credits.txt.
- workout.mp4 es el borrador mezclado. Solo aceptar una ejecución con código cero y manifest.json. La verificación comprueba duración, formatos, número de fotogramas, decodificación completa e igualdad del flujo H.264 antes y después de mezclar. Si falla, conservar los registros y usar otra carpeta de salida.
- El estado sigue siendo DRAFT. Revisar voz, técnica, derechos y originalidad antes de publicar. No hay publicación automática.

Pruebas rápidas sin modelos ni Docker

    python -B -m unittest discover -s channels/MuscleInFrames/longform/tests -v
