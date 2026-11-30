#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
T="${TINT_BUILD:-Build/Tint-Host}"
OUT="${OUT:-Build/pgmsl}"
LINK_TXT="$T/src/tint/CMakeFiles/tint_cmd_tint_cmd.dir/link.txt"

if [ ! -f "$LINK_TXT" ]; then
  if [ ! -d "Tools/dawn" ]; then
    git clone --depth 1 https://dawn.googlesource.com/dawn Tools/dawn
  fi
  cmake -S Tools/dawn -B "$T" -G "Unix Makefiles" \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_OSX_ARCHITECTURES=arm64 \
    -DCMAKE_OSX_DEPLOYMENT_TARGET=13.0 \
    -DDAWN_BUILD_MONOLITHIC_LIBRARY=OFF \
    -DDAWN_FETCH_DEPENDENCIES=ON \
    -DTINT_BUILD_CMD_TOOLS=ON \
    -DTINT_BUILD_MSL_WRITER=ON \
    -DTINT_BUILD_WGSL_READER=ON \
    -DTINT_BUILD_WGSL_WRITER=ON \
    -DTINT_BUILD_SPV_READER=OFF \
    -DTINT_BUILD_SPV_WRITER=OFF \
    -DTINT_BUILD_HLSL_WRITER=OFF \
    -DTINT_BUILD_GLSL_WRITER=OFF \
    -DTINT_BUILD_GLSL_VALIDATOR=OFF \
    -DTINT_BUILD_NULL_WRITER=OFF \
    -DTINT_BUILD_IR_BINARY=ON \
    -DDAWN_BUILD_SAMPLES=OFF \
    -DDAWN_ENABLE_D3D11=OFF \
    -DDAWN_ENABLE_D3D12=OFF \
    -DDAWN_ENABLE_VULKAN=OFF \
    -DDAWN_ENABLE_OPENGL=OFF \
    -DDAWN_ENABLE_OPENGLES=OFF \
    -DDAWN_ENABLE_DESKTOP_GL=OFF
  cmake --build "$T" --target tint_cmd_tint_cmd -j"$(sysctl -n hw.ncpu)"
fi

PGMSL_CC="$(find . .. -maxdepth 4 \( -name 'pgmsl.cc' -o -name 'pgmsl.cpp' \) 2>/dev/null | head -n 1)"
if [ -z "$PGMSL_CC" ] || [ ! -f "$PGMSL_CC" ]; then
  echo "Error: pgmsl source not found" >&2
  exit 1
fi
echo "Using pgmsl source: $PGMSL_CC"

mkdir -p "$(dirname "$OUT")"
LIBS=""
for f in $(tr ' ' '\n' < "$LINK_TXT" | grep '\.a$' | grep -v cmd_common); do
  if [ -f "$T/src/tint/$f" ]; then
    LIBS="$LIBS $T/src/tint/$f"
  elif [ -f "$T/$f" ]; then
    LIBS="$LIBS $T/$f"
  elif [ -f "$f" ]; then
    LIBS="$LIBS $f"
  fi
done

c++ -O2 -std=c++20 -arch arm64 -mmacosx-version-min=13.0 -fno-rtti -fno-exceptions \
  -DTINT_BUILD_MSL_WRITER=1 -DTINT_BUILD_WGSL_READER=1 -DTINT_BUILD_WGSL_WRITER=1 -DTINT_BUILD_SPV_READER=0 \
  -DTINT_BUILD_SPV_WRITER=0 -DTINT_BUILD_HLSL_WRITER=0 -DTINT_BUILD_GLSL_WRITER=0 -DTINT_BUILD_GLSL_VALIDATOR=0 \
  -DTINT_BUILD_NULL_WRITER=0 -DTINT_BUILD_IR_BINARY=1 -DTINT_BUILD_IS_MAC=1 -DTINT_BUILD_IS_LINUX=0 -DTINT_BUILD_IS_WIN=0 -DNDEBUG -DDAWN_HAVE_UTILS_BUILD_CONFIG \
  -ITools/dawn -ITools/dawn/include -I$T/gen -I$T/gen/src "$PGMSL_CC" $LIBS $LIBS \
  -framework Foundation -framework Metal -framework CoreGraphics -o "$OUT"

if [ "$OUT" != "Tools/pgmsl/pgmsl" ]; then
  mkdir -p Tools/pgmsl
  cp "$OUT" Tools/pgmsl/pgmsl
fi
chmod +x Tools/pgmsl/pgmsl
