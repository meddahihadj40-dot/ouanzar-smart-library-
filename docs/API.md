# API V2

Documentation interactive : `http://127.0.0.1:8000/docs`. Schéma complet : `openapi.json`.
Authentification : `Authorization: Bearer <jeton>` obtenu par `/api/v2/auth/login`.
Robot physique : WebSocket `/ws/robot` (voir `PROTOCOLE_ESP32_FR.md`).

| Méthode | Chemin | Accès |
|---|---|---|
| GET | `/api/library/info` | public |
| GET | `/api/library/sections` | public |
| GET | `/api/books/search` | public |
| POST | `/api/books` | librarian |
| GET | `/api/books/{book_id}/location` | public |
| GET | `/api/quiz/sample` | public |
| POST | `/api/assistance/request` | public |
| POST | `/api/robot/navigate` | public |
| POST | `/api/inventory/scan` | public |
| POST | `/api/v2/chat` | public |
| GET | `/api/v2/agents` | public |
| GET | `/api/v2/ai/status` | public |
| POST | `/api/v2/ai/live-token` | public (5/min/IP, quota quotidien `GEMINI_DAILY_LIMIT`) |
| GET | `/api/v2/recommend` | public |
| GET | `/api/v2/books/{book_id}/similar` | public |
| GET | `/api/v2/reading-path` | public |
| GET | `/api/v2/collections` | public |
| GET | `/api/v2/kids/quiz` | public |
| GET | `/api/v2/map` | public |
| GET | `/api/v2/map/route` | public |
| POST | `/api/v2/vision/{task}` | public |
| POST | `/api/v2/reader/login` | public |
| POST | `/api/v2/reader/consent` | public |
| POST | `/api/v2/auth/login` | public |
| POST | `/api/v2/users` | admin |
| POST | `/api/v2/books/import` | librarian |
| POST | `/api/v2/readers` | librarian |
| POST | `/api/v2/loans` | librarian |
| POST | `/api/v2/loans/{loan_id}/return` | librarian |
| POST | `/api/v2/inventory/scan` | librarian |
| GET | `/api/v2/inventory/report` | librarian |
| GET | `/api/v2/assistance` | librarian |
| PATCH | `/api/v2/assistance/{item_id}` | librarian |
| GET | `/api/v2/admin/dashboard` | librarian |
| GET | `/api/v2/admin/audit` | admin |
| POST | `/api/v2/admin/backup` | admin |
| PATCH | `/api/v2/books/{book_id}` | librarian |
| GET | `/api/v2/books/export` | librarian |
| POST | `/api/v2/books/{book_id}/cover` | librarian |
| GET | `/api/v2/loans/active` | librarian |
| GET | `/api/v2/labels/shelves.png` | librarian |
| PUT | `/api/v2/map` | admin |
| GET | `/api/v2/sim/status` | public |
| POST | `/api/v2/sim/goto` | public |
| POST | `/api/v2/sim/{action}` | public |
| POST | `/api/v2/sim-obstacle` | public |
| GET | `/api/v2/robot/status` | librarian |
| POST | `/api/v2/robot/arm` | admin |
| POST | `/api/v2/robot/move` | admin |
| POST | `/api/v2/robot/estop` | public |
| POST | `/api/v2/robot/estop_reset` | admin |

## V2.3
| Méthode | Route | Accès |
|---|---|---|
| GET | /api/v2/announcements | public (annonces actives à ce jour) |
| GET | /api/v2/announcements/all | bibliothécaire |
| POST | /api/v2/announcements | bibliothécaire |
| PATCH | /api/v2/announcements/{id} | bibliothécaire (`active`) |
| POST | /api/v2/feedback | public, 10/min |
| GET | /api/v2/feedback/summary | bibliothécaire |

## V2.4
| Méthode | Route | Accès |
|---|---|---|
| PUT | /api/v2/library/info | bibliothécaire (champ vide = valeur par défaut) |

## V2.5
| Méthode | Route | Accès |
|---|---|---|
| POST | /api/v2/books/import?preview=true | bibliothécaire (.xlsx ou .csv) |
| GET | /api/v2/books/template.xlsx | bibliothécaire |

## V2.6
| Méthode | Route | Accès |
|---|---|---|
| GET | /api/v2/recommend?section=CODE&age=6-8 | public |
| GET | /api/v2/books/{id}/qr.png | public, 30/min |

## V2.7
| Méthode | Route | Accès |
|---|---|---|
| GET | /api/v2/report?month=AAAA-MM | bibliothécaire |

## V2.11
| Méthode | Route | Accès |
|---|---|---|
| PUT | /api/v2/sections | bibliothécaire |
