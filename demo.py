import json
import subprocess
import sys
import tempfile
from pathlib import Path


def build(root):
    data = {
        "asset": {"version": "2.0"},
        "scenes": [{"nodes": [0]}, {"nodes": [2]}],
        "nodes": [
            {"mesh": 0, "children": [1]},
            {
                "mesh": 0,
                "extensions": {
                    "EXT_mesh_gpu_instancing": {"attributes": {"TRANSLATION": 1}}
                },
            },
            {"mesh": 1},
        ],
        "extensionsUsed": ["EXT_mesh_gpu_instancing"],
        "meshes": [
            {"name": "Coral", "primitives": [{"attributes": {"POSITION": 0}}]},
            {"primitives": [{"mode": 5, "attributes": {"POSITION": 0}}]},
        ],
        "accessors": [
            {
                "count": n,
                "type": "VEC3",
                "componentType": 5126,
                "min": [0, 0, 0],
                "max": [0, 0, 0],
            }
            for n in (30, 5)
        ],
    }
    (root / "reef.gltf").write_text(json.dumps(data))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        build(root)
        cli = (
            ["scenetally"]
            if "--installed" in sys.argv
            else [
                sys.executable,
                str(Path(__file__).with_name("scenetally.py").resolve()),
            ]
        )
        args = ["reef.gltf", "--max-triangles", "50"]
        print("Example: scenetally " + " ".join(args), file=sys.stderr, flush=True)
        result = subprocess.run(
            cli + args, check=False, cwd=root, stdout=subprocess.PIPE, text=True
        )
        if result.returncode != 1:
            raise SystemExit("Unexpected demo exit code: " + str(result.returncode))
        json.loads(result.stdout)
        print(result.stdout, end="")
