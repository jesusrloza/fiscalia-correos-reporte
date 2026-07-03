# Documentación técnica

Índice de la documentación del sistema de reporteo de correos institucionales de la FGE.

| Documento | Descripción |
|-----------|-------------|
| [reporte-triada.md](reporte-triada.md) | Reporte de adopción en la triada investigadora (AMP, PDI, SP) |
| [reporte-organigrama.md](reporte-organigrama.md) | Reporte de correos por estructura orgánica |
| [consolidado-organigrama.md](consolidado-organigrama.md) | Generación del consolidado v4 |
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
python src/generar_consolidado_organigrama.py
python src/clean_output.py

# Modos parciales (organigrama)
python src/report_organigrama.py --solo-carga
python src/report_organigrama.py --solo-clasificacion
python src/report_organigrama.py --sin-pdf
python src/report_organigrama.py --nivel UF
```

## Insumos requeridos

### Raw (`inputs/`)

- **Triada:** `UsuariosActivos RH.xlsx` + User Download
- **Generación consolidado:** Excel de estructura FGE + User Download

### Generados (`inputs/generated/`)

- **Organigrama:** `FGE_Correos_Organigrama_Consolidado_v4.xlsx` + User Download
