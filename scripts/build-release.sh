#!/bin/sh
# Build a versioned AIRCE release ZIP + manifest + SHA-256 (local artifact only).
# Publishing or sending the artifact always requires separate owner approval.
set -eu
REPO=$(dirname "$(dirname "$0")")
cd "$REPO"
REV=$(git rev-parse --short HEAD)
DATE=$(date -u +%Y%m%d)
OUT="release/airce-${REV}-${DATE}.zip"
mkdir -p release
rm -f "$OUT" "$OUT.sha256" "$OUT.manifest.json"
git archive --format=zip --prefix="airce-${REV}/" -o "$OUT" HEAD
python - "$OUT" <<'EOF'
import hashlib, json, sys, zipfile
path = sys.argv[1]
names = zipfile.ZipFile(path).namelist()
manifest = {"revision": None, "files": len(names),
            "sha256": hashlib.sha256(open(path, "rb").read()).hexdigest()}
json.dump(manifest, open(path + ".manifest.json", "w"), indent=2)
open(path + ".sha256", "w").write(manifest["sha256"] + "  " + path.split("/")[-1] + "\n")
print(f"release: {path} ({len(names)} files)")
print(f"sha256:  {manifest['sha256']}")
EOF
