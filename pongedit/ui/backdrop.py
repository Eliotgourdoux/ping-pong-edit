"""Fond de fenêtre : plat pour les thèmes sombre et clair (le QSS peint déjà le fond), photo de
marbre pour le thème « marbre ».

Le marbre est peint une seule fois par taille (pixmap en cache) : aucune animation, aucun
effet graphique, rien ne coûte pendant la lecture vidéo.
"""

from pathlib import Path

from PySide6.QtCore import Qt, QEvent, QRectF
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QWidget

from pongedit.ui.style import UI, is_marble

_MARBLE = Path(__file__).resolve().parent.parent / "assets" / "marbre" / "nero.jpg"
_SOURCE: QImage | None = None


def _source() -> QImage | None:
    global _SOURCE
    if _SOURCE is None:
        img = QImage(str(_MARBLE))
        _SOURCE = img if not img.isNull() else QImage()
    return None if _SOURCE.isNull() else _SOURCE


class ThemeBackdrop(QWidget):
    """Enfant plein cadre posé tout au fond de la fenêtre. Visible seulement en marbre."""

    def __init__(self, parent: QWidget, veil: int = 30):
        super().__init__(parent)
        self.veil = veil     # voile noir posé sur la photo (0-255) : veines atténuées
        self._cache: QPixmap | None = None
        self._key = None
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self.setGeometry(parent.rect())
        self.lower()
        parent.installEventFilter(self)
        self.refresh()

    def eventFilter(self, obj, ev):
        if obj is self.parentWidget() and ev.type() == QEvent.Type.Resize:
            self.setGeometry(obj.rect())
            self.lower()
        return False

    def refresh(self):
        """À appeler après un changement de thème."""
        self._cache = None
        self.setVisible(is_marble())
        self.lower()
        self.update()

    def _render(self, w: int, h: int, dpr: float) -> QPixmap:
        pw, ph = max(1, int(w * dpr)), max(1, int(h * dpr))
        pm = QPixmap(pw, ph)
        pm.setDevicePixelRatio(dpr)
        p = QPainter(pm)
        p.fillRect(0, 0, w, h, QColor(UI["bg"]))
        src = _source()
        if src is not None:
            # « cover » : l'image remplit tout le cadre, rognée au centre, sans déformation
            k = max(pw / src.width(), ph / src.height())
            sw, sh = pw / k, ph / k
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            p.drawImage(QRectF(0, 0, w, h), src,
                        QRectF((src.width() - sw) / 2, (src.height() - sh) / 2, sw, sh))
        p.fillRect(0, 0, w, h, QColor(11, 11, 13, self.veil))
        p.end()
        return pm

    def paintEvent(self, _):
        key = (self.width(), self.height(), self.devicePixelRatioF())
        if self._cache is None or self._key != key:
            self._cache, self._key = self._render(*key), key
        p = QPainter(self)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        p.drawPixmap(0, 0, self._cache)


def theme_window(win: QWidget, veil: int = 30) -> ThemeBackdrop:
    """Fenêtre principale ou boîte de dialogue : installe le fond du thème. Les dialogues
    portent du texte directement sur la photo : voile plus dense (veil ≈ 130)."""
    bd = ThemeBackdrop(win, veil)
    win._theme_backdrop = bd
    return bd
