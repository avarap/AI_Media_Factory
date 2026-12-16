# GEEKOM · Operación de los entrenamientos

Versión inicial 70bcdb0a1c18 del servicio sobre amf-longform:v1 (96a7cb5). El directorio de producción está fuera de Git. La separación permite reinstalar el código sin sobrescribir los episodios, la biblioteca ni la configuración privada.

En el servidor, comprobar la versión antes de operar. No imprimir los archivos de entorno ni la configuración interpolada de Compose.

    cd /srv/projects/ai-media-factory
    export AMF_ROOT="$PWD"
    export AMF_RELEASE="$(cat manifests/active-release)"
    docker compose -f "code/$AMF_RELEASE/infra/docker/compose.workouts.yml" ps
    curl -fsS http://127.0.0.1:8091/ready

La versión 8633fe95d5c9 escucha en 127.0.0.1 y 192.168.1.6 por el puerto 8091. Homepage enlaza el estudio desde Desarrollo e IA. La biblioteca y el editor se pueden consultar en la LAN. Recargar la web tras actualizar. Acceso intercambia el token por una cookie HttpOnly SameSite Strict durante siete días. Conectado → Cerrar sesión revoca la sesión del navegador. La API mantiene hasta 128 sesiones en un único proceso y las invalida al reiniciar. Usar siempre el mismo host para recuperar la sesión. HTTP en la LAN transmite el token sin cifrar. Para protegerlo desde Atlantis, usar el túnel SSH y abrir http://127.0.0.1:8091 mientras esté activo.

    ssh -N -L 127.0.0.1:8091:127.0.0.1:8091 geekom

El operador autorizado obtiene el token en el servidor desde api.env por un canal privado. No incluirlo en enlaces, tickets ni capturas. db.env está reservado a la conexión de los servicios. Ambos archivos tienen modo 600. amf_service hereda los permisos del grupo amf_runtime sin LOGIN. El rol de servicio carece de permisos de aprobación sobre episodios.

El estudio ofrece rutinas personalizadas mediante POST /v1/jobs/custom y plantillas mediante POST /v1/jobs/workout/fullbody y POST /v1/jobs/workout/hombros. Usar una idempotency_key nueva por producción y repetirla solo para reintentos del mismo trabajo. GET /v1/jobs/{id}/preview sirve el MP4 del intento aceptado. La salida queda en production/exports por UUID y por intento. La biblioteca se monta en modo lectura desde library/releases/v3-7ede7e48. Solo hay un worker. Las rutinas largas usan un plazo de 20 minutos con proceso de hasta 17 min 30 s.

Tras la migración 002, aplicar 003_studio.sql con copia verificada antes de iniciar el estudio en instalaciones nuevas. En GEEKOM ya está aplicada. Añade recipe JSONB y admite workout_custom sin cambiar permisos. Conservar el esquema si hay borradores personalizados.

Para reconstruir en un nuevo host, validar la biblioteca y construir primero la imagen de [montaje](LONGFORM.md) etiquetada amf-longform:v1. Compilar Dockerfile.workouts con contexto raíz y etiqueta amf-workouts correspondiente al commit. La migración 002_workouts.sql requiere transacción, revisión del esquema y copia previa. Ya está aplicada en GEEKOM. No repetirla. Las instalaciones nuevas deben pasar también por 001_core.sql y el aprovisionamiento de roles y secretos antes del arranque.

Para actualizar, conservar el árbol anterior, esperar a que finalicen los trabajos activos y usar compose.workouts.yml con AMF_ROOT y la versión nueva en AMF_RELEASE. Validar con config --quiet, up -d --wait y /ready antes de registrar la versión. En caso de fallo volver a la última imagen saludable compatible. En el primer despliegue, detener únicamente el proyecto ai-media-factory si no hay versión anterior saludable. No eliminar datos ni revertir la restricción de tipos si ya hay trabajos largos.

## Referencia histórica de la demo de curl

El procedimiento siguiente corresponde al Compose de demostración. No usar deploy.sh ni update-main.sh para sustituir el despliegue de entrenamientos.

# GEEKOM: deploy AI Media Factory

## Shared PostgreSQL
Decision: existing database **projects**, dedicated schema **ai_media_factory**, dedicated role amf_runtime. No new persistent database or PostgreSQL container. No DDL outside this schema. Confirm exact database name, actual host/network, owner, backup, existing schema and grants first. If schema exists with unexpected objects, stop and inspect before migration. Keep the migration owner distinct from runtime. Existing database-wide or PUBLIC privileges must be audited by the DBA; dedicated schema alone is not a security boundary.

1. With authorized DBA, verify backup and connect explicitly to projects. Create dedicated schema owner and runtime login, set password securely (psql password prompt), avoid passwords in Git or shell history. Grant CONNECT on projects as needed. Ensure runtime lacks inherited roles and unintended access to other schemas. Do not revoke global PUBLIC privileges indiscriminately: could break other projects.
2. As approved migration owner, run psql -d projects -v ON_ERROR_STOP=1 -f infra/database/migrations/001_core.sql after checking current_database(). Then run infra/database/grants.sql as schema owner/DBA. Existing schemas untouched. Future migrations require review; scripts do not automatically apply DDL. For disposable tests only use database named amf_test and apply the core SQL directly, not the production migrate helper.
3. Attach existing PostgreSQL and n8n to a trusted shared Docker network if needed, after checking names and existing networks. Prefer existing network. If creating amf_shared, configure persistence in existing stacks after review; no automatic changes to unrelated services. No host database port required.
4. Save infra/docker/.env.factory.example as /srv/data/ai-media-factory/runtime.env outside Git, chmod 600. Configure DATABASE_URL ending /projects, actual PostgreSQL DNS, strong random API token (openssl rand -hex 32), UID/GID, existing trusted network and absolute output directory. Ensure output dir writable by worker. URL-encode password. Do not source env as shell.
5. On reviewed checkout: export AMF_ENV_FILE=/srv/data/ai-media-factory/runtime.env; bash infra/scripts/deploy.sh. This builds API and worker, checks DB/schema, starts services with health check and records deployed SHA. No new n8n/Postgres. Docker access equivalent to root; run under authorized operator. No Docker socket in app containers.
6. Web at 127.0.0.1:8091 by default. From another trusted machine use SSH tunnel: ssh -L 8091:127.0.0.1:8091 geekom; open http://127.0.0.1:8091. Enter API token; not stored by app. Do not expose to internet; use authenticated HTTPS reverse proxy if LAN access later approved.
7. Import two JSON workflows into existing n8n, inactive. Set HTTP Header Auth credential Authorization=Bearer TOKEN on each HTTP node. Verify internal DNS amf-api. Run enqueue and paste returned UUID into status workflow. Stable key deliberately deduplicates this demo; new distinct work requires deliberate new key. Inspect preview in web, no publication.
8. Test isolated DB queue using AMF_TEST_DATABASE_URL pointing ONLY to disposable amf_test; install infra/docker/requirements-service.txt + httpx, set AMF_TEST_SERVICE=1, run python -m unittest discover -s tests -v. Never use projects for destructive integration tests.
9. Verify render, restart/retry behavior, output hash and logs. A completed job remains DRAFT.

## Automatic updates (opt-in)
Use dedicated clean main checkout /srv/ai-media-factory (not development workspace) and the systemd example service/timer in deploy/. Only after reviewing scripts, initializing successful deployment, confirming read-only Git access, and explicitly authorizing automatic updates. Replace operator in service, install systemd units with appropriate admin rights, enable timer. Timer checks reviewed main hourly. It refuses database changes compared with deployed SHA; failed updates can be retried, no force checkout or silent migration. Review main before merging; no automatic merges. Komodo may use the same compose definition with its deployment approvals instead of systemd; don't enable both. Never store credentials in Git.

Rollback: disable timer; note previous deployed SHA from deployment logs, check out that reviewed commit in a separate clean worktree, use same env/project name, run deploy.sh. If schema changed, consult DBA first; no automatic down migration. Existing containers may have been replaced if health check failed; manual rollback required. Do not use down -v. Preserve output and DB. Restore only with explicit approval.

## GEEKOM · revisión privada del 15 de diciembre de 2026

El despliegue activo usa `infra/docker/compose.workouts.yml` con `AMF_ROOT=/srv/projects/ai-media-factory` y la versión de `manifests/active-release`. Antes de actualizar, contrastar el manifiesto con las imágenes de ambos contenedores. El 15 de diciembre el manifiesto conservaba `8633fe95d5c9` y los dos contenedores usaban `3707d5a4594b`. Para revertir el despliegue de `40cb1ed04c58` usar `3707d5a4594b` con la cola vacía y el mismo proyecto Compose. Comprobar `/ready`, los dos servicios y el catálogo antes de actualizar el manifiesto. Conservar los volúmenes y las revisiones.

El comparador usa el montaje existente de solo lectura `/motion_plates`. Dentro de `motion/comparison/v1/` se necesitan `exercises.json`, `LICENSE`, `NOTICE.md` y el fichero `revision` con el SHA de [exercises-dataset](https://github.com/avarap/exercises-dataset/tree/7455efae41b330c265e7cd4b78dfa848e7ce5ebd). El lector valida la revisión y el SHA-256 del JSON en `factory/references.py`. Mantener el aviso de medios separado de la licencia de texto. El navegador carga el GIF seleccionado desde la ruta fijada en `references.GIF_ROOT` a 180 × 180 con atribución y sin enviar la cabecera Referer. Si GitHub falla, el enlace sigue disponible. GEEKOM no descarga los GIF ni los incorpora a los vídeos.

Los códigos de `factory/references.psv` son el ID sugerido, un ID precedido de `~` para variantes o de `?` para un aspecto parcial del gesto. Cada fila explica qué mirar. Las fichas parciales no demuestran el ejercicio completo de V3. La selección manual es temporal. El panel requiere sesión y la cabecera del estudio. Si falta el catálogo externo, se puede seguir revisando el vídeo original. Cada reinicio de la API invalida las sesiones en memoria.
