"""Minimal GLB reader: node name -> triangles in mm (no node transforms used)."""
import json, struct, numpy as np
CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
NC = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}
def load(path, scale=1000.0):
    b = open(path, "rb").read()
    l = struct.unpack_from("<I", b, 12)[0]; j = json.loads(b[20:20 + l])
    o = 20 + l; bl = struct.unpack_from("<I", b, o)[0]; buf = b[o + 8:o + 8 + bl]
    def acc(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]
        off = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(buf, CT[a["componentType"]], a["count"] * NC[a["type"]], off).reshape(a["count"], -1)
    out = {}
    for n in j["nodes"]:
        if "mesh" not in n: continue
        assert not any(k in n for k in ("matrix", "translation", "rotation", "scale")), n["name"]
        tris = []
        for p in j["meshes"][n["mesh"]]["primitives"]:
            v = acc(p["attributes"]["POSITION"]).astype(float) * scale
            idx = acc(p["indices"]).ravel()
            tris.append(v[idx].reshape(-1, 3, 3))
        out[n["name"]] = np.concatenate(tris)
    return out
