"""Run local translation in a separate process with a bounded JSON protocol.

Only this process imports the native runtime. The input thread handles cancellation
while the main thread loads models and runs inference.
"""

import argparse
import ctypes
import json
import math
import os
import platform
import re
import resource
import sys
import sysconfig
import threading
import unicodedata
from collections import Counter, OrderedDict, deque
from itertools import accumulate
from pathlib import Path
from time import monotonic

PROTOCOL = 1
MAX_LINE = 256 * 1024
MAX_SEGMENTS = 64
MAX_CHARS = 1500
MAX_TOKENS = 256
MAX_PENDING = 32
# a model serving several languages reads this token first, to know which one to write (">>pol<<")
TARGET_TOKEN = re.compile(r">>[a-z]{2,3}(?:_[A-Za-z]{2,4})?<<")


def project_runs(runs, source_spans, target, target_spans, attention, links=()):
    """Split the decoded sentence into contiguous runs or return None for fallback.

    Spans are half-open character offsets. Pieces crossing a source run boundary
    belong to the run with the most overlap. Multiple pieces decoding to a single
    target span vote for its owner.
    """
    if len(target_spans) != len(attention) or not source_spans:
        return None
    boundaries = [0, *accumulate(map(len, runs))]
    owners = []
    for start, end in source_spans:
        overlaps = [max(0, min(end, hi) - max(start, lo)) for lo, hi in zip(boundaries, boundaries[1:])]
        most = max(overlaps, default=0)
        owners.append(overlaps.index(most) if most and overlaps.count(most) == 1 else None)

    suffix = len(target.rstrip())
    while suffix and unicodedata.category(target[suffix - 1]).startswith("P"):
        suffix -= 1

    votes = {}
    for (start, end), row in zip(target_spans, attention):
        if not 0 <= start <= end <= len(target):
            return None
        end = min(end, suffix)
        if start >= end or not target[start:end].strip():
            continue
        if not len(owners) <= len(row) <= len(owners) + 1 or any(not math.isfinite(x) or x < 0 for x in row):
            return None
        high = max(row)
        strongest = {owners[i] if i < len(owners) else None for i, weight in enumerate(row) if weight == high}
        if not high or len(strongest) != 1 or None in strongest:
            return None
        votes.setdefault((start, end), Counter()).update(strongest)

    chunks = [""] * len(runs)
    cursor = 0
    current = None
    for (start, end), counts in sorted(votes.items()):
        best = counts.most_common(2)
        owner = best[0][0]
        if (len(best) > 1 and best[0][1] == best[1][1]) or start < cursor:
            return None
        if current is not None and owner < current:
            return None
        if target[cursor:start].strip():
            return None
        chunks[owner] += target[cursor:end]
        current, cursor = owner, end

    if current is None or target[cursor:suffix].strip():
        return None
    last = max((i for i, run in enumerate(runs) if run.strip()), default=current)
    if last < current:
        return None
    chunks[last] += target[cursor:]
    for i in range(1, len(runs)):
        if runs[i - 1] and runs[i - 1][-1].isspace() and runs[i] and not runs[i][0].isspace():
            stripped = chunks[i].lstrip()
            chunks[i - 1] += chunks[i][:len(chunks[i]) - len(stripped)]
            chunks[i] = stripped
    if any((run.strip() or i in links) and not chunks[i].strip() for i, run in enumerate(runs)):
        return None
    return chunks


class CT2Backend:
    """Load verified model directories supplied by the coordinator."""

    def __init__(self, models_root):
        import ctranslate2
        import sentencepiece

        self.ct2 = ctranslate2
        self.spm = sentencepiece
        self.models_root = models_root
        self.models = OrderedDict()

    def info(self):
        return {"ct2": self.ct2.__version__, "types": sorted(self.ct2.get_supported_compute_types("cpu"))}

    def load(self, model, path, threads, token=None):
        folder = Path(path).resolve(strict=True)
        if folder == self.models_root or not folder.is_relative_to(self.models_root) or not folder.is_dir():
            raise ValueError("model path outside installed models")
        cached = self.models.get(model)
        if cached and cached[:2] == (folder, threads) and cached[5] == token:
            self.models.move_to_end(model)
            return
        shared = folder / "vocab.spm"
        source_path = shared if shared.is_file() else folder / "source.spm"
        target_path = shared if shared.is_file() else folder / "target.spm"
        source = self.spm.SentencePieceProcessor(model_file=str(source_path))
        target = self.spm.SentencePieceProcessor(model_file=str(target_path))
        translator = self.ct2.Translator(
            str(folder), device="cpu", compute_type="int8", intra_threads=threads, inter_threads=1
        )
        self.models[model] = (folder, threads, translator, source, target, token)
        self.models.move_to_end(model)
        if len(self.models) > 2:
            self.models.popitem(last=False)

    def translate(self, model, segments, beam):
        _, _, translator, source, target, token = self.models[model]
        self.models.move_to_end(model)
        prefix = [token] if token else []
        source_rows = [_piece_offsets(source, "".join(seg["runs"])) for seg in segments]
        inputs = [prefix + pieces[:MAX_TOKENS - len(prefix)] for pieces, _, _ in source_rows]
        results = _infer(translator, inputs, beam, attention=any(len(seg["runs"]) > 1 for seg in segments))
        output = []
        fallback = {}
        for seg, (_, source_spans, _), result in zip(segments, source_rows, results):
            runs = seg["runs"]
            translated = None
            if result is None:
                translated = runs.copy()
            elif len(runs) == 1:
                translated = [_keep_whitespace(runs[0], target.decode(result.hypotheses[0]))]
            elif len(source_spans) <= MAX_TOKENS - len(prefix):
                _, target_spans, decoded = _piece_offsets(target, result.hypotheses[0], decode=True)
                # the target token is no word of the page: its attention column belongs to no run
                attention = [row[len(prefix):] for row in result.attention[0]]
                translated = project_runs(runs, source_spans, decoded, target_spans,
                                          attention, seg.get("links", ()))
                if translated is not None:
                    lead = runs[0][:len(runs[0]) - len(runs[0].lstrip())]
                    tail = runs[-1][len(runs[-1].rstrip()):]
                    translated[0] = lead + translated[0]
                    translated[-1] += tail
            if translated is None:
                for i, run in enumerate(runs):
                    if run.strip():
                        fallback.setdefault(run, []).append((len(output), i))
                translated = runs.copy()
            output.append({"k": seg["k"], "runs": translated})
        # Repeated runs share fallback results. Bound native batches even if one
        # segment contains many separate nodes.
        remaining = list(fallback)
        for start in range(0, len(remaining), MAX_SEGMENTS):
            batch = remaining[start:start + MAX_SEGMENTS]
            tokens = [prefix + source.encode(run, out_type=str)[:MAX_TOKENS - len(prefix)] for run in batch]
            for run, result in zip(batch, _infer(translator, tokens, beam, attention=False)):
                if result is not None:
                    text = _keep_whitespace(run, target.decode(result.hypotheses[0]))
                    for segment, index in fallback[run]:
                        output[segment]["runs"][index] = text
        for seg, item in zip(segments, output):
            item["runs"] = [run if run == old else _cjk_spaces(_byte_pieces(run))
                            for old, run in zip(seg["runs"], item["runs"])]
        return output


_BYTE_PIECES = re.compile(r"(?:<0x[0-9A-Fa-f]{2}>)+")


def _byte_pieces(text):
    """Byte pieces some vocabularies cannot turn back into text ("<0x3C>" for "<"), as their
    characters; a sequence that is not valid UTF-8 stays as it is."""
    def chars(match):
        try:
            return bytes(int(h, 16) for h in re.findall(r"<0x([0-9A-Fa-f]{2})>", match.group(0))).decode("utf-8")
        except UnicodeDecodeError:
            return match.group(0)
    return _BYTE_PIECES.sub(chars, text)


# Chinese and Japanese put no space between words; some models trained on segmented text do
_CJK = "\u3000-\u303f\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uff00-\uffef"
_CJK_SPACES = re.compile(r"(?<=[%s]) +(?=[%s])" % (_CJK, _CJK))


def _cjk_spaces(text):
    return _CJK_SPACES.sub("", text)


def _piece_offsets(processor, value, decode=False):
    # Both APIs expose Unicode offsets. The newer offset mapping does not
    # require the optional protobuf package.
    operation = processor.decode if decode else processor.encode
    if hasattr(processor, "EncodeAsOffsetMapping"):
        row = operation(value, out_type="offset_mapping")
        return row["pieces"], row["offsets"], row.get("text", value)
    row = operation(value, out_type="immutable_proto")
    return [p.piece for p in row.pieces], [(p.begin, p.end) for p in row.pieces], row.text


def _keep_whitespace(original, translated):
    if not translated.strip():
        return original
    return original[:len(original) - len(original.lstrip())] + translated.strip() + original[len(original.rstrip()):]


def _infer(translator, inputs, beam, attention):
    # Similar-length inputs can share a decoding limit and still run in native batches.
    buckets = {}
    for index, tokens in enumerate(inputs):
        if tokens:
            buckets.setdefault((len(tokens) - 1) // 16, []).append(index)
    results = [None] * len(inputs)
    for indices in buckets.values():
        longest = max(len(inputs[index]) for index in indices)
        rows = translator.translate_batch(
            [inputs[index] for index in indices], beam_size=beam, max_batch_size=32,
            max_input_length=MAX_TOKENS, max_decoding_length=min(MAX_TOKENS, 3 * longest // 2 + 10),
            return_attention=attention,
        )
        for index, row in zip(indices, rows):
            results[index] = row
    return results


class FakeBackend:
    """An identity translator for tests without the optional native packages."""

    def __init__(self):
        self.models = OrderedDict()

    def info(self):
        return {"ct2": "fake", "types": ["int8"]}

    def load(self, model, path, threads, token=None):
        self.models[model] = token
        self.models.move_to_end(model)
        if len(self.models) > 2:
            self.models.popitem(last=False)

    def translate(self, model, segments, beam):
        self.models.move_to_end(model)
        return [{"k": segment["k"], "runs": segment["runs"]} for segment in segments]


def _limited_int(text):
    if len(text) > 20:
        raise ValueError("integer too large")
    return int(text)


def _valid_id(value):
    return type(value) is int and 0 <= value < 2 ** 63


def _valid_text(value, size):
    return isinstance(value, str) and len(value) <= size and not any(
        "\ud800" <= char <= "\udfff" for char in value
    )


class _RequestError(ValueError):
    """Validation errors safe to return to the coordinator."""


def _segments(segs):
    if not isinstance(segs, list) or not 1 <= len(segs) <= MAX_SEGMENTS:
        raise _RequestError("invalid segment count")
    for seg in segs:
        if not isinstance(seg, dict) or not _valid_text(seg.get("k"), 512):
            raise _RequestError("invalid segment key")
        runs = seg.get("runs")
        if not isinstance(runs, list) or not 1 <= len(runs) <= MAX_CHARS:
            raise _RequestError("invalid runs")
        if any(not _valid_text(run, MAX_CHARS) for run in runs) or sum(map(len, runs)) > MAX_CHARS:
            raise _RequestError("segment too long or invalid text")
        links = seg.get("links", [])
        if not isinstance(links, list) or any(
            type(i) is not int or not 0 <= i < len(runs) or not runs[i] for i in links
        ):
            raise _RequestError("invalid link indexes")
    return segs


class Worker:
    def __init__(self, stdin, stdout, make_backend, sandbox, isa):
        self.stdin = stdin
        self.stdout = stdout
        self.make_backend = make_backend
        self.sandbox = sandbox
        self.isa = isa
        self.backend = None
        self.pending = deque()
        self.current_id = None
        self.current_cancelled = False
        self.finished = False
        self.condition = threading.Condition()

    def send(self, message):
        line = json.dumps(message, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
        if len(line) > MAX_LINE:
            self.error("reply too large", request_id=message.get("id"))
            return
        self.stdout.write(line + b"\n")
        self.stdout.flush()

    def error(self, text, request_id=None, model=None):
        message = {"op": "error", "message": text}
        if request_id is not None:
            message["id"] = request_id
        if model is not None:
            message["model"] = model
        self.send(message)

    def read(self):
        try:
            self.read_commands()
        finally:
            with self.condition:
                self.finished = True
                self.condition.notify()

    def read_commands(self):
        while line := self.stdin.readline(MAX_LINE + 2):
            if len(line.removesuffix(b"\n")) > MAX_LINE:
                while line and not line.endswith(b"\n"):
                    line = self.stdin.readline(MAX_LINE + 2)
                with self.condition:
                    self.error("line too long")
                continue
            try:
                request = json.loads(line.decode("utf-8"), parse_int=_limited_int)
                if not isinstance(request, dict):
                    raise _RequestError("expected an object")
            except (ValueError, RecursionError):
                with self.condition:
                    self.error("invalid JSON request")
                continue
            op = request.get("op")
            with self.condition:
                if op == "bye":
                    return
                if op == "cancel":
                    self.cancel(request.get("ids"))
                    continue
                request_id = request.get("id") if op == "tr" else None
                if op == "tr":
                    if not _valid_id(request_id):
                        self.error("invalid request id")
                        continue
                    if request_id == self.current_id or any(
                        r.get("op") == "tr" and r["id"] == request_id for r in self.pending
                    ):
                        self.error("duplicate pending request id")
                        continue
                if len(self.pending) >= MAX_PENDING:
                    model = request.get("model")
                    self.error("request queue full", request_id=request_id,
                               model=model if op == "load" and _valid_text(model, 128) else None)
                    continue
                self.pending.append(request)
                self.condition.notify()

    def cancel(self, ids):
        if not isinstance(ids, list) or len(ids) > MAX_SEGMENTS or not all(map(_valid_id, ids)):
            self.error("invalid cancellation ids")
            return
        wanted = set(ids)
        cancelled = {r["id"] for r in self.pending if r.get("op") == "tr" and r["id"] in wanted}
        self.pending = deque(r for r in self.pending if r.get("op") != "tr" or r["id"] not in wanted)
        if self.current_id in wanted and not self.current_cancelled:
            cancelled.add(self.current_id)
            self.current_cancelled = True
        self.send({"op": "cancelled", "ids": sorted(cancelled)})

    def handle(self, request):
        op = request.get("op")
        if op == "hello":
            proto = request.get("proto")
            if type(proto) is not int or proto != PROTOCOL:
                raise _RequestError("unsupported protocol")
            if self.backend is None:
                self.backend = self.make_backend()
            return {"op": "ready", "proto": PROTOCOL, "isa": self.isa, "sandbox": self.sandbox, **self.backend.info()}
        if op not in ("load", "tr"):
            raise _RequestError("unknown operation")
        if self.backend is None:
            raise _RequestError("hello required")

        model = request.get("model")
        if not model or not _valid_text(model, 128):
            raise _RequestError("invalid model id")
        start = monotonic()
        if op == "load":
            path, threads = request.get("path"), request.get("threads", 1)
            if not path or not _valid_text(path, 4096) or "\0" in path:
                raise _RequestError("invalid model path")
            if type(threads) is not int or not 1 <= threads <= 4:
                raise _RequestError("invalid thread count")
            token = request.get("token")
            if token is not None and not (isinstance(token, str) and TARGET_TOKEN.fullmatch(token)):
                raise _RequestError("invalid target token")
            self.backend.load(model, path, threads, token)
            reply = {"op": "loaded", "model": model}
        else:
            beam = request.get("beam", 1)
            if type(beam) is not int or beam not in (1, 2):
                raise _RequestError("invalid beam size")
            out = self.backend.translate(model, _segments(request.get("segs")), beam)
            reply = {"op": "done", "id": request["id"], "out": out}
        return {**reply, "ms": round((monotonic() - start) * 1000)}

    def run(self):
        threading.Thread(target=self.read, daemon=True).start()
        while True:
            with self.condition:
                self.condition.wait_for(lambda: self.pending or self.finished)
                if not self.pending:
                    return
                request = self.pending.popleft()
                self.current_id = request["id"] if request.get("op") == "tr" else None
                self.current_cancelled = False
            try:
                reply = self.handle(request)
                error = None
            except _RequestError as exc:
                error = str(exc)
            except Exception:
                # The native runtime's errors cannot be listed: any of them is one reply, never the
                # worker's end. Native exceptions may contain paths or text. Keep them out of the protocol.
                op = request.get("op")
                error = {
                    "hello": "worker initialization failed",
                    "load": "model load failed",
                    "tr": "translation failed",
                }.get(op if isinstance(op, str) else None, "invalid operation")
            with self.condition:
                if not self.current_cancelled:
                    if error is None:
                        self.send(reply)
                    else:
                        model = request.get("model")
                        self.error(error, self.current_id,
                                   model if request.get("op") == "load" and _valid_text(model, 128) else None)
                self.current_id = None


# Linux Landlock ABI on the Arch Linux x86-64 target.
_LANDLOCK_CREATE_RULESET = 444
_LANDLOCK_ADD_RULE = 445
_LANDLOCK_RESTRICT_SELF = 446
_LANDLOCK_READ_FILE = 1 << 2
_LANDLOCK_READ_DIR = 1 << 3
_LANDLOCK_EXECUTE = 1 << 0


class _Ruleset(ctypes.Structure):
    _fields_ = [("fs", ctypes.c_uint64), ("net", ctypes.c_uint64)]


class _PathRule(ctypes.Structure):
    # packed as in the kernel's header; Python 3.14 wants the layout named with _pack_
    _layout_ = "ms"
    _pack_ = 1
    _fields_ = [("access", ctypes.c_uint64), ("parent", ctypes.c_int32)]


def _landlock(libc, read_paths):
    if platform.machine() != "x86_64":
        return False, False
    abi = libc.syscall(_LANDLOCK_CREATE_RULESET, None, 0, 1)
    if abi < 1:
        return False, False

    # Handle all filesystem rights defined by the reported ABI, including writes.
    last_fs_bit = 15 if abi >= 5 else 14 if abi >= 3 else 13 if abi >= 2 else 12
    network = abi >= 4
    attrs = _Ruleset((1 << (last_fs_bit + 1)) - 1, 3 if network else 0)
    size = ctypes.sizeof(attrs) if network else ctypes.sizeof(ctypes.c_uint64)
    ruleset = libc.syscall(_LANDLOCK_CREATE_RULESET, ctypes.byref(attrs), size, 0)
    if ruleset < 0:
        return False, False
    try:
        for path in read_paths:
            try:
                fd = os.open(path, os.O_PATH | os.O_CLOEXEC)
            except FileNotFoundError:
                continue
            try:
                allowed = _LANDLOCK_READ_FILE
                if Path(path).is_dir():
                    allowed |= _LANDLOCK_READ_DIR | _LANDLOCK_EXECUTE
                rule = _PathRule(allowed, fd)
                if libc.syscall(_LANDLOCK_ADD_RULE, ruleset, 1, ctypes.byref(rule), 0):
                    return False, False
            finally:
                os.close(fd)
        # No TCP port rules are added; handled bind/connect are denied.
        applied = libc.syscall(_LANDLOCK_RESTRICT_SELF, ruleset, 0) == 0
        return applied, applied and network
    finally:
        os.close(ruleset)


def _try(action, *args):
    try:
        action(*args)
        return True
    except (OSError, ValueError):
        return False


def _limit(kind, ceiling):
    soft, hard = resource.getrlimit(kind)
    target = min(value for value in (ceiling, soft, hard) if value != resource.RLIM_INFINITY)
    resource.setrlimit(kind, (target, target))


def _cpu_isa():
    try:
        with open("/proc/cpuinfo", encoding="ascii") as cpuinfo:
            per_cpu = [set(line.split(":", 1)[1].split()) for line in cpuinfo if line.startswith("flags")]
    except (OSError, UnicodeError):
        return "unknown"
    flags = set.intersection(*per_cpu) if per_cpu else set()
    for flag, name in (("avx512f", "AVX-512"), ("avx2", "AVX2"), ("avx", "AVX"), ("sse4_1", "SSE4.1")):
        if flag in flags:
            return name
    return "unknown"


def setup_process(runtime, models_root, read_paths=()):
    """Apply restrictions before starting any thread or importing native packages."""
    os.environ["OMP_WAIT_POLICY"] = "PASSIVE"
    os.environ["GOMP_SPINCOUNT"] = "0"
    sys.dont_write_bytecode = True
    report = {
        "omp_wait_passive": True,
        "nice": _try(os.nice, 10),
        "sched_batch": hasattr(os, "SCHED_BATCH")
        and _try(os.sched_setscheduler, 0, os.SCHED_BATCH, os.sched_param(0)),
        "rlimit_core": _try(_limit, resource.RLIMIT_CORE, 0),
        "rlimit_nofile": _try(_limit, resource.RLIMIT_NOFILE, 64),
    }
    libc = ctypes.CDLL(None, use_errno=True)
    report["no_new_privs"] = libc.prctl(38, 1, 0, 0, 0) == 0
    unshare = getattr(os, "unshare", None)
    if unshare is not None:
        report["net_namespace"] = _try(unshare, os.CLONE_NEWUSER | os.CLONE_NEWNET)
    else:
        # The libc wrapper is also available on Python versions without os.unshare.
        report["net_namespace"] = libc.unshare(0x10000000 | 0x40000000) == 0

    # the interpreter's own standard library, wherever Python is installed (/usr on Arch Linux)
    stdlib = {sysconfig.get_path("stdlib"), sysconfig.get_path("platstdlib")}
    paths = ["/usr", "/etc/ld.so.cache", "/sys/devices/system/cpu", *sorted(p for p in stdlib if p), *read_paths]
    if runtime is not None:
        paths.append(runtime)
    if models_root is not None:
        paths.append(models_root)
    # Landlock may be unavailable, or disabled for the running kernel.
    try:
        report["landlock_fs"], report["landlock_tcp"] = _landlock(libc, paths)
    except OSError:
        report["landlock_fs"] = report["landlock_tcp"] = False
    return report


def main(make_fake=None, extend_parser=None, extra_reads=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models-root", type=Path, required=make_fake is None)
    parser.add_argument("--runtime", type=Path)
    if extend_parser is not None:
        extend_parser(parser)
    args = parser.parse_args()
    models_root = args.models_root.resolve() if args.models_root is not None else None
    runtime = args.runtime.resolve() if args.runtime is not None else None
    if runtime is not None:
        sys.path.insert(0, str(runtime))
    isa = _cpu_isa()
    report = setup_process(runtime, models_root, extra_reads(args) if extra_reads is not None else ())

    # Keep stdout exclusively for protocol messages, even if a native library logs.
    with os.fdopen(os.dup(sys.stdout.fileno()), "wb") as protocol:
        os.dup2(sys.stderr.fileno(), sys.stdout.fileno())
        sys.stdout = sys.stderr
        make_backend = (lambda: CT2Backend(models_root)) if make_fake is None else (lambda: make_fake(args))
        try:
            Worker(sys.stdin.buffer, protocol, make_backend, report, isa).run()
        except BrokenPipeError:
            pass


if __name__ == "__main__":
    main()
