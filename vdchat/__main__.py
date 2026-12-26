"""Start: python3 -m vdchat [--chat NUMMER [--text TEXT]] [whatsapp://send?phone=…] [--hidden]
Läuft schon eine Instanz, bekommt sie den Aufruf und holt ihr Fenster nach vorn."""
import json
import os
import sys

from PyQt6 import QtWebEngineWidgets  # noqa: F401  (muss vor der QApplication geladen sein)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import QApplication

from . import VERSION, aufruf

SOCKEL = f"visual-death-chat-{os.getuid()}"


def an_laufende_senden(nachricht: dict) -> bool:
    s = QLocalSocket()
    s.connectToServer(SOCKEL)
    if not s.waitForConnected(500):
        return False
    s.write(json.dumps(nachricht).encode())
    s.waitForBytesWritten(1000)
    s.disconnectFromServer()
    return True


def main() -> int:
    argumente = sys.argv[1:]
    chat = aufruf.aus_argumenten(argumente)
    if an_laufende_senden({"chat": chat} if chat else {"zeigen": True}):
        return 0
    # Chromium-Prozess in Containern/Root: nicht unser Fall; unter Wayland nativ laufen lassen
    os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--disable-gpu-driver-bug-workarounds")
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Visual Death Chat")
    app.setApplicationVersion(VERSION)
    app.setDesktopFileName("visual-death-chat")
    app.setQuitOnLastWindowClosed(False)
    app.styleHints().setColorScheme(Qt.ColorScheme.Dark)   # WhatsApp Web wählt damit schon die Anmeldeseite dunkel
    from .fenster import Fenster
    from . import update_ui
    fenster = Fenster(versteckt="--hidden" in argumente)
    server = QLocalServer()
    QLocalServer.removeServer(SOCKEL)
    server.listen(SOCKEL)

    def empfangen():
        verbindung = server.nextPendingConnection()
        verbindung.waitForReadyRead(500)
        try:
            nachricht = json.loads(bytes(verbindung.readAll()).decode() or "{}")
        except ValueError:
            nachricht = {}
        verbindung.disconnectFromServer()
        c = nachricht.get("chat")
        if isinstance(c, dict) and aufruf.nummer_bereinigen(str(c.get("nummer", ""))):
            fenster.chat_oeffnen(aufruf.nummer_bereinigen(str(c["nummer"])), str(c.get("text", ""))[:2000])
        else:
            fenster.zeigen()

    server.newConnection.connect(empfangen)
    if chat:
        QTimer.singleShot(0, lambda: fenster.chat_oeffnen(chat["nummer"], chat["text"]))
    if fenster.einst.value("update_pruefen", "1") == "1":
        QTimer.singleShot(8000, lambda: update_ui.suchen(fenster))
    code = app.exec()
    fenster.aufraeumen()
    if getattr(fenster, "neustart", False):
        os.execv(sys.executable, [sys.executable, "-m", "vdchat", *argumente])
    return code


if __name__ == "__main__":
    sys.exit(main())
