# Estado de producción

Atlantis conserva Blender V3 y los recursos originales. GEEKOM es el destino previsto de la API, la cola y el montaje CPU. El worker actual solo procesa render_curl_demo. El despliegue, los permisos reales, n8n y la producción de rutinas largas siguen pendientes.

Prueba en Atlantis con Docker Linux y PostgreSQL 16 temporal. Pasaron 8 pruebas, incluida la generación y decodificación de un MP4 DRAFT con amf_runtime sin permiso de actualizar episodios. Starlette avisó de la futura retirada de httpx en TestClient. Compose de producción validado con valores de ejemplo.

Desde la raíz, usar un nombre de proyecto exclusivo para la prueba. No conectar esta red interna a servicios reales.

    docker compose -p amf-disposable -f infra/docker/compose.test.yml up --build --abort-on-container-exit --exit-code-from tests
    docker compose -p amf-disposable -f infra/docker/compose.test.yml down

El reparto con Antigravity y Gemini es una propuesta pendiente de aceptación. Ver [coordinación](coordination/MULTI_AGENT.md).
