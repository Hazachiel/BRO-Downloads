from typing import Any, Dict
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel,
    QCheckBox, QComboBox, QSpinBox, QLineEdit, QPushButton,
    QScrollArea, QWidget
)
from PySide6.QtCore import Qt
from core.plugin_manager import PluginMetadata, PluginSettingField


class PluginConfigDialog(QDialog):
    """
    Ventana dinámica de configuración para un plugin, generada a partir
    del esquema de opciones declarado en su archivo plugin.json.
    """

    def __init__(self, metadata: PluginMetadata, current_values: Dict[str, Any], parent=None):
        super().__init__(parent)
        self.metadata = metadata
        self.current_values = dict(current_values)
        self.result_values: Dict[str, Any] = dict(current_values)
        self._widgets: Dict[str, tuple] = {}  # key -> (field_def, widget)

        self.setWindowTitle(f"Configurar plugin: {metadata.name}")
        self.resize(480, 360)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Cabecera informativa del plugin
        header_text = f"<b>{self.metadata.name}</b> <span style='color:#8c92a4'>v{self.metadata.version} ({self.metadata.origin_label})</span>"
        if self.metadata.description:
            header_text += f"<br><small style='color:#a1a1aa'>{self.metadata.description}</small>"
        lbl_header = QLabel(header_text)
        lbl_header.setWordWrap(True)
        layout.addWidget(lbl_header)

        # Área desplazable con el formulario generado
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        form_container = QWidget()
        form_layout = QFormLayout(form_container)
        form_layout.setSpacing(10)

        for field_def in self.metadata.settings_schema:
            val = self.current_values.get(field_def.key, field_def.default)
            widget = self._create_widget_for_field(field_def, val)
            self._widgets[field_def.key] = (field_def, widget)

            if field_def.field_type == "bool":
                form_layout.addRow("", widget)
            else:
                form_layout.addRow(f"{field_def.label}:", widget)

            if field_def.description:
                hint = QLabel(field_def.description)
                hint.setWordWrap(True)
                hint.setStyleSheet("color: #8c92a4; font-size: 11px;")
                form_layout.addRow("", hint)

        scroll.setWidget(form_container)
        layout.addWidget(scroll, stretch=1)

        # Botones inferiores
        btn_layout = QHBoxLayout()
        btn_reset = QPushButton("Restablecer predeterminados", self)
        btn_reset.clicked.connect(self._reset_defaults)
        btn_layout.addWidget(btn_reset)

        btn_layout.addStretch()

        btn_save = QPushButton("💾 Guardar", self)
        btn_save.setDefault(True)
        btn_save.clicked.connect(self._on_save)
        btn_layout.addWidget(btn_save)

        btn_cancel = QPushButton("Cancelar", self)
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)

        layout.addLayout(btn_layout)

    def _create_widget_for_field(self, field_def: PluginSettingField, value: Any) -> QWidget:
        ftype = field_def.field_type
        if ftype == "bool":
            chk = QCheckBox(field_def.label, self)
            chk.setChecked(bool(value))
            return chk
        if ftype == "select":
            combo = QComboBox(self)
            for opt in field_def.options:
                combo.addItem(opt)
            idx = combo.findText(str(value))
            if idx >= 0:
                combo.setCurrentIndex(idx)
            return combo
        if ftype == "int":
            spin = QSpinBox(self)
            spin.setRange(field_def.min_val, field_def.max_val)
            try:
                spin.setValue(int(value))
            except (TypeError, ValueError):
                spin.setValue(field_def.min_val)
            return spin

        line = QLineEdit(str(value) if value is not None else "", self)
        if ftype == "password":
            line.setEchoMode(QLineEdit.EchoMode.Password)
        return line

    def _reset_defaults(self):
        for key, (field_def, widget) in self._widgets.items():
            default = field_def.default
            if isinstance(widget, QCheckBox):
                widget.setChecked(bool(default))
            elif isinstance(widget, QComboBox):
                idx = widget.findText(str(default))
                if idx >= 0:
                    widget.setCurrentIndex(idx)
            elif isinstance(widget, QSpinBox):
                try:
                    widget.setValue(int(default))
                except (TypeError, ValueError):
                    widget.setValue(field_def.min_val)
            elif isinstance(widget, QLineEdit):
                widget.setText(str(default) if default is not None else "")

    def _on_save(self):
        values: Dict[str, Any] = {}
        for key, (field_def, widget) in self._widgets.items():
            if isinstance(widget, QCheckBox):
                values[key] = widget.isChecked()
            elif isinstance(widget, QComboBox):
                values[key] = widget.currentText()
            elif isinstance(widget, QSpinBox):
                values[key] = widget.value()
            elif isinstance(widget, QLineEdit):
                values[key] = widget.text()
        self.result_values = values
        self.accept()
