#!/bin/bash
# gates.sh OBJDUMP EXE EXPORTS_DIR: the two build gates of WRENCH (dirty-side issue 455, "Build gates").
#
# CPU gate: fails if the EXE contains an instruction newer than the i486 (i586: CPUID, RDTSC,
# RDMSR, WRMSR, CMPXCHG8B; i686: CMOV, FCMOV, FCOMI, FUCOMI; MMX, 3DNow!, SSE registers).
# Import gate: fails if the EXE imports a name missing from exports/<dll>-exports.txt, the export
# lists of msvcrt.dll 6.00.9782.0 and the Windows 98 SE kernel32, user32, gdi32 and ddraw.dll.
# OBJDUMP is the toolchain's i686-w64-mingw32-objdump or a binutils objdump with PE support.
# Exit status 0 when both pass. Called by the Makefile for each EXE.
set -eu
objdump=$1; exe=$2; dir=$3
fail=0
tmp=$(mktemp)

# Count only instructions that use MMX or SSE registers, or are i586/i686-only.
bad=$("$objdump" -d "$exe" | grep -E $'\t[a-z]' | grep -c -E $'\t(cpuid|rdtsc|rdmsr|wrmsr|cmpxchg8b|cmov[a-z]*|fcmov[a-z]*|fu?comip?|emms|femms) |%mm[0-7]|%xmm[0-9]' || true)
if [ "$bad" -ne 0 ]; then echo "CPU gate: FAIL, $bad instructions newer than the i486"; fail=1; else echo "CPU gate: pass"; fi

"$objdump" -p "$exe" | awk '/DLL Name:/{d=tolower($3); sub(/\.dll$/,"",d); next} /^$/{d=""; next} d && $1 != "vma:" && NF >= 3 {print d, $NF}' > "$tmp"
n=0; miss=0
while read -r d name; do
	n=$((n+1))
	list="$dir/$d-exports.txt"
	if [ ! -f "$list" ]; then echo "  no export list for $d.dll ($name)"; miss=$((miss+1)); continue; fi
	grep -q -E "[0-9a-f]{4} $name\$" "$list" || { echo "  $d.dll: $name not exported"; miss=$((miss+1)); }
done < "$tmp"
rm -f "$tmp"
if [ "$miss" -ne 0 ]; then echo "Import gate: FAIL, $miss of $n imports"; fail=1; else echo "Import gate: pass, $n imports"; fi
exit $fail
