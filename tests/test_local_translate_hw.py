from ike.translatehw import cpu_features, engine_supported, intra_threads, physical_cores


def test_cpu_flags_are_common_to_every_processor(tmp_path):
    cpuinfo = tmp_path / "cpuinfo"
    cpuinfo.write_text(
        "processor : 0\nflags : sse4_1 avx avx2 avx512f\n\n"
        "processor : 1\nflags : sse4_1 avx avx2\n",
    )
    assert cpu_features(cpuinfo) == dict(sse4_1=True, avx=True, avx2=True, avx512=False)
    assert engine_supported(cpuinfo) == (True, "")
    cpuinfo.write_text("flags : sse4_2\n")
    supported, reason = engine_supported(cpuinfo)
    assert not supported
    assert "SSE4.1" in reason
    assert not engine_supported(tmp_path / "missing")[0]


def test_counts_cores_across_packages_without_counting_siblings(tmp_path, monkeypatch):
    monkeypatch.setattr("ike.translatehw.os.cpu_count", lambda: 12)
    assert physical_cores(tmp_path) == 12
    for cpu, (package, core) in enumerate(((0, 0), (0, 0), (1, 0), (1, 2))):
        topology = tmp_path / f"cpu{cpu}" / "topology"
        topology.mkdir(parents=True)
        (topology / "physical_package_id").write_text(str(package))
        (topology / "core_id").write_text(str(core))
    assert physical_cores(tmp_path) == 3
    (topology / "core_id").write_text("-1")
    assert physical_cores(tmp_path) == 12


def test_thread_budget():
    assert [intra_threads(cores) for cores in (1, 2, 3, 6, 7, 24)] == [1, 1, 2, 2, 4, 4]
    assert intra_threads(24, battery=True) == 1
