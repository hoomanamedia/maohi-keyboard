<p align="center"><img src="docs/images/logo.png" width="180" alt="Logo Clavier Maohi"></p>

<h1 align="center">Clavier Ma'ohi pour macOS</h1>

<p align="center">Disposition de clavier tahitienne : tārava (ā ē ī ō ū), 'eta et tous les accents français.</p>

---

Le clavier « Ma'ohi » est un clavier tahitien initialement développé pour Windows. Une version pour Mac a ensuite été proposée, mais sa compatibilité s'arrête à macOS Monterey (12), sorti en 2021.

Ce nouveau projet vient donc prolonger cette initiative en proposant une version compatible avec les anciennes générations de macOS, mais également avec les versions les plus récentes, jusqu'à la dernière en date.

- **Disposition « Ma'ohi »**, sur la base du clavier AZERTY du Mac : toutes les touches restent à leur place, avec en plus les tārava. Le 'eta est l'apostrophe droite **'** de la touche 4.
- **Installateur « Installer Maohi »** : il installe, met à jour ou désinstalle le clavier, sans mot de passe administrateur.
- **Carte du clavier imprimable** : [docs/carte-clavier-maohi.pdf](docs/carte-clavier-maohi.pdf).

<p align="center"><img src="docs/images/apercu-carte.png" width="760" alt="Carte du clavier Maohi (clavier Mac)"></p>

## Télécharger

Rendez-vous sur la page **[Releases](../../releases/latest)** et téléchargez `Clavier-Maohi-1.3.dmg`.
Le même contenu existe en `.zip`.

## Installer

1. Ouvrez le `.dmg`, puis double-cliquez sur **Installer Maohi**.
2. Cliquez sur **Installer**. Si macOS ne l'active pas tout seul, l'installateur ouvre les Réglages : dans **Méthodes de saisie › +**, cherchez « Maohi » (rangé dans « Autres »).

Pour installer sans l'application, copiez `clavier/Maohi.keylayout` et `clavier/Maohi.icns` dans `~/Library/Keyboard Layouts`.
Fermez ensuite la session, puis ajoutez « Maohi » dans **Réglages Système › Clavier › Méthodes de saisie**
(cherchez « Maohi » dans le champ de recherche ; il est rangé dans « Autres »).

> Les dispositions sont fournies en fichiers `.keylayout` isolés, et non dans un `.bundle` : macOS 27 ignore les bundles de dispositions.

> **Avertissement de macOS.** Dans les Réglages, macOS indique que « le développeur peut accéder à tout ce que vous tapez ». Ce message s'affiche pour tous les claviers qui ne viennent pas d'Apple. Maohi est un simple fichier de disposition (`Maohi.keylayout`, du XML lisible dans TextEdit) : il ne contient aucun programme, n'enregistre rien et ne se connecte pas à Internet.

## Utiliser

| Pour obtenir | Tapez |
|---|---|
| ā ē ī ō ū | **Maj + ^** puis la voyelle |
| Ā Ē Ī Ō Ū | **Maj + ^** puis **Maj** + la voyelle |
| ' ('eta) | **'** (touche 4, sans Maj) : l'apostrophe droite, comme dans *Mā'ohi* ou *'Ia ora na* |
| ë ï ü ä ö ÿ | **Maj + ^** deux fois, puis la voyelle |
| â ê î ô û | **^** puis la voyelle |

Toutes les autres touches sont celles de la disposition « Français » d'Apple.

> **Le 'eta reste droit.** Le clavier tape toujours l'apostrophe droite `'`. Mais, par défaut, macOS la remplace par ’ pendant la frappe. L'installateur propose de désactiver ce remplacement. Pour le faire à la main : **Réglages Système › Clavier › Méthodes de saisie › Modifier… › Toutes les méthodes de saisie**, puis décochez **« Utiliser des guillemets courbes et des tirets »**. Le réglage se fait une seule fois pour tout le Mac. Pages, Keynote, Numbers, Word et Google Docs ont leur propre réglage de correction automatique.

Pour voir le clavier à l'écran : menu de saisie › **Afficher le visualiseur de clavier**.

## Pour les développeurs

```
clavier/                  disposition prête à l'emploi (Maohi.keylayout + icône, générées)
installateur/             application d'installation : script, lanceur C, activation, icône
docs/                     carte PDF, Lisez-moi du paquet, guide de signature, images
outils/fabriquer.sh       compile, signe, notarise et crée le .dmg et le .zip
outils/generateur/        générateur Python des dispositions, icônes et carte, avec les tests
sources/                  disposition Windows d'origine, référence Apple, logo
```

**Fabriquer une version signée** (sur Mac, avec un compte Apple Developer) : suivez [docs/SIGNATURE.md](docs/SIGNATURE.md), puis lancez :

```bash
./outils/fabriquer.sh
```

**Régénérer les dispositions** après une modification du générateur (Python 3 avec Pillow et numpy ; Chrome pour la carte) :

```bash
./outils/generateur/regenerer.sh
```

Les tests simulent la frappe sur chaque touche et chaque combinaison. Ils vérifient que :

- « Maohi » reproduit la disposition « Français » d'Apple, à l'exception des ajouts tahitiens ;
- le 'eta est bien l'apostrophe droite ' (U+0027), et aucune autre forme d'apostrophe ;
- la conversion de la disposition Windows est fidèle, touche par touche ;
- les phrases d'exemple se tapent correctement.

La conversion fidèle à Windows est générée dans un dossier temporaire pour ces tests ; elle n'est plus distribuée.

## Crédits

- Disposition « Maohi » : HOOMANA MEDIA - Fait avec passion en Polynésie.
- Caractères de la disposition « Français » d'Apple : d'après [custom.keylayout](https://github.com/mathiasbynens/custom.keylayout) de Mathias Bynens (licence MIT, voir `sources/reference/`).

L'historique des versions est dans [CHANGELOG.md](CHANGELOG.md).

---

<p align="center"><b>HOOMANA MEDIA</b> - Fait avec passion en Polynésie</p>
