# OUANZAR SMART LIBRARY ROBOT SL-R1 – V2.0

Plateforme de bibliothèque intelligente (FastAPI + page web) issue de la V1.1, avec un robot **virtuel** et une liaison ESP32-S3 préparée mais **jamais essayée sur du matériel**.

## Installation (Windows 11)
1. Python 3.11 ou 3.12 (64 bits), Chrome ou Edge.
2. `install_windows.bat` (Internet requis pour les paquets).
3. Modifier `.env` (informations de la bibliothèque ; clé Gemini et modèle Ollama facultatifs).
4. `create_admin_windows.bat` (mot de passe de 10 caractères au moins).
5. `start_windows.bat` → `http://127.0.0.1:8000`.

## Venir de la V1.1
Arrêtez la V1.1, puis copiez son `data/slr1.db` dans le `data/` de la V2 avant le premier démarrage. La V2 crée une sauvegarde `slr1.db.v1-backup-…` puis ajoute uniquement des colonnes et des tables.

Corrections et changements par rapport à la V1.1 :
- les boutons Recherche, Sections, Infos et Test API étaient inopérants (erreur JavaScript au chargement) ;
- le modèle vocal Gemini de la V1.1 est retiré par Google ; la V2 utilise `gemini-3.8-live` ;
- le fichier `.env` était documenté mais jamais lu ;
- `POST /api/books` exige désormais une connexion du personnel ;
- le serveur écoute sur la machine seule (`start_lan_windows.bat` pour le réseau) ;
- la clé saisie dans le navigateur n'est gardée que pour l'onglet ; CORS n'est plus `*` par défaut ;
- le script tiers « Playables SDK » présent dans la page a été retiré.

## Ce qui fonctionne sans Internet ni IA
Recherche au catalogue, emplacements, plan et itinéraires, robot virtuel, recommandations, quiz, demandes d'assistance, administration, lecture QR/codes-barres (après installation).

**Nécessitent Internet :** la voix Gemini Live, et la reconnaissance vocale de Chrome/Edge (bouton micro du Chat). **Nécessite Ollama :** la conversation libre hors ligne. La synthèse vocale dépend des voix installées dans Windows (ajouter les voix arabes et françaises dans les paramètres de langue).

## Voix Gemini
Deux voies : (a) recommandé : `GEMINI_API_KEY` dans `.env`, un bibliothécaire se connecte dans l'onglet Admin puis démarre l'assistant (jeton temporaire, la clé reste sur le serveur) ; (b) comme en V1, saisir la clé dans le navigateur (poste contrôlé uniquement).

## Catalogue
Les 4 livres et 5 sections fournis sont des exemples. Import : onglet Admin → CSV UTF-8, modèle `docs/modele_import_catalogue.csv`.
Plan réel : créer `data/library_map.json` (format décrit dans `docs/ARCHITECTURE_FR.md`). Couvertures de référence : `data/covers/<id du livre>.jpg`. Étiquettes d'étagère : `python scripts/manage.py make-qr HIS-001`.

## Avant une mise en service
Voir `docs/RAPPORT_TESTS.md`. Cette version **n'est pas déclarée prête pour la production**.

## Nouveautés V2.1
- **Admin → Gestion du catalogue** : ajouter, modifier, joindre une couverture, exporter en CSV. Pas de suppression : mettre la disponibilité à « Retiré ».
- **Admin → Prêts en cours** : retards signalés, retour en un clic. Durée : `LOAN_DAYS` (15 jours par défaut). Les prêts créés avant la V2.1 n'ont pas d'échéance.
- **Admin → Étiquettes QR** : une planche PNG à imprimer (cotes en lettres, chiffres et tirets ; 120 au maximum).
- **Admin → Éditeur du plan** (administrateur) : dessiner murs, ascenseurs, sections et étages ; l'ancien plan est sauvegardé.
- **Lecteur** : emprunts, suggestions, consentement à l'historique ; déconnexion après 2 minutes.
- **Darija** : quelques tournures courantes (texte en caractères arabes uniquement).

**Venir de la V2.0 :** arrêter le serveur, copier le dossier `data/` et le fichier `.env` dans le nouveau dossier.

## V2.2 : écran du robot
Bouton **« Écran robot »** ou adresse `http://127.0.0.1:8000/#robot`. Visage animé, grands boutons tactiles, guidage sur le plan, arrêt d'urgence, arabe/français/anglais.
- « Parler » utilise la voix Gemini Live (clé nécessaire) ; les autres boutons fonctionnent sans elle.
- Quitter : bouton 🏠 en haut de l’écran, ou Échap.
- Plein écran au démarrage : `robot_screen_windows.bat` (après `start_windows.bat`) ou `scripts/robot_screen_pi.sh` sur Raspberry Pi. Ces deux scripts n'ont pas été essayés.
- Le mouvement et la batterie affichés sont **simulés**. L'arrêt d'urgence à l'écran ne remplace pas un bouton électrique. Ce n'est pas un mode verrouillé : un visiteur disposant d'un clavier peut en sortir.

## Nouveautés V2.3 — Bibliothèque publique OUANZAR ABDELKRIM de Saïda

- **Annonces et activités** : onglet Admin → « Annonces du robot » (compte bibliothécaire) : titre en arabe et/ou en français, dates facultatives. On masque une annonce, on ne la supprime pas.
- **Écran robot** : bouton « 📣 Activités » ; après 30 s sans toucher, les annonces défilent sans son.
- **Avis visiteur** : 😊 😐 🙁 en un toucher, anonyme (aucun nom, aucun texte), conservé 365 jours (`RETENTION_FEEDBACK_DAYS`).
- **Test du son** : bouton 🔊 en haut de l'écran : deux bips puis une phrase (lecture par le navigateur, indépendante de Gemini).

## Nouveautés V2.4
- **Fiche de la bibliothèque** : onglet Admin → nom, adresse, horaires, téléphone, services (compte bibliothécaire). Le robot, le chat et la voix Gemini utilisent ces valeurs ; elles passent avant celles du fichier `.env`.
- **ℹ️ Infos sur l'écran robot** : la fiche, plus « Posez une question » au clavier ou au micro **sans Gemini**. La reconnaissance vocale est celle du navigateur (Chrome/Edge) : elle nécessite Internet et le son est traité par le service du navigateur.

## Nouveautés V2.5
> Après la mise à jour, relancez **install_windows.bat** une fois (nouvelle dépendance `openpyxl`). Vos données et `.env` sont conservés.
- **Import Excel (.xlsx) ou CSV** (onglet Admin) : colonnes en arabe, français ou anglais ; seul le titre est obligatoire. « 1. Vérifier » n'enregistre rien ; « 2. Importer » ajoute. Les livres déjà présents (même titre, auteur et cote, ou même ISBN) sont écartés. Seule la première feuille est lue. Les exemples de démonstration ne sont pas supprimés : passez-les en « Retiré » dans l'éditeur.
- **Modèle Excel** téléchargeable depuis le même écran.
- **Appels des visiteurs** : la page Admin ouverte émet un bip et liste les appels en attente (actualisation toutes les 5 s ; la session expire au bout d'une heure). Le navigateur peut bloquer le bip tant que vous n'avez pas cliqué dans la page.

## Nouveautés V2.6
- **✨ Un livre pour vous** : âge puis rayon, propositions tirées du vrai catalogue avec la raison. Pour les enfants, seuls les livres marqués pour leur tranche d'âge (ou « tous » du rayon jeunesse) sont proposés : renseignez la colonne « الفئة » à l'import.
- **📱 Sur mon téléphone** : QR code contenant titre, auteur, cote et nom de la bibliothèque, en texte simple (aucun lien, aucun suivi).
- Deux grands boutons sur l'accueil de l'écran robot.

## Nouveautés V2.7
- **📊 Rapport mensuel** (onglet Admin) en arabe et français, « Imprimer / PDF » : demandes à l'assistant, langues, appels, prêts et retours, avis, et **demandes sans réponse** (utile pour les achats). Aucun nom ni numéro de carte.
- Limites : la voix Gemini n'est pas comptée ; les demandes des enfants ne sont pas détaillées ; au-delà d'environ 90 jours les traces sont effacées, donc **imprimez le rapport chaque fin de mois**.

## Nouveautés V2.8
- Nouveau dessin du robot sur l’écran : corps blanc, visière, yeux lumineux, livre. La couleur et la posture changent selon l’état (vert : écoute, orange : réflexion, rouge : arrêt).

## Nouveautés V2.9
- En-tête officiel : مديرية الثقافة و الفنون لولاية سعيدة / مكتبة المطالعة العمومية وانزار عبد الكريم بسعيدة (écran robot, page principale, rapport imprimé).
- Robot en rendu 3D (modèle dans scripts/robot3d), socle mobile, voyants animés selon l’état.

## Nouveautés V2.10
- Boutons et icônes en relief, animés au clic (enfoncement, onde, rotation de l’icône), avec un bip court généré par le navigateur. Bouton 🔔/🔕 en haut de l’écran robot pour couper les bips (réglage mémorisé sur l’appareil).

## Nouveautés V2.11
- **Mode robot fixe (par défaut)** : pas de batterie, pas d'arrêt d'urgence, pas de déplacement ; « Guide-moi » dessine le chemin depuis l'accueil. Case à cocher dans la fiche (Admin) pour revenir à la démonstration.
- **Rayons** : ajout et renommage dans l'onglet Admin (pas de suppression).
- **Plan** : « Plan vide » à la taille de la salle (5 à 80 cases de 50 cm).

### Saisir la fiche et le plan
1. `create_admin_windows.bat` (une seule fois), puis onglet **Admin** → se connecter.
2. **Fiche de la bibliothèque** : remplir, puis « Enregistrer la fiche ».
3. **Rayons** : code court (ex. REL) et nom, « Enregistrer le rayon ».
4. **Éditeur du plan** : « Ouvrir le plan » → largeur/longueur → « Plan vide » ; outil « Mur / étagère » puis clics ; « Point de départ » = emplacement du robot ; « Position d'une section » : choisir le code et cliquer devant le rayon (case libre) ; « Enregistrer le plan » ; recharger la page.

## Nouveautés V2.12
- **Retour à l'accueil** : bouton 🏠 en haut de l'écran robot (la touche Échap fonctionne aussi).
- **Mode hors ligne** : bouton 🌐 en haut de l'écran robot. Il devient 📴 orange quand le mode est actif. Il s'active aussi tout seul quand le navigateur signale qu'il n'y a plus de réseau (une panne d'Internet derrière une box encore allumée n'est pas toujours détectée : utiliser alors le bouton).

### Ce qui marche sans Internet
Recherche de livres, questions écrites (bouton ⌨️), « un livre pour toi », guidage sur le plan, quiz, annonces, avis, appel du bibliothécaire, administration. Condition : le serveur de la bibliothèque (`start_windows.bat`) doit tourner.

### Ce qui ne marche pas sans Internet
La conversation vocale Gemini et la reconnaissance vocale du navigateur. Les réponses sont lues à voix haute seulement si une voix de la langue est installée dans Windows (Paramètres → Heure et langue → Voix) ; sinon elles sont affichées.

`install_windows.bat` a besoin d'Internet (une seule fois) ; `start_windows.bat` n'en a pas besoin.


## Nouveautés V2.12.1
- **Une seule langue à la fois** : le robot parle uniquement la langue sélectionnée (boutons ع / FR / EN de l'écran robot, ou liste « لغة الروبوت · Langue » sous l'assistant vocal). Changer de langue ferme la session vocale en cours : appuyer de nouveau sur « Parler ».
- La lecture à voix haute n'utilise jamais une voix d'une autre langue : sans voix installée pour la langue choisie, le texte est seulement affiché (Windows : Paramètres → Heure et langue → Voix).
- Les textes saisis par la bibliothèque (annonces, fiche) sont lus tels qu'ils ont été écrits : remplir les deux titres des annonces.

## Nouveautés V2.13
- Barre du haut en trois zones : identité à gauche, état au centre, langue / ⚙️ / 🏠 à droite. Son de test, bips, plein écran, grand texte, contraste élevé, diagnostic et visite guidée sont dans ⚙️.
- Un seul style : fond bleu nuit, ambre = chercher un livre, cyan = voix, vert = quiz, rouge = arrêt.
- Accueil selon l'heure, regard qui suit le côté touché, hochement et onde sonore pendant l'écoute.
- Plan : durée de marche estimée (distance du plan à 0,8 m/s ; juste seulement si le plan réel est saisi).
- Après 🙁 : trois motifs à toucher, comptés dans Admin (rapport). Aucun nom ni texte libre n'est enregistré.
- Visite guidée : ⚙️ → ▶, ou appui de 2 s sur « OUANZAR · SL-R1 » (la sortie se fait par 🏠). Toucher l'écran l'arrête.
- Mode kiosque Windows (sans onglets ni barre des tâches) : `start_windows.bat` puis `robot_screen_windows.bat` (Edge) ; quitter avec Alt+F4.

## Nouveautés V2.14
- Robot : nœud papillon, main levée (elle bouge quand il parle), piles de livres, panneaux lumineux décoratifs et rayonnages en fond. Image 3D générée par `scripts/robot3d`.

## Nouveautés V2.15
- Le projet s’appelle désormais OUANZAR SMART LIBRARY ROBOT SL-R1 (dossier, titres, assistant, documentation). Vos données et réglages ne changent pas.

## Nouveautés V2.16
- Admin (compte administrateur) → carte **🧹 Données de démonstration** : supprime les 4 livres d'exemple après une sauvegarde. Un exemple dont le titre ou l'ISBN a été modifié est conservé.

## Nouveautés V2.17
- Orthographe officielle en français : OUANZAR (le nom arabe « وانزار » est inchangé).

## Nouveautés V2.18
- Case « من هو عبد الكريم وانزار؟ » avec photo et biographie, sur l'écran robot et la page d'accueil (arabe, français, anglais). Texte et photo dans `web/about.js` et `web/ouanzar.webp`.

## Nouveautés V2.19
- Bouton plein écran ⛶ dans la barre du haut de l'écran robot.
- Grand robot à gauche aussi sur les écrans avec zoom Windows à 150 %.

## Nouveautés V2.20
- **Code-barres** : avec un lecteur USB (mode clavier + Entrée), scanner un livre sur l'écran robot affiche sa cote, sa disponibilité et des livres du même rayon. Dans Admin → Prêter, on peut scanner l'ISBN. Il faut que l'ISBN soit saisi dans le catalogue.
- **Je n'ai pas trouvé mon livre** : sous la recherche. Admin → « Livres demandés » (classés par nombre de demandes).
- **Inscription aux activités** : Admin → « Activités et inscriptions ». Les visiteurs s'inscrivent depuis « الأنشطة ». Noms visibles par le personnel seulement, effacés 30 jours après l'activité (par la purge).
- **Trésors de Saïda** : Admin → « كنوز سعيدة » (texte, photo, source). Aucun contenu n'est pré-rempli à part la biographie d'Abdelkrim Ouanzar. Les photos sont dans `data/heritage` : à copier avec `data`.
