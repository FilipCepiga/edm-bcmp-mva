#!/bin/sh
# Sprawozdanie: liczby z mva.py → dane.tex → sprawozdanie.pdf
# Wymaga results/wyniki.json (python3 mva.py) i tectonic (brew install tectonic).
set -e
cd "$(dirname "$0")"
python3 generuj_dane.py
PATH="/opt/homebrew/bin:$PATH" tectonic -X compile sprawozdanie.tex
echo "Gotowe: raport/sprawozdanie.pdf"
