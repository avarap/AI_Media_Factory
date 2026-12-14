# AI Media Factory

Primer MVP: render procedural original de un Short de fitness, sin API ni GPU. No es un video aprobado para publicar.

## Ejecutar en Linux (GEEKOM)

    sudo apt-get install ffmpeg fonts-dejavu-core python3-venv
    python3 -m venv .venv
    . .venv/bin/activate
    pip install -r requirements.txt
    python -m unittest discover -s tests -v
    python render.py --output out/curl-demo.mp4

## Docker

    docker build -t amf:dev .
    mkdir -p out
    docker run --rm --entrypoint python amf:dev -m unittest discover -s tests -v
    docker run --rm --user "$(id -u):$(id -g)" -v "$PWD/out:/app/out" amf:dev --output out/curl-demo.mp4

Salida: MP4 H.264, 720x1280, 24 fps, 30 s, 6 repeticiones, sin audio. El render valida resolución, codec y duración con ffprobe. No incluye material ajeno salvo dependencias y fuente del sistema. Marca provisional Motion Lab, no verificada como marca disponible. Animación frontal esquemática; requiere revisión de biomecánica y mejora visual antes de publicar. No se afirma que exista aprobación ni ingresos de YouTube.

Consultar BACKLOG.md y AGENTS.md antes de ampliar.

## Orquestación y web local

Base PostgreSQL existente: `proyectos`, esquema `ai_media_factory`. Ver [guía de despliegue](docs/DEPLOY_FACTORY.md), [asignaciones](docs/AGENT_ASSIGNMENTS.md) y [estado](docs/ORCHESTRATION_STATUS.md). Los servicios no se han desplegado todavía.
