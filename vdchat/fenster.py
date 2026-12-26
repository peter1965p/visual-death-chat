"""Hauptfenster: WhatsApp Web mit eigenem Profil, Dunkel-Modus in Blau/Orange, Tray mit Zähler, Benachrichtigungen, Downloads."""
import re
from pathlib import Path

from PyQt6.QtCore import QPoint, QRectF, QSettings, Qt, QTimer, QUrl
from PyQt6.QtGui import QAction, QColor, QDesktopServices, QFont, QIcon, QImage, QPainter, QPixmap
from PyQt6.QtWebEngineCore import QWebEngineDownloadRequest, QWebEnginePage, QWebEnginePermission, QWebEngineProfile, QWebEngineScript, QWebEngineSettings
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import QApplication, QFileDialog, QMainWindow, QMenu, QSystemTrayIcon

from . import VERSION, design, update_ui

ASSETS = Path(__file__).parent / "assets"
START = "https://web.whatsapp.com/"
ERLAUBT = ("web.whatsapp.com", "whatsapp.com", "wa.me", "static.whatsapp.net")   # alles andere öffnet im Standardbrowser
import os
DATEN = Path(os.environ.get("VDCHAT_DATEN", str(Path.home() / ".local/share/visual-death/chat")))


def ungelesen(titel: str) -> int:
    """Der Zähler steht im Seitentitel: „(3) WhatsApp“."""
    m = re.match(r"\s*\((\d{1,5})\)", titel or "")
    return int(m.group(1)) if m else 0


def fenstertitel(n: int) -> str:
    return f"({n}) Visual Death Chat" if n else "Visual Death Chat"


def browser_kennung(standard: str) -> str:
    """WhatsApp Web verlangt einen gängigen Chrome: die Chrome-Version der eingebauten Engine, ohne den Zusatz „QtWebEngine“."""
    m = re.search(r"Chrome/([\d.]+)", standard or "")
    return f"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{m.group(1) if m else '130.0.0.0'} Safari/537.36"


def symbol(zaehler: int = 0, groesse: int = 64) -> QIcon:
    """Das Programmsymbol; mit Zähler ein orangefarbener Kreis rechts unten."""
    bild = QPixmap(str(ASSETS / "vdchat.png")).scaled(groesse, groesse, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    if zaehler > 0:
        p = QPainter(bild)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        d = groesse * 0.52
        kreis = QRectF(groesse - d, groesse - d, d, d)
        p.setPen(QColor(design.GRUND))
        p.setBrush(QColor(design.ORANGE))
        p.drawEllipse(kreis)
        f = QFont()
        f.setBold(True)
        f.setPixelSize(int(d * (0.62 if zaehler < 100 else 0.46)))
        p.setFont(f)
        p.setPen(QColor(design.GRUND))
        p.drawText(kreis, Qt.AlignmentFlag.AlignCenter, str(zaehler) if zaehler < 100 else "99+")
        p.end()
    return QIcon(bild)


class Seite(QWebEnginePage):
    def __init__(self, profil, eltern):
        super().__init__(profil, eltern)
        self.permissionRequested.connect(self._berechtigung)

    @staticmethod
    def _berechtigung(frage: QWebEnginePermission):
        T = QWebEnginePermission.PermissionType
        if frage.origin().host() not in ("web.whatsapp.com",):
            return frage.deny()
        if frage.permissionType() in (T.Notifications, T.MediaAudioCapture, T.MediaVideoCapture, T.MediaAudioVideoCapture, T.ClipboardReadWrite):
            return frage.grant()
        frage.deny()

    def acceptNavigationRequest(self, url, art, hauptframe):
        if art == QWebEnginePage.NavigationType.NavigationTypeLinkClicked and (url.host() or "") not in ERLAUBT and not url.host().endswith(".whatsapp.com"):
            if url.scheme() in ("http", "https", "mailto", "tel"):
                QDesktopServices.openUrl(url)
            return False
        return super().acceptNavigationRequest(url, art, hauptframe)

    def createWindow(self, art):
        """Neues Fenster (target=_blank): Adresse im Standardbrowser öffnen, nicht im Chat-Fenster."""
        hilfs = QWebEnginePage(self.profile(), self)
        hilfs.urlChanged.connect(lambda u: (QDesktopServices.openUrl(u) if u.scheme() in ("http", "https") and u.host() != "web.whatsapp.com" else None, hilfs.deleteLater()))
        return hilfs


class Fenster(QMainWindow):
    def __init__(self, versteckt: bool = False):
        super().__init__()
        self.setWindowTitle("Visual Death Chat")
        self.setWindowIcon(symbol(0, 256))
        self.einst = QSettings("visual-death", "chat")
        self.beenden = False
        DATEN.mkdir(parents=True, exist_ok=True)
        self.profil = QWebEngineProfile("vdchat", self)
        self.profil.setPersistentStoragePath(str(DATEN / "profil"))
        self.profil.setCachePath(str(DATEN / "cache"))
        self.profil.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)
        self.profil.setHttpUserAgent(browser_kennung(self.profil.httpUserAgent()))
        self.profil.settings().setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanAccessClipboard, True)
        self.profil.setNotificationPresenter(self._benachrichtigung)
        self.profil.downloadRequested.connect(self._download)
        self._skripte()
        self.ansicht = QWebEngineView(self)
        self.seite = Seite(self.profil, self.ansicht)
        self.ansicht.setPage(self.seite)
        self.setCentralWidget(self.ansicht)
        self.seite.titleChanged.connect(self._titel)
        self.seite.load(QUrl(START))
        self._tray()
        geo = self.einst.value("geometrie")
        if geo:
            self.restoreGeometry(geo)
        else:
            self.resize(1180, 760)
        self.zaehler = 0
        self.wartend: dict | None = None
        self.seite.loadFinished.connect(self._geladen)
        if not versteckt:
            self.show()

    # --- Seite vorbereiten ---
    def _skripte(self):
        for name, quelltext, zeitpunkt in (("vd-dunkel", design.SKRIPT_VORHER, QWebEngineScript.InjectionPoint.DocumentCreation),
                                           ("vd-stil", design.SKRIPT_STIL, QWebEngineScript.InjectionPoint.DocumentReady)):
            s = QWebEngineScript()
            s.setName(name)
            s.setSourceCode(quelltext)
            s.setInjectionPoint(zeitpunkt)
            s.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
            s.setRunsOnSubFrames(False)
            self.profil.scripts().insert(s)

    # --- Tray, Zähler ---
    def _tray(self):
        self.tray = QSystemTrayIcon(symbol(0), self)
        menue = QMenu()
        a = menue.addAction("Visual Death Chat öffnen")
        a.triggered.connect(self.zeigen)
        n = menue.addAction("Neuer Chat")
        n.triggered.connect(lambda: (self.zeigen(), self.seite.runJavaScript(design.NEUER_CHAT_JS)))
        menue.addSeparator()
        self.im_tray = QAction("Beim Schließen im Tray weiterlaufen", menue, checkable=True)
        self.im_tray.setChecked(self.einst.value("im_tray", "1") == "1")
        self.im_tray.toggled.connect(lambda an: self.einst.setValue("im_tray", "1" if an else "0"))
        menue.addAction(self.im_tray)
        menue.addSeparator()
        suche = menue.addAction("Nach Updates suchen")
        suche.triggered.connect(lambda _=False: (self.zeigen(), update_ui.suchen(self, laut=True)))
        auto = QAction("Beim Start nach Updates suchen", menue, checkable=True)
        auto.setChecked(self.einst.value("update_pruefen", "1") == "1")
        auto.toggled.connect(lambda an: self.einst.setValue("update_pruefen", "1" if an else "0"))
        menue.addAction(auto)
        ende = menue.addAction(f"Beenden (Version {VERSION})")
        ende.triggered.connect(self.richtig_beenden)
        self.tray.setContextMenu(menue)
        self.tray.activated.connect(lambda grund: self.zeigen() if grund in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick) else None)
        self.tray.show()
        self._menue = menue

    def _titel(self, titel: str):
        n = ungelesen(titel)
        self.setWindowTitle(fenstertitel(n))
        if n != getattr(self, "zaehler", -1):
            self.zaehler = n
            self.tray.setIcon(symbol(n))
            self.setWindowIcon(symbol(n, 256))
            self.tray.setToolTip(f"Visual Death Chat – {n} ungelesen" if n else "Visual Death Chat")

    def zeigen(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def richtig_beenden(self):
        self.beenden = True
        self.close()
        QApplication.quit()

    def closeEvent(self, e):
        self.einst.setValue("geometrie", self.saveGeometry())
        if not self.beenden and self.im_tray.isChecked() and self.tray.isVisible():
            e.ignore()
            self.hide()
            return
        super().closeEvent(e)

    # --- Benachrichtigungen, Downloads ---
    def _benachrichtigung(self, n):
        symbolbild = n.icon()
        self.tray.showMessage(n.title(), n.message(), QIcon(QPixmap.fromImage(symbolbild)) if not symbolbild.isNull() else symbol(0), 8000)
        n.show()
        self._letzte = n
        try:
            self.tray.messageClicked.disconnect()
        except TypeError:
            pass
        self.tray.messageClicked.connect(lambda: (self.zeigen(), n.click()))

    def _download(self, d: QWebEngineDownloadRequest):
        ordner = Path.home() / "Downloads"
        ordner.mkdir(exist_ok=True)
        vorschlag = str(ordner / (d.downloadFileName() or "datei"))
        pfad, _ = QFileDialog.getSaveFileName(self, "Speichern unter", vorschlag)
        if not pfad:
            return d.cancel()
        d.setDownloadDirectory(str(Path(pfad).parent))
        d.setDownloadFileName(Path(pfad).name)
        d.accept()

    def aufraeumen(self):
        """Qt verlangt: erst die Seite, dann das Profil freigeben (sonst bricht Chromium beim Beenden mit einem Abbruch ab)."""
        self.ansicht.setPage(None)
        self.seite.deleteLater()
        QApplication.sendPostedEvents(None, 0)
        QApplication.processEvents()

    # --- Aufruf von außen ---
    def chat_oeffnen(self, nummer: str, text: str = ""):
        self.zeigen()
        self.wartend = {"nummer": nummer, "text": text}
        if self.seite.url().host() == "web.whatsapp.com" and not self.seite.isLoading():
            self._abarbeiten()

    def _geladen(self, ok: bool):
        if ok and self.wartend:
            self._abarbeiten()

    def _abarbeiten(self):
        w, self.wartend = self.wartend, None
        if w:
            self.seite.load(QUrl(design.chat_adresse(w["nummer"], w["text"])))
