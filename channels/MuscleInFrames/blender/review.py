import sys
from pathlib import Path

from v3.composition.review import assemble

if __name__ == "__main__":
    assemble(Path(sys.argv[1]), highlighted="--clean" not in sys.argv)
