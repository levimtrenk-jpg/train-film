"""Poly Haven (CC0) helper for the violin film. Runs on GitHub Actions (sandbox can't reach Poly Haven).
  list  -> ads/bathroom/assets/ph_list.json (all textures + models with categories/tags)
  fetch -> downloads 2k maps for textures and 1k gltf for models listed in job.json
"""
import json, os, sys, urllib.request
UA = {"User-Agent": "anim-engine-ad/0.1 (private project)"}
OUT = "films/violin/assets"
def get(u, t=120):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t) as r:
        return r.read()
job = json.load(open("films/violin/job.json"))
os.makedirs(OUT, exist_ok=True)
if job.get("kind") == "list" or job.get("list"):
    res = {}
    for t in ("textures", "models", "hdris"):
        d = json.loads(get(f"https://api.polyhaven.com/assets?t={t}"))
        res[t] = {k: {"name": v.get("name"), "cat": v.get("categories"), "tags": v.get("tags")} for k, v in d.items()}
    json.dump(res, open(f"{OUT}/ph_list.json", "w"), ensure_ascii=False)
    print({k: len(v) for k, v in res.items()})
else:
    MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough", "Displacement": "disp", "AO": "ao", "arm": "arm"}
    for tid in job.get("textures", []):
        res = job.get("res", "2k")
        if isinstance(tid, list):
            tid, res = tid
        files = json.loads(get(f"https://api.polyhaven.com/files/{tid}"))
        os.makedirs(f"{OUT}/tex/{tid}", exist_ok=True)
        for key, short in MAPS.items():
            node = files.get(key)
            if not node or res not in node or (short == "disp" and tid not in job.get("disp", [])):
                continue
            fm = node[res]
            ext = "jpg" if "jpg" in fm else ("png" if "png" in fm else None)
            if not ext:
                continue
            dest = f"{OUT}/tex/{tid}/{short}.{ext}"
            open(dest, "wb").write(get(fm[ext]["url"], 300))
            print(dest, os.path.getsize(dest))
    for mid in job.get("models", []):
        try:
            files = json.loads(get(f"https://api.polyhaven.com/files/{mid}"))
        except Exception as e:
            print("skip", mid, e); continue
        if "gltf" not in files:
            print("skip (no gltf)", mid); continue
        g = files["gltf"][job.get("mres", "1k")]["gltf"]
        total = g.get("size", 0) + sum(v.get("size", 0) for v in g.get("include", {}).values())
        if total > 40e6:
            print("skip (too big)", mid, total); continue
        d = f"{OUT}/models/{mid}"
        os.makedirs(d, exist_ok=True)
        open(f"{d}/{mid}.gltf", "wb").write(get(g["url"]))
        for rel, inc in g.get("include", {}).items():
            p = os.path.join(d, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "wb").write(get(inc["url"], 300))
        print(d, sum(os.path.getsize(os.path.join(a, f)) for a, _, fs in os.walk(d) for f in fs))
    for hid in job.get("hdris", []):
        files = json.loads(get(f"https://api.polyhaven.com/files/{hid}"))
        u = files["hdri"][job.get("hres", "1k")]["hdr"]["url"]
        os.makedirs(f"{OUT}/hdri", exist_ok=True)
        open(f"{OUT}/hdri/{hid}.hdr", "wb").write(get(u, 300)); print(hid)
