# AI Media Factory

[Abrir MuscleInFrames en GEEKOM](http://192.168.1.6:8091/) desde la LAN o desde Homepage → Desarrollo e IA. Pulsa una animación para verla y usa + para añadirla. Ajusta el orden y los tiempos o elige una plantilla de 15 minutos. Para generar y consultar producciones, consulta la [guía de acceso](docs/DEPLOY_FACTORY.md).

## Estructura

- [MuscleInFrames](channels/MuscleInFrames/) contiene Blender V3, el renderer CPU y la marca local en brand/.
- [factory](factory/) contiene API, cola y worker compartidos.
- [infra](infra/) contiene Docker, SQL, despliegue, scripts y flujos de n8n.
- tests/ cubre los servicios y el renderer. out/ guarda resultados locales.

Prototipo CPU: render procedural original de un Short de fitness, sin API ni GPU. No es un video aprobado para publicar.

## Ejecutar en Linux (GEEKOM)

    sudo apt-get install ffmpeg fonts-dejavu-core python3-venv
    python3 -m venv .venv
    . .venv/bin/activate
    pip install -r channels/MuscleInFrames/renderer/requirements.txt
    python -m unittest discover -s tests -v
    python channels/MuscleInFrames/renderer/render.py --output out/curl-demo.mp4

## Docker

    docker build -f infra/docker/Dockerfile -t amf:dev .
    mkdir -p out
    docker run --rm --entrypoint python amf:dev -m unittest discover -s tests -v
    docker run --rm --user "$(id -u):$(id -g)" -v "$PWD/out:/app/out" amf:dev --output out/curl-demo.mp4

Salida: MP4 H.264, 720x1280, 24 fps, 30 s, 6 repeticiones, sin audio. El render valida resolución, codec y duración con ffprobe. No incluye material ajeno salvo dependencias y fuente del sistema. Marca provisional Motion Lab, no verificada como marca disponible. Animación lateral con trayectoria de la mancuerna; requiere revisión de biomecánica y mejora visual antes de publicar. No se afirma que exista aprobación ni ingresos de YouTube.

Consultar BACKLOG.md y AGENTS.md antes de ampliar.

## Orquestación y web local

Base PostgreSQL existente: `projects`, esquema `ai_media_factory`. Ver [guía de despliegue](docs/DEPLOY_FACTORY.md), [asignaciones](docs/AGENT_ASSIGNMENTS.md) y [estado](docs/ORCHESTRATION_STATUS.md). La API y el worker de entrenamientos están desplegados en GEEKOM.

## Producción local de fitness
La referencia actual es [V3 por capas](channels/MuscleInFrames/blender/V3.md). Los prototipos 2D y las comparativas
anteriores se mantienen para reproducir resultados. V3 es una elección estética y sigue pendiente
la aprobación editorial y técnica.

## Vídeos largos en Docker Linux

El [generador de Hombros y Full Body](docs/LONGFORM.md) usa las placas V3 ya renderizadas y genera voz española, SRT, reloj, maestro, mezcla y manifiesto. Admite ejecución independiente y desde el worker de compose.workouts.yml.

## Rutinas de 15 minutos

Abrir [el ensayo de tiempos](channels/MuscleInFrames/routines/preview.html) en un navegador local. Incluye siete borradores, dos vueltas de cuatro bloques y selector de material. Jueves y domingo son sin carga en ambos modos. El ensayo carece de animaciones y audio. Validar las transiciones, el equipo disponible y la técnica antes de grabar.

    node --test channels/MuscleInFrames/routines/week.test.js

## Operación cotidiana y crecimiento
- [Paso a paso Hermes y n8n](docs/HERMES_USER_GUIDE.md): usar el consumidor de borradores existente, revisión y handoff a Estudio/cola.
- [Plan de crecimiento vigente](docs/MIF_GROWTH_SPRINT.md): calendario condicionado a QA, métricas orgánicas frente a promociones y YPP; sin gasto ni publicación automáticos.
