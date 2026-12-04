import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.constants import OFFICIAL_PLUGINS_DIR, USER_PLUGINS_DIR, PLUGIN_CONFIGS_DIR
from core.settings_manager import SettingsManager


@dataclass
class PluginSettingField:
    """Define un campo configurable declarado en plugin.json."""
    key: str
    label: str
    field_type: str = "text"  # "bool", "select", "int", "text", "password"
    default: Any = ""
    options: List[str] = field(default_factory=list)
    description: str = ""
    min_val: int = 0
    max_val: int = 999999


@dataclass
class PluginMetadata:
    """Metadatos de un plugin cargado desde su manifiesto plugin.json."""
    id: str
    name: str
    version: str
    author: str
    origin_label: str
    is_official: bool
    domains: List[str]
    description: str
    github_url: str
    plugin_dir: Path
    enabled: bool = True
    settings_schema: List[PluginSettingField] = field(default_factory=list)

    @property
    def domains_display(self) -> str:
        return ", ".join(self.domains) if self.domains else "General"

    @property
    def has_settings(self) -> bool:
        return len(self.settings_schema) > 0


class PluginManager:
    """
    Gestor de descubrimiento, metadatos y configuración por plugin.
    Escanea:
      - <APP_DIR>/plugins/ (Origen: "Oficial")
      - ~/.brodownloads/plugins/ (Origen: nombre del autor)
    """

    _instance: Optional["PluginManager"] = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(
        self,
        official_dir: Optional[Path] = None,
        user_dir: Optional[Path] = None,
        configs_dir: Optional[Path] = None,
    ):
        if getattr(self, "_initialized", False) and not any((official_dir, user_dir, configs_dir)):
            return

        self.official_dir: Path = official_dir or OFFICIAL_PLUGINS_DIR
        self.user_dir: Path = user_dir or USER_PLUGINS_DIR
        self.configs_dir: Path = configs_dir or PLUGIN_CONFIGS_DIR
        self._plugins: Dict[str, PluginMetadata] = {}

        self.reload_plugins()
        self._initialized = True

    def reload_plugins(self) -> List[PluginMetadata]:
        """Re-escanea las carpetas de plugins oficiales y de usuario."""
        self._plugins.clear()
        disabled = set(SettingsManager().settings.disabled_plugins or [])

        self._scan_directory(self.official_dir, is_official=True, disabled_ids=disabled)
        self._scan_directory(self.user_dir, is_official=False, disabled_ids=disabled)
        return self.get_all_plugins()

    def _scan_directory(self, base_dir: Path, is_official: bool, disabled_ids: set):
        if not base_dir.exists() or not base_dir.is_dir():
            return

        for entry in sorted(base_dir.iterdir(), key=lambda p: p.name.lower()):
            if not entry.is_dir():
                continue
            manifest_path = entry / "plugin.json"
            if not manifest_path.exists():
                continue

            meta = self._parse_manifest(manifest_path, entry, is_official, disabled_ids)
            if meta:
                self._plugins[meta.id] = meta

    def _parse_manifest(
        self,
        manifest_path: Path,
        plugin_dir: Path,
        is_official: bool,
        disabled_ids: set
    ) -> Optional[PluginMetadata]:
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"[PluginManager] Error leyendo {manifest_path}: {e}")
            return None

        plugin_id = str(data.get("id") or plugin_dir.name).strip()
        if not plugin_id:
            return None

        author = str(data.get("author") or "Usuario").strip()
        origin_label = "Oficial" if is_official else (author or "Usuario")

        raw_domains = data.get("domains") or []
        if isinstance(raw_domains, str):
            raw_domains = [d.strip() for d in raw_domains.split(",") if d.strip()]
        domains = [str(d).strip() for d in raw_domains if str(d).strip()]

        github_url = str(data.get("github_url") or data.get("homepage") or "").strip()

        schema: List[PluginSettingField] = []
        for item in data.get("settings", []):
            if not isinstance(item, dict) or not item.get("key"):
                continue
            schema.append(PluginSettingField(
                key=str(item["key"]),
                label=str(item.get("label") or item["key"]),
                field_type=str(item.get("type") or "text").lower(),
                default=item.get("default", ""),
                options=[str(o) for o in item.get("options", [])],
                description=str(item.get("description") or ""),
                min_val=int(item.get("min", 0)),
                max_val=int(item.get("max", 999999)),
            ))

        return PluginMetadata(
            id=plugin_id,
            name=str(data.get("name") or plugin_id),
            version=str(data.get("version") or "1.0.0"),
            author=author,
            origin_label=origin_label,
            is_official=is_official,
            domains=domains,
            description=str(data.get("description") or ""),
            github_url=github_url,
            plugin_dir=plugin_dir,
            enabled=(plugin_id not in disabled_ids),
            settings_schema=schema,
        )

    def get_all_plugins(self) -> List[PluginMetadata]:
        return list(self._plugins.values())

    def get_plugin(self, plugin_id: str) -> Optional[PluginMetadata]:
        return self._plugins.get(plugin_id)

    def set_plugin_enabled(self, plugin_id: str, enabled: bool):
        meta = self._plugins.get(plugin_id)
        if meta:
            meta.enabled = enabled

        sm = SettingsManager()
        disabled = set(sm.settings.disabled_plugins or [])
        if enabled:
            disabled.discard(plugin_id)
        else:
            disabled.add(plugin_id)
        sm.settings.disabled_plugins = sorted(disabled)
        sm.save()

    def get_plugin_config(self, plugin_id: str) -> Dict[str, Any]:
        """Devuelve la configuración actual del plugin combinando defaults del schema y valores guardados."""
        meta = self._plugins.get(plugin_id)
        config: Dict[str, Any] = {}
        if meta:
            for field_def in meta.settings_schema:
                config[field_def.key] = field_def.default

        cfg_file = self.configs_dir / f"{plugin_id}.json"
        if cfg_file.exists():
            try:
                with open(cfg_file, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                if isinstance(saved, dict):
                    config.update(saved)
            except Exception as e:
                print(f"[PluginManager] Error cargando config de '{plugin_id}': {e}")

        return config

    def save_plugin_config(self, plugin_id: str, values: Dict[str, Any]):
        """Guarda los valores configurados para el plugin en ~/.brodownloads/plugin_configs/<id>.json."""
        try:
            self.configs_dir.mkdir(parents=True, exist_ok=True)
            cfg_file = self.configs_dir / f"{plugin_id}.json"
            with open(cfg_file, "w", encoding="utf-8") as f:
                json.dump(values, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"[PluginManager] Error guardando config de '{plugin_id}': {e}")
