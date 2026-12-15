from __future__ import annotations

from collections.abc import Sequence

from PyQt6 import QtWidgets

from ..options.config import Option, OPTIONS

PRIORITY_MIN = -1
PRIORITY_MAX = 99


class LrclibOptionsWidget(QtWidgets.QWidget):
    """Widget containing LRCLIB options UI elements."""

    def __init__(
        self,
        options: Sequence[Option] | None = None,
    ) -> None:
        super().__init__()
        opts = options or OPTIONS

        self.box = QtWidgets.QVBoxLayout(self)

        self.checkboxes: dict[str, QtWidgets.QCheckBox] = {}
        self.spinboxes: dict[str, QtWidgets.QSpinBox] = {}
        for option in opts:
            # bool must be checked first: bool is a subclass of int.
            if isinstance(option.default, bool):
                checkbox = QtWidgets.QCheckBox(option.desc, self)
                self.box.addWidget(checkbox)
                self.checkboxes[option.key] = checkbox
            else:
                row = QtWidgets.QHBoxLayout()
                label = QtWidgets.QLabel(option.desc + ":", self)
                spinbox = QtWidgets.QSpinBox(self)
                spinbox.setRange(PRIORITY_MIN, PRIORITY_MAX)
                spinbox.setValue(option.default)
                spinbox.setToolTip(
                    "Higher values are preferred. Use a negative value to disable this type."
                )
                row.addWidget(label)
                row.addWidget(spinbox)
                row.addStretch()
                self.box.addLayout(row)
                self.spinboxes[option.key] = spinbox

        self.box.addSpacing(20)

        cleanup_label = QtWidgets.QLabel("Cleanup Tools:", self)
        cleanup_label.setStyleSheet("font-weight: bold;")
        self.box.addWidget(cleanup_label)

        self.cleanup_button = QtWidgets.QPushButton("Clean Orphaned Lyrics Files", self)
        self.cleanup_button.setToolTip(
            "Recursively scan a directory for lyrics files without matching audio files"
        )
        self.box.addWidget(self.cleanup_button)

        self.spacer = QtWidgets.QSpacerItem(
            0,
            0,
            QtWidgets.QSizePolicy.Policy.Minimum,
            QtWidgets.QSizePolicy.Policy.Expanding,
        )
        self.box.addItem(self.spacer)

        self.description = QtWidgets.QLabel(self)
        self.description.setText(
            "LRCLIB Music provides millions of lyrics from artist all around the world.\n"
            "Lyrics provided are for educational purposes and personal use only. Commercial use is not allowed.\n"
            "If searching for lyrics when loading tracks, the loading process will be slowed significantly."
        )
        self.description.setOpenExternalLinks(True)
        self.box.addWidget(self.description)