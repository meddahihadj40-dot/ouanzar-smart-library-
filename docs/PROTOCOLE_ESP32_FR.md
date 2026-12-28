# Protocole Raspberry Pi 5 ↔ ESP32-S3 (v1)

Transport : WebSocket, l'ESP32 se connecte à `ws://<serveur>:8000/ws/robot`. **Non chiffré** : réseau dédié uniquement. Les messages sont authentifiés.

Trame : `<HMAC-SHA256 hexadécimal>|<JSON compact>` (768 octets max), clé `ROBOT_SHARED_KEY` (32 caractères min).
Champs communs : `v`=1, `type`, `seq` (strictement croissant), `sid` (session).

| Type | Sens | Champs |
|---|---|---|
| hello | ESP32 → Pi | device_id, nonce, sid="" |
| welcome | Pi → ESP32 | session, nonce (renvoyé) |
| heartbeat | Pi → ESP32 | toutes les 0,4 s |
| move | Pi → ESP32 | left, right (−40..40 %), ms (50..1000) |
| stop / estop / estop_reset | Pi → ESP32 | |
| ack | ESP32 → Pi | ack (seq), ok, reason |
| telemetry | ESP32 → Pi | estop, state, battery_mv (seulement si un pont diviseur est câblé) |

Arrêts automatiques côté ESP32 : fin de durée, plus de message depuis 1 s, déconnexion, bouton d'urgence (contact normalement fermé sur GPIO15).

## Mise en route (dans cet ordre)
1. Copier `secrets.example.h` en `secrets.h`. Installer la bibliothèque Arduino « WebSockets » (Markus Sattler). Compiler et téléverser avec `MOTORS_ENABLED 0`, alimentation moteurs débranchée.
2. `.env` : `ROBOT_PHYSICAL_ENABLED=true`, `ROBOT_SHARED_KEY=…` ; lancer `start_lan_windows.bat` (ou uvicorn `--host 0.0.0.0` sur le Pi).
3. Vérifier la connexion (onglet Robot, administrateur).
4. Tester le bouton d'urgence, puis le watchdog (couper le Wi-Fi), **roues levées**.
5. Seulement ensuite, créer `data/safety_validation.json` :
```json
{"device_id":"slr1-base-01","validated_by":"Nom du responsable",
 "estop_button_tested":true,"watchdog_tested":true,
 "wheels_off_ground_test":true,"area_clear_procedure":true}
```
6. Mouvement : `POST /api/v2/robot/arm` puis `POST /api/v2/robot/move` (administrateur, `confirm:"MOVE"`, armement valable 60 s).

Le firmware n'a **pas** été compilé pour l'ESP32 ni essayé ; seul `protocol.h` a été compilé sur PC et confronté au serveur. Adapter les broches au pilote moteur réel. Un arrêt d'urgence qui coupe physiquement l'alimentation moteur reste indispensable.
