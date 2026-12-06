#!/bin/bash
# Régénère la disposition, les icônes et la carte PDF, puis lance les tests.
# Nécessite Python 3 avec Pillow et numpy, Google Chrome (carte PDF) et pdftoppm (aperçu PNG).
set -euo pipefail
G="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$G/../.." && pwd)"
cd "$ROOT"
python3 -I "$G/build.py" clavier
python3 -I "$G/make_icons.py" clavier
python3 -I "$G/make_app_icon.py" installateur/AppIcon.icns docs/images/logo.png
python3 -I "$G/make_carte.py" clavier/Maohi.keylayout docs/carte-clavier-maohi.pdf docs/images/apercu-carte.png
python3 -I "$G/test_layouts.py" clavier
