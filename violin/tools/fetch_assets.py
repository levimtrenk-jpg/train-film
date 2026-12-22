"""Download the Poly Haven (CC0) assets the train film uses into violin/assets (same layout as the local copy).
Runs on GitHub Actions; the result is kept by actions/cache keyed on assets_manifest.json, so it runs once."""
import json, os, shutil, urllib.request
UA = {"User-Agent": "train-film-render/0.1"}
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(HERE, "assets")
def get(u, t=180):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t) as r: return r.read()
def save(u, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if not os.path.exists(p): open(p, "wb").write(get(u))
m = json.load(open(os.path.join(HERE, "assets_manifest.json")))
for h in m["hdris"]:
    f = json.loads(get(f"https://api.polyhaven.com/files/{h}"))
    save(f["hdri"]["2k"]["hdr"]["url"], f"{OUT}/hdri/{h}.hdr"); print("hdri", h, flush=True)
MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough", "Displacement": "disp", "AO": "ao", "arm": "arm"}
for t, spec in m["textures"].items():
    f = json.loads(get(f"https://api.polyhaven.com/files/{t}"))
    for key, short in MAPS.items():
        if short not in spec["maps"] or key not in f: continue
        node = f[key].get(spec["res"]) or f[key].get("2k") or next(iter(f[key].values()))
        url = node.get("jpg", node.get("png", {})).get("url")
        if url: save(url, f"{OUT}/tex/{t}/{short}.jpg")
    print("tex", t, flush=True)
for mod in m["models"]:
    f = json.loads(get(f"https://api.polyhaven.com/files/{mod}"))
    g = f["gltf"].get("1k") or next(iter(f["gltf"].values())); g = g["gltf"]
    save(g["url"], f"{OUT}/models/{mod}/{mod}.gltf")
    for rel, inc in g.get("include", {}).items(): save(inc["url"], f"{OUT}/models/{mod}/{rel}")
    print("model", mod, flush=True)
shutil.copytree(os.path.join(HERE, "photos_static"), f"{OUT}/photos", dirs_exist_ok=True)
print("ASSETS_DONE")
