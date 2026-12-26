#!/bin/sh
# Rebuild README_AR.pdf from readme_ar.html.
# Needs Google Chrome (or Chromium) on the machine. Everything else is plain HTML.
# على ويندوز: chrome --headless=new --print-to-pdf=README_AR.pdf readme_ar.html
cd "$(dirname "$0")" || exit 1
CHROME=${CHROME:-google-chrome}
"$CHROME" --headless=new --disable-gpu --no-sandbox --no-pdf-header-footer \
    --virtual-time-budget=8000 \
    --print-to-pdf="$PWD/README_AR.pdf" "file://$PWD/readme_ar.html"
echo "built $PWD/README_AR.pdf"
