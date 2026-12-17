import argparse
import json
import struct
from collections import Counter
from pathlib import Path

LIMIT = 32 * 1024**2


def model(file):
    path = Path(file)
    with path.open("rb") as f:
        if f.read(4) == b"glTF":
            version, total, length, kind = struct.unpack("<III4s", f.read(16))
            if (
                version != 2
                or total != path.stat().st_size
                or kind != b"JSON"
                or length > LIMIT
            ):
                raise ValueError("invalid or oversized GLB header")
            payload = f.read(length)
            if len(payload) != length:
                raise ValueError("truncated GLB JSON")
        else:
            if path.stat().st_size > LIMIT:
                raise ValueError("JSON exceeds 32 MiB")
            f.seek(0)
            payload = f.read()
    data = json.loads(payload)
    if data["asset"]["version"] != "2.0":
        raise ValueError("need glTF 2.0")
    return data


def at(items, key):
    if type(key) is not int or key < 0 or key >= len(items):
        raise ValueError("invalid object reference")
    return items[key]


def count(data, key):
    n = at(data["accessors"], key)["count"]
    if type(n) is not int or n < 1:
        raise ValueError("invalid accessor count")
    return n


def triangles(data, mesh_id):
    total = 0
    for p in at(data["meshes"], mesh_id)["primitives"]:
        mode = p.get("mode", 4)
        n = count(data, p["indices"] if "indices" in p else p["attributes"]["POSITION"])
        if mode == 4:
            if n % 3:
                raise ValueError("incomplete triangle list")
            total += n // 3
        elif mode in (5, 6):
            total += max(0, n - 2)
        elif mode not in (0, 1, 2, 3):
            raise ValueError("unknown primitive mode")
    return total


def run(args):
    data = model(args.file)
    index = data.get("scene", 0) if args.scene is None else args.scene
    scene = at(data["scenes"], index)
    todo, visited = list(scene.get("nodes", [])), set()
    used = Counter()
    while todo:
        key = todo.pop()
        node = at(data["nodes"], key)
        if key in visited:
            raise ValueError("node cycle or repeated node")
        visited.add(key)
        todo.extend(node.get("children", []))
        if "mesh" not in node:
            continue
        mesh = node["mesh"]
        at(data["meshes"], mesh)
        instance = node.get("extensions", {}).get("EXT_mesh_gpu_instancing")
        factor = 1
        if instance is not None:
            counts = {count(data, i) for i in instance["attributes"].values()}
            if len(counts) != 1:
                raise ValueError("inconsistent GPU instance counts")
            factor = counts.pop()
        used[mesh] += factor
    rows = []
    for key, n in sorted(used.items()):
        size = triangles(data, key)
        rows.append(
            {
                "mesh": key,
                "name": data["meshes"][key].get("name", ""),
                "instances": n,
                "stored": size,
                "expanded": size * n,
            }
        )
    rows.sort(key=lambda x: -x["expanded"])
    expanded = sum(x["expanded"] for x in rows)
    exceeded = args.max_triangles is not None and expanded > args.max_triangles
    return {
        "scene": index,
        "unique_triangles": sum(x["stored"] for x in rows),
        "expanded_triangles": expanded,
        "exceeded": exceeded,
        "meshes": rows,
    }, exceeded


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Budget rendered glTF triangles by scene, not just stored meshes."
    )
    parser.add_argument("--version", action="version", version="scenetally 0.1.0")
    parser.add_argument("--compact", action="store_true", help="emit single-line JSON")
    parser.add_argument("file")
    parser.add_argument(
        "--scene",
        type=int,
        help="zero-based scene index; default active scene or first",
    )
    parser.add_argument("--max-triangles", type=int, help="expanded scene budget")
    args = parser.parse_args(argv)
    try:
        data, flagged = run(args)
        print(json.dumps(data, indent=None if args.compact else 2, allow_nan=False))
        return 1 if flagged else 0
    except (
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        AttributeError,
        OSError,
        OverflowError,
        RecursionError,
        struct.error,
    ) as exc:
        parser.error(
            str(exc)
            if isinstance(exc, (ValueError, OSError))
            else "invalid input structure: " + type(exc).__name__
        )


if __name__ == "__main__":
    raise SystemExit(main())
