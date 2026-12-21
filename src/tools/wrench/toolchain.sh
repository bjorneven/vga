#!/bin/bash
# toolchain.sh DIR [CACHE]: installs the pinned mingw-lite cross toolchain for WRENCH into DIR.
#
# The Linux cross toolchain x-mingw32_486-msvcrt_win98-16.2.0-r1.tar.zst (103 MB, GCC 16.2.0,
# mingw-w64 14.0.0, everything built for the i486) comes from the download cache CACHE (default
# cache/, ignored by git) when a copy there has the pinned SHA-256; otherwise it is downloaded from the
# mingw-lite GitHub release into CACHE, checked, and kept there for the next install. Its layers are
# copied into one prefix, so it needs no overlay mount and no root. Afterwards
# DIR/bin/i686-w64-mingw32-gcc is the compiler. Called by make (WRENCH_TC, the first build of
# WRENCH.EXE or `make wrench-toolchain`). Needs curl, tar with zstd support and sha256sum.
# Dirty-side issue 455, "Toolchain"; the cache: issue #502.
set -eu
[ $# -ge 1 ] && [ $# -le 2 ] || { echo "usage: $0 DIR [CACHE]" >&2; exit 2; }
dir=$1
cache=${2:-cache}
rel=16.2.0-r1
file=x-mingw32_486-msvcrt_win98-$rel.tar.zst
url=https://github.com/redpanda-cpp/mingw-lite/releases/download/$rel/$file
sum=91a28c5b1760cb6cc63550422caf29a88e31a0ab91425ce5e52601a73cd5671f

mkdir -p "$cache"
if [ -f "$cache/$file" ] && (cd "$cache" && echo "$sum  $file" | sha256sum -c --status -); then
	echo "Using $cache/$file (SHA-256 checked)"
else
	echo "Downloading $url into $cache"
	curl -sSfL -o "$cache/$file.part" "$url"
	(cd "$cache" && echo "$sum  $file.part" | sha256sum -c -)
	mv "$cache/$file.part" "$cache/$file"
fi

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/x"
tar --zstd -xf "$cache/$file" -C "$tmp/x"
layers=$(find "$tmp/x" -maxdepth 3 -type d -name crt-target -printf '%h\n' | head -1)
[ -n "$layers" ] || { echo "toolchain.sh: no crt-target layer in $file" >&2; exit 1; }
mkdir -p "$dir"
for l in binutils crt-target gcc gcc-lib headers winpthreads mcfgthread thunk-target; do
	if [ -d "$layers/$l/usr/local" ]; then cp -a "$layers/$l/usr/local/." "$dir/"; fi
done
"$dir/bin/i686-w64-mingw32-gcc" --version | head -1
echo "Installed in $dir"
