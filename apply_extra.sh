#!/bin/sh
# Runs once at install/update time inside the Flatpak sandbox (offline, only
# the runtime /usr and /app/extra are bound). Unpacks the official PdfCraft
# Linux tarball (GUI, pdfcraft-cli, OCR models, licences) into
# /app/extra/pdfcraft and deletes the archive.
set -eu

extra_root="${EXTRA_ROOT:-/app/extra}"
cd "$extra_root"
[ -f pdfcraft.tar.gz ] || { echo "missing extra-data: pdfcraft.tar.gz" >&2; exit 1; }

rm -rf pdfcraft work
mkdir -p work

bsdtar --no-same-owner -xf pdfcraft.tar.gz -C work
top="$(find work -mindepth 1 -maxdepth 1 -type d | head -1)"
[ -n "$top" ] || { echo "unexpected tarball layout (no top directory)" >&2; exit 1; }
mv "$top" pdfcraft

[ -x pdfcraft/bin/pdfcraft ] || { echo "pdfcraft GUI binary missing after unpack" >&2; exit 1; }
[ -x pdfcraft/bin/pdfcraft-cli ] || { echo "pdfcraft-cli missing after unpack" >&2; exit 1; }
[ -f pdfcraft/share/pdfcraft/models/text-recognition.onnx ] \
    || { echo "OCR models missing after unpack" >&2; exit 1; }

rm -rf work pdfcraft.tar.gz
