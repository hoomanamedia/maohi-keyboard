# Disposition « Français » d'Apple (référence)

`azerty-apple.keylayout` vient du projet [custom.keylayout](https://github.com/mathiasbynens/custom.keylayout)
de Mathias Bynens, sous licence MIT (voir `LICENCE-MIT.txt`). C'est une version légèrement modifiée de la
disposition « Français - numérique » d'Apple.

Le générateur y lit les caractères de chaque touche du clavier AZERTY du Mac, puis :

- annule les modifications décrites dans le README de ce projet, pour retrouver les caractères d'Apple ;
- applique le comportement de la disposition « Français » (Verr. Maj donne les capitales É È Ç À Ù).

Les tests comparent ensuite la disposition « Maohi », touche par touche, avec cette référence.
