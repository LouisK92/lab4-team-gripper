#!/usr/bin/env bash
# Rebuild marvel-fusion/multi-ife/ (gitignored): download MULTI-IFE m150304 (Mendeley) and the MULTI-3D.2026.2
# material library (Zenodo), verify checksums, extract, compile, and check against the bundled reference run.
# Needs gfortran (conda activate nextExpHack26-env; installed there from conda-forge).
set -euo pipefail
cd "$(dirname "$0")"
D=multi-ife; mkdir -p "$D/download" "$D/src" "$D/src3d" "$D/m150304" "$D/tables_lib"

fetch() { # url file checksum-cmd checksum
  [ -f "$D/download/$2" ] || curl -sSL -m 600 -o "$D/download/$2" "$1"
  echo "$4  $D/download/$2" | $3 -c
}
fetch "https://data.mendeley.com/public-files/datasets/cnrvy8czt7/files/7394ae6d-5207-41e4-8642-542ac24304e8/file_downloaded" \
  aezr_v1_0.tar.gz sha256sum 46e49b0f6f7901a36dd7cec24667da050e3a2945de3e3f4fbe3fc7d1c38606df
fetch "https://zenodo.org/api/records/21514501/files/MULTI-3D.2026.2.tar.gz/content" \
  MULTI-3D.2026.2.tar.gz md5sum 1ce74dfa3c9a16facbabfb3158ace85d

tar xzf "$D/download/aezr_v1_0.tar.gz" -C "$D/src"
tar xf "$D/src/Multi-IFE/multi_base/archive/MULTI-IFE-2015" -C "$D/m150304"
tar xzf "$D/download/MULTI-3D.2026.2.tar.gz" -C "$D/src3d"
for a in "$D"/src3d/MULTI-3D.2026.2/archive/mat_*; do
  n=$(basename "$a"); mkdir -p "$D/tables_lib/$n"; tar xf "$a" -C "$D/tables_lib/$n"
done

gfortran -O2 -o "$D/m150304/multi" "$D/m150304/m150304.f95"

# reference check: direct-drive example must reproduce the bundled output
R=runs/ref_2015DIR; mkdir -p "$R"
cp "$D/m150304/2015DIR.input" "$R/fort.12"; ln -sfn ../../$D/m150304/tables "$R/tables"
(cd "$R" && ../../$D/m150304/multi > screen.out)
n=$(diff "$R/screen.out" "$D/m150304/2015DIR.output" | grep -c '^<' || true)
echo "MULTI-IFE built: $D/m150304/multi  (reference diff: $n line(s); 1 last-digit rounding line is expected)"
