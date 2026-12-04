import os
from typing import Optional
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt
from models.download_item import DownloadItem


class AttentionResolutionDialog(QDialog):
    """
    Diálogo para resolver una descarga en estado 'Atención' (archivo existente,
    disco lleno o error al mover desde la carpeta temporal).
    """

    def __init__(self, item: DownloadItem, parent=None):
        super().__init__(parent)
        self.item = item
        self.setWindowTitle("⚠️ Atención requerida para finalizar descarga")
        self.resize(540, 250)

        self.result_filename: str = item.filename
        self.result_save_path: str = item.save_path
        self.overwrite_existing: bool = False

        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        reason = self.item.error_message or "No se pudo mover el archivo al destino final."
        lbl_reason = QLabel(f"⚠️ <b>No se pudo completar el guardado final:</b><br>{reason}")
        lbl_reason.setWordWrap(True)
        lbl_reason.setStyleSheet(
            "background-color: #2b2416; border: 1px solid #ca8a04; "
            "border-radius: 6px; padding: 10px; color: #fef08a;"
        )
        layout.addWidget(lbl_reason)

        # Nombre de archivo
        lbl_name = QLabel("Nombre de archivo:")
        layout.addWidget(lbl_name)

        h_name = QHBoxLayout()
        self.txt_filename = QLineEdit(self.item.filename, self)
        h_name.addWidget(self.txt_filename, stretch=1)

        self.btn_autonumber = QPushButton("🔢 Autonumerar", self)
        self.btn_autonumber.setToolTip("Genera un nombre único como 'archivo (1).ext'")
        self.btn_autonumber.clicked.connect(self._suggest_unique_name)
        h_name.addWidget(self.btn_autonumber)
        layout.addLayout(h_name)

        # Carpeta de destino
        lbl_path = QLabel("Carpeta de destino:")
        layout.addWidget(lbl_path)

        h_path = QHBoxLayout()
        self.txt_save_path = QLineEdit(self.item.save_path, self)
        self.txt_save_path.setReadOnly(True)
        h_path.addWidget(self.txt_save_path, stretch=1)

        btn_browse = QPushButton("📁 Examinar...", self)
        btn_browse.clicked.connect(self._browse_folder)
        h_path.addWidget(btn_browse)
        layout.addLayout(h_path)

        # Botones de acción
        btn_layout = QHBoxLayout()

        dest_path = os.path.join(self.item.save_path, self.item.filename)
        self.btn_overwrite = QPushButton("⚠️ Sobrescribir existente", self)
        self.btn_overwrite.setStyleSheet("background-color: #b45309; color: white; font-weight: bold;")
        self.btn_overwrite.setVisible(os.path.exists(dest_path))
        self.btn_overwrite.clicked.connect(self._on_overwrite)
        btn_layout.addWidget(self.btn_overwrite)

        btn_layout.addStretch()

        self.btn_save = QPushButton("💾 Guardar / Reintentar", self)
        self.btn_save.setDefault(True)
        self.btn_save.clicked.connect(self._on_save_retry)
        btn_layout.addWidget(self.btn_save)

        btn_cancel = QPushButton("Dejar pendiente", self)
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)

        layout.addLayout(btn_layout)

    def _suggest_unique_name(self):
        folder = self.txt_save_path.text().strip() or self.item.save_path
        current = self.txt_filename.text().strip() or self.item.filename
        base, ext = os.path.splitext(current)
        counter = 1
        candidate = f"{base} ({counter}){ext}"
        while os.path.exists(os.path.join(folder, candidate)):
            counter += 1
            candidate = f"{base} ({counter}){ext}"
        self.txt_filename.setText(candidate)

    def _browse_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar carpeta de destino",
            self.txt_save_path.text() or self.item.save_path
        )
        if folder:
            self.txt_save_path.setText(folder)

    def _on_overwrite(self):
        new_name = self.txt_filename.text().strip()
        new_path = self.txt_save_path.text().strip()
        if not new_name:
            QMessageBox.warning(self, "Nombre requerido", "El nombre de archivo no puede estar vacío.")
            return
        self.result_filename = new_name
        self.result_save_path = new_path
        self.overwrite_existing = True
        self.accept()

    def _on_save_retry(self):
        new_name = self.txt_filename.text().strip()
        new_path = self.txt_save_path.text().strip()
        if not new_name:
            QMessageBox.warning(self, "Nombre requerido", "El nombre de archivo no puede estar vacío.")
            return
        self.result_filename = new_name
        self.result_save_path = new_path
        self.overwrite_existing = False
        self.accept()
