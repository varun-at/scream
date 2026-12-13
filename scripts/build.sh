#!/bin/bash
# Build dist/Scream.app and dist/Scream-<version>.zip (+ .sha256) for a GitHub release.
set -euo pipefail
cd "$(dirname "$0")/.."
VER=$(poetry run python -c "import scream; print(scream.__version__)")
[ -f assets/Scream.icns ] || poetry run python scripts/make_icon.py
rm -rf build dist
poetry run pyinstaller --noconfirm scream.spec
# Ad-hoc sign with a fixed designated requirement (the bundle id), so the signature identity stays the
# same across rebuilds and macOS keeps the Microphone/Accessibility/Input Monitoring grants after updates.
codesign --force --sign - -r='designated => identifier "com.scream.dictation"' dist/Scream.app
codesign --verify --deep --strict dist/Scream.app
cd dist
ditto -c -k --keepParent Scream.app "Scream-$VER.zip"
shasum -a 256 "Scream-$VER.zip" > "Scream-$VER.zip.sha256"
echo "Built dist/Scream-$VER.zip"
