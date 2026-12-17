# Configuración externa y generación desde Estudio / n8n

Decisión de Toni (17/12/2026): la web existente y n8n deben permitir iniciar generación sin editar Python ni depender de ChatGPT. Ambos usan la misma API/cola; Hermes propone briefs y ejecuta tareas acotadas. No duplicar renderer, scheduler ni lógica de negocio.

| Tipo | Formato canónico |
|---|---|
| Prompts y locuciones reutilizables | MD/TXT |
| Perfiles de canal, estilos y parámetros | JSON/YAML versionados |
| Brief, timeline, receta y manifiesto por trabajo | JSON validado |
| Catálogo y exportación de métricas | CSV/JSON; PostgreSQL para estado transaccional |
| Workflows ComfyUI y n8n | JSON exportado y versionado, sin credenciales |
| Configuración de despliegue | YAML; variables de entorno para rutas y endpoints locales |
| Secretos | Gestor de secretos/credenciales local, nunca Git |

Python implementa mecanismos reutilizables (validación, render, mezcla, hashing, adaptadores, seguridad); no incrusta textos editoriales, prompts, listas de ejercicios, calendarios, paletas, voces, duraciones comerciales ni URLs de servicios que puedan externalizarse. Las invariantes de seguridad, validación y tipos de trabajo permitidos permanecen en código. No permitir que configuración ejecute comandos arbitrarios, elija rutas fuera del workspace o eluda QA.

## Flujo único
Estudio web: formulario para canal, formato, tema, perfil visual, voz, duración, catálogo y modo borrador; previsualizar brief y permitir editar antes de encolar.
n8n: disparador manual o calendario autorizado -> leer configuración versionada -> solicitar brief Hermes/Ollama -> validar -> enviar a API existente -> consultar estado -> notificar revisión. Nunca montar shell a partir de texto IA ni llamar directamente al renderer desde dos sitios.
API: validar esquema, catálogo, perfiles permitidos, versión y hash de configuración; deduplicar con clave idempotente; persistir snapshot del brief efectivo para reproducibilidad. Usar contratos existentes o introducir cambios con tests y migración explícita. No asumir rutas actuales.
Worker: consumir snapshot, resolver adaptadores VoiceStudio/ComfyUI/Blender por configuración local autorizada, generar DRAFT y manifest. No publicar. PostgreSQL conserva estado, no duplicar archivos pesados en BD. Web muestra progreso, artefactos, bloqueos y revisión.

## Criterios de aceptación
1. El mismo brief enviado por web y n8n produce el mismo contrato de trabajo; duplicados no crean renders duplicados.
2. Cambiar prompt, perfil, duración o voz autorizada no requiere modificar Python ni reconstruir imagen.
3. Config inválida, IDs desconocidos y paths inseguros se rechazan antes de encolar. Sin credenciales en payload ni logs.
4. Una ejecución privada con VoiceStudio y ComfyUI opcional conserva versiones, semillas y hashes; si falta contrato, estado BLOCKED.
5. Tests de contrato, idempotencia y regresión QA; despliegue solo autorizado. Reutilizar Estudio y workflows existentes antes de crear otros.

Estado: diseño y política, no interfaz ni workflow desplegado. Próximo paso: inventariar API y workflows actuales, validar contratos locales y conectar un Short privado desde Estudio y n8n.
