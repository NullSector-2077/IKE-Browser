import os, glob
def steps(ike, qapp, out):
    for i in range(240):
        yield 1000
        b = ike.blocker
        if i > 20 and b.have_lists() and not b.building and getattr(b, "engine", None) is not None:
            break
    yield 20000   # dark lists, debounce, etc.
    out["have_lists"] = ike.blocker.have_lists()
    out["files"] = sorted((os.path.basename(p), os.path.getsize(p)) for p in glob.glob(os.environ["XDG_DATA_HOME"] + "/ike-browser/**", recursive=True) if os.path.isfile(p))
    out["config"] = {k: ike.config[k] for k in ("filter_lists", "last_lists_update", "last_darklists_update", "last_debounce_update", "lists_version")}
