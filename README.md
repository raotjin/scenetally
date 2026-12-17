# scenetally

Budget rendered glTF triangles by scene, not just stored meshes.

```sh
scenetally reef.glb --scene 0 --max-triangles 100000
```

Walk the selected scene, count each referenced mesh once and again for every node and GPU instance. Mesh rows rank contributions to expanded triangle count. Indexed primitives use the index accessor; unindexed ones use POSITION. The metadata-only sample contains zero-valued positions; it exercises accounting, not visual fidelity.

## Quick start

Python 3.11+ with no runtime dependencies. From this folder, use a virtual environment if installing. The demo creates synthetic inputs in a temporary directory, runs the real CLI and cleans up.

```sh
python demo.py
python scenetally.py --help
python -m pip install .
scenetally --version
```

## Scope and exit codes

Exit 1 above an optional expanded budget; 0 otherwise. Reads glTF 2.0 JSON or a GLB JSON chunk (32 MiB maximum), never external buffers. Counts triangle lists, strips and fans including degenerates. Skips points and lines. No culling, LOD simulation, other extension effects or actual GPU timing. This is a geometry estimate, not file validation. Use `--compact` for JSON Lines pipelines. Exit 2 means invalid input or usage. Review filenames or other identifiers before sharing output.

## Why this exists

[glTF Transform #1054, August 2023](https://github.com/donmccurdy/glTF-Transform/discussions/1054) explains the gap between mesh and instance counts. Complement [glTF Transform inspect](https://github.com/donmccurdy/glTF-Transform/blob/main/packages/functions/src/inspect.ts) with a selected-scene gate, including [GPU instance multipliers](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Vendor/EXT_mesh_gpu_instancing/README.md).

## Development

```sh
python -m unittest -v
python demo.py --installed
```

The latter runs the installed command from a clean working directory. CI uses Linux, Windows and macOS. MIT licensed.

