# Appli Android (Play Store)

- `.github/workflows/android.yml` fabrique le fichier `.aab` avec Capacitor (onglet Actions → « Appli Android » → Run workflow).
- Identifiant de l'appli : `com.novalya.jeu` (`capacitor.config.json`). **Ne plus le changer après le premier envoi sur le Play Store.**
- Icônes : `icon-only.png` (1024, rendu d'Inès sur fond jaune), `icon-foreground.png` (le même à 80 % sur fond transparent, pour l'icône ronde d'Android),
  `icon-background.png` (jaune), `splash*.png` (écran de démarrage).
- Clé d'envoi : `upload.jks.enc` (chiffrée, AES-256). Mot de passe = secret GitHub `ANDROID_KEY_PASSWORD` (aussi gardé par Prescillia).
  Empreinte SHA-256 : 32:BB:45:45:50:DD:7B:43:BC:A1:4C:38:0C:D0:B7:C1:FB:DF:77:E7:17:8D:F8:E2:F9:53:4F:6C:A6:94:25:A1
  Si elle est perdue : Play Console → Intégrité de l'appli → demander une nouvelle clé d'importation (Play App Signing garde la vraie clé).
- Dans l'appli (`NATIVE` dans js/app.js, `NAT` dans js/cloud.js) : pas de service worker, pas de « Mettre à jour l'appli »,
  connexion Google cachée (elle repasse par une page web), liens des e-mails vers le site GitHub Pages.
- Version : `versionName` = APP_VERSION, `versionCode` = APP_VERSION × 100 + numéro du lancement.
