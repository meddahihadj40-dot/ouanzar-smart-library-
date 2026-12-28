# Rapport de tests (25–26/12/2026)

Environnement : Linux, Python 3.13 (OpenCV 5.1) et Python 3.12 (OpenCV 4.14). **Aucun essai sous Windows 11.**

## Résultats
- `pytest tests` : 84 réussis sur les deux environnements (V2.1).
- `tests/e2e_browser.py` (Chromium, serveur réel) : 29/29.

| Demande | Ce qui a été vérifié | Limite |
|---|---|---|
| Agents et orchestration | les 10 agents, refus des rôles, routage AR/FR/EN | jeu de phrases réduit |
| Repli local/cloud | 4 combinaisons de disponibilité | Ollama et Gemini **simulés** |
| Voix AR/FR/EN | chaîne texte ; bouton micro avec reconnaissance factice (FR) ; branchement Gemini Live avec faux SDK | **aucun audio réel** |
| Vision | QR, EAN-13 à 4 échelles, couverture pivotée, mouvement | images de synthèse et caméra factice |
| Recherche | titres attendus sur les données de démonstration | pas de mesure sur un catalogue réel |
| Recommandations | explications, filtre d'âge, consentement | pertinence non évaluée par des lecteurs |
| Navigation | accessibilité, replanification, arrêt d'urgence | plan de démonstration |
| Liaison matérielle | poignée de main, signature, rejeu, armement, accusés ; `protocol.h` compilé sur PC | **aucun ESP32 ; `.ino` non compilé** |
| Sécurité | rôles, jetons, débit, CORS, injection HTML, caviardage | pas d'audit de sécurité externe |
| Migration | base créée par le code V1.1 puis ouverte par la V2 | SQLite seulement ; PostgreSQL non essayé |

## Non testés
Scripts `.bat`, HTTPS (`gen-cert`), PostgreSQL, jeton temporaire Gemini avec une vraie clé, voix installées sous Windows, charge et usage prolongé.

## À faire avant mise en service
1. Installer sur le poste Windows et lancer `run_tests_windows.bat`.
2. Essayer la voix Gemini et le micro du Chat en arabe (dont darija), français et anglais.
3. Importer le catalogue réel et contrôler une vingtaine de recherches.
4. Faire relire les questions des enfants par un bibliothécaire.

## Ajouts V2.1
Édition du catalogue, couvertures, export, échéances, étiquettes QR (relues par le décodeur, pas imprimées), éditeur du plan, espace lecteur et darija (sept tournures en texte) sont couverts par les tests. La darija parlée n’est pas testée.

## V2.2 écran du robot
Testé dans Chromium à 800×480, 800×1280, 1024×600 et 1280×800 (40/40 contrôles), avec faux SDK pour la voix. Aucun écran tactile réel, ni Raspberry Pi.
