# Signer et notariser « Installer Maohi »

Une application signée avec votre certificat **Developer ID** et **notarisée** par Apple s'ouvre
sans blocage sur tous les Mac : macOS affiche seulement la question habituelle « app téléchargée
depuis Internet, voulez-vous l'ouvrir ? ».

Le script `outils/fabriquer.sh` fait tout : compilation, signature, notarisation, agrafage du ticket,
puis création de l'image disque (`.dmg`) et du `.zip`. Les étapes 1 à 3 ne se font **qu'une seule fois**.

## 1. Outils Xcode

Dans le Terminal :

```bash
xcode-select --install
```

(Inutile si Xcode est déjà installé.)

## 2. Certificat « Developer ID Application »

1. Ouvrez **Xcode › Réglages › Comptes**, sélectionnez votre identifiant Apple puis votre équipe.
2. Cliquez sur **Gérer les certificats…**, puis sur **+** › **Developer ID Application**.

Seul le **titulaire du compte** (Account Holder) peut créer ce certificat. Vérifiez qu'il est bien
dans le trousseau :

```bash
security find-identity -v -p codesigning
```

Une ligne `"Developer ID Application: Votre Nom (ABCDE12345)"` doit apparaître.
Le code entre parenthèses est votre **Team ID**.

## 3. Identifiants de notarisation

1. Sur [account.apple.com](https://account.apple.com), rubrique **Connexion et sécurité ›
   Mots de passe pour app**, créez un mot de passe (par exemple « notarisation Maohi »).
2. Enregistrez-le dans le trousseau (remplacez l'adresse et le Team ID) :

```bash
xcrun notarytool store-credentials "maohi-notarisation" \
    --apple-id "vous@exemple.com" --team-id "ABCDE12345"
```

L'outil vous demande alors le mot de passe pour app créé à l'étape 1. Il ne sera plus jamais
redemandé.

## 4. Fabriquer la version signée

Dans le Terminal, depuis le dossier du projet :

```bash
./outils/fabriquer.sh
```

Comptez quelques minutes : Apple vérifie l'application, puis l'image disque. À la fin, vous obtenez
dans `dist/` :

| Fichier | Usage |
|---|---|
| `Clavier-Maohi-1.1.dmg` | à proposer au téléchargement (recommandé) |
| `Clavier-Maohi-macOS-1.1.zip` | même contenu, en zip |
| `SHA256SUMS.txt` | empreintes, pour vérifier les téléchargements |

Si vous avez plusieurs certificats ou un autre nom de profil :

```bash
MAOHI_IDENTITE="Developer ID Application: Votre Nom (ABCDE12345)" \
MAOHI_PROFIL="mon-profil" ./outils/fabriquer.sh
```

## 5. Vérifier

```bash
spctl --assess --type execute -vv "dist/build/Installer Maohi.app"
```

Le résultat attendu est `accepted` et `source=Notarized Developer ID`.

Le meilleur test reste de publier les fichiers sur GitHub, puis de les télécharger avec Safari sur
un autre Mac.

## En cas de refus

Le script affiche le rapport d'Apple et s'arrête. Causes fréquentes :

- **Certificat « Apple Development » au lieu de « Developer ID Application »** : refaites l'étape 2.
- **Profil introuvable** : refaites l'étape 3 avec le même nom de profil.
- **Horloge du Mac incorrecte** : la signature horodatée échoue ; réglez la date automatiquement.

## Pour tester sans signer

```bash
./outils/fabriquer.sh --sans-signature
```

Cette commande crée un paquet non signé. Au premier lancement, macOS le bloque : il faut passer par
Réglages Système › Confidentialité et sécurité › **Ouvrir quand même**.
