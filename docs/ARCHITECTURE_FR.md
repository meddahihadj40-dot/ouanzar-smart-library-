# Architecture V2 et plan de migration

## Vue d'ensemble
```
web/ (page V1 + onglets)  ──HTTP──►  backend/app/api
                                         │
                                   brain.py (OUANZAR AI BRAIN)
                                         │ choisit un agent
                    agents/ (10) ── outils autorisés seulement ──► catalog, recommend, libmap,
                                         │                        quiz, vision, robot/sim, SQL
                                   ai/providers.py ──► Ollama (local) | Gemini (cloud) | règles
robot/physical.py ◄── WebSocket signé ──► ESP32-S3   (aucun agent n'y a accès)
```

## Orchestration
1. Règles multilingues (hors ligne, déterministes).
2. Sinon un modèle choisit parmi les intentions **publiques** uniquement.
3. Sans modèle : une courte phrase est traitée comme une recherche.

Les faits du catalogue (titre, cote, emplacement) sont rendus par gabarit à partir de la base ; aucun modèle de langage ne les rédige. La conversation libre reçoit la consigne de ne rien affirmer sur le fonds ; une réponse de modèle reste à considérer comme non vérifiée.

## Agents
| Agent | Rôle minimal | Outils |
|---|---|---|
| library_assistant | visiteur | aucun (infos, conversation) |
| book_search | visiteur | catalog.search/sections/location |
| recommendation | visiteur | recommend.*, catalog |
| reader_services | visiteur (prêts : lecteur connecté) | assistance.create, reader.loans |
| inventory | bibliothécaire | inventory.scan/report |
| voice_interaction | visiteur | aucun (texte à prononcer) |
| computer_vision | visiteur | vision.analyze |
| navigation | visiteur | map.route, robot.simulate, catalog |
| quiz_education | visiteur | quiz.questions, recommend.suggest |
| librarian_support | bibliothécaire | librarian.pending |

Schémas d'entrée/sortie : `GET /api/v2/agents`. Aucun outil ne supprime, ne change les droits ni ne commande le matériel.

## Repli IA
| Situation | Conversation libre | Catalogue, plan, quiz |
|---|---|---|
| Cloud + local | cloud d'abord (question complexe), local pour le classement | oui |
| Cloud indisponible | Ollama | oui |
| Local indisponible | Gemini | oui |
| Aucun | message explicite | oui |

`local_only`, `child_mode` ou `PRIVACY_LOCAL_ONLY=true` : aucun appel cloud côté serveur. Cela ne concerne ni la voix Gemini Live (onglet Assistant) ni la reconnaissance vocale du navigateur.

## Plan de carte (`data/library_map.json`)
```json
{"cell_m":0.5,"home":{"floor":0,"x":1,"y":9},
 "points":{"HIS":{"floor":0,"x":9,"y":1}},
 "floors":[{"id":0,"name":"RDC","grid":["#####","#..L#","#####"]}]}
```
`#` obstacle, `.` sol, `s` escalier (exclu en mode accessible), `L` ascenseur. Deux étages communiquent par la même case `s` ou `L`. Les codes de `points` doivent être ceux des sections.

## Base de données
Conservées : `sections`, `books` (+ `keywords`, `audience`), `assistance_requests`, `robot_requests`. Nouvelles : `users`, `readers`, `loans`, `inventory_scans`, `interactions`, `book_requests`, `audit_logs`.

## Plan de migration
1. Sauvegarde automatique, colonnes ajoutées (fait).
2. API V1 conservée, testée (fait).
3. Import du catalogue réel et plan réel (bibliothèque).
4. Essais voix AR/FR/EN sur le poste final (bibliothèque).
5. Matériel : banc d'essai ESP32, puis capteurs, localisation réelle (odométrie/lidar) — à développer.

## Non réalisé
Reconnaissance et synthèse vocales hors ligne ; MQTT (WebSocket choisi) ; TLS côté firmware ; navigation physique autonome ; détection d'objets sans modèle ONNX fourni ; détection de personnes (seul un indice de mouvement existe) ; détection d'obstacle par caméra ; MFA ; réinitialisation de mot de passe par l'interface (utiliser `manage.py create-user`) ; chiffrement de la base au repos.

## Sécurité
PBKDF2-SHA256, jetons signés d'une heure, rôles revérifiés en base, limitation de débit en mémoire (un seul processus), journal d'audit, masquage des courriels et numéros, purge selon rétention, sauvegarde SQLite (`pg_dump` pour PostgreSQL). HTTPS : `python scripts/manage.py gen-cert <IP>` (OpenSSL requis, certificat auto-signé).
