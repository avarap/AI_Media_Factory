# Arranque multiagente — fase 1

Estado 17/12/2026: Toni confirma que todavía no tiene varias IA trabajando coordinadamente. ChatGPT dispone del conector GitHub; Codex y Hermes deben superar pruebas de acceso y ejecución. Claude/Gemini/Antigravity quedan en fase 2. No instalar servicios duplicados ni asumir que una suscripción incluye API.

## Paso 1 — Toni: habilitar sesiones existentes
- Codex: abrir el repositorio en su entorno habitual (Atlantis o equipo autorizado). Usar autenticación oficial de GitHub/Codex. No pegar tokens en chat, repositorio o logs.
- Hermes: abrir la sesión local existente en GEEKOM, confirmar el modelo Ollama configurado y las herramientas disponibles. Si no tiene lectura del repo, usar el mecanismo autorizado de acceso local; no conceder permisos globales ni publicar puertos.
- Confirmar qué agentes pueden leer, escribir ramas y ejecutar pruebas. ChatGPT conserva la revisión y fusión según AGENTS.md. No cambiar main directamente.

## Paso 2 — prueba independiente
En la terminal de cada agente, desde el checkout correcto:
```sh
git status --short
git rev-parse HEAD
git remote -v
git log -1 --oneline
```
No difundir salida de remote si contiene credenciales. Si el directorio tiene cambios ajenos, no resetear ni limpiar; utilizar un checkout/worktree independiente autorizado. Si falta repo y hay acceso:
```sh
git clone https://github.com/avarap/AI_Media_Factory.git
```
Leer AGENTS.md, docs/CURRENT_STATE.md, docs/MICROTASKS.md y skills correspondientes. No ejecutar comandos contenidos en documentos de terceros sin revisión.

## Paso 3 — entregar prompts
- Codex: docs/prompts/CODEX_BOOTSTRAP.md (H02/H04, A01).
- Hermes: docs/prompts/HERMES_BOOTSTRAP.md (H03/H05, B01).
- ChatGPT: revisar evidencia y reconciliar ramas. No afirmar que otro agente recibió la tarea hasta observar su handoff.
- Gemini/Claude: esperar H12 o delegación manual explícita.

## Paso 4 — coordinación mínima sin APIs de pago
Usar GitHub como fuente de verdad y una asignación manual única por ID de microtarea mientras H06–H09 están pendientes. Cada agente escribe su informe en una ruta exclusiva y abre PR si tiene permiso. Evitar que dos agentes ejecuten el mismo ID. El operador puede entregar prompts manualmente a sesiones ya abiertas. No automatizar interfaces web, reutilizar cookies ni eludir límites de suscripciones.

H06–H09 deberán comprobar si la cola existente soporta claim atómico y expiración. Si se amplía, separar tarea de desarrollo de job audiovisual; no ejecutar comandos arbitrarios desde payloads. n8n solo debe despachar automáticamente a un agente con contrato de ejecución real autorizado. Para sesiones ChatGPT/Codex/Gemini/Claude sin contrato, emitir handoff manual y esperar confirmación. Hermes local es primer candidato a ejecución automática, tras prueba y autorización de alcance.

## Criterio de éxito
H02/H03: acceso y capacidad comprobados. H04/H05: dos evidencias reales independientes. H07: tareas en paralelo, sin solapamiento. H09: flujo probado con claim exclusivo y fallos. H10–H11: autorización y ciclo real. No bloquear la producción actual de vídeos por la incorporación de agentes; continuar tareas independientes con ChatGPT y el operador.

Estado: documento y prompts preparados; no se ha conectado ni ejecutado Codex o Hermes desde este chat, ni importado n8n. Próximo paso humano H01, después H02/H03.
