#!/bin/bash
# Installer Maohi - installe le clavier tahitien Maohi sur macOS.
# Lancé par Contents/MacOS/installer-maohi (lanceur compilé, voir lanceur.c).
# Installation pour l'utilisateur courant (~/Library/Keyboard Layouts) : aucun mot de passe nécessaire.
# Les dispositions sont installées en fichiers .keylayout isolés (chacun avec son icône .icns) :
# macOS 27 ignore les claviers emballés dans un « .bundle ».
# Compatible avec le bash 3.2 fourni par macOS.

VERSION="__VERSION__"
PATH="${MAOHI_TEST_PATH:+$MAOHI_TEST_PATH:}/usr/bin:/bin:/usr/sbin:/sbin"
RES="$(cd "$(dirname "$0")" && pwd)"
SRC_DIR="$RES/clavier"
# Tous les fichiers Maohi possibles (y compris les noms des versions de test, pour le nettoyage)
FILES=("Maohi.keylayout" "Maohi.icns" "Maohi-PC.keylayout" "Maohi-PC.icns" "Maohi - PC.keylayout" "Maohi - PC.icns")
ICON="$RES/AppIcon.icns"
JS="$RES/activer.js"
CARTE="$RES/carte-clavier-maohi.pdf"
DEST_DIR="$HOME/Library/Keyboard Layouts"
LEGACY="$DEST_DIR/Maohi.bundle"                       # format des premières versions de test
SYS_DIR="${MAOHI_SYS_DIR:-/Library/Keyboard Layouts}"
LOG="$HOME/Library/Logs/Installer Maohi.log"
TITLE="Clavier Maohi $VERSION"
# Identifiants que macOS attribue aux fichiers .keylayout isolés
ID_MAC="org.unknown.keylayout.Maohi"
ID_PC="org.unknown.keylayout.Maohi-PC"
ID_ANCIEN_PC="org.unknown.keylayout.Maohix0020-x0020PC"     # nom « Maohi - PC » des versions de test

mkdir -p "$(dirname "$LOG")" 2>/dev/null
log() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" >> "$LOG" 2>/dev/null; }

# ask "message" "Bouton 1|Bouton 2|Bouton 3" "bouton par défaut" "bouton d'annulation (ou vide)"
# Affiche une fenêtre macOS et écrit le bouton choisi ("" si la fenêtre est annulée).
ask() {
    osascript - "$1" "$2" "$3" "$4" "$ICON" "$TITLE" 2>>"$LOG" <<'APPLESCRIPT'
on run argv
	set msg to item 1 of argv
	set AppleScript's text item delimiters to "|"
	set btns to text items of (item 2 of argv)
	set AppleScript's text item delimiters to ""
	set defBtn to item 3 of argv
	set cancelBtn to item 4 of argv
	set iconPath to item 5 of argv
	set ttl to item 6 of argv
	activate
	try
		try
			if cancelBtn is "" then
				set r to display dialog msg buttons btns default button defBtn with title ttl with icon (POSIX file iconPath)
			else
				set r to display dialog msg buttons btns default button defBtn cancel button cancelBtn with title ttl with icon (POSIX file iconPath)
			end if
		on error errMsg number errNum
			if errNum is -128 then error number -128
			-- icône introuvable : même fenêtre avec l'icône standard
			if cancelBtn is "" then
				set r to display dialog msg buttons btns default button defBtn with title ttl with icon note
			else
				set r to display dialog msg buttons btns default button defBtn cancel button cancelBtn with title ttl with icon note
			end if
		end try
		return button returned of r
	on error number -128
		return ""
	end try
end run
APPLESCRIPT
}

installed_version() {
    local f
    for f in "$DEST_DIR/Maohi.keylayout" "$DEST_DIR/Maohi-PC.keylayout" "$DEST_DIR/Maohi - PC.keylayout" \
             "$SYS_DIR/Maohi.keylayout" "$SYS_DIR/Maohi-PC.keylayout"; do
        if [ -f "$f" ]; then
            sed -n 's/.*<!-- Maohi \([0-9][0-9.]*\) (tahitien).*/\1/p' "$f" | head -n 1; return
        fi
    done
    for f in "$LEGACY" "$SYS_DIR/Maohi.bundle"; do
        if [ -d "$f" ]; then
            sed -n '/CFBundleShortVersionString/{n;s/.*<string>\(.*\)<\/string>.*/\1/p;}' "$f/Contents/Info.plist" 2>/dev/null | head -n 1; return
        fi
    done
}

user_copy_exists() {
    local f
    for f in "${FILES[@]}"; do [ -f "$DEST_DIR/$f" ] && return 0; done
    [ -d "$LEGACY" ]
}

system_copies() {   # écrit les copies présentes dans le dossier système, une par ligne
    local f
    for f in "Maohi.bundle" "${FILES[@]}"; do [ -e "$SYS_DIR/$f" ] && echo "$SYS_DIR/$f"; done
}

remove_user_copy() {
    local f
    rm -rf "$LEGACY"
    for f in "${FILES[@]}"; do rm -f "$DEST_DIR/$f"; done
}

open_settings() {
    open "x-apple.systempreferences:com.apple.Keyboard-Settings.extension" 2>>"$LOG" \
        || open -b com.apple.systempreferences 2>>"$LOG"
}

help_text() {
    cat <<EOF
AIDE-MÉMOIRE

Tārava (voyelles longues)
   Maj + ^   puis   a e i o u   →   ā ē ī ō ū
   Maj + ^   puis   Maj + A …   →   Ā Ē Ī Ō Ū

'Eta
   touche 4, sans Maj   →   '
   C'est l'apostrophe droite : Mā'ohi, 'Ia ora na
   Si ' devient ’ en tapant : Réglages Système > Clavier >
   Méthodes de saisie > Modifier… > Toutes les méthodes de saisie >
   décochez « Utiliser des guillemets courbes et des tirets ».

Tréma
   Maj + ^ deux fois   puis   e i u …   →   ë ï ü

Circonflexe
   ^   puis   voyelle   →   â ê î ô û

Les autres touches sont celles du clavier Français du Mac.
Carte imprimable : bouton « Carte du clavier ».
Clavier à l'écran : menu de saisie (en haut à droite) > Afficher le visualiseur de clavier.
EOF
}

remove_system_copy() {
    local copies c
    copies=$(system_copies)
    [ -n "$copies" ] || return 0
    c=$(ask "Une ancienne copie du clavier Maohi se trouve dans le dossier système (/Library/Keyboard Layouts).

Il vaut mieux la supprimer pour éviter d'avoir le clavier en double. macOS va vous demander votre mot de passe." "Garder|Supprimer" "Supprimer" "")
    if [ "$c" = "Supprimer" ]; then
        printf '%s\n' "$copies" | tr '\n' '\0' | xargs -0 osascript \
            -e 'on run argv' -e 'set cmd to "/bin/rm -rf"' \
            -e 'repeat with p in argv' -e 'set cmd to cmd & " " & quoted form of (p as text)' -e 'end repeat' \
            -e 'do shell script cmd with administrator privileges' -e 'end run' >>"$LOG" 2>&1 \
            && log "copie système supprimée" || log "copie système non supprimée"
    fi
}

do_uninstall() {
    log "désinstallation"
    osascript -l JavaScript "$JS" disable "$ID_MAC" "$ID_PC" "$ID_ANCIEN_PC" >>"$LOG" 2>&1
    remove_user_copy
    remove_system_copy
    if user_copy_exists; then
        ask "La désinstallation n'a pas pu se terminer. Supprimez les fichiers « Maohi » à la main dans le dossier :
$DEST_DIR" "OK" "OK" "" >/dev/null
        return 1
    fi
    ask "Le clavier Maohi a été désinstallé.

Il disparaîtra complètement du menu de saisie à la prochaine ouverture de session." "OK" "OK" "" >/dev/null
}

# Pendant la frappe, macOS remplace ' par ’ (« Utiliser des guillemets courbes et des tirets »,
# actif par défaut) : le 'eta ne reste alors pas droit. C'est un réglage global de l'utilisateur,
# le même que la case des Réglages Système : il se fait une seule fois.
guillemets_courbes_actifs() {
    [ "$(defaults read -g NSAutomaticQuoteSubstitutionEnabled 2>/dev/null)" != "0" ]
}

eta_droit() {
    guillemets_courbes_actifs || { log "guillemets courbes déjà désactivés"; return 0; }
    local c
    c=$(ask "Garder le 'eta droit ?

Pendant la frappe, macOS remplace l'apostrophe droite ' par l'apostrophe courbe ’. C'est le réglage « Utiliser des guillemets courbes et des tirets », actif par défaut.

Pour que le 'eta reste droit, l'installateur peut désactiver ce réglage. Il concerne tout le Mac et se fait une seule fois. Quittez et rouvrez ensuite les apps déjà ouvertes.

Pages, Keynote, Numbers, Word et Google Docs ont leur propre réglage : voir le Lisez-moi." "Laisser tel quel|Garder le 'eta droit" "Garder le 'eta droit" "")
    if [ "$c" = "Garder le 'eta droit" ]; then
        if defaults write -g NSAutomaticQuoteSubstitutionEnabled -bool false 2>>"$LOG" \
            && defaults write -g NSAutomaticDashSubstitutionEnabled -bool false 2>>"$LOG"; then
            log "guillemets courbes et tirets désactivés"
        else
            log "échec de la désactivation des guillemets courbes"
        fi
    else
        log "guillemets courbes laissés actifs"
    fi
}

avertissement_macos() {   # explique l'avertissement « Installed Input Source » de macOS avant d'installer
    local c
    c=$(ask "Avertissement de macOS.
Dans les Réglages, macOS indique que « le développeur peut accéder à tout ce que vous tapez ». Ce message s'affiche pour tous les claviers qui ne viennent pas d'Apple. Maohi est un simple fichier de disposition. Il ne contient aucun programme, n'enregistre rien et ne se connecte pas à Internet." "Annuler|Continuer" "Continuer" "Annuler")
    [ "$c" = "Continuer" ]
}

do_install() {
    local id="$ID_MAC" name="Maohi"
    if ! avertissement_macos; then log "annulé (avertissement)"; return 0; fi
    log "installation ($name)"
    remove_system_copy
    if ! mkdir -p "$DEST_DIR" 2>>"$LOG"; then
        ask "Impossible de créer le dossier :
$DEST_DIR" "OK" "OK" "" >/dev/null; return 1
    fi
    # Retire la variante PC et le format « bundle » des versions de test, puis installe Maohi.
    # Maohi n'est jamais désactivé : s'il était déjà actif, il le reste.
    local f
    osascript -l JavaScript "$JS" disable "$ID_PC" "$ID_ANCIEN_PC" >>"$LOG" 2>&1
    rm -rf "$LEGACY"
    rm -f "$DEST_DIR/Maohi-PC.keylayout" "$DEST_DIR/Maohi-PC.icns" "$DEST_DIR/Maohi - PC.keylayout" "$DEST_DIR/Maohi - PC.icns"
    for f in "$name.keylayout" "$name.icns"; do
        ditto --noqtn "$SRC_DIR/$f" "$DEST_DIR/$f" 2>>"$LOG" || cp "$SRC_DIR/$f" "$DEST_DIR/$f" 2>>"$LOG"
        xattr -d com.apple.quarantine "$DEST_DIR/$f" 2>/dev/null
    done
    if [ ! -f "$DEST_DIR/$name.keylayout" ]; then
        ask "La copie du clavier a échoué. Détails dans le fichier :
$LOG" "OK" "OK" "" >/dev/null; return 1
    fi
    log "copié dans $DEST_DIR"
    eta_droit

    res=$(osascript -l JavaScript "$JS" enable "$id" "$DEST_DIR/$name.keylayout" 2>>"$LOG")
    log "activation : $res"
    if [ "$res" = "OK" ]; then
        msg="C'est fait ! Le clavier « $name » est installé et activé.

Il est déjà sélectionné : essayez Maj + ^ puis a pour taper ā.

Pour changer de clavier, utilisez le menu de saisie en haut à droite de l'écran (icône ā)."
        btns="Aide-mémoire|Terminé"; def="Terminé"
    else
        msg="Le clavier « $name » est installé.

Dernière étape, à faire une seule fois :
1. Ouvrez Réglages Système > Clavier > Méthodes de saisie > Modifier…
   (s'il était déjà ouvert, quittez-le d'abord avec ⌘ Q).
2. Cliquez sur « + », tapez « Maohi » dans le champ de recherche
   (il est rangé dans « Autres »).
3. Choisissez « $name », puis Ajouter."
        [ "$res" = "REGISTERED" ] || msg="$msg

Si « Maohi » n'apparaît pas, fermez la session puis rouvrez-la (menu  > Fermer la session)."
        btns="Aide-mémoire|Terminé|Ouvrir les Réglages"; def="Ouvrir les Réglages"
    fi
    while true; do
        c=$(ask "$msg" "$btns" "$def" "")
        case "$c" in
            "Aide-mémoire")
                h=$(ask "$(help_text)" "Carte du clavier|Retour" "Retour" "")
                [ "$h" = "Carte du clavier" ] && open "$CARTE" 2>>"$LOG" ;;
            "Ouvrir les Réglages") open_settings; break ;;
            *) break ;;
        esac
    done
}

main() {
    log "=== Installer Maohi $VERSION ($0)"
    if [ ! -f "$SRC_DIR/Maohi.keylayout" ] || [ ! -f "$JS" ] || [ ! -f "$CARTE" ]; then
        ask "Des fichiers de l'installateur sont manquants. Téléchargez à nouveau « Installer Maohi »." "OK" "OK" "" >/dev/null
        exit 1
    fi
    if user_copy_exists || [ -n "$(system_copies)" ]; then
        cur=$(installed_version)
        [ -n "$cur" ] || cur="?"
        if [ "$cur" = "$VERSION" ]; then act="Réinstaller"; else act="Mettre à jour"; fi
        c=$(ask "Le clavier Maohi (version $cur) est déjà installé sur ce Mac.

Que voulez-vous faire ?" "Désinstaller|Annuler|$act" "$act" "Annuler")
        case "$c" in
            "Désinstaller") do_uninstall; exit 0 ;;
            "$act") do_install; exit 0 ;;
            *) log "annulé"; exit 0 ;;
        esac
    fi
    c=$(ask "'Ia ora na !

Cet assistant installe le clavier tahitien Maohi : tārava (ā ē ī ō ū), 'eta et tous les accents français.

Il reprend le clavier AZERTY du Mac (MacBook, iMac, Magic Keyboard) : toutes les touches restent à leur place." "Annuler|Installer" "Installer" "Annuler")
    case "$c" in
        "Installer") do_install ;;
        *) log "annulé"; exit 0 ;;
    esac
}

main "$@"
