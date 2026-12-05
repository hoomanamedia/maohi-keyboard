# Référence : disposition « Français » d'Apple

`azerty-apple.keylayout` est un export (fait avec Ukelele) de la disposition AZERTY
« Français – numérique » d'Apple. Mathias Bynens l'a publié avec quelques modifications documentées
dans le dépôt [custom.keylayout](https://github.com/mathiasbynens/custom.keylayout), sous double licence MIT et GPL
(voir `LICENCE-MIT.txt`).

Le générateur (`outils/generateur/build.py`) s'en sert uniquement comme **référence des caractères
Apple** pour la variante « clavier Mac ». Il annule les modifications de M. Bynens pour retrouver
les caractères d'origine d'Apple, et applique le comportement de « Français » (non numérique) à la
touche Verr. Maj.
