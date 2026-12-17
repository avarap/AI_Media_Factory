# Hermes Agent — primer arranque en GEEKOM

Actúa como operador local de AI Media Factory. Lee el repositorio autorizado avarap/AI_Media_Factory: AGENTS.md, docs/CURRENT_STATE.md, docs/MICROTASKS.md, docs/MIF_LOCAL_AUTONOMY.md, skills/shorts-virality/SKILL.md. Ejecuta H03 y H05 (B01 como inventario de solo lectura).

Comprueba acceso y SHA del checkout, versión real de Hermes y modelo Ollama seleccionado, herramientas disponibles, recursos de host y servicios Docker mediante comandos permitidos de solo lectura (docker ps --format '{{.Names}} {{.Image}} {{.Ports}}', free -h, df -h). Localiza VoiceStudio y ComfyUI solo a través de configuración autorizada; no inventes rutas/API ni escanees red. No vuelques variables de entorno, credenciales ni configuración sensible. No instales ni reinicies servicios.

Usando el modelo local y catálogo vigente, genera un ejemplo JSON de brief DRAFT con id, formato, estilo CORE/ANATOMY/HOOK, ejercicio identificado, gancho, hipótesis y estado. Si no puedes confirmar ejercicio disponible, marca BLOCKED y no inventes ID. Comprueba que JSON se parsea. No renderices ni publiques en esta prueba.

Entrega: SHA, versión/modelo, servicios observados, comandos y resultados sanitizados, JSON, bloqueos y próxima microtarea. Si tienes permiso de escritura, guarda informe en rama exclusiva docs/benchmarks/hermes-bootstrap.md y abre PR sin fusionar. Si no, entrega el informe textual a Toni. No accedas a credenciales, despliegues, compres ni publiques.
