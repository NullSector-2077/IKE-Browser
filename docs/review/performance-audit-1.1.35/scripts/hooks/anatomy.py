exec(open("/opt/audit/hooks/common.py").read())
def steps(ike, qapp, out):
    yield int(os.environ.get("SETTLE_MS", "25000"))
    out["t0_state"] = state()
    out["t0_tree"] = tree_pss()
    out["census"] = census()
    trim(); out["after_trim"] = state()
    if os.environ.get("PYTHONTRACEMALLOC"):
        import tracemalloc
        snap = tracemalloc.take_snapshot()
        out["traced_total_MB"] = round(sum(s.size for s in snap.statistics("filename")) / 2**20, 2)
        out["traced_by_file"] = [[str(s.traceback[0].filename).replace("/usr/lib/ike-browser/", ""), round(s.size / 2**20, 2)] for s in snap.statistics("filename")[:45]]
        out["traced_by_line"] = [[str(s.traceback[0]), round(s.size / 2**20, 2)] for s in snap.statistics("lineno")[:40]]
        agg = {}
        for st in snap.statistics("traceback"):
            key = None
            for fr in reversed(list(st.traceback)):
                if "/ike-browser/ike/" in fr.filename:
                    key = fr.filename.split("/ike/")[-1] + ":" + str(fr.lineno)
                    break
            key = key or ("(non-ike) " + str(st.traceback[-1].filename).split("/")[-1])
            agg[key] = agg.get(key, 0) + st.size
        out["traced_by_ike_caller"] = sorted([[k, round(v / 2**20, 2)] for k, v in agg.items()], key=lambda x: -x[1])[:40]
        return
    b = ike.blocker
    out["engine_refcount"] = sys.getrefcount(b.engine)
    eng = b.engine
    b.engine = None; b._way = None
    del eng
    gc.collect(); trim()
    out["no_engine"] = state()
    sc = b.scriptlets
    out["scriptlets_attrs"] = {k: type(v).__name__ for k, v in vars(sc).items()}
    for k, v in list(vars(sc).items()):
        if isinstance(v, (dict, list, set, str, bytes)):
            setattr(sc, k, type(v)())
    gc.collect(); trim()
    out["no_scriptlets"] = state()
    # dark lists, debounce, psl and other module-level data
    sizes = []
    for name, mod in list(sys.modules.items()):
        if not name.startswith("ike"):
            continue
        for k, v in list(vars(mod).items()):
            if isinstance(v, (dict, list, set, frozenset, str, bytes, tuple)) and not k.startswith("__"):
                try:
                    n = len(v)
                except Exception:
                    continue
                if n > 2000:
                    sizes.append([name + "." + k, type(v).__name__, n])
    out["big_module_data"] = sorted(sizes, key=lambda x: -x[2])[:40]
