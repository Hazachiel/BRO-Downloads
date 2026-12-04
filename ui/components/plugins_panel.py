import os
import webbrowser
from typing import Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QTableWidget,
    QTableWidgetItem, QHeaderView, QPushButton, QLabel, QMenu,
    QMessageBox, QAbstractItemView
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction

from core.plugin_manager import PluginManager, PluginMetadata
from ui.dialogs.plugin_config_dialog import PluginConfigDialog


class PluginsPanel(QWidget):
    """
    Panel reutilizable para gestionar plugins instalados (oficiales y de usuario).
    Puede incrustarse en OptionsDialog o en una ventana independiente.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.plugin_manager = PluginManager()
        self._is_populating = False
        self._init_ui()
        self.refresh_table()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # Barra superior: buscador
        top_layout = QHBoxLayout()
        self.txt_search = QLineEdit(self)
        self.txt_search.setPlaceholderText("🔍 Buscar plugin por nombre, sitio web (ej. youtube.com) o autor...")
        self.txt_search.textChanged.connect(self._apply_filter)
        top_layout.addWidget(self.txt_search, stretch=1)

        self.lbl_count = QLabel("0 plugins", self)
        self.lbl_count.setStyleSheet("color: #8c92a4;")
        top_layout.addWidget(self.lbl_count)
        layout.addLayout(top_layout)

        # Tabla de plugins
        self.table = QTableWidget(0, 5, self)
        self.table.setHorizontalHeaderLabels(["Activo", "Nombre", "Sitios Web", "Origen", "Versión"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setColumnWidth(1, 180)

        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)
        self.table.itemChanged.connect(self._on_item_changed)
        self.table.doubleClicked.connect(self._on_double_clicked)

        layout.addWidget(self.table, stretch=1)

        # Nota de seguridad + botones de acción inferiores
        lbl_note = QLabel(
            "⚠️ Los plugins externos ejecutan código Python local. "
            "Instala únicamente plugins de autores o repositorios de confianza."
        )
        lbl_note.setWordWrap(True)
        lbl_note.setStyleSheet("color: #f59e0b; font-size: 11px;")
        layout.addWidget(lbl_note)

        bottom_layout = QHBoxLayout()
        btn_open_user_dir = QPushButton("📂 Abrir carpeta de plugins (Usuario)", self)
        btn_open_user_dir.setToolTip(f"Abrir {self.plugin_manager.user_dir}")
        btn_open_user_dir.clicked.connect(self._open_user_plugins_folder)
        bottom_layout.addWidget(btn_open_user_dir)

        bottom_layout.addStretch()

        btn_reload = QPushButton("🔄 Recargar lista", self)
        btn_reload.clicked.connect(self.reload_and_refresh)
        bottom_layout.addWidget(btn_reload)

        layout.addLayout(bottom_layout)

    def reload_and_refresh(self):
        self.plugin_manager.reload_plugins()
        self.refresh_table()

    def refresh_table(self):
        self._is_populating = True
        try:
            plugins = self.plugin_manager.get_all_plugins()
            self.table.setRowCount(0)

            for row, meta in enumerate(plugins):
                self.table.insertRow(row)

                chk_item = QTableWidgetItem()
                chk_item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                chk_item.setCheckState(Qt.CheckState.Checked if meta.enabled else Qt.CheckState.Unchecked)
                chk_item.setData(Qt.ItemDataRole.UserRole, meta.id)
                self.table.setItem(row, 0, chk_item)

                name_item = QTableWidgetItem(meta.name)
                name_item.setData(Qt.ItemDataRole.UserRole, meta.id)
                if meta.description:
                    name_item.setToolTip(meta.description)
                self.table.setItem(row, 1, name_item)

                domains_item = QTableWidgetItem(meta.domains_display)
                domains_item.setToolTip(meta.domains_display)
                self.table.setItem(row, 2, domains_item)

                origin_item = QTableWidgetItem(meta.origin_label)
                self.table.setItem(row, 3, origin_item)

                version_item = QTableWidgetItem(meta.version)
                version_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, 4, version_item)

            self.lbl_count.setText(f"{len(plugins)} plugin(s)")
            self._apply_filter(self.txt_search.text())
        finally:
            self._is_populating = False

    def _apply_filter(self, text: str):
        query = (text or "").strip().lower()
        visible = 0
        for row in range(self.table.rowCount()):
            if not query:
                self.table.setRowHidden(row, False)
                visible += 1
                continue

            name = (self.table.item(row, 1).text() if self.table.item(row, 1) else "").lower()
            domains = (self.table.item(row, 2).text() if self.table.item(row, 2) else "").lower()
            origin = (self.table.item(row, 3).text() if self.table.item(row, 3) else "").lower()
            match = (query in name) or (query in domains) or (query in origin)
            self.table.setRowHidden(row, not match)
            if match:
                visible += 1

        total = self.table.rowCount()
        if query:
            self.lbl_count.setText(f"{visible} de {total} plugin(s)")
        else:
            self.lbl_count.setText(f"{total} plugin(s)")

    def _get_plugin_for_row(self, row: int) -> Optional[PluginMetadata]:
        item = self.table.item(row, 0)
        if not item:
            return None
        plugin_id = item.data(Qt.ItemDataRole.UserRole)
        return self.plugin_manager.get_plugin(plugin_id)

    def _on_item_changed(self, item: QTableWidgetItem):
        if self._is_populating or item.column() != 0:
            return
        plugin_id = item.data(Qt.ItemDataRole.UserRole)
        if plugin_id:
            enabled = item.checkState() == Qt.CheckState.Checked
            self.plugin_manager.set_plugin_enabled(plugin_id, enabled)

    def _on_double_clicked(self, index):
        meta = self._get_plugin_for_row(index.row())
        if meta and meta.has_settings:
            self._configure_plugin(meta)

    def _show_context_menu(self, pos):
        index = self.table.indexAt(pos)
        if not index.isValid():
            return
        self.table.selectRow(index.row())
        meta = self._get_plugin_for_row(index.row())
        if not meta:
            return

        menu = QMenu(self)

        action_config = QAction("⚙️ Configurar...", self)
        action_config.setEnabled(meta.has_settings)
        action_config.triggered.connect(lambda: self._configure_plugin(meta))
        menu.addAction(action_config)

        action_visit = QAction("🌐 Visitar página", self)
        has_valid_url = meta.github_url.startswith(("http://", "https://"))
        action_visit.setEnabled(has_valid_url)
        action_visit.triggered.connect(lambda: self._visit_plugin_page(meta))
        menu.addAction(action_visit)

        menu.addSeparator()

        action_folder = QAction("📂 Abrir carpeta del plugin", self)
        action_folder.triggered.connect(lambda: self._open_folder(meta.plugin_dir))
        menu.addAction(action_folder)

        menu.exec(self.table.mapToGlobal(pos))

    def _configure_plugin(self, meta: PluginMetadata):
        if not meta.has_settings:
            QMessageBox.information(self, "Sin opciones", f"El plugin '{meta.name}' no define opciones configurables.")
            return
        current_cfg = self.plugin_manager.get_plugin_config(meta.id)
        dialog = PluginConfigDialog(meta, current_cfg, parent=self)
        if dialog.exec():
            self.plugin_manager.save_plugin_config(meta.id, dialog.result_values)

    def _visit_plugin_page(self, meta: PluginMetadata):
        if meta.github_url.startswith(("http://", "https://")):
            webbrowser.open(meta.github_url)

    def _open_folder(self, folder_path):
        if folder_path.exists():
            os.startfile(str(folder_path))
        else:
            QMessageBox.warning(self, "No encontrado", f"La carpeta no existe:\n{folder_path}")

    def _open_user_plugins_folder(self):
        self.plugin_manager.user_dir.mkdir(parents=True, exist_ok=True)
        os.startfile(str(self.plugin_manager.user_dir))
