# Historique des versions

## 1.3 — décembre 2026

- **Le 'eta reste droit** : macOS remplace ' par ’ pendant la frappe (réglage « Utiliser des guillemets
  courbes et des tirets », actif par défaut). L'installateur propose maintenant de désactiver ce réglage,
  une seule fois pour tout le Mac. Il ne pose la question que si le réglage est actif.
- Aide-mémoire, Lisez-moi, README et carte du clavier : explication du réglage, et des réglages propres
  à Pages, Keynote, Numbers, Word et Google Docs.

## 1.2 — décembre 2026

- **'Eta : l'apostrophe droite '** (U+0027), sur la touche 4, sans Maj, comme dans *Mā'ohi*.
  Le 'eta courbe de la version 1.1 (caractère U+02BB) est retiré : ⌥ + ' redonne ‘, comme sur la
  disposition Français d'Apple, et Maj + ^ puis ' ne le produit plus. Les tests vérifient qu'aucune
  autre forme d'apostrophe n'est produite.
- **Nouveau logo « Ma'ohi »** pour l'application, la documentation et la carte du clavier.
- Textes de l'installateur, aide-mémoire, Lisez-moi, README et carte PDF : le 'eta est partout
  l'apostrophe droite. La fenêtre d'accueil dit « 'Ia ora na ! ».

## 1.1 — décembre 2026

### Disposition

- **'Eta** (caractère U+02BB) : ⌥ + ', ou Maj + ^ puis '.
- **Tréma retrouvé** : Maj + ^ deux fois, puis la voyelle (ä ë ï ö ü ÿ, en minuscules et en majuscules).
- Maj + ^ puis Maj + Y donne Ÿ.

### Installation et documentation

- **Installateur « Installer Maohi »** :
  - activation automatique quand macOS l'accepte, sinon ouverture des Réglages ;
  - mise à jour et désinstallation ;
  - aide-mémoire intégré ;
  - fenêtre d'explication de l'avertissement de macOS avant l'installation ;
  - signature Developer ID et notarisation Apple.
- **Carte du clavier imprimable** (PDF), générée à partir de la disposition.
- Disposition installée en **fichier `.keylayout` isolé** (avec son icône en couleur), car macOS 27 ignore les bundles de dispositions.
- **Une seule disposition**, pour le clavier du Mac : la variante PC n'est plus distribuée (elle reste générée pour les tests de fidélité).
- Nouvelle icône de l'application.

### Changements par rapport à la 1.0

- ⌥ + ' donnait ‘ ; il donne le 'eta (U+02BB). La 1.2 revient à ‘.
- Maj + ^ deux fois donnait ¯. On l'obtient toujours avec Maj + ^ puis espace.

## 1.0 — novembre 2026

- Première version pour macOS, convertie depuis la disposition Windows « Maohi ».
- Deux variantes : « Maohi » (clavier Mac, sur la base de la disposition Français d'Apple) et « Maohi-PC » (identique à Windows).
- Touche morte macron sur Maj + ^ : ā ē ī ō ū, Ā Ē Ī Ō Ū, ŋ, ÿ.
