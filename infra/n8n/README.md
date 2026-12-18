# Muscle In Frames · instalación por lotes (piloto)

Basado en la CLI 2.49.9 comunicada por Toni. El instalador solo crea cuatro workflows manuales e inactivos, nunca importa el backup completo ni modifica credenciales, contenedores, DB o workflows previos intencionalmente. No necesita clave n8n. Usa la CLI local del contenedor autorizado. ID de proyecto y carpeta son parámetros locales, no se versionan.

## Alcance del paquete
- Metadata y SRT/guion de voz (PR #33, Ollama gemma4:12b instalado).
- Despacho de **largos** y consulta de estado (contratos /v1/jobs/custom y /v1/jobs/{id} comprobados contra la revisión dd9657270f32 desplegada). Configurar credencial Header Auth existente de AMF en los nodos HTTP, no introducir token en JSON. La receta se valida también en API contra catálogo. El flujo requiere confirmación manual y clave idempotente.
- No se importan demo, rama manual antigua, operadores existentes ni las 39 copias antiguas. No se incluyen Shorts, doblaje final, subida privada genérica, inventario YouTube o miniaturas todavía: requieren contratos/QA y pruebas adicionales. No se declara pipeline completo.

## Uso en GEEKOM
Desde una copia de revisión de la rama PR #33 (no el directorio de producción) ejecutar:

```bash
bash infra/n8n/install.sh --project-id ID_DEL_PROYECTO
```

Por defecto solo comprueba CLI, exporta a un temporal, valida manifiesto y detecta colisiones por nombre o ID en toda la instancia; no importa nada. Comprobar salida. Si es correcta, ejecutar:

```bash
bash infra/n8n/install.sh --project-id ID_DEL_PROYECTO --apply
```

Guarda export privado y nuevos IDs en ~/mif-n8n-backups (no versionar), importa con --activeState=false, exporta de nuevo y coteja los grafos existentes y los nuevos IDs. Si hay fallo o concurrencia, parar y revisar; **no repetir a ciegas**. Si ya hay un nombre/ID, incluso de una ejecución parcial, se detiene antes de importar. Este es un instalador inicial, no un actualizador.

n8n 2.49.9 CLI no ofrece --folderId. Los workflows llegan al proyecto (Personal), no garantizamos ubicación exacta. En Workflows del proyecto, localizar los cuatro nombres mostrados y moverlos a MuscleinFrames_new mediante menú Move. No mover el operador anterior ni tocar otros proyectos. Mantener todos los nuevos inactivos.

## Conectividad (solo lectura)
```bash
docker exec geekom-n8n node -e 'fetch("http://geekom-ollama:11434/api/tags").then(r=>{if(!r.ok)throw Error(r.status);return r.json()}).then(j=>console.log(j.models.some(m=>m.name==="gemma4:12b"))).catch(e=>{console.error(e.message);process.exitCode=1})'
docker exec geekom-n8n node -e 'fetch("http://amf-api:8000/health").then(r=>{console.log(r.status);if(!r.ok)process.exitCode=1}).catch(e=>{console.error(e.message);process.exitCode=1})'
```

Si DNS no funciona, revisar redes Docker y endpoint interno autorizado; no cambiar redes sin revisión ni exponer API/Ollama. Comprobar traducciones con muestras antes de producir, según [guía](../../docs/MIF_TRANSLATIONS.md). Para largos, usar catálogo aprobado de Estudio para IDs, no nombres libres. El resultado "succeeded" sigue siendo DRAFT. No publicar desde n8n. No ejecutar el largo hasta aprobar receta y tener hueco libre en cola.

## Rollback
Consultar new_ids.json del backup y, desde UI, archivar **solo** los nuevos workflows de ese lote después de verificar IDs y estado. No restaurar la exportación global sobre producción, no borrar los antiguos, no usar import de credenciales. Si falla import parcialmente, consultar los IDs realmente creados. No hay rollback destructivo automatizado.

## Pruebas y estado
Preflight/validación del manifiesto y pruebas locales con mocks, sin conexión n8n/worker real. Ver pruebas de instalación y workflows. Importación/ejecución y movimiento de carpeta pendientes en GEEKOM. Mantener PR en DRAFT.
