import argparse
import json
import os
import time
from importlib.metadata import version
from pathlib import Path

from . import assembly, audio, library, visual
from .qa import check, validate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("recipe", choices=["hombros", "fullbody"])
    parser.add_argument("--library", type=Path, default=Path("/library"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.library.resolve()
    recipe_path = Path(__file__).parent / "recipes" / (args.recipe + ".json")
    recipe = json.loads(recipe_path.read_text(encoding="utf8"))
    validate(recipe)
    plan = recipe["blocks"]
    started = time.monotonic()
    meta = {
        "state": "DRAFT",
        "recipe": args.recipe,
        "recipe_sha256": library.digest(recipe_path),
        "library_sha256": library.verify(root),
    }
    args.output.mkdir(parents=True, exist_ok=False)
    os.chdir(args.output)
    Path("timeline.json").write_bytes(recipe_path.read_bytes())
    print("Narration", args.recipe)
    captions = audio.synth(recipe, root)
    print("Animation")
    visual.render(plan, root, recipe["title"])
    print("Master")
    assembly.assemble(plan, captions)
    print("Mix")
    assembly.mix(root)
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

    meta.update(check())
    meta["elapsed_seconds"] = round(time.monotonic() - started, 2)
    Path("manifest.json").write_text(json.dumps(meta, indent=2))
    print(meta)


if __name__ == "__main__":
    main()
