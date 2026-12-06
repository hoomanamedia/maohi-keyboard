# Signer et notariser « Installer Maohi »

Une application signée avec un certificat **Developer ID** et **notarisée** par Apple s'ouvre sans
avertissement « développeur non identifié ». Il faut un compte Apple Developer (99 $ par an) et un Mac
avec Xcode ou les outils en ligne de commande (`xcode-select --install`).

Les étapes 1 et 2 ne se font qu'une seule fois.

## 1. Certificat « Developer ID Application »

Le certificat ne peut être créé que par le **titulaire du compte** (Account Holder).

**Avec Xcode** : Xcode › Réglages › Comptes › votre équipe › Gérer les certificats › « + » ›
**Developer ID Application**.

**Sur le site** (si Xcode refuse) :

1. Créez une demande de certificat (CSR) dans le Terminal :
   ```bash
   openssl req -new -newkey rsa:2048 -nodes -keyout maohi.key -out maohi.csr \
     -subj "/emailAddress=VOTRE_EMAIL/CN=VOTRE NOM/C=PF"
   ```
2. Sur [developer.apple.com › Certificates](https://developer.apple.com/account/resources/certificates/list),
   cliquez sur « + », choisissez **Developer ID Application** (profil G2 Sub-CA), envoyez `maohi.csr`
   et téléchargez le fichier `.cer`.
3. Réunissez la clé et le certificat, puis importez-les dans le trousseau :
   ```bash
   openssl x509 -inform DER -in developerID_application.cer -out maohi.pem
   openssl pkcs12 -export -inkey maohi.key -in maohi.pem -out maohi.p12 \
     -keypbe PBE-SHA1-3DES -certpbe PBE-SHA1-3DES -macalg sha1
   security import maohi.p12 -k ~/Library/Keychains/login.keychain-db -T /usr/bin/codesign
   ```
   (Les options `PBE-SHA1-3DES` et `sha1` sont nécessaires : sinon le trousseau répond
   « MAC verification failed ».)
4. Supprimez les fichiers temporaires `maohi.key`, `maohi.pem` et `maohi.p12` : la clé privée ne doit
   rester que dans le trousseau.

Vérification :
```bash
security find-identity -v -p codesigning
```
La liste doit contenir « Developer ID Application: … (IDENTIFIANT_ÉQUIPE) ».

## 2. Profil de notarisation

Créez un **mot de passe pour app** sur [account.apple.com](https://account.apple.com)
(Connexion et sécurité › Mots de passe pour app), puis enregistrez-le dans le trousseau :

```bash
xcrun notarytool store-credentials maohi-notarisation \
  --apple-id VOTRE_IDENTIFIANT_APPLE --team-id IDENTIFIANT_ÉQUIPE
```

La commande demande le mot de passe pour app. Il est conservé dans le trousseau : il n'apparaît
dans aucun fichier du projet.

## 3. Fabriquer la version signée

```bash
./outils/fabriquer.sh
```

Le script compile le lanceur (Apple Silicon et Intel), signe l'application avec le premier certificat
« Developer ID Application » trouvé, la fait notariser, puis crée et notarise le `.dmg`. Comptez
quelques minutes pour chaque notarisation. Les fichiers à publier sont dans `dist/`.

Pour choisir un autre certificat ou un autre profil :

```bash
MAOHI_IDENTITE="Developer ID Application: Nom (ÉQUIPE)" MAOHI_PROFIL=autre-profil ./outils/fabriquer.sh
```

Version de test sans compte Apple Developer : `./outils/fabriquer.sh --sans-signature`.
