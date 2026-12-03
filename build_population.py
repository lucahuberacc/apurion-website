#!/usr/bin/env python3
"""Small population facts per municipality for the site, taken from data/features_ch.json
(BFS regional portraits 2021, built by build_features_ch.py). Output: data/population.json"""
import json
d = json.load(open("data/features_ch.json"))
keep = {"foreign": 1, "age65": 1, "popChg": 1, "density": 0}
out = {b: {k: round(v[k], n) for k, n in keep.items() if v.get(k) is not None} for b, v in d["byBfs"].items()}
json.dump({"source": "BFS Regionalporträts 2021", "byBfs": out}, open("data/population.json", "w"), separators=(",", ":"))
print(len(out))
