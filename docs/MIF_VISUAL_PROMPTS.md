# Muscle In Frames — prompts base v1

Uso: generar referencias de apariencia, fondos y miniaturas con ComfyUI; Blender conserva técnica y rig. Los prompts no certifican anatomía. Sustituir variables con valores validados del catálogo; no inventar un ejercicio disponible. Generar imagen sin texto y componer rótulos después. Usar modelos propios/licenciados, seed registrado y pose/depth control solo si el workflow instalado lo admite.

Variables: EXERCISE, POSE_DESCRIPTION, CAMERA, CHARACTER_ID, EQUIPMENT, BACKGROUND, ACTIVE_MUSCLES (revisado), SEED. 9:16 para Shorts; 16:9 para largos/miniaturas. Mantener pies, manos y equipo visibles cuando sean necesarios.

## CORE — semirrealista
Positive:
Original adult athletic 3D fitness character, consistent CHARACTER_ID, natural human proportions, clean semi-realistic stylized anatomy, EXERCISE, POSE_DESCRIPTION, EQUIPMENT, CAMERA, stable visible contact points, neutral expression, clean matte materials, subtle illustrative orange highlight on ACTIVE_MUSCLES, soft studio key light and fill, BACKGROUND, clear silhouette, professional educational fitness visualization, uncluttered composition, safe space for captions, no text, no logo.

## ANATOMY — impacto educativo
Positive:
Same original CHARACTER_ID and validated EXERCISE pose, POSE_DESCRIPTION, EQUIPMENT, CAMERA, semi-realistic anatomical educational 3D illustration, localized orange muscle overlay on reviewed ACTIVE_MUSCLES, non-graphic intact skin or clean schematic overlay, visible joint alignment and support, restrained neutral background, focused studio lighting, crisp readable shapes, no clinical claims, no labels baked into image, no text, no logo.

## HOOK — cinematográfico
Positive:
Same original CHARACTER_ID, EXERCISE, POSE_DESCRIPTION, EQUIPMENT, CAMERA, cinematic fitness studio, dramatic but readable directional lighting, orange muscular accent on ACTIVE_MUSCLES, strong visual contrast, immediate recognizable action silhouette, dynamic composition without distorting pose, BACKGROUND, clear joint and equipment contact, no motion blur over key anatomy, mobile-first framing, space for short headline, no text, no logo.

## Negative común (si el modelo soporta negative prompt)
Extra limbs, fused fingers, malformed joints, impossible pose, floating feet, misplaced equipment, distorted anatomy, duplicated character, inconsistent identity, misleading muscle overlay, exaggerated physique, obscured contact points, injury imagery, nudity, gore, brand logos, watermarks, generated lettering, clutter, excessive blur.

## Prompt para guion (Hermes/Ollama)
Lee shorts-virality, fitness-content, publishing-qa y catálogo vigente. Genera 10 ideas originales en español para principiantes. Devuelve JSON con id, format, style (CORE/ANATOMY/HOOK), exercise_ids, hook_visual, hook_text, segments [{start_s,end_s,narration,shot,overlay}], duration_s, hypothesis, score_components, required_assets, safety_review, license_review, state:DRAFT. Selecciona hasta tres por claridad, valor y factibilidad. No afirmes que la técnica o licencia están aprobadas. Frases cortas, voz natural, duración comprobada mediante audio real; no inventar métricas. Si falta asset, marcar BLOCKED en informe, no generar pose falsa.

## Ejemplo de brief privado
EXERCISE: sentarse y levantarse de silla; POSE_DESCRIPTION: usar pose exacta de placa revisada, pies apoyados, silla estable; CAMERA: lateral; STYLE: ANATOMY; HOOK: NO TE DEJES CAER. Secuencia: contraste visual, demostración controlada, alternativa con manos, cierre. No publicar hasta revisión técnica y derechos. No reproducir imágenes externas.
