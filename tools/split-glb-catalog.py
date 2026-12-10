#!/usr/bin/env python3
"""Split named city elements from lo-th/3d.city's world.glb without decoding geometry."""

from __future__ import annotations

import json
import re
import struct
import sys
from pathlib import Path


WORLD_CATEGORIES = {
    "Buildings/Flats": re.compile(r"^r_\d+$"),
    "Buildings/Homes": re.compile(r"^rh_\d+$"),
    "Buildings/Commercial": re.compile(r"^c_\d+$"),
    "Buildings/Industrial": re.compile(r"^i_\d+$"),
    "Buildings/Civic": re.compile(r"^(police|fire|coal|nuclear|stadium|airport|port)$"),
    "Nature/Trees": re.compile(r"^ttt\d+$"),
    "Nature/Parks": re.compile(r"^park_\d+$"),
    "Transport/City-Vehicles": re.compile(r"^(train|plane|ship|elico)$"),
    "Effects": re.compile(r"^(monster|tornado|explosion|feux(_[gro])?)$"),
}


def read_glb(path: Path):
    data = path.read_bytes()
    if data[:4] != b"glTF":
        raise ValueError(f"Not a GLB file: {path}")
    version, total = struct.unpack_from("<II", data, 4)
    if version != 2 or total != len(data):
        raise ValueError(f"Unsupported or malformed GLB: {path}")
    json_size, json_type = struct.unpack_from("<II", data, 12)
    if json_type != 0x4E4F534A:
        raise ValueError("Expected a JSON chunk first")
    doc = json.loads(data[20 : 20 + json_size].decode("utf-8"))
    offset = 20 + json_size
    binary = b""
    while offset < len(data):
        size, chunk_type = struct.unpack_from("<II", data, offset)
        chunk = data[offset + 8 : offset + 8 + size]
        if chunk_type == 0x004E4942:
            binary = chunk
            break
        offset += 8 + size
    return doc, binary


def write_glb(path: Path, doc, binary: bytes):
    encoded = json.dumps(doc, separators=(",", ":")).encode("utf-8")
    encoded += b" " * ((-len(encoded)) % 4)
    binary += b"\0" * ((-len(binary)) % 4)
    total = 12 + 8 + len(encoded) + 8 + len(binary)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        b"glTF"
        + struct.pack("<II", 2, total)
        + struct.pack("<II", len(encoded), 0x4E4F534A)
        + encoded
        + struct.pack("<II", len(binary), 0x004E4942)
        + binary
    )


def selected_subtree(doc, pattern):
    root_index = doc["scenes"][doc.get("scene", 0)]["nodes"][0]
    root = doc["nodes"][root_index]
    keep = {root_index}
    selected = []

    def visit(index):
        if index in keep:
            return
        keep.add(index)
        for child in doc["nodes"][index].get("children", []):
            visit(child)

    for index in root.get("children", []):
        if pattern.match(doc["nodes"][index].get("name", "")):
            selected.append(index)
            visit(index)
    if not selected:
        return None
    return root_index, keep, selected


def extract(doc, binary, pattern):
    result = selected_subtree(doc, pattern)
    if result is None:
        return None
    root_index, keep_nodes, selected_roots = result
    node_ids = [root_index] + sorted(keep_nodes - {root_index})
    node_map = {old: new for new, old in enumerate(node_ids)}
    mesh_ids = sorted({doc["nodes"][i]["mesh"] for i in node_ids if "mesh" in doc["nodes"][i]})
    mesh_map = {old: new for new, old in enumerate(mesh_ids)}
    accessor_ids, material_ids, draco_view_ids = set(), set(), set()
    for mesh_id in mesh_ids:
        for primitive in doc["meshes"][mesh_id].get("primitives", []):
            accessor_ids.update(primitive.get("attributes", {}).values())
            if "indices" in primitive:
                accessor_ids.add(primitive["indices"])
            for target in primitive.get("targets", []):
                accessor_ids.update(target.values())
            if "material" in primitive:
                material_ids.add(primitive["material"])
            draco = primitive.get("extensions", {}).get("KHR_draco_mesh_compression")
            if draco:
                draco_view_ids.add(draco["bufferView"])

    def accessor_views(index):
        accessor = doc["accessors"][index]
        if "bufferView" in accessor:
            return [accessor["bufferView"]]
        sparse = accessor.get("sparse", {})
        return [part["bufferView"] for key in ("indices", "values")
                if (part := sparse.get(key)) and "bufferView" in part]

    view_ids = set(draco_view_ids)
    for accessor_id in accessor_ids:
        view_ids.update(accessor_views(accessor_id))
    view_ids.discard(None)
    view_map = {old: new for new, old in enumerate(sorted(view_ids))}
    accessor_map = {old: new for new, old in enumerate(sorted(accessor_ids))}
    material_map = {old: new for new, old in enumerate(sorted(material_ids))}

    nodes = []
    for old in node_ids:
        node = dict(doc["nodes"][old])
        if old == root_index:
            node["children"] = [node_map[i] for i in selected_roots]
            # The upstream root scale is a display/export transform; source
            # geometry is authored in tile units and consumed without it.
            node["scale"] = [1, 1, 1]
            node.pop("translation", None)
        elif "children" in node:
            node["children"] = [node_map[i] for i in node["children"] if i in node_map]
        if "mesh" in node:
            node["mesh"] = mesh_map[node["mesh"]]
        nodes.append(node)

    meshes = []
    for old in mesh_ids:
        mesh = dict(doc["meshes"][old])
        primitives = []
        for primitive0 in mesh.get("primitives", []):
            primitive = dict(primitive0)
            primitive["attributes"] = {key: accessor_map[value] for key, value in primitive["attributes"].items()}
            if "indices" in primitive:
                primitive["indices"] = accessor_map[primitive["indices"]]
            if "material" in primitive:
                primitive["material"] = material_map[primitive["material"]]
            if "targets" in primitive:
                primitive["targets"] = [{key: accessor_map[value] for key, value in target.items()} for target in primitive["targets"]]
            extensions = primitive.get("extensions")
            if extensions and "KHR_draco_mesh_compression" in extensions:
                draco = dict(extensions["KHR_draco_mesh_compression"])
                draco["bufferView"] = view_map[draco["bufferView"]]
                extensions = dict(extensions)
                extensions["KHR_draco_mesh_compression"] = draco
                primitive["extensions"] = extensions
            primitives.append(primitive)
        mesh["primitives"] = primitives
        meshes.append(mesh)

    accessors = []
    for old in sorted(accessor_ids):
        accessor = json.loads(json.dumps(doc["accessors"][old]))
        if "bufferView" in accessor:
            accessor["bufferView"] = view_map[accessor["bufferView"]]
        sparse = accessor.get("sparse")
        if sparse:
            for key in ("indices", "values"):
                if key in sparse and "bufferView" in sparse[key]:
                    sparse[key]["bufferView"] = view_map[sparse[key]["bufferView"]]
        accessors.append(accessor)

    views = []
    for old in sorted(view_ids):
        view = dict(doc["bufferViews"][old])
        views.append(view)

    out = {
        "asset": dict(doc["asset"]),
        "scene": 0,
        "scenes": [{"name": "Asset catalog", "nodes": [0]}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": [doc["materials"][i] for i in sorted(material_ids)],
        "accessors": accessors,
        "bufferViews": views,
        "buffers": [dict(doc["buffers"][0])],
    }
    for key in ("extensionsUsed", "extensionsRequired"):
        if key in doc:
            out[key] = doc[key]
    return out


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: split-glb-catalog.py SOURCE_WORLD_GLB OUTPUT_ASSETS_DIR")
    source, output = Path(sys.argv[1]), Path(sys.argv[2])
    doc, binary = read_glb(source)
    for folder, pattern in WORLD_CATEGORIES.items():
        packed = extract(doc, binary, pattern)
        if packed:
            target = output / folder / "elements.glb"
            write_glb(target, packed, binary)
            print(f"{target.relative_to(output)}: {len(packed['nodes']) - 1} named elements")


if __name__ == "__main__":
    main()
