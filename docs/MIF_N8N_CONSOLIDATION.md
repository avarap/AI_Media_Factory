# MIF · auditoría y consolidación de n8n — 18/12/2026

Fuente: export JSON privado entregado por Toni, analizado localmente sin ejecutar workflows ni leer credenciales. No subir el export a este repo público. No acceso a instancia viva, historial de ejecuciones ni estado de tablas. Los resultados son estáticos a fecha del export.

## Inventario comprobado

| Grupo | Total | Activos |
|---|---:|---:|
| Muscle In Frames | 39 | 1 |
| AI Shorts (otro pipeline) | 5 | 5 |
| AI Series | 1 | 1 |
| Total export | 45 | 7 |

MIF: 375 nodos; 38 workflows inactivos, uno activo (Operador de borradores). Los 39 tienen un disparador manual, el operador además webhook. No hay nodos Execute Workflow dentro de MIF. Esto no demuestra ausencia de dependencias externas (webhooks, ficheros, cron, llamadas HTTP o ejecuciones históricas).

### Familias reales
| Familia | Cantidad | Acción propuesta |
|---|---:|---|
| Subida privada estándar, 7 nodos | 19 | Consolidar en uno tras piloto; 5 Desde cero, 6 Enero, 4 largos Reto y 4 Shorts Reto |
| Subida Full Body antigua, 5 nodos | 1 | Conservar temporalmente; candidato a retirar tras migrar |
| Portada/pistas/material por paquetes | 7 | Separar metadatos/miniaturas y subtítulos, iterar por registro |
| Control/verificación de pistas | 8 | Inventario y QA reutilizables |
| Inventario | 2 | Unificar en consulta parametrizada |
| Lectura de métricas | 1 | Conservar como origen de datos, ampliar con autorización |
| Operador Hermes | 1 | Conservar activo sin duplicar |

La agrupación clasifica los 39 workflows, contando el antiguo Miniatura y SRT dentro de los 7 paquetes; Control/verificación incluye Consultar pistas y Verificación privada. Las 4 parejas de nombres repetidos (Reto 21 y Desde cero, Control y Portada y pistas) **no** son duplicados exactos: distintas piezas, nodos y destinos.

### Evidencia de parametrización
Los 19 de siete nodos comparten tipos/versiones, nombres y conexiones exactas: Inicio manual → Canal → Inventario → Comprobar canal y duplicados → Leer MP4 → Solo privado → Verificar privacidad. Los únicos parámetros que varían son jsCode del control, ruta del MP4, título y opciones del nodo YouTube (descripción, tags y otros campos); todos tienen privacidad private. El control verifica canal concreto y título, exige inventario no vacío sin nextPageToken, por lo que bloquea listados paginados. No depende de hash final o aprobación ligada al artefacto. No reejecutar uploads existentes.

En el Operador Hermes, webhook → tabla de encargos es una rama independiente; la rama manual de diagnóstico no alcanza la subida desde Validar vídeo y el nodo YouTube está deshabilitado. Hay conexiones residuales en la rama aislada de subida: mantener deshabilitada, no reconectar. No desactivar el operador de borradores.

### Reto 21
En el export existen largo04–largo07 (rutinas de 15 min), dia04–dia07 (Shorts), dos controles y dos paquetes de publicación de portada/pistas. No se encontraron workflows de días 1–3 o 8–21 por nombre; no demuestra inexistencia de videos/recetas. Las capturas previas de Studio mostraban 3 largos públicos y 4 privados asociados al reto, pendiente reconciliar IDs y estados. **No se necesitan 28 nuevos workflows para días 8–21**. Necesitamos recetas de contenido y registros de producción.

| Día | Tema largo observado | Short observado |
|---|---|---|
| 4 | Movilidad de pie | Giro sin mover cintura |
| 5 | Espalda y hombros | Remo vs apertura |
| 6 | Abdomen y coordinación | Rodilla alterna |
| 7 | Descanso activo | Paso lateral |
| 8–21 | Pendiente definir / comprobar recetas | Pendiente definir |

## Arquitectura objetivo (no implementada)
No crear otro scheduler. Estudio/n8n → API y cola existentes → worker → QA / manifiesto → aprobación humana → preparación de subida privada. PostgreSQL projects.ai_media_factory como estado persistente; no acceder desde modelo ni hacer DDL sin revisión y backup. Hermes solo genera briefs y reporta bloqueos. Las subtareas se parametrizan mediante receta validada, no comandos arbitrarios ni rutas aportadas por el modelo.

1. **Operador de borradores** (existente, conservar).
2. **Production dispatch** (reusar API /v1/jobs/custom para largos y adaptador de Shorts cuando exista; idempotencia).
3. **Job status / QA** (reusar GET /v1/jobs/{id}; no convertir DRAFT en READY por éxito técnico).
4. **Upload private** (un solo flujo; revisión humana y hash final, desactivado por defecto).
5. **Metadata / thumbnail** (título y descripción por idioma, miniatura apta, destino autorizado).
6. **Captions / audio** (SRT + pistas lingüísticas; subida manual de audio en Studio hasta confirmar contrato API oficial soportado; no automatizar navegador ni eludir verificación).
7. **Inventory / analytics** (lectura paginada, canal permitido explícito y separación pagado/orgánico/YPP).

El número final puede variar. No retirar flujos hasta probar dependencias, equivalencia y rollback. AI Shorts y AI Series quedan fuera de alcance.

## Contrato de encargo propuesto
Un registro por pieza, no por ejecución. Ejemplo conceptual sin IDs reales:

```json
{
  "series": "reto-21",
  "day": 8,
  "format": "long",
  "language": "es",
  "recipe_ref": "REVIEWED_RECIPE_ID",
  "idempotency_key": "reto21-d08-long-es-v1",
  "state": "PLANNED"
}
```

Estados conceptuales: PLANNED → DRAFT → REVIEWED (técnica/licencias/autoridad) → READY → UPLOADED_PRIVATE → PUBLISHED (solo Toni). Reconciliar con los estados reales de la cola antes de implementar. Vincular aprobación al SHA-256 del MP4, SRT y assets; el payload no puede autoaprobarse. Resolver rutas desde directorio permitido y manifiesto de worker; no aceptar rutas arbitrarias ni shell. Guardar resultado de subida (ID YouTube) transaccionalmente y si petición falla con respuesta ambigua, reconciliar inventario antes de reintentar. No deduplicar solo por título; paginar y comprobar canal y estado. Mantener notifySubscribers=false y private para pruebas; cualquier publicación pública requiere revisión y autorización separadas.

### Plan de migración (reutiliza V03/H06/H09/G07/G08)
- [ ] M1: inventario privado de los 21 días con ID YouTube, estado, receta, hash y archivos existentes. Días 8–21: no generar hasta disponer de catálogo revisado.
- [ ] M2: completar contrato de cola Shorts y prueba real offline de #30; aunque #30 esté fusionada, no hay evidencia de render real en este export.
- [ ] M3: crear un workflow genérico inactivo y modo dry-run que falle ante ID inválido, canal incorrecto, hash distinto, archivo fuera del directorio o ausencia de aprobación. Probar paginación y respuesta ambigua con mocks; no subir nada en pruebas.
- [ ] M4: probar con una pieza nueva de día 8 solo tras autorización explícita, no duplicar piezas de 4–7. Verificar resultado privado, procesamiento, subtítulos y hash; prueba de error y reanudación. Los largos y Shorts usan la misma etapa de subida.
- [ ] M5: preparar paquetes de metadatos/SRT por locale, voz inglesa sincronizada y misma animación, probar una traducción en Studio; audio multilingüe manual mientras no haya contrato oficial confirmado. Mantener original español.
- [ ] M6: archivar los 19 flujos específicos solo después de comprobar ausencia de dependencia y equivalencia; export privado de rollback, sin borrar historial; migrar otros paquetes por familias.
- [ ] M7: tres ciclos privados completos, métricas y feedback. Actualizar inventario n8n/DB solo tras permisos y pruebas.

## Verificación y límites
Analizado JSON con Python: conteos, agrupación por tipos/versiones, igualdad de conexiones de 19 flujos, campos de parámetros variables, presencia de nodos deshabilitados y grafo del operador. No se ejecutó n8n, no se verificó producción, no se importó ni activó ningún flujo. El export contiene configuración privada y se conserva fuera de GitHub. Este documento es diseño/plan, no un workflow listo para importar.
