import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6 import QtWebEngineWidgets  # noqa: F401  (vor QApplication)
from PyQt6.QtWidgets import QApplication

from vdchat import aufruf, design

app = QApplication.instance() or QApplication([])


class Aufrufe(unittest.TestCase):
    def test_nummern_werden_bereinigt_und_unsinn_verworfen(self):
        self.assertEqual(aufruf.nummer_bereinigen("+49 170 1234567"), "491701234567")
        self.assertEqual(aufruf.nummer_bereinigen("0049 (170) 12-34567"), "491701234567")
        for schlecht in ("", "abc", "12", "1234567890123456", "49170/<script>", "+49 170 12x4567"):
            self.assertEqual(aufruf.nummer_bereinigen(schlecht), "", schlecht)

    def test_adressen(self):
        self.assertEqual(aufruf.aus_adresse("whatsapp://send?phone=491701234567&text=Hallo"), {"nummer": "491701234567", "text": "Hallo"})
        self.assertEqual(aufruf.aus_adresse("https://wa.me/491701234567?text=Hi%20du"), {"nummer": "491701234567", "text": "Hi du"})
        self.assertEqual(aufruf.aus_adresse("tel:+49170 1234567")["nummer"], "491701234567")
        self.assertIsNone(aufruf.aus_adresse("https://boese.example/send?phone=491701234567"))
        self.assertIsNone(aufruf.aus_adresse("https://wa.me.boese.example/491701234567"))
        self.assertIsNone(aufruf.aus_adresse("whatsapp://send?phone=abc"))

    def test_kommandozeile(self):
        self.assertEqual(aufruf.aus_argumenten(["--chat", "+49 170 1234567", "--text", "Moin"]), {"nummer": "491701234567", "text": "Moin"})
        self.assertEqual(aufruf.aus_argumenten(["whatsapp://send?phone=491701234567"])["nummer"], "491701234567")
        self.assertIsNone(aufruf.aus_argumenten(["--chat"]))
        self.assertIsNone(aufruf.aus_argumenten(["--hidden"]))

    def test_chat_adresse_kodiert_den_text(self):
        self.assertEqual(design.chat_adresse("491701234567", "a b&c"), "https://web.whatsapp.com/send?phone=491701234567&text=a%20b%26c")
        self.assertEqual(design.chat_adresse("491701234567"), "https://web.whatsapp.com/send?phone=491701234567")


class Fenster(unittest.TestCase):
    def test_zaehler_aus_dem_titel(self):
        from vdchat.fenster import ungelesen
        self.assertEqual(ungelesen("(3) WhatsApp"), 3)
        self.assertEqual(ungelesen("(128) WhatsApp"), 128)
        self.assertEqual(ungelesen("WhatsApp"), 0)
        self.assertEqual(ungelesen("Lisa (3) schreibt"), 0)
        self.assertEqual(ungelesen(""), 0)

    def test_browserkennung_ohne_qtwebengine_zusatz(self):
        from vdchat.fenster import browser_kennung
        k = browser_kennung("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) QtWebEngine/6.12.0 Chrome/140.0.7339.0 Safari/537.36")
        self.assertIn("Chrome/140.0.7339.0", k)
        self.assertNotIn("QtWebEngine", k)
        self.assertIn("Chrome/", browser_kennung(""))

    def test_symbol_mit_und_ohne_zaehler_unterscheidet_sich(self):
        from vdchat.fenster import symbol
        a, b = symbol(0, 64).pixmap(64, 64).toImage(), symbol(7, 64).pixmap(64, 64).toImage()
        self.assertFalse(a.isNull())
        self.assertNotEqual(a.pixel(54, 54), b.pixel(54, 54))      # rechts unten sitzt der orangefarbene Kreis

    def test_design_hat_cockpit_farben_und_dunkelmodus(self):
        self.assertIn(design.BLAU, design.CSS)
        self.assertIn(design.ORANGE, design.CSS)
        for farbe in (design.GRUND, design.KARTE, design.ORANGE, design.EIGEN):
            self.assertIn(farbe, design.SKRIPT_STIL)
        self.assertIn("theme", design.SKRIPT_VORHER)
        self.assertIn("dark", design.SKRIPT_VORHER)

    def test_fenstertitel(self):
        from vdchat.fenster import fenstertitel
        self.assertEqual(fenstertitel(5), "(5) Visual Death Chat")
        self.assertEqual(fenstertitel(0), "Visual Death Chat")


if __name__ == "__main__":
    unittest.main()
