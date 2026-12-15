"""Create a self-contained offline review directory once all 60 clips pass QA."""
import csv
import json
import hashlib
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED

root = Path("screening")
with Path("motion_catalog.csv").open(encoding="utf-8-sig") as file:
    rows = list(csv.DictReader(file))
labels = ["Pecho", "Espalda", "Hombros", "Bíceps", "Tríceps", "Piernas",
          "Glúteos", "Core", "Gemelos", "Movilidad"]
groups = dict(zip(dict.fromkeys(r["grupo"] for r in rows), labels, strict=True))
assert len(rows) == 60 and len({r["id"] for r in rows}) == 60
for i, row in enumerate(rows,1):
    g = row["grupo"]
    row["clip"] = f"{i:02}-{row['id']}.mp4"
    row["group"] = f"grupo-{list(groups).index(g)+1:02}-{g}.mp4"
    for name in (row["clip"], row["group"]):
        assert (root / name).stat().st_size > 0
template = Path("review60.html").read_text(encoding="utf-8")
page = template.replace("__DATA__",json.dumps(rows)).replace("__GROUPS__",json.dumps(groups))
(root/"index.html").write_text(page, encoding="utf-8")
paths=sorted(root.glob("*.mp4"))+[root/"index.html",root/"poses.jpg"]
assert len(paths)==73
with (root/"SHA256SUMS").open("w") as manifest:
    for path in paths:
        manifest.write(hashlib.sha256(path.read_bytes()).hexdigest()+"  "+path.name+"\n")
with ZipFile("MuscleInFrames-V3-60.zip","w",ZIP_STORED) as package:
    for path in paths+[root/"SHA256SUMS"]:
        package.write(path,"MuscleInFrames/"+path.name)
with ZipFile("MuscleInFrames-V3-60.zip") as package:
    assert package.testzip() is None
print("Verified",len(paths),"files")
