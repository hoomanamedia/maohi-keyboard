#!/bin/bash
# Fabrique « Installer Maohi.app », puis le .dmg et le .zip de distribution, sur un Mac.
#
#   ./outils/fabriquer.sh                 version signée (Developer ID) et notarisée par Apple
#   ./outils/fabriquer.sh --sans-signature version de test, non signée
#
# Prérequis pour la version signée : voir docs/SIGNATURE.md
#   - un certificat « Developer ID Application » dans le trousseau ;
#   - un profil notarytool enregistré dans le trousseau (par défaut : maohi-notarisation).
# Variables facultatives : MAOHI_IDENTITE (nom du certificat), MAOHI_PROFIL (profil notarytool).
#
# Résultat dans dist/ :
#   Clavier-Maohi-<version>.dmg        à publier (Releases GitHub)
#   Clavier-Maohi-macOS-<version>.zip  même contenu, en .zip
#   clavier-maohi-github-v<version>.zip   le dépôt (sources), pour GitHub
#   SHA256SUMS.txt
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VERSION="$(tr -d '[:space:]' < "$ROOT/VERSION")"
DIST="$ROOT/dist"
BUILD="$DIST/build"
APP="$BUILD/Installer Maohi.app"
PKG="$BUILD/Clavier Maohi pour Mac"
PROFIL="${MAOHI_PROFIL:-maohi-notarisation}"
SIGNER=1
[ "${1:-}" = "--sans-signature" ] && SIGNER=0

etape() { printf '\n==> %s\n' "$*"; }
[ "$(uname)" = "Darwin" ] || { echo "Ce script doit être lancé sur un Mac."; exit 1; }

# Fichiers générés (voir outils/generateur/regenerer.sh)
for f in clavier/Maohi.keylayout clavier/Maohi.icns installateur/AppIcon.icns docs/carte-clavier-maohi.pdf \
         docs/Lisez-moi.txt installateur/installer-maohi.sh installateur/activer.js installateur/lanceur.c \
         installateur/Info.plist; do
    [ -f "$ROOT/$f" ] || { echo "Fichier manquant : $f"; exit 1; }
done
# Le 'eta doit être l'apostrophe droite ' : aucun ʻ (U+02BB) ni ʼ (U+02BC) dans ce qui est distribué
if grep -l $'\xca\xbb\|\xca\xbc' "$ROOT/clavier/Maohi.keylayout" "$ROOT/docs/Lisez-moi.txt" \
        "$ROOT/installateur/installer-maohi.sh"; then
    echo "Caractère ʻ ou ʼ trouvé : le 'eta doit être l'apostrophe droite '."; exit 1
fi

if [ $SIGNER = 1 ]; then
    IDENTITE="${MAOHI_IDENTITE:-$(security find-identity -v -p codesigning \
        | sed -n 's/.*"\(Developer ID Application: [^"]*\)".*/\1/p' | head -n 1)}"
    [ -n "$IDENTITE" ] || { echo "Aucun certificat « Developer ID Application » : voir docs/SIGNATURE.md"; exit 1; }
    echo "Signature avec : $IDENTITE (notarisation : profil $PROFIL)"
fi

etape "Application Installer Maohi $VERSION"
rm -rf "$DIST"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources/clavier" "$PKG/Installation manuelle"
clang -arch arm64 -arch x86_64 -mmacosx-version-min=10.13 -O2 -Wall \
    -o "$APP/Contents/MacOS/installer-maohi" "$ROOT/installateur/lanceur.c"
sed "s/__VERSION__/$VERSION/g" "$ROOT/installateur/Info.plist" > "$APP/Contents/Info.plist"
printf 'APPL????' > "$APP/Contents/PkgInfo"
sed "s/__VERSION__/$VERSION/g" "$ROOT/installateur/installer-maohi.sh" > "$APP/Contents/Resources/installer-maohi.sh"
chmod 755 "$APP/Contents/Resources/installer-maohi.sh"
cp "$ROOT/installateur/activer.js" "$ROOT/installateur/AppIcon.icns" "$ROOT/docs/carte-clavier-maohi.pdf" \
   "$APP/Contents/Resources/"
cp "$ROOT/clavier/Maohi.keylayout" "$ROOT/clavier/Maohi.icns" "$APP/Contents/Resources/clavier/"
plutil -lint "$APP/Contents/Info.plist" >/dev/null
xattr -cr "$APP"

notariser() {   # notariser <fichier .zip ou .dmg>
    xcrun notarytool submit "$1" --keychain-profile "$PROFIL" --wait --timeout 30m | tee "$BUILD/notarisation.log"
    grep -q 'status: Accepted' "$BUILD/notarisation.log" || { echo "Notarisation refusée : voir le journal ci-dessus."; exit 1; }
}

if [ $SIGNER = 1 ]; then
    etape "Signature de l'application"
    codesign --force --options runtime --timestamp --sign "$IDENTITE" "$APP"
    codesign --verify --strict --deep --verbose=2 "$APP"
    etape "Notarisation de l'application (quelques minutes)"
    ditto -c -k --keepParent "$APP" "$BUILD/app-notarisation.zip"
    notariser "$BUILD/app-notarisation.zip"
    xcrun stapler staple "$APP"
fi

etape "Paquet « Clavier Maohi pour Mac »"
ditto "$APP" "$PKG/Installer Maohi.app"
cp "$ROOT/docs/carte-clavier-maohi.pdf" "$PKG/Carte du clavier Maohi.pdf"
printf '\xef\xbb\xbf' | cat - "$ROOT/docs/Lisez-moi.txt" > "$PKG/Lisez-moi.txt"
cp "$ROOT/clavier/Maohi.keylayout" "$ROOT/clavier/Maohi.icns" "$PKG/Installation manuelle/"

etape "Image disque"
DMG="$DIST/Clavier-Maohi-$VERSION.dmg"
hdiutil create -quiet -volname "Clavier Maohi $VERSION" -srcfolder "$PKG" -ov -format UDZO "$DMG"
if [ $SIGNER = 1 ]; then
    codesign --force --timestamp --sign "$IDENTITE" "$DMG"
    etape "Notarisation de l'image disque"
    notariser "$DMG"
    xcrun stapler staple "$DMG"
fi

etape "Archive .zip et sources"
( cd "$BUILD" && zip -qry -X "$DIST/Clavier-Maohi-macOS-$VERSION.zip" "Clavier Maohi pour Mac" -x "*/.DS_Store" )
( cd "$ROOT/.." && zip -qr -X "$DIST/clavier-maohi-github-v$VERSION.zip" "$(basename "$ROOT")" \
    -x "*/dist/*" "*/.git/*" "*/__pycache__/*" "*.pyc" "*.DS_Store" "*/.travail/*" "*/_a_supprimer/*" )

etape "Vérifications"
if [ $SIGNER = 1 ]; then
    spctl --assess --type execute --verbose=2 "$APP"
    spctl --assess --type open --context context:primary-signature --verbose=2 "$DMG"
    xcrun stapler validate "$DMG"
fi
FICHIERS=()
for f in "Clavier-Maohi-$VERSION.dmg" "Clavier-Maohi-macOS-$VERSION.zip" "clavier-maohi-github-v$VERSION.zip"; do
    [ -f "$DIST/$f" ] && FICHIERS+=("$f")
done
( cd "$DIST" && shasum -a 256 "${FICHIERS[@]}" > SHA256SUMS.txt && cat SHA256SUMS.txt )
etape "Terminé : $DIST"
