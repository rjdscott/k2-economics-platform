"""Sizing model for M0.11. Run: python3 -I size.py. All inputs are assumptions anchored on published docs."""

# name: (publisher, release, releases per year N, new periods per series per year n, [(S, H, rho, K) low, expected, high])
# S series, H periods per series today, rho share of series revised per release, K past periods whose published value changes per revised series
D = {
    "abs.cpi": (
        "abs",
        "v1",
        12,
        12,
        [(2000, 31, 0.02, 1), (6000, 31, 0.05, 2), (15000, 31, 0.10, 4)],
    ),
    "abs.cpi_q": (
        "abs",
        "v1",
        4,
        4,
        [(1500, 60, 0.02, 1), (4000, 120, 0.05, 2), (10000, 300, 0.10, 4)],
    ),
    "rba.f1": (
        "rba",
        "v1",
        252,
        252,
        [(10, 3000, 0.0, 1), (20, 3800, 0.001, 1), (30, 9000, 0.005, 2)],
    ),
    "rba.f2": (
        "rba",
        "v1",
        52,
        252,
        [(8, 3000, 0.0, 1), (15, 3800, 0.001, 1), (30, 9000, 0.005, 2)],
    ),
    "abs.lf": (
        "abs",
        "v1",
        12,
        12,
        [(3000, 300, 0.30, 4), (12000, 400, 0.50, 12), (40000, 586, 0.60, 36)],
    ),
    "abs.jv": ("abs", "v1", 4, 4, [(200, 40, 0.05, 1), (600, 60, 0.15, 3), (1500, 100, 0.30, 6)]),
    "abs.wpi": ("abs", "v1", 4, 4, [(500, 60, 0.01, 1), (1500, 60, 0.05, 2), (4000, 120, 0.10, 4)]),
    "abs.dwelling_values": (
        "abs",
        "v1.1",
        4,
        4,
        [(100, 30, 0.05, 2), (300, 30, 0.10, 4), (800, 40, 0.20, 6)],
    ),
    "abs.lending_indicators": (
        "abs",
        "v1.1",
        12,
        12,
        [(500, 150, 0.10, 3), (2000, 250, 0.30, 6), (6000, 300, 0.50, 12)],
    ),
    "abs.household_income": (
        "abs",
        "v1.1",
        4,
        4,
        [(200, 150, 0.30, 8), (500, 250, 0.50, 12), (1500, 260, 0.70, 20)],
    ),
    "rba.d1": ("rba", "v1.1", 12, 12, [(20, 400, 0.0, 1), (30, 600, 0.02, 2), (50, 600, 0.05, 3)]),
    "rba.d2": (
        "rba",
        "v1.1",
        12,
        12,
        [(50, 400, 0.02, 2), (80, 600, 0.05, 3), (120, 600, 0.10, 6)],
    ),
    "rba.f5": ("rba", "v1.1", 12, 12, [(15, 100, 0.0, 1), (25, 200, 0.01, 1), (40, 300, 0.02, 2)]),
    "rba.f6": ("rba", "v1.1", 12, 12, [(25, 100, 0.0, 1), (40, 150, 0.01, 1), (80, 300, 0.02, 2)]),
    "apra.madis": (
        "apra",
        "v1.1",
        12,
        12,
        [(3000, 92, 0.01, 2), (8000, 92, 0.02, 3), (20000, 92, 0.05, 6)],
    ),
}
BPO_JSON = [25, 40, 80]  # bytes per observation, SDMX-JSON response
BPO_CSV = [8, 12, 20]  # bytes per cell, RBA wide CSV
SILV = [50, 70, 110]  # parquet bytes per silver row
BRZ = [40, 60, 90]  # parquet bytes per bronze row
EXPB = [40, 60, 100]  # export parquet+csv bytes per row
BRONZE_F = [0.05, 1.0, 2.0]  # bronze rows written per release as a multiple of a full payload


def landed(pub, N, ci):
    """Objects landed per year (each a full payload)."""
    if pub == "abs":  # meta.prepared changes every response, so every fetch is a new object
        return [N + 52, N * 2 + 1460, N * 3 + 8760][ci]
    if pub == "apra":
        return [N, N * 2, N * 2][ci]
    return [N, N * 1.5, N * 2 + 365][ci]  # byte-identical unchanged fetches dedupe


def fm(x):
    for u, d in (("TB", 1e12), ("GB", 1e9), ("MB", 1e6), ("KB", 1e3)):
        if x >= d:
            return f"{x / d:.1f} {u}"
    return f"{x:.0f} B"


def fn(x):
    if x >= 1e6:
        return f"{x / 1e6:.2f}M"
    if x >= 1e3:
        return f"{x / 1e3:.1f}k"
    return f"{x:.0f}"


res = {}
for k, (pub, ver, N, n, P) in D.items():
    res[k] = {}
    for ci in range(3):
        S, H, rho, K = P[ci]
        r0 = S * H
        per_yr = S * (n + N * rho * K)
        r5 = r0 + 5 * per_yr
        growth = 1 + n * 2.5 / H  # mean payload growth over five years
        if pub == "apra":
            pay = 0.33e6 + 2.62e6  # observed: monthly file plus back series
            pay5 = pay
        else:
            bpo = (BPO_CSV if pub == "rba" else BPO_JSON)[ci]
            pay = S * H * bpo * 1.2
            pay5 = pay * growth
        L = landed(pub, N, ci)
        land5 = 5 * L * pay5
        brz_rows = S * H * growth * N * 5 * BRONZE_F[ci]
        silv5 = (r5 + 1.1 * S) * SILV[ci]
        exp5 = 0 if pub == "apra" else 5 * N * (S * H * growth) * EXPB[ci]
        rows_per_series = H + 5 * (n + N * rho * K)
        res[k][ci] = {
            "S": S,
            "H": H,
            "r0": r0,
            "per_yr": per_yr,
            "r5": r5,
            "L": L,
            "pay": pay,
            "land5": land5,
            "brz_rows": brz_rows,
            "silv5": silv5,
            "exp5": exp5,
            "ver": ver,
            "rps": rows_per_series,
        }

for ver in ("v1", "v1.1", "all"):
    for ci, cn in enumerate(["low", "exp", "high"]):
        ks = [k for k in res if ver == "all" or res[k][0]["ver"] == ver]
        s = lambda f, ci=ci, ks=ks: sum(res[k][ci][f] for k in ks)
        print(
            ver,
            cn,
            "S",
            fn(s("S")),
            "r0",
            fn(s("r0")),
            "r5",
            fn(s("r5")),
            "silver",
            fm(s("silv5")),
            "brz_rows",
            fn(s("brz_rows")),
            "bronze",
            fm(s("brz_rows") * BRZ[ci]),
            "landing5",
            fm(s("land5")),
            "exports5",
            fm(s("exp5")),
            "land_objs_yr",
            fn(s("L")),
        )
print()
for k, r in res.items():
    c3 = lambda f, g, r=r: " / ".join(g(r[c][f]) for c in range(3))
    print(
        k,
        "|",
        c3("S", fn),
        "|",
        c3("H", str),
        "|",
        c3("r0", fn),
        "|",
        c3("per_yr", fn),
        "|",
        c3("r5", fn),
        "|",
        c3("rps", fn),
        "|",
        c3("pay", fm),
        "|",
        c3("L", fn),
        "|",
        c3("land5", fm),
        "|",
        c3("silv5", fm),
        "|",
        c3("exp5", fm),
    )
