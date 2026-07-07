# Documentación técnica

| Documento | Descripción |
|-----------|-------------|
| [reporte-triada.md](reporte-triada.md) | Reporte triada investigadora |
| [reporte-organigrama.md](reporte-organigrama.md) | Reporte correos por estructura orgánica |
| [reporte-estructura.md](reporte-estructura.md) | Correos de área por ESTRUCTURA RRHH |
| [reporte-politicas.md](reporte-politicas.md) | Infractores de políticas de correo |
| [consolidado-organigrama.md](consolidado-organigrama.md) | Generación consolidado v4 |
| [clasificacion-correos.md](clasificacion-correos.md) | Reglas área vs nominal |
| [estructura-proyecto.md](estructura-proyecto.md) | Árbol de directorios |
| [catalogo-insumos.md](catalogo-insumos.md) | Fichas de insumos externos |
| [mapa-salidas.md](mapa-salidas.md) | Inventario de entregables |
| [convenciones-repo.md](convenciones-repo.md) | Nombres de scripts y carpetas |
| [runbook-mensual.md](runbook-mensual.md) | Ciclo mensual de reportes |

## Comandos

```bash
python src/generar_consolidado_organigrama.py
python src/reporte_triada.py
python src/reporte_organigrama.py
python src/reporte_estructura.py
python src/reporte_politicas.py
python src/generar_carga_masiva_gw.py
python src/generar_correccion_masiva_gw.py
python src/limpiar_outputs.py
```

## Insumos

Ver [catalogo-insumos.md](catalogo-insumos.md) e [inputs/README.md](../inputs/README.md).

## Entry points

`fiscalia-reporte-triada`, `fiscalia-reporte-organigrama`, `fiscalia-reporte-estructura`, `fiscalia-reporte-politicas`, `fiscalia-generar-consolidado-organigrama`, `fiscalia-generar-carga-masiva-gw`, `fiscalia-generar-correccion-masiva-gw`, `fiscalia-limpiar-outputs`.
