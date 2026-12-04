"""Value-for-money model: how expensive is a municipality relative to its location factors?

Spatial error model (SEM), estimated by maximum likelihood:
    ln(price) = X b + u,   u = lambda * W u + e
X = constant, municipal tax rate, ln(distance to Zürich HB), ln(0.2 + distance to Lake Zurich in km).
Model selection (4 Dec 2026, flats n=70, spatial-model AIC / leave-one-out R²):
  tax + travel + ln_dist + trains>2           AIC -53.7  CV 0.731
  + ln distance to Lake Zurich                AIC -67.4  CV 0.812  (lake t -4.9)
  tax + ln_dist + ln lake (chosen)            AIC -69.9  CV 0.818  (all |t| > 2.4; houses: best too)
Once Lake Zurich is in, public-transport travel time and every train-frequency form tested (linear, ln, caps,
>0, >2, >=4, >=6, 0/1-3/4-5/6+ classes) add nothing (|t| <= 1.3, worse AIC/CV): they are captured by distance.
W = 5 nearest neighbours (by centroid), row-standardised.

The "premium" of a municipality is ln(actual) - X b: the part of its price level that taxes and
public transport do not explain (lake, views, schools, housing stock, ...). It is a description,
not a causal statement. Income is deliberately NOT a predictor: it is partly a result of prices.
"""
import math
import numpy as np

FEATURES = ["tax", "ln_dist", "ln_lake"]
HB = (8.5403, 47.3779)    # Zürich HB lon/lat
K = 5


def centroid(geom):
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    ring = max((p[0] for p in polys), key=len)
    a = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        f = x1 * y2 - x2 * y1
        a += f; cx += (x1 + x2) * f; cy += (y1 + y2) * f
    return cx / (3 * a), cy / (3 * a)


def km(lon1, lat1, lon2, lat2):
    return math.hypot((lon1 - lon2) * 111.32 * math.cos(math.radians((lat1 + lat2) / 2)), (lat1 - lat2) * 110.57)


def knn_weights(xy, k=K):
    n = len(xy)
    W = np.zeros((n, n))
    for i in range(n):
        d = np.hypot(*(xy - xy[i]).T)
        d[i] = np.inf
        W[i, np.argsort(d)[:k]] = 1.0 / k
    return W


def fit_sem(y, X, W):
    n = len(y)
    I = np.eye(n)
    best = None
    for lam in np.linspace(-0.9, 0.95, 371):
        A = I - lam * W
        ys, Xs = A @ y, A @ X
        b, *_ = np.linalg.lstsq(Xs, ys, rcond=None)
        e = ys - Xs @ b
        s2 = e @ e / n
        sign, logdet = np.linalg.slogdet(A)
        ll = -n / 2 * (math.log(2 * math.pi * s2) + 1) + logdet
        if best is None or ll > best[0]:
            best = (ll, lam, b, s2)
    ll, lam, b, s2 = best
    A = I - lam * W
    Xs = A @ X
    cov = s2 * np.linalg.inv(Xs.T @ Xs)          # conditional on lambda
    # OLS benchmark for R2 and Moran's I
    bo, *_ = np.linalg.lstsq(X, y, rcond=None)
    eo = y - X @ bo
    r2 = 1 - eo @ eo / ((y - y.mean()) @ (y - y.mean()))
    moran = n / W.sum() * (eo @ W @ eo) / (eo @ eo)
    return {"b": b, "se": np.sqrt(np.diag(cov)), "lambda": lam, "ll": ll, "r2_ols": r2, "moran_ols": moran}


def price_level(series, last):
    v = [series.get(str(y)) for y in (last, last - 1, last - 2) if series.get(str(y))]
    return sum(v) / len(v) if len(v) >= 2 else None


def noise_se(prices, ids, last, k=3):
    """Standard error of each municipality's 3-year mean log price, from its idiosyncratic
    year-to-year noise: residual SD of a two-way (municipality + year) fixed-effects fit."""
    rec = [(b, int(y), math.log(v)) for b, s in prices.items() for y, v in s.items() if v]
    bs = sorted({r[0] for r in rec}); ys = sorted({r[1] for r in rec})
    bi = {b: i for i, b in enumerate(bs)}; yi = {y: i for i, y in enumerate(ys)}
    B = np.array([bi[r[0]] for r in rec]); Y = np.array([yi[r[1]] for r in rec]); v = np.array([r[2] for r in rec])
    a = np.zeros(len(bs)); g = np.zeros(len(ys))
    for _ in range(200):                                  # alternating projections
        a = np.bincount(B, v - g[Y], len(bs)) / np.maximum(np.bincount(B, minlength=len(bs)), 1)
        g = np.bincount(Y, v - a[B], len(ys)) / np.maximum(np.bincount(Y, minlength=len(ys)), 1)
    e = v - a[B] - g[Y]
    pooled = float(np.sqrt(np.mean(e ** 2)))
    out = {}
    for b in ids:
        m = B == bi[b]
        n_i = int(m.sum())
        sd = float(np.sqrt((e[m] ** 2).sum() / max(n_i - 1, 1))) if n_i >= 4 else pooled
        sd = max(sd, 0.5 * pooled)                        # guard against implausibly small SDs
        used = sum(1 for y in (last, last - 1, last - 2) if prices[b].get(str(y)))
        out[b] = sd / math.sqrt(max(used, 1))
    return out


def build(data):
    """Return {"etw"|"efh": {bfs: premium %}} and model summaries."""
    cent = {f["id"]: centroid(f["geometry"]) for f in data["geo"]["features"]}
    feats = data.get("features")
    if feats is None:
        import json, os
        fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "features.json")
        feats = json.load(open(fp))["byBfs"]
    out, models = {}, {}
    for kind in ("etw", "efh"):
        prices = data["prices"].get(kind) or {}
        if not prices:
            continue
        last = max(int(y) for s in prices.values() for y in s)
        rows = []
        for bfs, ser in prices.items():
            if bfs == "261" or bfs not in cent:
                continue
            p = price_level(ser, last)
            t = data.get("transit", {}).get(bfs)
            tx = data.get("tax", {}).get(bfs, {})
            sf = tx.get(str(last)) or (tx[max(tx)] if tx else None)
            zs = (feats.get(bfs) or {}).get("zsKm")
            if p is None or sf is None or zs is None:
                continue
            lon, lat = cent[bfs]
            rows.append((bfs, math.log(p), sf, math.log(km(lon, lat, *HB)), math.log(0.2 + zs), lon, lat))
        if len(rows) < 30:
            continue
        ids = [r[0] for r in rows]
        y = np.array([r[1] for r in rows])
        X = np.column_stack([np.ones(len(rows))] + [np.array([r[i] for r in rows]) for i in range(2, 5)])
        W = knn_weights(np.array([[r[5], r[6]] for r in rows]))
        m = fit_sem(y, X, W)
        prem = y - X @ m["b"]
        prem = prem - prem.mean()                     # centre: 0 = typical for its location factors
        se = noise_se(prices, ids, last)
        out[kind] = {b: {"pct": round(100 * (math.exp(v) - 1), 1),
                         "sig": bool(abs(v) > 1.96 * se[b])} for b, v in zip(ids, prem)}
        models[kind] = {"n": len(rows), "years": f"{last - 2}-{last}", "lambda": round(float(m["lambda"]), 3),
                        "r2_ols": round(float(m["r2_ols"]), 3), "moran_ols": round(float(m["moran_ols"]), 3),
                        "coef": {name: [round(float(c), 5), round(float(s), 5)]
                                 for name, c, s in zip(["const"] + FEATURES, m["b"], m["se"])}}
        print(f"value model {kind}: n={len(rows)}, lambda={m['lambda']:.2f}, R2(OLS)={m['r2_ols']:.3f}, "
              f"Moran(OLS)={m['moran_ols']:.2f}; " +
              ", ".join(f"{k} {c:+.4f} (t {c / s:+.1f})" for k, c, s in zip(FEATURES, m['b'][1:], m['se'][1:])))
    return out, models


if __name__ == "__main__":
    import json, sys
    d = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "data/zh.json"))
    v, ms = build(d)
    names = {f["id"]: f["properties"]["name"] for f in d["geo"]["features"]}
    for kind, vals in v.items():
        s = sorted(vals.items(), key=lambda x: x[1]["pct"])
        print(kind, f"significant: {sum(v['sig'] for v in vals.values())} of {len(vals)}")
        print(kind, "cheapest vs location:", [(names[b], p["pct"], "*" if p["sig"] else "") for b, p in s[:8]])
        print(kind, "priciest vs location:", [(names[b], p["pct"], "*" if p["sig"] else "") for b, p in s[-8:]])
        print(kind, "Adliswil", vals.get("131"), "Langnau", vals.get("136"), "Thalwil", vals.get("141"), "Stäfa", vals.get("158"), "Affoltern", vals.get("2"))
