import argparse
import hashlib
import json
import os
import sys
import time
from importlib.metadata import version
from pathlib import Path

from . import assembly, audio, library, visual
from .qa import check, validate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("recipe", choices=["hombros", "fullbody", "custom"])
    parser.add_argument("--library", type=Path, default=Path("/library"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.library.resolve()
    recipe_path = Path(__file__).parent / "recipes" / (args.recipe + ".json")
    if args.recipe == "custom":
        from factory.routines import Routine, compile_routine

        recipe = compile_routine(Routine.model_validate_json(sys.stdin.buffer.read()))
        raw = json.dumps(recipe, ensure_ascii=False, indent=2).encode()
    else:
        raw = recipe_path.read_bytes()
        recipe = json.loads(raw)
    duration = recipe.get("duration", 900)
    music = recipe.get("music", True)
    validate(recipe)
    plan = recipe["blocks"]
    started = time.monotonic()
    meta = {
        "state": "DRAFT",
        "recipe": args.recipe,
        "recipe_sha256": hashlib.sha256(raw).hexdigest(),
        "library_sha256": library.verify(root),
    }
    args.output.mkdir(parents=True, exist_ok=False)
    os.chdir(args.output)
    Path("timeline.json").write_bytes(raw)
    print("Narration", args.recipe)
    captions = audio.synth(recipe, root)
    print("Animation")
    visual.render(plan, root, recipe["title"], recipe)
    print("Master")
    assembly.assemble(plan, captions, hud=recipe.get("hud", "classic"))
    print("Mix")
    assembly.mix(root, duration, music)
    Path("credits.txt").write_text(
        "MuscleInFrames · " + recipe["title"] + " · DRAFT\n"
        "Voz sintética local Kokoro-82M · ef_dora · es\n"
        "Música: Cipher — Kevin MacLeod (incompetech.com)\n"
        "https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1100844\n"
        "CC BY 4.0 https://creativecommons.org/licenses/by/4.0/\n"
        "Repetición, mezcla, ajuste de volumen y fundidos. Mantener el crédito en la descripción.\n"
        "Resaltado muscular ilustrativo. Pendientes revisión técnica y derechos.\n",
        encoding="utf8",
    )
    if not music:
        Path("credits.txt").write_text(
            recipe["title"] + " · DRAFT · Kokoro ef_dora · Sin música\n",
            encoding="utf8",
        )
    meta["narration"] = {
        "provider": "kokoro-onnx",
        "version": version("kokoro-onnx"),
        "voice": "ef_dora",
        "language": "es",
        "cues": len(captions),
        "source": "https://huggingface.co/hexgrad/Kokoro-82M",
    }
    meta["audio_inputs"] = library.FILES
    meta["captions_sha256"] = library.digest(Path("voice.srt"))

    meta.update(check(duration))
    meta["elapsed_seconds"] = round(time.monotonic() - started, 2)
    Path("manifest.json").write_text(json.dumps(meta, indent=2))
    print(meta)


if __name__ == "__main__":
    main()
