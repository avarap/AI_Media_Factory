"""Bundle the reviewed ES pilot locally, without committing media or credentials."""
import base64
import hashlib
from pathlib import Path
import sys

def pack(source, output):
    template = Path(__file__).resolve().parents[1] / 'workflows/n8n/11_youtube_private.json'
    body = template.read_text(encoding="utf-8")
    data = source.read_bytes()
    if hashlib.sha256(data).hexdigest() != '561390b801dadc9c8afa91fc0a816416eb73e19af935cf61d698a6590668749c':
        raise ValueError('Expected reviewed MIF-3x-ES.mp4 without burnt-in captions')
    if body.count('__LOCAL_MP4__') != 1:
        raise ValueError('Invalid template')
    with output.open('x', encoding='utf-8') as f:
        f.write(body.replace('__LOCAL_MP4__', base64.b64encode(data).decode('ascii')))

if __name__ == '__main__':
    pack(Path(sys.argv[1]), Path(sys.argv[2]))
