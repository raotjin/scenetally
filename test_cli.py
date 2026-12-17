import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import demo


class TestCLI(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        demo.build(self.root)

    def cli(self, *args, status=0):
        result = subprocess.run(
            [
                sys.executable,
                str(Path(__file__).with_name("scenetally.py").resolve()),
                *args,
            ],
            check=False,
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(result.returncode, status, result.stderr + result.stdout)
        if status == 2:
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        return json.loads(result.stdout)

    def test_expanded(self):
        data = self.cli("reef.gltf", "--max-triangles", "59", status=1)
        self.assertEqual(
            (data["unique_triangles"], data["expanded_triangles"]), (10, 60)
        )

    def test_strip(self):
        self.assertEqual(
            self.cli("reef.gltf", "--scene", "1")["expanded_triangles"], 28
        )

    def test_glb(self):
        import struct

        payload = (self.root / "reef.gltf").read_bytes()
        payload += b" " * (-len(payload) % 4)
        header = struct.pack(
            "<4sIII4s", b"glTF", 2, len(payload) + 20, len(payload), b"JSON"
        )
        (self.root / "reef.glb").write_bytes(header + payload)
        self.assertEqual(self.cli("reef.glb")["expanded_triangles"], 60)

    def test_cycle(self):
        src = self.root / "reef.gltf"
        data = json.loads(src.read_text())
        data["nodes"][1]["children"] = [0]
        src.write_text(json.dumps(data))
        self.cli("reef.gltf", status=2)

    def test_bad_arguments(self):
        self.cli(status=2)

    def test_indexed(self):
        src = self.root / "reef.gltf"
        data = json.loads(src.read_text())
        data["accessors"].append({"count": 90, "componentType": 5123, "type": "SCALAR"})
        data["meshes"][0]["primitives"][0]["indices"] = 2
        src.write_text(json.dumps(data))
        self.assertEqual(self.cli("reef.gltf")["expanded_triangles"], 180)
