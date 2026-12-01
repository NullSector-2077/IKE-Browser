def steps(ike, qapp, out):
    yield 2000
    done = {}
    ike.blocker.updated.connect(lambda ok, failed: done.update(ok=ok, failed=failed))
    if not done:
        ike.blocker.update()
    for _ in range(600):
        if done:
            break
        yield 500
    yield 8000
    out.update(done)
