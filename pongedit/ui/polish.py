"""Finitions : liste déroulante dont le texte trop long finit par « … »."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QStylePainter, QStyleOptionComboBox, QStyle


class ElidedCombo(QComboBox):
    """QComboBox identique, mais le texte affiché trop long finit par « … » au lieu d'être
    coupé net (le contenu de la liste n'est pas modifié)."""

    def paintEvent(self, _):
        p = QStylePainter(self)
        opt = QStyleOptionComboBox()
        self.initStyleOption(opt)
        p.drawComplexControl(QStyle.ComplexControl.CC_ComboBox, opt)
        r = self.style().subControlRect(QStyle.ComplexControl.CC_ComboBox, opt,
                                        QStyle.SubControl.SC_ComboBoxEditField, self)
        opt.currentText = self.fontMetrics().elidedText(opt.currentText, Qt.TextElideMode.ElideMiddle,
                                                        max(0, r.width() - 4))
        p.drawControl(QStyle.ControlElement.CE_ComboBoxLabel, opt)
