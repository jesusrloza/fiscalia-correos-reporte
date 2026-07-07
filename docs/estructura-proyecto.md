# Estructura del proyecto

```
fiscalia-correos-reporte/
├── config.py
├── config/
│   ├── puestos_estructura.json
│   └── politicas_correo.json
├── inputs/
│   ├── README.md
│   ├── google_workspace/
│   ├── rrhh/
│   └── organigrama/
├── outputs/
│   ├── intermedios/organigrama/
│   ├── triada/
│   ├── organigrama/
│   ├── estructura/
│   └── politicas/
├── docs/
└── src/
    ├── reporte_triada.py
    ├── reporte_organigrama.py
    ├── reporte_estructura.py
    ├── reporte_politicas.py
    ├── reporte_errores_estructura.py
    ├── generar_consolidado_organigrama.py
    ├── generar_carga_masiva_gw.py
    ├── generar_correccion_masiva_gw.py
    ├── limpiar_outputs.py
    └── fge_reporte/
        ├── common/          # gw_loader, funnel, excel_theme
        ├── triada/
        ├── organigrama/
        ├── estructura/
        └── politicas/
├── tests/
│   └── fixtures/
│       ├── generar_datos_ejemplo.py
│       └── sample_inputs/   # generado localmente (no versionado)
```

## Scripts ejecutables

| Script | Entry point |
|--------|-------------|
| `reporte_triada.py` | `fiscalia-reporte-triada` |
| `reporte_organigrama.py` | `fiscalia-reporte-organigrama` |
| `reporte_estructura.py` | `fiscalia-reporte-estructura` |
| `reporte_politicas.py` | `fiscalia-reporte-politicas` |
| `generar_consolidado_organigrama.py` | `fiscalia-generar-consolidado-organigrama` |
| `generar_carga_masiva_gw.py` | `fiscalia-generar-carga-masiva-gw` |
| `generar_correccion_masiva_gw.py` | `fiscalia-generar-correccion-masiva-gw` |
| `limpiar_outputs.py` | `fiscalia-limpiar-outputs` |
| `reporte_errores_estructura.py` | `fiscalia-reporte-errores-estructura` |
