"""Independent raw-archive audit of the frozen same-reference witness link.

This script imports no scorer helpers and uses no KD-tree. It selects the first
and last saved witness, ordered by tile/month/query native index, in every
model/tolerance/radius/reference/scenario stratum. Empty strata are explicit.
All sampled outcomes, depth/native tie rules and values are reconstructed from
the original raw-centre climate arrays. This is validation, not a new analysis.
"""
from pathlib import Path
import argparse
import base64
import hashlib
import io
import itertools
import json
import platform
import zipfile
import zlib

import numpy as np
import pandas as pd
import pyproj


DESIGN_COMMIT = "1ffc423eda14234a6aee3e2d25992bbcbdf5bd64"
DESIGN_SHA = "ea4de03130b3d5b9f4683060984f754ffbb67437b8740ad7c95cac0522cbedfa"
MATCH_LIMIT = 1.0 + 1e-10
SIGN_ZERO = 1e-8
MASK = "eJztVkEOgjAQXOKBZ/QpPA0SHwY3jz4BjQePkngoxlosHGR32yAVbEzsHEhnutNZApR2XUREREQolG75ErSJv4P2tzxWzvNab88FlfMEMY7lcN1yT8WFA1tEAytoNtMFKmEJdMGC0DZFRhMuSC1hmjXmxm5O0RogjyrF5BqqhQhfyHF4RDL+KvALpBaFlYvcEfhpmW0nI3MAlLcA5CMcFMipVBmJZRgFBJUasMu6AiDhmrYy+1hhSRG/DNepqg7dxByUH/qsG6zfOe6+0dwgGWf+G5vOKc0IY5uwnJik7IwJOT0Qgn/X+ASl3DUadSdcxvEHcnqNcN4XoZ9Rh2ep"
MASK_SHA = "9f6c0b291ad4bfa823e172a940c9b3cf8b431ecc8a3b8c322935cd31d7087d13"
TILES = [146398,147097,147099,147788,147789,147799,147800,148488,148500,
         149898,150601,151299,151999,154101,154801,154802,154803,155501,
         155502,156202,156203,156895,156896,156902,156903,157601,158301,
         158302,159697,159702,160398,160402,160403,161103,161104,161804,
         161805,167409]
MODELS = {
    "FGOALS-g3": ("b0b76c5265fa252f29118492221bdc4a2d09b7b8feba1bae91d6306fb33bf7d0", .36041677583491027, .12553532295842099),
    "MPI-ESM1-2-LR": ("7edbfd0423318ffd8d542e9649dd29b8d06f0626d79644cf7d72184a7d716648", .92882043200134778, .3439062437804839),
    "CIESM": ("38b6a10c3b44eccd48cd3fbf98f25b4cc976b0cdc4178edf66004236982f5da1", .70182397265694574, .2275406163185256),
    "BCC-CSM2-MR": ("526ac7ef416b93147a773162b8d4c1fa178bcc7d93bd30e263253827304a3b41", .60496860386159212, .1447729529691644),
    "CESM2": ("c0bb49ba61201e8bb288a1da2e3b93c26d0b483e23239e3047770c0175f50e69", .81128648009105309, .32608657149183617),
    "EC-Earth3": ("1bfc3414410b2790a29729c1af20c6bce66c8f5b1d860574f080dea071abc645", 1.0716206612466883, .56913179109497924),
    "EC-Earth3-Veg-LR": ("4e66c0c56d52739d2c19b92473b8a18e11a397ae67c049325207b5e164d04957", .90207935241981985, .54547997454363306),
    "MRI-ESM2-0": ("f6ebfc48a654a932093332a9decd64afe351bef0390eb976fd179c74bbd7f947", .74371148358061467, .17849173914936811),
    "CanESM5": ("3b00638aad56639c0e8e8e0f26af5169cf261a0e2efaa220121f031406128137", .8528432602227574, .33420097515679864),
    "CanESM5-CanOE": ("d69547f825fb59e6f9e90d10918fece7d4435e06021aa6dd036fa3b062893fca", .8809400521310002, .3238770113450488),
    "CESM2-WACCM": ("03a8439d49e705686e242c42f1879e724133f7ac3f098791f6174b95aad6a479", .9069370201502858, .363509910521724),
    "CMCC-CM2-SR5": ("177e918ef97b77e6b6c8617bf7e0c9d33c0ad291a1e53a34926914a09912fbe0", .7378680777449962, .425016390140166),
    "HadGEM3-GC31-LL": ("5fd68bf02e508c05115b44437529335bb3dd7e7b6d86118a8ec825e80a76717c", 1.0033935432558005, .5145387373408212),
}
SEPARATE_REGIONAL = {"FGOALS-g3", "MPI-ESM1-2-LR", "CIESM"}
TOLERANCES = [("annual_sd", .5), ("annual_sd", 1.), ("annual_sd", 2.), ("absolute", 1.)]
TILE_KEYS = ["model", "tile", "radius", "ref", "scenario", "method", "scale"]
STRATA_KEYS = ["model", "method", "scale", "radius", "ref", "scenario"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def serial(x):
    if isinstance(x, np.generic):
        return x.item()
    raise TypeError(type(x).__name__)


def read_zip(path, expected, audit):
    actual = digest(path)
    assert actual == expected, (path, actual, expected)
    audit["archive_sha256"][path.name] = actual
    z = zipfile.ZipFile(path)
    assert z.testzip() is None, path
    if "SHA256SUMS" in z.namelist():
        for line in z.read("SHA256SUMS").decode().splitlines():
            h, n = line.split(maxsplit=1)
            assert hashlib.sha256(z.read(n.removeprefix("./"))).hexdigest() == h, (path, n)
            audit["internal_member_hash_checks"] += 1
    return z


def close(actual, expected, audit, key, tol=2e-12):
    x, y = np.asarray(actual, dtype=float), np.asarray(expected, dtype=float)
    err = float(np.max(np.abs(x-y)))
    audit["maximum_errors"][key] = max(audit["maximum_errors"].get(key, 0.), err)
    np.testing.assert_allclose(x, y, atol=tol, rtol=0)


def sign(x, zero):
    return np.where(x > zero, 1, np.where(x < -zero, -1, 0))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", type=Path, required=True)
    ap.add_argument("--directory", type=Path, default=Path(__file__).resolve().parent)
    ap.add_argument("--models", nargs="*", default=sorted(MODELS))
    args = ap.parse_args()
    out = args.directory
    cp = out/"checkpoints"
    assert digest(out/"DESIGN.md") == DESIGN_SHA
    audit = {
        "status": "RUNNING", "frozen_design_commit": DESIGN_COMMIT,
        "design_sha256": digest(out/"DESIGN.md"), "audit_code_sha256": digest(Path(__file__)),
        "independence": "No scorer imports, no KD-tree; original raw-centre arrays and explicit comparisons.",
        "fixed_sample_rule": "First and last witness after tile/month_index/query_native_index sort in every model/method/scale/radius/ref/scenario stratum; singleton checked once; empty strata retained.",
        "archive_sha256": {}, "input_output_sha256": {}, "internal_member_hash_checks": 0,
        "maximum_errors": {}, "strata": [], "sampled_events": [],
        "event_rows": 0, "tile_mass_checks": 0, "support_row_checks": 0, "sampled_witnesses": 0,
        "raw_pair_level_evaluations": 0,
        "versions": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__, "pyproj": pyproj.__version__},
    }
    common = np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(MASK)), dtype=np.uint8))[:34135].astype(bool)
    assert int(common.sum()) == 33711
    assert hashlib.sha256(common.tobytes()).hexdigest() == MASK_SHA
    with read_zip(args.inputs/"original_surface_geometry.zip", "8d92c9a1a63f979853906767124fc18663396afbc9de963fc0805f7cae7d20fc", audit) as z:
        with np.load(io.BytesIO(z.read("offshore_fields.npz")), allow_pickle=False) as a:
            geometry = {k:a[k] for k in ["sample_id", "lat", "lon"]}
    with read_zip(args.inputs/"regional_frame.zip", "13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060", audit) as z:
        frame = pd.read_csv(z.open("opportunity_tiles.csv"))
    frame = frame.loc[(frame.band_km == 5) & frame.tile.isin(TILES)].sort_values("tile")
    assert len(frame) == 38 and frame.block.nunique() == 4
    geod = pyproj.Geod(ellps="WGS84")
    distances = {}
    for t in frame.itertuples():
        distances[int(t.tile)] = geod.inv(
            np.full(len(geometry["lat"]), t.lon), np.full(len(geometry["lat"]), t.lat),
            geometry["lon"], geometry["lat"])[2]/1000.
    for model in args.models:
        h, tsd, ssd = MODELS[model]
        name = ("vertical-regional-" if model in SEPARATE_REGIONAL else "vertical-local-")+model+".zip"
        with read_zip(args.inputs/name, h, audit) as z:
            with np.load(io.BytesIO(z.read("vertical_fields.npz")), allow_pickle=False) as inp:
                a = dict(inp)
            rec = json.loads(z.read("receipt.json"))
        assert rec["model"] == model and rec["status"] == "EXTRACTED" and rec["original_native_replay"]
        ix = a["raw_index"]
        native = a["native_index"]
        depths = a["depth_m"]
        assert np.all(np.diff(depths) > 0) and depths[-1] <= 100.
        near = int(np.argmin(np.abs(depths-30)))
        assert 0 < near < len(depths)-1 and abs(depths[near]-30) <= 10
        assert len(np.unique(ix)) == len(ix) and common[ix].all()
        for k in geometry:
            np.testing.assert_array_equal(a[k], geometry[k][ix])
        wet = np.ones((len(ix),len(depths)),dtype=bool)
        for e in ["historical", "ssp245", "ssp585"]:
            wet &= np.isfinite(a[e]).all(axis=3).all(axis=0)
        wet &= wet[:,0][:,None]
        # Verify duplicate-native equality before choosing any representative.
        _, first, inverse = np.unique(native, return_index=True, return_inverse=True)
        for e in ["historical", "ssp245", "ssp585"]:
            np.testing.assert_array_equal(a[e], a[e][:,first[inverse]])
        domains = {}
        for tile in TILES:
            all_d = distances[tile]
            d = all_d[ix]
            raw_q = np.flatnonzero((d > 2) & (d <= 100))
            np.testing.assert_array_equal(np.sort(ix[raw_q]), np.flatnonzero(common & (all_d > 2) & (all_d <= 100)))
            q = raw_q[wet[raw_q,near]]
            assert len(q) >= 5 and len(q) >= .8*len(raw_q)
            for radius in [100,1000]:
                raw_c = np.flatnonzero((d > 2) & (d <= radius))
                np.testing.assert_array_equal(np.sort(ix[raw_c]), np.flatnonzero(common & (all_d > 2) & (all_d <= radius)))
                c = raw_c[wet[raw_c,near]]
                assert len(c) >= (5 if radius == 100 else 20) and len(c) >= .8*len(raw_c)
                domains[tile,radius] = (q,c)
            assert set(domains[tile,100][1]).issubset(set(domains[tile,1000][1]))
        ep = cp/(model+"_witness.csv.gz")
        tp = cp/(model+"_tile.csv")
        sp = cp/(model+"_support.csv")
        events = pd.read_csv(ep)
        tiles = pd.read_csv(tp)
        support = pd.read_csv(sp)
        audit["input_output_sha256"][str(ep.relative_to(out))] = digest(ep)
        audit["input_output_sha256"][str(tp.relative_to(out))] = digest(tp)
        audit["input_output_sha256"][str(sp.relative_to(out))] = digest(sp)
        assert len(support) == 76 and not support.duplicated(["model","tile","radius"]).any()
        for sr in support.itertuples():
            q,c = domains[int(sr.tile),int(sr.radius)]
            d = distances[int(sr.tile)][ix]
            assert sr.q_raw == len(q) and sr.q_native == len(np.unique(native[q]))
            assert sr.candidate_raw == len(c) and sr.candidate_native == len(np.unique(native[c]))
            assert sr.q_frame == ((d > 2)&(d <= 100)).sum()
            assert sr.candidate_frame == ((d > 2)&(d <= sr.radius)).sum()
            close([sr.reference_wet_depth_m,sr.shallow_depth_m,sr.near30_depth_m,sr.deepest_m],
                  [depths[near],depths[0],depths[near],depths[-1]],audit,"support_depths")
            assert sr.n_levels == len(depths)
            audit["support_row_checks"] += 1
        assert len(tiles) == 38*4*2*2*2 and not tiles.duplicated(TILE_KEYS).any()
        assert not events.duplicated(TILE_KEYS+["month_index","query_native_index"]).any()
        assert set(tiles.model) == {model}
        if len(events):
            assert set(events.model) == {model} and (events.query_weight > 0).all()
        audit["event_rows"] += len(events)
        sums = events.groupby(TILE_KEYS).query_weight.sum()
        ti = tiles.set_index(TILE_KEYS)
        assert sums.index.isin(ti.index).all()
        sums = sums.reindex(ti.index,fill_value=0.)
        close(sums.to_numpy(), ti.split_deep_only.to_numpy(), audit, "all_tile_event_mass", 1e-12)
        audit["tile_mass_checks"] += len(ti)
        assert events["ref_T_class"].isin([-1,0,1]).all() and events["ref_S_class"].isin([-1,0,1]).all()
        assert not ((events.ref_T_class == 0) & (events.ref_S_class == 0)).any()
        for method,scale in TOLERANCES:
            tol = np.array([tsd,ssd])*scale if method == "annual_sd" else np.array([.25,.1])
            for radius,ref,scenario in itertools.product([100,1000],["shallow","near30"],["ssp245","ssp585"]):
                keys = dict(model=model,method=method,scale=scale,radius=radius,ref=ref,scenario=scenario)
                chosen = events.loc[(events.method == method)&(events.scale == scale)&(events.radius == radius)&(events.ref == ref)&(events.scenario == scenario)].sort_values(["tile","month_index","query_native_index"],kind="stable")
                subt = tiles.loc[(tiles.method == method)&(tiles.scale == scale)&(tiles.radius == radius)&(tiles.ref == ref)&(tiles.scenario == scenario)]
                assert len(subt) == 38
                rec_stratum = dict(keys,event_count=len(chosen),tile_count=len(subt),sum_tile_split_deeper_only_mass=float(subt.split_deep_only.sum()),empty=len(chosen)==0,sample_count=0)
                if not len(chosen):
                    assert (subt.split_deep_only == 0).all(), keys
                    audit["strata"].append(rec_stratum)
                    continue
                picks = chosen.iloc[sorted(set([0,len(chosen)-1]))]
                rec_stratum["sample_count"] = len(picks)
                audit["strata"].append(rec_stratum)
                j = 0 if ref == "shallow" else near
                for ev in picks.itertuples():
                    tile,month = int(ev.tile),int(ev.month_index)
                    assert month in [0,1,2]
                    q,c = domains[tile,radius]
                    qraw = q[native[q] == int(ev.query_native_index)]
                    assert len(qraw) > 0
                    close([ev.tolerance_T,ev.tolerance_S],tol,audit,"tolerance")
                    assert ev.q_raw == len(q) and ev.query_raw_multiplicity == len(qraw)
                    close(ev.query_weight,len(qraw)/len(q)/3.,audit,"query_weight")
                    historical = a["historical"][month,qraw[0],j]
                    fixed_values = a[scenario][month,c,j]
                    fdist = np.abs((fixed_values-historical)/tol)
                    scalar = (fdist <= MATCH_LIMIT).any(axis=0)
                    assert scalar.all() and not (fdist <= MATCH_LIMIT).all(axis=1).any(), keys
                    hit = []
                    depth_candidates = []
                    depth_norms = []
                    for k in range(len(depths)):
                        ck = c[wet[c,k]]
                        norm = np.max(np.abs((a[scenario][month,ck,k]-historical)/tol),axis=1) if len(ck) else np.array([])
                        depth_candidates.append(ck)
                        depth_norms.append(norm)
                        hit.append(bool((norm <= MATCH_LIMIT).any()))
                        audit["raw_pair_level_evaluations"] += len(ck)
                    assert any(hit[j+1:]) and not any(hit[:j]), keys
                    selected = next(k for k in range(j+1,len(depths)) if hit[k])
                    ck = depth_candidates[selected]
                    norm = depth_norms[selected]
                    minimum = float(norm.min())
                    tied = ck[norm == minimum]
                    expected_native = int(native[tied].min())
                    assert int(ev.witness_native_index) == expected_native, (keys,ev.witness_native_index,expected_native)
                    ci = tied[np.flatnonzero(native[tied] == expected_native)[0]]
                    fr,fd = a[scenario][month,ci,j],a[scenario][month,ci,selected]
                    rr = fr-historical
                    gradient = fd-fr
                    rd = fd-historical
                    close(ev.depth_m,depths[j],audit,"reference_depth")
                    close(ev.selected_depth_m,depths[selected],audit,"selected_depth")
                    close(ev.depth_offset_m,depths[selected]-depths[j],audit,"depth_offset")
                    for label,actual in [("historical",historical),("future_ref",fr),("future_deep",fd),("ref_residual",rr),("g",gradient),("deep_residual",rd)]:
                        close([getattr(ev,label+"_T"),getattr(ev,label+"_S")],actual,audit,label)
                    close(rr+gradient,rd,audit,"independent_residual_identity")
                    close([ev.ref_chebyshev,ev.deep_chebyshev],[np.max(np.abs(rr/tol)),np.max(np.abs(rd/tol))],audit,"chebyshev")
                    assert np.max(np.abs(rr/tol)) > MATCH_LIMIT and np.max(np.abs(rd/tol)) <= MATCH_LIMIT
                    np.testing.assert_array_equal([ev.ref_T_class,ev.ref_S_class],sign(rr,tol*MATCH_LIMIT))
                    np.testing.assert_array_equal([ev.g_T_sign,ev.g_S_sign],sign(gradient,SIGN_ZERO))
                    audit["sampled_witnesses"] += 1
                    audit["sampled_events"].append(dict(keys,tile=tile,month_index=month,query_native_index=int(ev.query_native_index),witness_native_index=expected_native,selected_depth_m=float(depths[selected]),raw_queries=len(q),raw_candidates=len(c),matching_minimum_native_count=len(np.unique(native[tied])),status="PASS"))
        print(json.dumps({"model":model,"event_rows":len(events),"cumulative_samples":audit["sampled_witnesses"],"status":"PASS"}),flush=True)
    audit["models"] = len(args.models)
    audit["strata_count"] = len(audit["strata"])
    assert audit["strata_count"] == len(args.models)*32
    audit["empty_strata_count"] = sum(r["empty"] for r in audit["strata"])
    audit["nonempty_strata_count"] = audit["strata_count"]-audit["empty_strata_count"]
    audit["status"] = "PASS"
    audit["scope"] = "All tile event masses and support geometry; fixed first/last event sample only for raw value/depth/native witness verification. No claim of exhaustive per-event replay."
    (out/"INDEPENDENT_WITNESS_AUDIT.json").write_text(json.dumps(audit,indent=2,default=serial)+"\n")
    print(json.dumps({k:audit[k] for k in ["status","models","strata_count","empty_strata_count","nonempty_strata_count","sampled_witnesses","event_rows","tile_mass_checks","support_row_checks","raw_pair_level_evaluations","maximum_errors"]},indent=2))


if __name__ == "__main__":
    main()
