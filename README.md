# Visual Death Chat

WhatsApp in einem eigenen Fenster der Visual-Death-Familie (Blau und Orange, dunkel).
Ein eigenständiger Client um **WhatsApp Web**: Der Chat läuft bei WhatsApp, dieses Programm ist nur das Fenster darum.
Mit WhatsApp/Meta hat das Projekt nichts zu tun.

## Was es kann

- Eigenes Profil (Anmeldung bleibt), Dunkel-Modus, Farben wie im Cockpit (dunkelgrau, Orange, Blau)
- Tray-Symbol mit orangefarbenem Zähler der ungelesenen Chats, Schließen schickt ins Tray (abschaltbar)
- Desktop-Benachrichtigungen; Klick darauf holt das Fenster nach vorn
- Chat von außen öffnen: `visual-death-chat --chat "+49 170 1234567" --text "Hallo"`, `whatsapp://send?phone=…`, `https://wa.me/…` – nur Telefonnummern werden angenommen, nie beliebige Adressen
- Läuft nur einmal: ein zweiter Start (oder Aufruf) holt das laufende Fenster nach vorn
- Selbst-Update über GitHub-Releases (Prüfsumme geprüft), ohne GitHub-API; im Tray-Menü „Nach Updates suchen“

## Start

```
python3 -m vdchat            # Voraussetzung: python-pyqt6, python-pyqt6-webengine
```

Die Anmeldung ist die von WhatsApp Web: QR-Code mit dem Handy scannen (Einstellungen → Verknüpfte Geräte). Daten liegen unter `~/.local/share/visual-death/chat`.

## Entwickeln

```
QT_QPA_PLATFORM=offscreen python3 -m unittest discover -s tests
sh scripts/release.sh 0.1.0 notizen.md
```

Lizenz: GPL-3.0.
