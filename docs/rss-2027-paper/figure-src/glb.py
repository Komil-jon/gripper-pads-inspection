"""Minimal GLB reader: returns {node name: (n,3,3) triangle array in mm}. Geometry in the head
assembly is baked (no node transforms); units are metres."""
import json, struct, numpy as np
CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
NC = {"SCALAR": 1, "VEC3": 3}
def load_glb(path, scale=1000.0):
    b = open(path, "rb").read()
    jl = struct.unpack_from("<I", b, 12)[0]; j = json.loads(b[20:20 + jl])
    off = 20 + jl; bl = struct.unpack_from("<I", b, off)[0]; binc = b[off + 8: off + 8 + bl]
    def acc(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]
        start = v.get("byteOffset", 0) + a.get("byteOffset", 0); n = a["count"] * NC[a["type"]]
        return np.frombuffer(binc, CT[a["componentType"]], n, start).reshape(a["count"], NC[a["type"]])
    out = {}
    for node in j["nodes"]:
        if "mesh" not in node: continue
        assert "matrix" not in node and "translation" not in node and "rotation" not in node
        tris = []
        for p in j["meshes"][node["mesh"]]["primitives"]:
            pos = acc(p["attributes"]["POSITION"]).astype(float) * scale
            idx = acc(p["indices"]).reshape(-1, 3) if "indices" in p else np.arange(len(pos)).reshape(-1, 3)
            tris.append(pos[idx])
        out[node["name"]] = np.concatenate(tris)
    return out
