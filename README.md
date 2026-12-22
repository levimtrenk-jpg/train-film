# Train film: render pipeline

Wordless short film. Stills are rendered from Python with Blender (Cycles), one GitHub Actions job per still, up to 20 in parallel.

- `train/` scene, character and style code (`stylize2.py LOOK=anime|feature|...`).
- `violin/` shared helpers; `violin/assets_manifest.json` lists the Poly Haven (CC0) assets, downloaded once and cached.
- Characters: MakeHuman / MPFB based (CC0 assets), from the `humans-lib` branch of bunker3d, cached.
- `jobs/jobs.json`: one entry per render. Push it to run. Results are attached to the run as artifacts.
