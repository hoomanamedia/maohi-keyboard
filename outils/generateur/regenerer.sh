#!/bin/bash
# Régénère tous les fichiers produits à partir des sources, puis lance les tests :
#   clavier/ (Maohi.keylayout et son icône), installateur/AppIcon.icns,
#   docs/images/logo.png, docs/carte-clavier-maohi.pdf
# Nécessite : Python 3 avec Pillow et numpy ; Google Chrome ou Chromium pour la carte PDF.
set -euo pipefail
cd "$(dirname "$0")"
ROOT="$(cd ../.. && pwd)"; V="$(cat "$ROOT/VERSION")"
C="$ROOT/clavier"   # fichier .keylayout isolé + icône (macOS 27 ignore les bundles)
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
# Les deux variantes sont générées dans un dossier temporaire : la variante PC (fidèle à Windows)
# n'est plus distribuée, mais elle sert aux tests de fidélité de la conversion.
python3 build.py "$T"
rm -rf "$C"; mkdir -p "$C"
cp "$T/Maohi.keylayout" "$C/"
python3 make_icons.py "$C"
python3 make_app_icon.py "$ROOT/sources/logo/logo-maohi.jpg" "$ROOT/installateur/AppIcon.icns" "$ROOT/docs/images/logo.png"
python3 make_carte.py "$C" "$ROOT/docs/images/logo.png" "$ROOT/docs/carte-clavier-maohi.pdf" \
    || echo "Attention : carte PDF non régénérée (Chrome introuvable ?)"
echo "--- Tests"
python3 test_layouts.py "$T"
echo "Terminé : version $V"
