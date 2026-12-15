#!/bin/sh
# rebuilds MANIFEST.sha256
find . -type f ! -path './.git/*' ! -path '*/__pycache__/*' ! -name MANIFEST.sha256 | sort | sed 's#^\./##' | xargs -d '\n' sha256sum > MANIFEST.sha256
