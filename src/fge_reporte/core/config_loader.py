"""Carga y validación de config/reportes.yaml."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from config import BASE_DIR


@dataclass
class ReportOutput:
    format: str
    path: str
    hojas: list[str] = field(default_factory=list)


@dataclass
class ReportDef:
    id: str
    enabled: bool
    titulo: str = ""
    descripcion: str = ""
    requires: list[str] = field(default_factory=list)
    reglas: dict = field(default_factory=dict)
    outputs: list[ReportOutput] = field(default_factory=list)


@dataclass
class AppConfig:
    version: int
    fecha_referencia: datetime | None
    debug: bool
    inputs: dict[str, str]
    global_settings: dict[str, Any]
    reglas_compartidas: dict[str, Any]
    reportes: list[ReportDef]
    config_path: Path

    def reporte_por_id(self, report_id: str) -> ReportDef | None:
        return next((r for r in self.reportes if r.id == report_id), None)

    def reportes_habilitados(self) -> list[ReportDef]:
        return [r for r in self.reportes if r.enabled]

    def resolver_ruta_output(self, plantilla: str, fecha: datetime) -> Path:
        fecha_str = fecha.strftime("%Y%m%d")
        path = plantilla.replace("{fecha}", fecha_str)
        if not Path(path).is_absolute():
            path = str(BASE_DIR / path)
        return Path(path)


def _parse_outputs(raw: list) -> list[ReportOutput]:
    result = []
    for item in raw or []:
        result.append(
            ReportOutput(
                format=item["format"],
                path=item["path"],
                hojas=item.get("hojas", []),
            )
        )
    return result


def cargar_config(ruta: Path | None = None) -> AppConfig:
    config_path = ruta or (BASE_DIR / "config" / "reportes.yaml")
    with open(config_path, encoding="utf-8") as f:
        data = yaml.safe_load(f)

    fecha_raw = data.get("fecha_referencia")
    fecha_ref = datetime.fromisoformat(fecha_raw) if fecha_raw else None

    reportes = []
    for r in data.get("reportes", []):
        reportes.append(
            ReportDef(
                id=r["id"],
                enabled=bool(r.get("enabled", True)),
                titulo=r.get("titulo", ""),
                descripcion=r.get("descripcion", ""),
                requires=list(r.get("requires", [])),
                reglas=dict(r.get("reglas", {})),
                outputs=_parse_outputs(r.get("outputs", [])),
            )
        )

    return AppConfig(
        version=int(data.get("version", 1)),
        fecha_referencia=fecha_ref,
        debug=bool(data.get("debug", False)),
        inputs=dict(data.get("inputs", {})),
        global_settings=dict(data.get("global", {})),
        reglas_compartidas=dict(data.get("reglas_compartidas", {})),
        reportes=reportes,
        config_path=config_path,
    )


def validar_schema(config: AppConfig) -> list[str]:
    """Validación básica; retorna lista de errores en español."""
    errores: list[str] = []
    schema_path = BASE_DIR / "config" / "schemas" / "reportes.schema.json"
    if not schema_path.exists():
        return errores

    try:
        import jsonschema
    except ImportError:
        return errores

    with open(schema_path, encoding="utf-8") as f:
        schema = json.load(f)
    with open(config.config_path, encoding="utf-8") as f:
        data = yaml.safe_load(f)

    try:
        jsonschema.validate(data, schema)
    except jsonschema.ValidationError as e:
        errores.append(f"Configuración inválida: {e.message}")

    ids = {r.id for r in config.reportes}
    if len(ids) != len(config.reportes):
        errores.append("Hay IDs de reporte duplicados en reportes.yaml")

    for r in config.reportes:
        for req in r.requires:
            if req not in ids and req not in _INSUMOS_VIRTUALES:
                errores.append(f"Reporte '{r.id}': dependencia desconocida '{req}'")

    return errores


_INSUMOS_VIRTUALES = {
    "google_workspace",
    "rrhh_personal",
    "rrhh_estructura",
    "organigrama_v2",
}
