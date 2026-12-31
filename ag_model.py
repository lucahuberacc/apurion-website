#!/usr/bin/env python3
"""Aargau price model -> data/ag_estimates.json (and the etw/efh fields in data/ag.json).

No official sale prices are published per Aargau municipality, so the estimate is transferred from
Zurich, where the canton publishes median sale prices (Handänderungsstatistik, open data):

  Flats:  ln(CHF/m²)      = ridge(ln jobs reachable, ln car minutes to the nearest centre,
                                  ln km to Lake Zurich, ln median taxable income, ln population density)
          price           = CHF/m² x modelled median flat size (GWR inputs, fitted on Zurich sizes)
  Houses: ln(total price) = same five inputs

Targets: municipality level of the pooled 2016–2025 series with year effects (two-way fixed effects),
expressed at the 2025 level, weighted by the number of years observed. Inputs come from
data/features_ch.json (GWR, BFS regional portrait, ESTV income, transport timetable, OSM lake outlines).

Why these five inputs (13 Dec 2026, Claude Luca): richer sets (age of the housing stock, single-family
share, top incomes, vacancy) fit Zurich slightly better but transfer worse to Aargau. Distance to *any*
lake was dropped: it gave Lake Hallwil the Lake Zurich premium (Reinach, Menziken +30–40 %).

Checks printed on every run: leave-one-out error in Zurich, and an out-of-canton level check against
the official Basel-Landschaft flat prices per district (data/bl_apartments.csv). Building land ("land")
is kept from the previous file (land route, unchanged).
Usage: python3 ag_model.py   (reads and writes only files in data/, no network)
"""
import copy, csv, json, math, os
from datetime import date
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
D = lambda f: os.path.join(HERE, "data", f)
YEARS = [str(y) for y in range(2016, 2026)]
REF = "2025"
LAM = 5.0                 # ridge penalty on standardised inputs
CROSS_SD = 0.06           # extra log-sd for the transfer to another canton (BL check: se about 0.04)
Z80 = 1.2816
COLS = ["ljobs", "lcar", "lzs", "linc", "ldens", "shore"]
# Lakeshore (any lake): 1 at the shore, falling linearly to 0 at SHORE_KM from the dwelling-weighted centre (Luca, 14.12.2026,
# Hallwilersee). Unlike the dropped "km to any lake" it only reaches shore villages: Reinach/Menziken (2.6 km) get nothing.
# Zurich fit: flats leave-one-out 11.6 % -> 10.9 %, houses 15.8 % unchanged.
SHORE_KM = 2.5
# Lake Zurich shoreline (approximate points, lon/lat); distance check against features.json zsKm: r = 0.97
LAKE_ZH = [(8.545, 47.366), (8.553, 47.34), (8.565, 47.30), (8.60, 47.262), (8.66, 47.235), (8.71, 47.215),
           (8.78, 47.205), (8.82, 47.222), (8.76, 47.235), (8.72, 47.245), (8.66, 47.265), (8.62, 47.29),
           (8.585, 47.32), (8.56, 47.35)]
BL_DIST = {"1301": (2761, 2775), "1302": (2781, 2795), "1303": (2821, 2838), "1304": (2841, 2869), "1305": (2881, 2895)}


def km(a, b, c, d):
    return math.hypot((a - c) * 111.32 * math.cos(math.radians((b + d) / 2)), (b - d) * 110.57)


def inputs(v):
    return {"ljobs": math.log(v["jobsReach"]), "lcar": math.log(max(v["carCentre"], 3)),
            "lzs": math.log(0.5 + min(km(v["lon"], v["lat"], *p) for p in LAKE_ZH)),
            "linc": math.log(v["incMed"]), "ldens": math.log(max(v.get("density") or 50, 50)),
            "shore": max(0.0, 1 - (v["lakeKm"] if v.get("lakeKm") is not None else 99) / SHORE_KM),
            "sfh": v["sfhShare"], "year": (v["medYear"] - 1980) / 20, "new": v["newShare"]}


def regional_centres(feats):
    """Car minutes to the nearest centre, with Aarau, Baden and Zug counted as centres too (Luca, 14.12.2026;
    Luzern is already one of the big centres).
    features_ch.json only knows the big centres (Zürich, Winterthur, Basel, Luzern ...), so Aarau was "40 min from
    the centre" although it is one. Drive times to Aarau and Baden come from data/car_times.json (OSRM, Zurich and
    Aargau municipalities), the same source and definition as carCentre. Applied to Zurich (training) and Aargau alike."""
    try:
        ct = json.load(open(D("car_times.json")))
    except FileNotFoundError:
        return 0
    n = 0
    for b, v in feats.items():
        t = ct.get(b) or {}
        reg = [t[c] for c in ("Aarau", "Baden", "Zug") if t.get(c) is not None]
        if v.get("carCentre") is not None and reg and min(reg) < v["carCentre"]:
            v["carCentre"] = min(reg); n += 1
    return n


def fill_density(feats, canton="ag"):
    """Population density for merged municipalities that the BFS regional portrait does not know yet (Zurzach, Böztal,
    Herznach-Ueken): dwellings x persons per dwelling (median of the canton) / area of the boundary in ag.json. Without it
    they kept an old estimate, far too low (560k instead of 760k; found by Apurion, 31.12.2026)."""
    geo = {f["id"]: f["geometry"] for f in json.load(open(D("ag.json")))["geo"]["features"]}

    def area(g):
        s = 0
        for p in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]):
            r = p[0]
            s += abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:] + r[:1]))) / 2 * 111.32 * math.cos(math.radians(r[0][1])) * 110.57
        return s
    ids = [b for b in geo if b in feats and feats[b]["canton"] == canton and feats[b].get("dwellings")]
    ppd = float(np.median([feats[b]["density"] * area(geo[b]) / feats[b]["dwellings"] for b in ids if feats[b].get("density")]))
    miss = [b for b in ids if not feats[b].get("density")]
    for b in miss:
        feats[b]["density"] = ppd * feats[b]["dwellings"] / area(geo[b])
    return miss


def rent_model(feats, f_m2):
    """Average rent of a 4-room flat (existing contracts, BFS) for Aargau municipalities without a BFS value:
    ln(rent) = a + b ln(modelled CHF/m²), fitted on all Zurich and Aargau towns with a BFS value (same idea as m.rentE in
    build_demo.py, but with the modelled price level because Aargau has no sale prices). Level check: official canton average."""
    rz, ra = (json.load(open(D(f)))["m"] for f in ("rents.json", "rents_ag.json"))
    obs = {b: r["r4"] for m in (rz, ra) for b, r in m.items() if r.get("r4") and b in feats and usable(feats[b])}
    bs = sorted(obs, key=int); x = f_m2(mat(bs, feats)); y = np.log([obs[b] for b in bs])
    line = lambda k: np.polyfit(x[k], y[k], 1)
    err = np.array([y[i] - np.polyval(line(np.arange(len(bs)) != i), x[i]) for i in range(len(bs))])
    ea = err[[b in ra for b in bs]]
    p = line(np.ones(len(bs), bool))
    ag = [b for b, v in feats.items() if v["canton"] == "ag" and usable(v)]
    est = dict(zip(ag, np.exp(np.polyval(p, f_m2(mat(ag, feats))))))
    w = np.array([feats[b]["dwellings"] * (1 - feats[b]["sfhShare"]) for b in ag])
    info = {"n": len(bs), "nAg": len(ea), "slope": round(float(p[0]), 3), "looAg": round(float(np.sqrt((ea ** 2).mean())), 3),
            "meanAg": round(float((np.array([est[b] for b in ag]) * w).sum() / w.sum()))}
    return {b: int(round(v / 10) * 10) for b, v in est.items()}, info


def impi_factor(ref):
    """BFS IMPI, Switzerland: mean of the two latest quarters / mean of the reference year, for houses and flats.
    Same rule as the Zurich prices in the app (pIx in index.html), but with the national series because the BFS
    municipality type is not in the repo for Aargau (type series differ by about ±1–2 %)."""
    ij = json.load(open(D("impi.json")))
    qs = list(ij["q"]); last = [ij["q"][k] for k in qs[-2:]]
    yr = [v for k, v in ij["q"].items() if k.endswith(ref)]
    if len(yr) < 4:
        return ij["latest"], {"efh": 1.0, "egw": 1.0}
    f = {t: (sum(x[t][0] for x in last) / 2) / (sum(x[t][0] for x in yr) / 4) for t in ("efh", "egw")}
    return ij["latest"], {t: round(v, 4) for t, v in f.items()}


def usable(v):
    return all(v.get(k) is not None for k in ("jobsReach", "carCentre", "incMed", "density", "medYear", "sfhShare"))


def pooled(series, min_obs=3):
    """Municipality level at REF from a two-way fixed-effects fit of ln price on municipality + year."""
    rec = [(b, y, math.log(v)) for b, s in series.items() for y, v in s.items() if y in YEARS and v]
    bs = sorted({r[0] for r in rec}); ys = sorted({r[1] for r in rec})
    bi = {b: i for i, b in enumerate(bs)}; yi = {y: i for i, y in enumerate(ys)}
    B = np.array([bi[r[0]] for r in rec]); Y = np.array([yi[r[1]] for r in rec]); v = np.array([r[2] for r in rec])
    a = np.zeros(len(bs)); g = np.zeros(len(ys))
    for _ in range(400):
        a = np.bincount(B, v - g[Y], len(bs)) / np.maximum(np.bincount(B, minlength=len(bs)), 1)
        g = np.bincount(Y, v - a[B], len(ys)) / np.maximum(np.bincount(Y, minlength=len(ys)), 1)
    n = np.bincount(B, minlength=len(bs)); a = a + g[yi[REF]]
    return {b: (float(a[bi[b]]), int(n[bi[b]])) for b in bs if n[bi[b]] >= min_obs}


class Ridge:
    def __init__(self, X, y, w, lam=LAM):
        self.mu, self.sd = X.mean(0), X.std(0)
        Z = np.column_stack([np.ones(len(X)), (X - self.mu) / self.sd])
        P = np.eye(Z.shape[1]) * lam; P[0, 0] = 0
        Wd = np.diag(w)
        self.c = np.linalg.solve(Z.T @ Wd @ Z + P, Z.T @ Wd @ y)

    def __call__(self, X):
        return np.column_stack([np.ones(len(X)), (X - self.mu) / self.sd]) @ self.c


def fit(target, feats, cols=COLS):
    bs = [b for b in target if b in feats and usable(feats[b])]
    X = np.array([[inputs(feats[b])[c] for c in cols] for b in bs])
    y = np.array([target[b][0] for b in bs]); w = np.sqrt([target[b][1] for b in bs])
    loo = []
    for i in range(len(bs)):
        m = np.ones(len(bs), bool); m[i] = False
        loo.append(y[i] - Ridge(X[m], y[m], w[m])(X[i:i + 1])[0])
    return Ridge(X, y, w), float(np.std(loo)), len(bs)


def mat(bs, feats, cols=COLS):
    return np.array([[inputs(feats[b])[c] for c in cols] for b in bs])


def main():
    feats = json.load(open(D("features_ch.json")))["byBfs"]
    m2 = json.load(open(D("m2.json")))["m"]
    zh = json.load(open(D("zh.json")))["prices"]
    old = json.load(open(D("ag_estimates.json")))
    filled = fill_density(feats)
    as_of, ix = impi_factor(REF)

    t_m2 = pooled({b: v["m2"] for b, v in m2.items() if v.get("k") == "mun"})
    t_efh = pooled({b: s for b, s in zh["efh"].items() if b != "261"})
    f_m2, sd_m2, n_m2 = fit(t_m2, feats)
    # houses only: with the regional centres the Aargau flats overshoot the reference prices (Aarau about +30 %),
    # while houses were the part that was too low (check 14.12.2026). Flats keep the big-centre definition.
    feats_h = copy.deepcopy(feats); n_reg = regional_centres(feats_h)
    f_efh, sd_efh, n_efh = fit(t_efh, feats_h)

    # median flat size (m²) from GWR-type inputs, fitted on the Zurich sale statistics
    scols = ["sfh", "ldens", "year", "linc", "new"]
    sb = [b for b, v in m2.items() if v.get("k") == "mun" and v.get("s") and b in feats and usable(feats[b])]
    SX = np.column_stack([np.ones(len(sb)), mat(sb, feats, scols)])
    sy = np.log([m2[b]["s"] for b in sb])
    sc, *_ = np.linalg.lstsq(SX, sy, rcond=None)
    sd_size = float(np.std(sy - SX @ sc))
    lsize = lambda bs: np.column_stack([np.ones(len(bs)), mat(bs, feats, scols)]) @ sc

    # out-of-canton level check: Basel-Landschaft official median flat price per district
    off = {}
    for r in csv.DictReader(open(D("bl_apartments.csv")), delimiter=";"):
        if r["Zimmerzahl"] == "Total" and r["Verkaufspreis_CHF"] not in ("", "."):
            off.setdefault(r["Bezirk_Nummer"], {})[r["Jahr"]] = float(r["Verkaufspreis_CHF"])
    bl_log = []
    for d, (lo, hi) in BL_DIST.items():
        bs = [b for b, v in feats.items() if v["canton"] == "bl" and lo <= int(b) <= hi and usable(v)]
        if not bs:
            continue
        lp = f_m2(mat(bs, feats)) + lsize(bs); w = np.array([feats[b]["dwellings"] for b in bs], float)
        model = math.exp((lp * w).sum() / w.sum())
        bl_log += [math.log(off[d][y] / model) for y in ("2023", "2024", "2025") if y in off.get(d, {})]
    bl_ratio = math.exp(float(np.mean(bl_log)))

    ag = sorted((b for b, v in feats.items() if v["canton"] == "ag" and usable(v)), key=int)
    l_etw = f_m2(mat(ag, feats)) + lsize(ag); # Houses: distance to Lake Zurich is capped at the largest distance in the Zurich training data (Luca, 14.12.2026).
    # Beyond it the term only extrapolates the "far from Zurich" discount; in the Fricktal (60 km) that cut houses by a
    # third although Basel is 20 minutes away (Basel already counts as a centre via carCentre). Flats keep the raw
    # distance: their out-of-canton check (Basel-Landschaft) already matches at 1.00.
    zs_i = COLS.index("lzs")
    zs_cap = max(inputs(feats_h[b])["lzs"] for b in t_efh if b in feats_h and usable(feats_h[b]))
    X_h = mat(ag, feats_h); X_h[:, zs_i] = np.minimum(X_h[:, zs_i], zs_cap)
    l_efh = f_efh(X_h)
    s_etw = math.sqrt(sd_m2 ** 2 + sd_size ** 2 + CROSS_SD ** 2); s_efh = math.sqrt(sd_efh ** 2 + CROSS_SD ** 2)
    r10 = lambda x: int(round(x / 10000.0) * 10000)
    rng = lambda l, s, f: [r10(f * math.exp(l)), r10(f * math.exp(l - Z80 * s)), r10(f * math.exp(l + Z80 * s))]
    est = {}
    l_size = lsize(ag); r4, rinfo = rent_model(feats, f_m2)
    for b, le, lh, ls in zip(ag, l_etw, l_efh, l_size):
        est[b] = {"etw": rng(le, s_etw, ix["egw"]), "efh": rng(lh, s_efh, ix["efh"]),
                  "m2": int(round(ix["egw"] * math.exp(le - ls) / 10) * 10), "s": int(round(math.exp(ls))), "r4": r4[b]}
        if (old["est"].get(b) or {}).get("land") is not None:
            est[b]["land"] = old["est"][b]["land"]
    missing = sorted(set(old["est"]) - set(est), key=int)
    for b in missing:                      # no inputs: keep the previous estimate rather than drop the municipality
        e = dict(old["est"][b])
        if not old.get("asOf"):            # previous file was at the reference-year level: index once
            for k, t in (("etw", "egw"), ("efh", "efh")):
                if e.get(k):
                    e[k] = [r10(x * ix[t]) for x in e[k]]
        est[b] = e

    level = (f"Level from Zurich median sale prices (pooled {YEARS[0]}–{YEARS[-1]}, {REF} level), transferred with the "
             f"model, then indexed to {as_of} with the BFS IMPI (Switzerland; houses x{ix['efh']:.3f}, flats x{ix['egw']:.3f}); "
             f"out-of-canton check: Basel-Landschaft official flat prices per district = {bl_ratio:.2f} x model "
             f"(2023–2025, 5 districts, no correction applied). Building land: land route, unchanged.")
    method = (f"Flats: ridge on ln CHF/m² with jobs reachable, car time to the nearest centre, distance to Lake Zurich, "
              f"median taxable income (ESTV), population density and lakeshore (any lake, within {SHORE_KM} km) (n={n_m2} Zurich municipalities, leave-one-out "
              f"sd {100 * sd_m2:.0f} %), times modelled median flat size; houses: same inputs on total price, with Aarau, Baden and Zug also counted as centres and the Lake Zurich distance capped at the Zurich range ({math.exp(zs_cap) - 0.5:.0f} km) (n={n_efh}, "
              f"leave-one-out sd {100 * sd_efh:.0f} %); 80 % range for the median incl. {CROSS_SD:.2f} log-sd "
              f"cross-canton uncertainty")
    out = {"generated": date.today().isoformat(), "asOf": as_of, "ix": ix, "level": level, "method": method,
           "model": {"inputs": COLS, "lambda": LAM, "years": [YEARS[0], YEARS[-1]], "ref": REF,
                     "etw_m2": {"n": n_m2, "looSd": round(sd_m2, 3), "coef": [round(float(c), 4) for c in f_m2.c]},
                     "efh": {"n": n_efh, "looSd": round(sd_efh, 3), "coef": [round(float(c), 4) for c in f_efh.c]},
                     "size": {"n": len(sb), "sd": round(sd_size, 3)}, "rent": rinfo, "blRatio": round(bl_ratio, 3)},
           "est": dict(sorted(est.items(), key=lambda x: int(x[0])))}
    json.dump(out, open(D("ag_estimates.json"), "w"), ensure_ascii=False, separators=(",", ":"))

    # update the map layer in place (boundaries in ag.json stay as they are; build_ag.py rebuilds them with network)
    agj = json.load(open(D("ag.json")))
    for b, i in agj["info"].items():
        if b in est:
            i["etw"], i["efh"] = est[b]["etw"], est[b]["efh"]
    agj["level"], agj["method"], agj["updated"], agj["asOf"] = level, method, date.today().isoformat(), as_of
    json.dump(agj, open(D("ag.json"), "w"), ensure_ascii=False, separators=(",", ":"))

    print(f"flats CHF/m²: n={n_m2}, LOO sd {100 * sd_m2:.1f} %; size: n={len(sb)}, sd {100 * sd_size:.1f} %; "
          f"houses: n={n_efh}, LOO sd {100 * sd_efh:.1f} %; BL official/model {bl_ratio:.3f}")
    print(f"regional centres: carCentre shortened for {n_reg} municipalities; houses: Lake Zurich distance capped at "
          f"{math.exp(zs_cap) - 0.5:.1f} km; indexed to {as_of}: {ix}")
    print(f"density filled: {filled}; rents: {rinfo}")
    print(f"Aargau: {len(ag)} modelled, kept previous: {missing or 'none'}")


if __name__ == "__main__":
    main()
