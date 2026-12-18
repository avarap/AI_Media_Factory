# Muscle In Frames · instalación por lotes (piloto)

Basado en la CLI 2.49.9 comunicada por Toni. El instalador solo crea seis workflows manuales e inactivos, nunca importa el backup completo ni modifica credenciales, contenedores, DB o workflows previos intencionalmente. No necesita clave n8n. Usa la CLI local del contenedor autorizado. ID de proyecto y carpeta son parámetros locales, no se versionan.

## Alcance del paquete
- Metadata y SRT/guion de voz (PR #33, Ollama gemma4:12b instalado).
- Despacho de **largos** y consulta de estado (contratos /v1/jobs/custom y /v1/jobs/{id} comprobados contra la revisión dd9657270f32 desplegada). Configurar credencial Header Auth existente de AMF en los nodos HTTP, no introducir token en JSON. La receta se valida también en API contra catálogo. El flujo requiere confirmación manual y clave idempotente.
- No se importan demo, rama manual antigua, operadores existentes ni las 39 copias antiguas. Incluye WF 08 para solicitar audio localizado DRAFT (confirmación manual; requiere API/worker compatible) y WF 09 para investigar YouTube por OAuth de solo lectura (no persistir resultados). No se incluyen Shorts, subida privada genérica o miniaturas todavía: requieren contratos/QA y pruebas adicionales. No se declara pipeline completo.

## Uso en GEEKOM
Desde el checkout revisado del repositorio ejecutar. Para recargar el lote sin sobrescribir una instalación previa, usar el mismo sufijo nuevo en preflight y apply:

```bash
bash infra/n8n/install.sh --project-id ID_DEL_PROYECTO --revision 20261218-r2
```

Por defecto solo comprueba CLI, exporta a un temporal, valida manifiesto y detecta colisiones por nombre o ID en toda la instancia; no importa nada. Comprobar salida. Si es correcta, ejecutar:

```bash
bash infra/n8n/install.sh --project-id ID_DEL_PROYECTO --revision 20261218-r2 --apply
```

Guarda export privado y nuevos IDs en ~/mif-n8n-backups (no versionar), importa con --activeState=false, exporta de nuevo y coteja los grafos existentes y los nuevos IDs. Si hay fallo o concurrencia, parar y revisar; **no repetir a ciegas**. Si ya hay un nombre/ID, incluso de una ejecución parcial, se detiene antes de importar. La opción --revision añade un sufijo al nombre y deriva IDs nuevos deterministas: permite probar una nueva revisión en paralelo. No sustituye workflows anteriores. Si ya existe esa revisión, no repetir con otra a ciegas; revisar primero. Sin --revision usa nombres canónicos. Tras validar los nuevos, archivar manualmente solo los reemplazados y conservar el operador activo.

n8n 2.49.9 CLI no ofrece --folderId. Los workflows llegan al proyecto (Personal), no garantizamos ubicación exacta. En Workflows del proyecto, localizar los seis nombres mostrados y moverlos a MuscleinFrames_new mediante menú Move. No mover el operador anterior ni tocar otros proyectos. Mantener todos los nuevos inactivos.

## Credenciales y prueba de YouTube

En WF 09 seleccionar la credencial local YouTube account en Buscar vídeos y Consultar estadísticas. No hay IDs de credencial en el repo. Ejecutar manualmente: hasta cuatro búsquedas de diez resultados recientes y una consulta de detalles (hasta 40 IDs); no se estiman Shorts ni ratios. Consultar tabla Resultados; no fijar datos ni almacenar exportaciones sin gestionar su caducidad. Si error OAuth, verificar scopes de lectura y API habilitada, sin copiar secretos al repo. Las ejecuciones manuales y resultados no se guardan deliberadamente. WF 08 requiere credencial AMF y API/worker ya compatibles; mantener confirm_enqueue=false hasta validación autorizada.

## Conectividad (solo lectura)
```bash
docker exec geekom-n8n node -e 'fetch("http://geekom-ollama:11434/api/tags").then(r=>{if(!r.ok)throw Error(r.status);return r.json()}).then(j=>console.log(j.models.some(m=>m.name==="gemma4:12b"))).catch(e=>{console.error(e.message);process.exitCode=1})'
docker exec geekom-n8n node -e 'fetch("http://amf-api:8000/health").then(r=>{console.log(r.status);if(!r.ok)process.exitCode=1}).catch(e=>{console.error(e.message);process.exitCode=1})'
```

Si DNS no funciona, revisar redes Docker y endpoint interno autorizado; no cambiar redes sin revisión ni exponer API/Ollama. Comprobar traducciones con muestras antes de producir, según [guía](../../docs/MIF_TRANSLATIONS.md). Para largos, usar catálogo aprobado de Estudio para IDs, no nombres libres. El resultado "succeeded" sigue siendo DRAFT. No publicar desde n8n. No ejecutar el largo hasta aprobar receta y tener hueco libre en cola.

## Rollback
Consultar new_ids.json del backup y, desde UI, archivar **solo** los nuevos workflows de ese lote después de verificar IDs y estado. No restaurar la exportación global sobre producción, no borrar los antiguos, no usar import de credenciales. Si falla import parcialmente, consultar los IDs realmente creados. No hay rollback destructivo automatizado.

## Pruebas y estado
Preflight/validación del manifiesto y pruebas locales con mocks. El 18/12 Toni ejecutó importación real de revisión 20261218-r2 en GEEKOM (n8n 2.49.9): 49 workflows anteriores, 6 nuevos inactivos, backup privado creado y verificación de grafos anteriores sin cambios. WF 09 OAuth probado por Toni el 18/12: salida JSON válida con 30 IDs únicos; no se versiona el payload. Pendientes: mover a carpeta, validar traducción y credenciales AMF; integración API/worker de audio requiere validación separada. No activar ni retirar antiguos hasta validación.
