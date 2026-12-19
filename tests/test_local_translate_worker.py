"""Worker protocol and alignment checks without downloading any models."""

import importlib.util
import json
import os
import re
import select
import subprocess
import sys
import threading
from collections import OrderedDict
from http.server import HTTPServer
from pathlib import Path
from types import SimpleNamespace

import pytest

from ike.translateworker import (
    MAX_CHARS,
    MAX_LINE,
    MAX_SEGMENTS,
    CT2Backend,
    FakeBackend,
    Worker,
    _byte_pieces,
    _cjk_spaces,
    _piece_offsets,
    project_runs,
)

ROOT = Path(__file__).resolve().parents[1]
FAKE = Path(__file__).with_name("fake_translate_worker.py")
HELLO = {"op": "hello", "proto": 1}
LOAD = {"op": "load", "model": "en-it/tiny@1", "path": "/test", "threads": 2}


def request(request_id, runs, **extra):
    return {"op": "tr", "model": LOAD["model"], "id": request_id, "segs": [{"k": "text", "runs": runs, **extra}]}


def lines(*messages):
    return b"".join(message if isinstance(message, bytes) else json.dumps(message).encode() + b"\n"
                    for message in messages)


def run_worker(*messages, script=FAKE, args=()):
    reply = subprocess.run(
        [sys.executable, "-I", str(script), *map(str, args)], input=lines(*messages),
        capture_output=True, check=True, timeout=10,
    )
    assert b"Traceback" not in reply.stderr
    return [json.loads(line) for line in reply.stdout.splitlines()]


def test_protocol_preserves_plain_text_and_reports_setup():
    runs = ['<script>alert("2")</script>', '"><img onerror=alert(1)>', "caffè 🦉\n"]
    ready, loaded, done = run_worker(HELLO, LOAD, request(17, runs, links=[1]), {"op": "bye"})
    assert ready["proto"] == 1
    assert ready["ct2"] == "fake"
    assert ready["op"] == "ready"
    assert set(ready["sandbox"]) >= {"no_new_privs", "net_namespace", "landlock_fs", "landlock_tcp",
                                     "rlimit_core", "rlimit_nofile", "omp_wait_passive"}
    assert all(type(value) is bool for value in ready["sandbox"].values())
    assert loaded["op"] == "loaded" and loaded["model"] == LOAD["model"]
    assert done["op"] == "done" and done["id"] == 17
    assert done["out"] == [{"k": "text", "runs": runs}]


def test_invalid_requests_are_rejected_and_worker_recovers():
    too_many = request(3, ["a"])
    too_many["segs"] *= MAX_SEGMENTS + 1
    responses = run_worker(
        b'x' * (MAX_LINE + 1) + b"\n",
        b"{malformed\n",
        b'{"op":"tr","id":123456789012345678901}\n',
        [],
        {"op": "hello", "proto": True},
        LOAD, HELLO, LOAD,
        request(1, ["œ" * (MAX_CHARS + 1)]),
        request(2, ["a", ""]),
        too_many,
        request(4, ["a"], links=[2]),
        request(5, ["\ud800"]),
        request(6, ["z" * MAX_CHARS]),
        {"op": "bye"},
    )
    assert responses[0] == {"op": "error", "message": "line too long"}
    assert [r["op"] for r in responses] == [
        "error", "error", "error", "error", "error", "error", "ready", "loaded",
        "error", "done", "error", "error", "error", "done",
    ]
    assert [r["id"] for r in responses[8:]] == [1, 2, 3, 4, 5, 6]
    assert responses[-1]["out"][0]["runs"] == ["z" * MAX_CHARS]


def test_cancel_discards_queued_and_running_replies():
    entered, release = threading.Event(), threading.Event()

    class BlockingBackend(FakeBackend):
        def translate(self, model, segments, beam):
            entered.set()
            assert release.wait(5)
            return super().translate(model, segments, beam)

    in_read, in_write = os.pipe()
    out_read, out_write = os.pipe()
    with os.fdopen(in_read, "rb") as stdin, os.fdopen(in_write, "wb", buffering=0) as writer, \
            os.fdopen(out_read, "rb", buffering=0) as reader, os.fdopen(out_write, "wb") as stdout:
        worker = Worker(stdin, stdout, BlockingBackend, {}, "test")
        thread = threading.Thread(target=worker.run, daemon=True)
        thread.start()
        writer.write(lines(HELLO, LOAD, request(1, ["a"])))
        try:
            assert entered.wait(5)
            writer.write(lines(request(2, ["b"]), {"op": "cancel", "ids": [1, 2, 9]}, {"op": "bye"}))
            replies = []
            for _ in range(3):
                assert select.select([reader], [], [], 5)[0]
                replies.append(json.loads(reader.readline()))
            assert [reply["op"] for reply in replies] == ["ready", "loaded", "cancelled"]
            assert replies[-1]["ids"] == [1, 2]
        finally:
            release.set()
        thread.join(5)
        assert not thread.is_alive()
        stdout.close()
        assert reader.read() == b""


def test_projects_contiguous_runs_with_spacing_and_final_punctuation():
    runs = ["Click ", "here", " to continue."]
    source = [(0, 5), (6, 10), (11, 13), (14, 23)]
    target = "Clicca qui per continuare!"
    target_spans = [(0, 6), (6, 10), (10, 14), (14, 25), (25, 26)]
    attention = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1], [1, 0, 0, 0]]
    assert project_runs(runs, source, target, target_spans, attention, links=[1]) == [
        "Clicca ", "qui", " per continuare!"
    ]


def test_projection_assigns_ambiguous_offsets_by_majority():
    runs = ["éé", "x"]
    assert project_runs(
        runs, [(1, 3), (0, 2), (2, 3)], "🦉 y",
        [(0, 1), (0, 1), (0, 1), (1, 3)],
        [[0, 1, 0], [0, 1, 0], [0, 0, 1], [0, 0, 1]],
    ) == ["🦉", " y"]
    assert project_runs(runs, [(0, 3), (2, 3)], "a b", [(0, 1), (1, 3)], [[1, 0], [0, 1]]) == ["a", " b"]


@pytest.mark.parametrize("attention", [
    [[0, 1], [1, 0]],  # crossed runs
    [[1, 0], [1, 0]],  # link would be empty
    [[0.5, 0.5], [0, 1]],  # source owners tied
    [[0, 0], [0, 1]],  # no alignment
    [[0, 0, 1], [0, 1, 0]],  # source EOS wins
    [[float("nan"), 0], [0, 1]],
    [[0, 1]],  # bad attention shape
])
def test_projection_declines_uncertain_alignment(attention):
    assert project_runs(["a", "b"], [(0, 1), (1, 2)], "x y", [(0, 1), (1, 3)], attention, links=[1]) is None


@pytest.mark.parametrize("modern", [True, False])
def test_sentencepiece_offsets_keep_unicode_character_indices(modern):
    def operation(value, out_type):
        assert out_type == ("offset_mapping" if modern else "immutable_proto")
        if modern:
            return {"pieces": ["é", "x"], "offsets": [(0, 1), (1, 2)], "text": "éx"}
        return SimpleNamespace(
            pieces=[SimpleNamespace(piece=piece, begin=i, end=i + 1) for i, piece in enumerate("éx")],
            text="éx",
        )

    processor = SimpleNamespace(encode=operation, decode=operation)
    if modern:
        processor.EncodeAsOffsetMapping = operation
    for value, decode in (("éx", False), (["é", "x"], True)):
        assert _piece_offsets(processor, value, decode) == (["é", "x"], [(0, 1), (1, 2)], "éx")


def sandbox_probe(code, *args):
    script = """import json, socket, sys
from pathlib import Path
from types import SimpleNamespace
from ike.translateworker import setup_process
report = setup_process(None, None)
""" + code + "\nprint(json.dumps([report, allowed]))"
    result = subprocess.run(
        [sys.executable, "-c", script, *map(str, args)], cwd=ROOT, capture_output=True, check=True, timeout=10,
    )
    return json.loads(result.stdout)


def test_worker_network_namespace_denies_access_to_browser_loopback():
    with HTTPServer(("127.0.0.1", 0), None) as server:
        report, allowed = sandbox_probe(
            """try:
    with socket.create_connection(("127.0.0.1", int(sys.argv[1])), timeout=1):
        allowed = True
except OSError:
    allowed = False
""", server.server_port,
        )
    if not report["net_namespace"] and not report["landlock_tcp"]:
        pytest.skip("worker network namespace and Landlock TCP isolation are unavailable")
    assert not allowed


def test_worker_landlock_denies_writing_outside_read_roots(tmp_path):
    target = tmp_path / "outside"
    report, allowed = sandbox_probe(
        """try:
    Path(sys.argv[1]).write_text("sandbox probe")
    allowed = True
except PermissionError:
    allowed = False
""", target,
    )
    if not report["landlock_fs"]:
        pytest.skip("Landlock filesystem restrictions are unavailable")
    assert not allowed
    assert not target.exists()


def test_worker_with_installed_native_runtime_and_model():
    runtime = importlib.util.find_spec("ctranslate2")
    if runtime is None or importlib.util.find_spec("sentencepiece") is None:
        pytest.skip("CTranslate2 and SentencePiece are not installed")
    raw_path = os.environ.get("IKE_TEST_CT2_MODEL")
    if not raw_path:
        pytest.skip("IKE_TEST_CT2_MODEL does not point to an installed model")
    path = Path(raw_path).resolve(strict=True)
    ready, loaded, done = run_worker(
        HELLO, {**LOAD, "path": str(path)}, request(1, ["Click ", "here", " to continue."], links=[1]),
        {"op": "bye"}, script=ROOT / "ike" / "translateworker.py",
        args=("--runtime", Path(runtime.origin).resolve().parents[1], "--models-root", path.parent),
    )
    assert ready["op"] == "ready" and "int8" in ready["types"]
    assert loaded["op"] == "loaded"
    assert done["op"] == "done" and len(done["out"][0]["runs"]) == 3 and done["out"][0]["runs"][1]


def test_published_runtime_without_mkl(tmp_path):
    """The runtime archive I.K.E. publishes (tools/build-translate-runtime.sh), unpacked as the
    browser unpacks it, runs the real worker in its sandbox with nothing else installed."""
    from ike.translatemodels import _extract_wheel

    archive, model = os.environ.get("IKE_TEST_CT2_RUNTIME"), os.environ.get("IKE_TEST_CT2_MODEL")
    if not archive or not model:
        pytest.skip("IKE_TEST_CT2_RUNTIME (a runtime archive) and IKE_TEST_CT2_MODEL are not set")
    python = os.environ.get("IKE_TEST_CT2_PYTHON", sys.executable)
    tag = subprocess.run([python, "-I", "-c", "import sys; print('cp%d%d' % sys.version_info[:2])"],
                         capture_output=True, text=True, check=True).stdout.strip()
    if not Path(archive).name.endswith("-%s.zip" % tag):
        pytest.skip("the runtime archive is not for %s (set IKE_TEST_CT2_PYTHON)" % tag)
    runtime = tmp_path / "runtime"
    runtime.mkdir()
    files = _extract_wheel(Path(archive), runtime, None)
    assert not any("mkl" in name.lower() for name in files)
    path = Path(model).resolve(strict=True)
    reply = subprocess.run(
        [python, "-I", str(ROOT / "ike" / "translateworker.py"), "--runtime", str(runtime),
         "--models-root", str(path.parent)],
        input=lines(HELLO, {**LOAD, "path": str(path)}, request(1, ["Click ", "here", " to continue."], links=[1]),
                    {"op": "bye"}),
        capture_output=True, check=True, timeout=60,
    )
    assert reply.stderr == b""
    ready, loaded, done = [json.loads(line) for line in reply.stdout.splitlines()]
    pinned = re.search(r"^CT2_VERSION=(\S+)", (ROOT / "tools" / "build-translate-runtime.sh").read_text("utf-8"), re.M)
    assert ready["op"] == "ready" and ready["ct2"] == pinned.group(1) and "int8" in ready["types"]
    assert loaded["op"] == "loaded"
    assert done["op"] == "done" and len(done["out"][0]["runs"]) == 3 and done["out"][0]["runs"][1]


def test_byte_pieces_become_characters():
    assert _byte_pieces("<0x3C>script> e 3 <0x3C> 4") == "<script> e 3 < 4"
    assert _byte_pieces("caff<0xC3><0xA8>") == "caffè"
    assert _byte_pieces("<0xC3> resta") == "<0xC3> resta"


def test_cjk_output_loses_the_spaces_of_segmented_training_text():
    assert _cjk_spaces("これ は この 記事 の 説明 です。") == "これはこの記事の説明です。"
    assert _cjk_spaces("I.K.E. は web です") == "I.K.E. は web です"
    assert _cjk_spaces("이것은 기사의 설명입니다") == "이것은 기사의 설명입니다"


def test_target_token_is_checked_by_the_protocol():
    ready, loaded, bad, wrong = run_worker(
        HELLO, {**LOAD, "token": ">>srp_Cyrl<<"}, {**LOAD, "token": "<<hrv>>"}, {**LOAD, "token": 7},
        {"op": "bye"})
    assert loaded == {"op": "loaded", "model": LOAD["model"], "ms": loaded["ms"]}
    assert bad["op"] == wrong["op"] == "error" and bad["message"] == "invalid target token"


class _Pieces:
    """Words as pieces, enough for the backend's offsets."""

    EncodeAsOffsetMapping = True

    def encode(self, text, out_type=str):
        words, spans, start = text.split(), [], 0
        for word in words:
            start = text.index(word, start)
            spans.append((start, start + len(word)))
            start += len(word)
        return {"pieces": words, "offsets": spans, "text": text} if out_type == "offset_mapping" else words

    def decode(self, pieces, out_type=str):
        text = " ".join(pieces)
        return self.encode(text, "offset_mapping") if out_type == "offset_mapping" else text


def test_a_model_of_several_languages_reads_its_target_token_first():
    """en-zls writes Bosnian, Croatian, Slovenian or Serbian: the token goes before the page's words,
    and its attention column belongs to no run of the page."""
    seen = []

    class Translator:
        def translate_batch(self, rows, return_attention=False, **options):
            seen.extend(rows)
            # the token's column is the strongest: counted as a word, the runs would be swapped
            return [SimpleNamespace(hypotheses=[["Kliknite", "ovdje"]],
                                    attention=[[[0.0, 0.9, 0.1, 0.0], [0.95, 0.05, 0.9, 0.0]]]) for _ in rows]

    backend = CT2Backend.__new__(CT2Backend)
    backend.models = OrderedDict({"en-hr/base@1": (None, 1, Translator(), _Pieces(), _Pieces(), ">>hrv<<")})
    out = backend.translate("en-hr/base@1", [{"k": "a", "runs": ["Click ", "here"], "links": [1]}], 1)
    assert seen == [[">>hrv<<", "Click", "here"]]
    assert out == [{"k": "a", "runs": ["Kliknite ", "ovdje"]}]
