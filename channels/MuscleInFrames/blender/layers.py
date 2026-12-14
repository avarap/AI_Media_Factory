"""Independent entry points for the V3 picture master and soundtrack."""

import argparse
from pathlib import Path

from v3.audio.mix import export
from v3.composition.master import picture
from v3.composition.overlay import tracks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    pic = commands.add_parser("picture")
    pic.add_argument("plates", type=Path)
    pic.add_argument("script", choices=tracks)
    pic.add_argument("output", type=Path)
    pic.add_argument("--captions", type=Path)
    pic.add_argument("--background", choices=["sand", "slate"], default="sand")
    pic.add_argument("--no-detail", action="store_true")
    sound = commands.add_parser("sound")
    sound.add_argument("master", type=Path)
    sound.add_argument("voice", type=Path)
    sound.add_argument("output", type=Path)
    sound.add_argument("--language", choices=["spa", "eng"], required=True)
    sound.add_argument("--music", type=Path)
    sound.add_argument("--credit", default="")
    sound.add_argument("--offset", type=float, default=0)
    args = parser.parse_args()
    if args.output.suffix.lower() != ".mp4":
        parser.error("Output must be an MP4")
    args.output.parent.mkdir(exist_ok=True, parents=True)
    if args.command == "picture":
        picture(
            args.plates,
            args.script,
            args.captions,
            args.output,
            args.background,
            not args.no_detail,
        )
    else:
        export(
            args.master,
            args.voice,
            args.output,
            args.language,
            args.music,
            args.credit,
            args.offset,
        )


if __name__ == "__main__":
    main()
