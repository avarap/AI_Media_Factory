---
name: sprint-coordination
description: Coordinar agentes, implementar el siguiente bloqueo y entregar cambios verificables sin pisar trabajo.
---
# Sprint coordination

1. Leer main, AGENTS.md, BACKLOG.md, PRs abiertas, issues y cambios recientes; si no hay acceso, declarar bloqueo.
2. Elegir un P0/P1 con criterio de aceptación. Si otro agente ya lo desarrolla, revisar su PR o escoger otro bloque.
3. Trabajar en rama exclusiva desde la base vigente. No forzar refs. ChatGPT tiene autorización permanente de Toni para fusionar PRs listas de este repositorio tras revisar diff, dependencias, conflictos, pruebas y checks obligatorios, con SHA esperado. No fusionar borradores con bloqueos materiales o pruebas críticas pendientes. Despliegue y publicación requieren autorización separada.
4. Implementar código o artefactos útiles; ejecutar tests disponibles y registrar comando, resultado y entorno. No inventar resultados.
5. Actualizar backlog y abrir PR con alcance, pruebas, limitaciones, siguiente paso y responsable. No incluir secretos ni binarios pesados.
6. Si una ejecución no puede avanzar, informar solo del bloqueo accionable. Priorizar render y piezas originales frente a infraestructura secundaria.

Salida: enlace de PR, archivos, evidencia, pendientes y próxima acción.

## Handoff obligatorio
Leer docs/CURRENT_STATE.md al iniciar. Antes de perder contexto, guardar un commit pequeño de trabajo real y registrar rama, PR, base/HEAD observado, archivos, pruebas ejecutadas o pendientes, decisiones, bloqueos y siguiente acción. Actualizar checkpoint al consolidar, preservar avances concurrentes. Si falla el push, conservar parche/artefacto y declarar que no está en GitHub. No hacer cambios cosméticos de estado sin avance.
