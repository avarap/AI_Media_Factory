import sys
from pathlib import Path

from v3.audio.voice import synth

if __name__ == "__main__":
    synth(Path(sys.argv[1]))
