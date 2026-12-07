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
# Versions are pinned below; a new CTranslate2 or oneDNN is a change of this file.
set -euo pipefail

CT2_VERSION=4.9.1
CT2_COMMIT=88e735ac42a2a97c7c10daec4e7ce9db49edf562
ONEDNN_VERSION=3.1.1          # the version CTranslate2's own wheels are built with
SPM_VERSION=0.2.3
# the builder's own glibc (Ubuntu's runner of tools/ci-pins.py); Arch Linux's is newer
PLATFORM=manylinux_$(ldd --version | head -1 | grep -oE '[0-9]+\.[0-9]+$' | tr . _)_x86_64
declare -A SPM_SHA256=(
  [cp314]=22dce81a65b8a1819eef9fef4970d6581ea0cbde7f58fbbbb42521535eba15e2
  [cp315]=016218e381da4c492323f2d7959012338795a2fb2dfccf14a2bc421c1b040612
)

out=$(realpath -m "${1:?output directory}"); shift
[ $# -gt 0 ] || { echo "give at least one Python interpreter" >&2; exit 2; }
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
jobs=$(nproc)
# CMake 4 no longer configures projects that ask for CMake < 3.5: oneDNN 3.1.1 and CTranslate2's cpu_features do
export CMAKE_POLICY_VERSION_MINIMUM=3.5
mkdir -p "$out"

git clone -q --depth 1 --branch "v$ONEDNN_VERSION" https://github.com/oneapi-src/oneDNN.git "$work/onednn"
cmake -S "$work/onednn" -B "$work/onednn-build" -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="$work/prefix" -DCMAKE_POSITION_INDEPENDENT_CODE=ON \
  -DONEDNN_LIBRARY_TYPE=STATIC -DONEDNN_BUILD_EXAMPLES=OFF -DONEDNN_BUILD_TESTS=OFF \
  -DONEDNN_ENABLE_WORKLOAD=INFERENCE -DONEDNN_ENABLE_PRIMITIVE="CONVOLUTION;REORDER" \
  -DONEDNN_BUILD_GRAPH=OFF
cmake --build "$work/onednn-build" -j "$jobs" --target install

git clone -q --depth 1 --branch "v$CT2_VERSION" --recurse-submodules --shallow-submodules \
  https://github.com/OpenNMT/CTranslate2.git "$work/ct2"
[ "$(git -C "$work/ct2" rev-parse HEAD)" = "$CT2_COMMIT" ] || { echo "CTranslate2 tag moved" >&2; exit 1; }
cmake -S "$work/ct2" -B "$work/ct2-build" -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="$work/prefix" -DCMAKE_PREFIX_PATH="$work/prefix" \
  -DCMAKE_CXX_FLAGS="-msse4.1" -DWITH_MKL=OFF -DWITH_DNNL=ON -DOPENMP_RUNTIME=COMP \
  -DENABLE_CPU_DISPATCH=ON -DWITH_CUDA=OFF -DBUILD_CLI=OFF -DBUILD_TESTS=OFF
cmake --build "$work/ct2-build" -j "$jobs" --target install
strip --strip-unneeded "$work"/prefix/lib/libctranslate2.so.*.*.*

for python in "$@"; do
  tag=$("$python" -c 'import sys; print("cp%d%d" % sys.version_info[:2])')
  [ -n "${SPM_SHA256[$tag]:-}" ] || { echo "no SentencePiece hash for $tag" >&2; exit 1; }
  env=$work/venv-$tag
  "$python" -m venv "$env"
  "$env/bin/pip" install -q "pybind11==2.13.6" setuptools wheel auditwheel patchelf
  rm -rf "$work/ct2/python/build"
  (cd "$work/ct2/python" && CTRANSLATE2_ROOT="$work/prefix" "$env/bin/pip" wheel -q --no-deps \
    --no-build-isolation -w "$work/raw-$tag" .)
  # the libraries it needs (CTranslate2's, GCC's OpenMP) copied next to it, found through its RPATH
  PATH="$env/bin:$PATH" LD_LIBRARY_PATH="$work/prefix/lib" auditwheel repair --plat "$PLATFORM" \
    -w "$work/fixed-$tag" "$work"/raw-$tag/ctranslate2-*.whl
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
