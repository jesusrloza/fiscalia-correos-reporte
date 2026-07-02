# Documentación técnica

Índice de la documentación del sistema de reporteo de correos institucionales de la FGE.

| Documento | Descripción |
|-----------|-------------|
| [reporte-triada.md](reporte-triada.md) | Reporte de adopción en la triada investigadora (AMP, PDI, SP) |
| [reporte-organigrama.md](reporte-organigrama.md) | Reporte de correos por estructura orgánica |
| [clasificacion-correos.md](clasificacion-correos.md) | Reglas para distinguir correos de área vs. nominales |
| [estructura-proyecto.md](estructura-proyecto.md) | Árbol de directorios y convenciones del código |

## Comandos rápidos

```bash
# Activar entorno
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -e .

# Reportes
python src/report_triada.py
python src/report_organigrama.py
python src/clean_output.py

# Modos parciales (organigrama)
python src/report_organigrama.py --solo-carga
python src/report_organigrama.py --solo-clasificacion
python src/report_organigrama.py --sin-pdf
```

## Insumos requeridos

Colocar en `inputs/`:

- **Triada:** `rrhh.xlsx` + User Download (CSV o Excel)
- **Organigrama:** `FGE_Correos_Consolidado_v3.xlsx` (o similar) + User Download

Los nombres exactos pueden configurarse en `config.py`.
