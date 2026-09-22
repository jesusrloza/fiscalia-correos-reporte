"""Snapshots de insumos cargados una vez por ejecución."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from config import INPUTS_DIR
from src.fge_reporte.common.gw_loader import (
    cargar_user_download,
    detectar_archivo_organigrama,
    detectar_archivo_estructura_rrhh,
    detectar_archivo_rrhh_personal,
    preparar_nombres_user_download,
)
from src.fge_reporte.core.adscripcion_resolver import AdscripcionResolver
from src.fge_reporte.core.config_loader import AppConfig
from src.fge_reporte.core.identity_resolver import IdentityResolver
from src.fge_reporte.core.personal_activo_adapter import cargar_personal_activo
from src.fge_reporte.core.referencia_rrhh import unir_referencia_si_existe
from src.fge_reporte.estructura.loader import cargar_estructura_rrhh


@dataclass
class DataContext:
    config: AppConfig
    fecha_ref: datetime
    inputs_dir: Path = INPUTS_DIR
    adscripcion_resolver: AdscripcionResolver = field(default_factory=AdscripcionResolver)
    identity_resolver: IdentityResolver = field(default_factory=IdentityResolver)
    _cache: dict[str, Any] = field(default_factory=dict)

    def artifact(self, key: str) -> Any:
        return self._cache.get(key)

    def set_artifact(self, key: str, value: Any) -> None:
        self._cache[key] = value

    def google_workspace(self) -> pd.DataFrame:
        if "google_workspace" not in self._cache:
            archivo = self.config.inputs.get("google_workspace")
            arg = None if archivo == "auto" else archivo
            df = cargar_user_download(self.inputs_dir, arg)
            self._cache["google_workspace"] = preparar_nombres_user_download(df)
        return self._cache["google_workspace"]

    def rrhh_personal(self) -> pd.DataFrame:
        if "rrhh_personal" not in self._cache:
            archivo = self.config.inputs.get("rrhh_personal")
            arg = None if archivo == "auto" else archivo
            ruta = detectar_archivo_rrhh_personal(self.inputs_dir, arg)
            df = cargar_personal_activo(ruta, adscripcion_resolver=None)
            df = unir_referencia_si_existe(df, self.inputs_dir)
            gs = self.config.global_settings
            if gs.get("solo_activos", True):
                col_est = gs.get("columna_estatus", "Estatus")
                val = gs.get("valor_activo", "Activo")
                if col_est in df.columns:
                    df = df[df[col_est].astype(str).str.strip().str.lower() == val.lower()]
            self._cache["rrhh_personal"] = df
        return self._cache["rrhh_personal"]

    def rrhh_estructura(self) -> pd.DataFrame:
        if "rrhh_estructura" not in self._cache:
            df = cargar_estructura_rrhh(self.inputs_dir)
            self._cache["rrhh_estructura"] = df
        return self._cache["rrhh_estructura"]

    def organigrama_path(self) -> Path:
        if "organigrama_path" not in self._cache:
            archivo = self.config.inputs.get("organigrama")
            arg = None if archivo in (None, "auto") else archivo
            self._cache["organigrama_path"] = detectar_archivo_organigrama(self.inputs_dir, arg)
        return self._cache["organigrama_path"]

    def validar_insumos(self, requeridos: set[str]) -> list[str]:
        errores: list[str] = []
        for insumo in requeridos:
            try:
                if insumo == "google_workspace":
                    from src.fge_reporte.common.gw_loader import detectar_user_download
                    detectar_user_download(self.inputs_dir, None)
                elif insumo == "rrhh_personal":
                    detectar_archivo_rrhh_personal(self.inputs_dir, None)
                elif insumo == "rrhh_estructura":
                    detectar_archivo_estructura_rrhh(self.inputs_dir, None)
                elif insumo == "organigrama":
                    detectar_archivo_organigrama(self.inputs_dir, None)
            except FileNotFoundError as e:
                errores.append(str(e))
        return errores
