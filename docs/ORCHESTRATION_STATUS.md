# Estado de producción

Atlantis conserva Blender V3. En GEEKOM, la [API y el worker](DEPLOY_FACTORY.md) admiten la demo de curl y las rutinas de Hombros y Full Body. La interfaz requiere token y el puerto del host está ligado a loopback. n8n y las actualizaciones automáticas siguen pendientes.

Las 10 pruebas de servicio pasaron en Atlantis con PostgreSQL 16 temporal. Incluyen el cambio de restricción, la cola de entrenamientos, autenticación e idempotencia. GEEKOM utiliza la base projects existente.

Desde la raíz, usar un nombre de proyecto exclusivo para la prueba. No conectar esta red interna a servicios reales.

    docker compose -p amf-disposable -f infra/docker/compose.test.yml up --build --abort-on-container-exit --exit-code-from tests
    docker compose -p amf-disposable -f infra/docker/compose.test.yml down

El reparto con Antigravity y Gemini es una propuesta pendiente de aceptación. Ver [coordinación](coordination/MULTI_AGENT.md).
