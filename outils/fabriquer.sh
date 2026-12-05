#!/bin/bash
# Fabrique « Installer Maohi.app » et les paquets de distribution (dmg + zip).
#
#   ./outils/fabriquer.sh                    Sur Mac : compile, signe (Developer ID), notarise et agrafe.
#   ./outils/fabriquer.sh --sans-signature   Paquet non signé pour les tests (marche aussi sous Linux avec zig).
#
# Variables facultatives :
#   MAOHI_IDENTITE  identité de signature (défaut : le premier certificat « Developer ID Application » du trousseau)
#   MAOHI_PROFIL    profil enregistré avec « xcrun notarytool store-credentials » (défaut : maohi-notarisation)
# Préparation (une seule fois) : voir docs/SIGNATURE.md
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
V="$(cat "$ROOT/VERSION")"
SIGNER=1; [ "${1:-}" = "--sans-signature" ] && SIGNER=0
OS="$(uname -s)"
DIST="$ROOT/dist"; BUILD="$DIST/build"
DOSSIER="Clavier Maohi pour Mac"
ZIP="$DIST/Clavier-Maohi-macOS-$V.zip"; DMG="$DIST/Clavier-Maohi-$V.dmg"
PROFIL="${MAOHI_PROFIL:-maohi-notarisation}"

etape() { printf '\n==> %s\n' "$*"; }
echec() { printf '\nERREUR : %s\n' "$*" >&2; exit 1; }

notariser() {   # envoie un fichier au service de notarisation d'Apple et attend la réponse
    local sortie id
    sortie="$(xcrun notarytool submit "$1" --keychain-profile "$PROFIL" --wait 2>&1)" || true
    printf '%s\n' "$sortie"
    if ! printf '%s\n' "$sortie" | grep -q "status: Accepted"; then
        id="$(printf '%s\n' "$sortie" | sed -n 's/^ *id: *\([0-9a-fA-F-]\{36\}\).*/\1/p' | head -n 1)"
        [ -n "$id" ] && xcrun notarytool log "$id" --keychain-profile "$PROFIL" || true
        echec "notarisation refusée par Apple (détails ci-dessus)"
    fi
}

# --- vérifications
for f in clavier/Maohi.keylayout clavier/Maohi.icns \
         installateur/installer-maohi.sh installateur/activer.js installateur/lanceur.c installateur/Info.plist \
         installateur/AppIcon.icns docs/carte-clavier-maohi.pdf docs/Lisez-moi.txt; do
    [ -e "$ROOT/$f" ] || echec "fichier manquant : $f"
done
if [ "$SIGNER" = 1 ]; then
    [ "$OS" = Darwin ] || echec "la signature se fait sur un Mac (sinon : $0 --sans-signature)"
    xcrun --find notarytool >/dev/null 2>&1 || echec "outils Xcode manquants : lancez « xcode-select --install »"
    IDENTITE="${MAOHI_IDENTITE:-$(security find-identity -v -p codesigning | sed -n 's/.*"\(Developer ID Application[^"]*\)".*/\1/p' | head -n 1)}"
    [ -n "$IDENTITE" ] || echec "aucun certificat « Developer ID Application » dans le trousseau (docs/SIGNATURE.md, étape 2)"
    xcrun notarytool history --keychain-profile "$PROFIL" >/dev/null 2>&1 \
        || echec "profil de notarisation « $PROFIL » introuvable ou invalide (docs/SIGNATURE.md, étape 3)"
fi

etape "Assemblage de « Installer Maohi.app » $V"
rm -rf "$BUILD"; mkdir -p "$BUILD"
APP="$BUILD/Installer Maohi.app"; C="$APP/Contents"
mkdir -p "$C/MacOS" "$C/Resources"
sed "s/__VERSION__/$V/g" "$ROOT/installateur/Info.plist" > "$C/Info.plist"
printf 'APPL????' > "$C/PkgInfo"
sed "s/__VERSION__/$V/g" "$ROOT/installateur/installer-maohi.sh" > "$C/Resources/installer-maohi.sh"
chmod 755 "$C/Resources/installer-maohi.sh"
cp "$ROOT/installateur/activer.js" "$ROOT/installateur/AppIcon.icns" "$ROOT/docs/carte-clavier-maohi.pdf" "$C/Resources/"
mkdir -p "$C/Resources/clavier" && cp "$ROOT/clavier/"* "$C/Resources/clavier/"

etape "Compilation du lanceur (Apple Silicon + Intel)"
EXE="$C/MacOS/installer-maohi"
if [ "$OS" = Darwin ]; then
    xcrun clang -Os -Wall -arch arm64 -arch x86_64 -mmacosx-version-min=10.13 -o "$EXE" "$ROOT/installateur/lanceur.c"
elif python3 -c 'import ziglang' 2>/dev/null; then
    python3 -m ziglang cc -Os -Wall -target aarch64-macos.11.0 -o "$BUILD/lanceur-arm64" "$ROOT/installateur/lanceur.c"
    python3 -m ziglang cc -Os -Wall -target x86_64-macos.10.13 -o "$BUILD/lanceur-x86_64" "$ROOT/installateur/lanceur.c"
    python3 "$ROOT/outils/generateur/fat_macho.py" "$EXE" "$BUILD/lanceur-x86_64" "$BUILD/lanceur-arm64"
    rm -f "$BUILD/lanceur-arm64" "$BUILD/lanceur-x86_64"
else
    echec "pas de compilateur pour macOS (hors Mac : pip install ziglang)"
fi
chmod 755 "$EXE"

if [ "$SIGNER" = 1 ]; then
    etape "Signature avec « $IDENTITE »"
    xattr -cr "$APP"
    codesign --force --options runtime --timestamp --sign "$IDENTITE" "$APP"
    codesign --verify --strict --deep --verbose=2 "$APP"
    etape "Notarisation de l'application (quelques minutes)"
    ditto -c -k --keepParent "$APP" "$BUILD/notarisation.zip"
    notariser "$BUILD/notarisation.zip"
    rm -f "$BUILD/notarisation.zip"
    xcrun stapler staple "$APP"
    spctl --assess --type execute --verbose=2 "$APP"
fi

etape "Dossier « $DOSSIER »"
P="$BUILD/$DOSSIER"; mkdir -p "$P/Installation manuelle"
cp -R "$APP" "$P/"
cp "$ROOT/clavier/"* "$P/Installation manuelle/"
cp "$ROOT/docs/carte-clavier-maohi.pdf" "$P/Carte du clavier Maohi.pdf"
printf '\xef\xbb\xbf' | cat - "$ROOT/docs/Lisez-moi.txt" > "$P/Lisez-moi.txt"
[ "$OS" = Darwin ] && xattr -cr "$P/Installation manuelle" "$P/Carte du clavier Maohi.pdf" "$P/Lisez-moi.txt"

etape "Paquets"
rm -f "$ZIP" "$DMG"
if [ "$OS" = Darwin ]; then
    ditto -c -k --sequesterRsrc --keepParent "$P" "$ZIP"
    hdiutil create -volname "Clavier Maohi $V" -srcfolder "$P" -ov -format UDZO "$DMG" >/dev/null
    if [ "$SIGNER" = 1 ]; then
        codesign --force --timestamp --sign "$IDENTITE" "$DMG"
        etape "Notarisation de l'image disque (quelques minutes)"
        notariser "$DMG"
        xcrun stapler staple "$DMG"
        spctl --assess --type open --context context:primary-signature --verbose=2 "$DMG"
    fi
else
    ( cd "$BUILD" && zip -qr -X "$ZIP" "$DOSSIER" )
fi
(
    cd "$DIST"; paquets=()
    for f in ./*.zip ./*.dmg; do [ -f "$f" ] && paquets+=("${f#./}"); done
    if command -v shasum >/dev/null; then shasum -a 256 "${paquets[@]}"; else sha256sum "${paquets[@]}"; fi > SHA256SUMS.txt
)

etape "Terminé"
for f in "$DIST"/*; do [ "${f##*/}" = build ] || echo "   dist/${f##*/}"; done
[ "$SIGNER" = 1 ] && echo "   Signé et notarisé : prêt à publier." || echo "   ATTENTION : paquet NON signé (tests uniquement)."
