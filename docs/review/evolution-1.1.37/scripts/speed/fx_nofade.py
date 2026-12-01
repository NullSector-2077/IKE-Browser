def steps(ike, qapp, out):
    from ike import polish
    polish.PARTS["page_fade"] = False
    yield 10**8
