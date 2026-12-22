#!/bin/bash
# The I.K.E. Translation Engine's runtime: CTranslate2 built WITHOUT Intel MKL,
# with oneDNN (static) for the matrix products and CTranslate2's own CPU
# dispatch (SSE4.1 at least; AVX, AVX2 and AVX-512 chosen at run time), so
# the same file runs on a 10-15 year old processor without AVX2 and on a new
# one, on Intel and on AMD. SentencePiece (the official wheel from PyPI, its
# sha256 checked) goes in the same archive. One archive per Python ABI.
#
# The archive is a zip with only the four package folders
# ike/translatemodels.py accepts (ctranslate2, ctranslate2.libs,
# sentencepiece, sentencepiece.libs): no dist-info, no scripts, no data.
#
#   tools/build-translate-runtime.sh OUT_DIR PYTHON...   (python3.14 python3.15)
#
# Needs: git, cmake, ninja, a C++17 compiler, network (GitHub, PyPI).
# Versions are pinned below; tools/translate-update.py moves them (CTranslate2's tags, the newest oneDNN,
# pybind11, spdlog and cpu_features of the major versions CTranslate2 names, SentencePiece's wheels): a new one
# is a change of this file.
set -euo pipefail

CT2_VERSION=4.9.1
CT2_COMMIT=88e735ac42a2a97c7c10daec4e7ce9db49edf562
ONEDNN_VERSION=3.1.1          # the newest of the major version CTranslate2's own wheels are built with
PYBIND11_VERSION=2.13.6       # compiled into CTranslate2's Python module: the newest of the major CTranslate2 names
SPDLOG_VERSION=1.10.0         # CTranslate2's git submodules, compiled into its library: the newest of the major
CPU_FEATURES_VERSION=0.7.0    # of the commit CTranslate2's tag names
SPM_VERSION=0.2.3
PLATFORM=manylinux_2_39_x86_64  # glibc 2.39 (Ubuntu 24.04, the builder); Arch Linux's is newer
declare -A SPM_SHA256=(
  [cp314]=22dce81a65b8a1819eef9fef4970d6581ea0cbde7f58fbbbb42521535eba15e2
  [cp315]=016218e381da4c492323f2d7959012338795a2fb2dfccf14a2bc421c1b040612
)

out=$(realpath -m "${1:?output directory}"); shift
[ $# -gt 0 ] || { echo "give at least one Python interpreter" >&2; exit 2; }
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
jobs=$(nproc)
mkdir -p "$out"

# A build prints the commands it runs: an error that names a file it made, a link's above all, is explained by how
# that file was compiled, and AUTOMAT's AIs read those lines with the error (docs/automat/JAMS.md 95). When it
# fails it says what compiled it too: the compiler, and what it turns on by itself, which no command shows (96)
build() {
  cmake --build "$1" -j "$jobs" --target install --verbose && return
  { echo "the compiler, and what it turns on with no option asking (c++ -Q --help=target):"
    c++ --version | head -n 1
    c++ -Q --help=target | grep -E '^ +-m(arch|tune)=|^ +-m(sse4\.1|avx|avx2|avx512f)[[:space:]]'; } >&2 || :
  exit 1
}

git clone -q --depth 1 --branch "v$ONEDNN_VERSION" https://github.com/oneapi-src/oneDNN.git "$work/onednn"
cmake -S "$work/onednn" -B "$work/onednn-build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
  -DCMAKE_INSTALL_PREFIX="$work/prefix" -DCMAKE_CXX_FLAGS="-fno-math-errno" -DCMAKE_POSITION_INDEPENDENT_CODE=ON \
  -DONEDNN_LIBRARY_TYPE=STATIC -DONEDNN_BUILD_EXAMPLES=OFF -DONEDNN_BUILD_TESTS=OFF \
  -DONEDNN_ENABLE_WORKLOAD=INFERENCE -DONEDNN_ENABLE_PRIMITIVE="CONVOLUTION;REORDER" \
  -DONEDNN_BUILD_GRAPH=OFF
build "$work/onednn-build"

git clone -q --depth 1 --branch "v$CT2_VERSION" --recurse-submodules --shallow-submodules \
  https://github.com/OpenNMT/CTranslate2.git "$work/ct2"
[ "$(git -C "$work/ct2" rev-parse HEAD)" = "$CT2_COMMIT" ] || { echo "CTranslate2 tag moved" >&2; exit 1; }
for sub in "spdlog v$SPDLOG_VERSION" "cpu_features v$CPU_FEATURES_VERSION"; do
  read -r name tag <<< "$sub"
  git -C "$work/ct2/third_party/$name" fetch -q --depth 1 origin tag "$tag"
  git -C "$work/ct2/third_party/$name" checkout -q "$tag"
done
cmake -S "$work/ct2" -B "$work/ct2-build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
  -DCMAKE_INSTALL_PREFIX="$work/prefix" -DCMAKE_PREFIX_PATH="$work/prefix" \
  -DCMAKE_CXX_FLAGS="-march=x86-64 -msse4.1 -fno-math-errno" -DWITH_MKL=OFF -DWITH_DNNL=ON -DOPENMP_RUNTIME=COMP \
  -DENABLE_CPU_DISPATCH=ON -DWITH_CUDA=OFF -DBUILD_CLI=OFF -DBUILD_TESTS=OFF
build "$work/ct2-build"
strip --strip-unneeded "$work"/prefix/lib/libctranslate2.so.*.*.*

for python in "$@"; do
  tag=$("$python" -c 'import sys; print("cp%d%d" % sys.version_info[:2])')
  [ -n "${SPM_SHA256[$tag]:-}" ] || { echo "no SentencePiece hash for $tag" >&2; exit 1; }
  env=$work/venv-$tag
  "$python" -m venv "$env"
  "$env/bin/pip" install -q "pybind11==$PYBIND11_VERSION" setuptools wheel auditwheel patchelf
  rm -rf "$work/ct2/python/build"
  (cd "$work/ct2/python" && CTRANSLATE2_ROOT="$work/prefix" "$env/bin/pip" wheel -q --no-deps \
    --no-build-isolation -w "$work/raw-$tag" .)
  # the libraries it needs (CTranslate2's, GCC's OpenMP) copied next to it, found through its RPATH; refused,
  # the log says why: which versioned symbols of which library are too new, the tag they hold the wheel to
  # (its error alone does not name them, and a fix read from the log is a guess without them: JAMS.md 88)
  if ! PATH="$env/bin:$PATH" LD_LIBRARY_PATH="$work/prefix/lib" auditwheel repair --plat "$PLATFORM" \
      -w "$work/fixed-$tag" "$work"/raw-$tag/ctranslate2-*.whl; then
    PATH="$env/bin:$PATH" LD_LIBRARY_PATH="$work/prefix/lib" auditwheel show "$work"/raw-$tag/ctranslate2-*.whl >&2
    # and the functions behind it: each one the wheel's libraries and CTranslate2's take from glibc at a version
    # newer than the tag's (auditwheel names the library and the version, never the function: JAMS.md 90)
    # (only a manylinux tag holds a glibc version; at most 40 lines, so the log's end the AIs read keeps the error)
    glibc=${PLATFORM#manylinux_2_}
    glibc=${glibc%%_*}
    case $glibc in '' | *[!0-9]*) glibc= ;; esac
    if [ -n "$glibc" ]; then
      rm -rf "$work/show-$tag"
      "$env/bin/python" -m zipfile -e "$(ls "$work"/raw-$tag/ctranslate2-*.whl)" "$work/show-$tag"
      find "$work/show-$tag" "$work/prefix/lib" -name '*.so*' -type f -exec objdump -T {} + \
        | awk -v tag="$glibc" '/\*UND\*/ && match($0, /GLIBC_2\.[0-9]+/) &&
            substr($0, RSTART + 8, RLENGTH - 8) + 0 > tag + 0 {
              print "newer than glibc 2." tag " of the tag: " $NF " (" substr($0, RSTART, RLENGTH) ")" }' \
        | sort -u | head -n 40 >&2 || :
    fi
    exit 1
  fi
  "$env/bin/pip" download -q --no-deps --only-binary=:all: -d "$work/spm-$tag" "sentencepiece==$SPM_VERSION"
  spm=$(ls "$work"/spm-$tag/sentencepiece-*.whl)
  echo "${SPM_SHA256[$tag]}  $spm" | sha256sum -c --quiet
  "$python" - "$out/ike-translate-runtime-$CT2_VERSION-$tag.zip" "$work"/fixed-$tag/ctranslate2-*.whl "$spm" <<'EOF'
import sys
import zipfile

ALLOWED = {"ctranslate2", "ctranslate2.libs", "sentencepiece", "sentencepiece.libs"}
target, *wheels = sys.argv[1:]
seen = set()
with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as out:
    for wheel in wheels:
        with zipfile.ZipFile(wheel) as source:
            for info in sorted(source.infolist(), key=lambda i: i.filename):
                name = info.filename
                top = name.split("/")[0]
                if top not in ALLOWED or name.endswith("/") or "/__pycache__/" in name:
                    continue
                if top == "ctranslate2" and not (name.endswith(".py") or (name.count("/") == 1 and name.split("/")[1].startswith("_ext") and name.endswith(".so"))):
                    continue
                if name in seen:
                    raise SystemExit("duplicate " + name)
                seen.add(name)
                entry = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))
                entry.external_attr = (0o100644 << 16)
                entry.compress_type = zipfile.ZIP_DEFLATED
                out.writestr(entry, source.read(info))
EOF
done
(cd "$out" && sha256sum ike-translate-runtime-*.zip && stat -c '%s %n' ike-translate-runtime-*.zip)
