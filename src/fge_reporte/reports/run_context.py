"""Contexto de ejecución de un reporte."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from src.fge_reporte.core.config_loader import AppConfig, ReportDef
from src.fge_reporte.core.data_context import DataContext


@dataclass
class RunContext:
    config: AppConfig
    data: DataContext
    report: ReportDef
    fecha_ref: datetime
    verbose: bool = True
    generated: list[Path] = field(default_factory=list)

    def output_path(self, index: int = 0) -> Path:
        out = self.report.outputs[index]
        return self.config.resolver_ruta_output(out.path, self.fecha_ref)

    def registrar(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.generated.append(path)
        return path
