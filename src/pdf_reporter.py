"""Generación del reporte PDF con visualizaciones."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import pandas as pd
import io
from pathlib import Path
from datetime import datetime

from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch, cm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle,
    PageBreak, KeepTogether,
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT

# Colores institucionales
AZUL_FGE = "#1F4E79"
AZUL_CLARO = "#2E75B6"
VERDE = "#548235"
NARANJA = "#ED7D31"
ROJO = "#C00000"
GRIS = "#808080"
PALETA = [AZUL_FGE, AZUL_CLARO, VERDE, NARANJA, ROJO, GRIS, "#FFC000", "#4472C4"]

sns.set_theme(style="whitegrid")
plt.rcParams.update({"figure.dpi": 150, "savefig.bbox": "tight"})


def _fig_a_imagen(fig, ancho=6*inch) -> Image:
    """Convierte figura matplotlib a Image de reportlab."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=150)
    plt.close(fig)
    buf.seek(0)
    img = Image(buf, width=ancho, height=ancho * 0.6)
    return img


def _grafico_embudo(metricas: dict, titulo: str, periodos) -> plt.Figure:
    """Crea gráfico de embudo horizontal."""
    etiquetas = ["Total Triada", "Con correo", "Con acceso"]
    valores = [metricas["total"], metricas["con_correo"], metricas["con_acceso"]]

    # Agregar desglose temporal
    for etq, _ in periodos:
        v = metricas["desglose_temporal"].get(etq, 0)
        etiquetas.append(f"  └ {etq}")
        valores.append(v)

    fig, ax = plt.subplots(figsize=(8, max(4, len(etiquetas) * 0.45)))
    colores = [AZUL_FGE, AZUL_CLARO, VERDE] + [NARANJA] * len(periodos)

    bars = ax.barh(range(len(valores)), valores, color=colores[:len(valores)])
    ax.set_yticks(range(len(valores)))
    ax.set_yticklabels(etiquetas, fontsize=9)
    ax.invert_yaxis()
    ax.set_xlabel("Número de empleados")
    ax.set_title(titulo, fontsize=12, fontweight="bold", color=AZUL_FGE)

    for bar, val in zip(bars, valores):
        ax.text(bar.get_width() + max(valores) * 0.01, bar.get_y() + bar.get_height()/2,
                str(val), va="center", fontsize=9, fontweight="bold")

    ax.xaxis.set_major_locator(mticker.MaxNLocator(integer=True))
    plt.tight_layout()
    return fig


def _grafico_comparativo(resumen: dict, periodos) -> plt.Figure:
    """Gráfico de barras comparativo entre tipos de triada."""
    tipos = [k for k in resumen if k != "General"]
    niveles = ["Total", "Con correo", "Con acceso"]

    datos = {}
    for t in tipos:
        m = resumen[t]
        datos[t] = [m["total"], m["con_correo"], m["con_acceso"]]

    fig, ax = plt.subplots(figsize=(8, 5))
    x = range(len(niveles))
    ancho = 0.8 / len(tipos)
    for i, tipo in enumerate(tipos):
        offset = (i - len(tipos)/2 + 0.5) * ancho
        bars = ax.bar([xi + offset for xi in x], datos[tipo], ancho,
                      label=tipo, color=PALETA[i % len(PALETA)])
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2, h + 0.5, str(int(h)),
                    ha="center", va="bottom", fontsize=8, fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels(niveles)
    ax.set_ylabel("Empleados")
    ax.set_title("Comparativo por Tipo – Embudo de Adopción", fontsize=12,
                 fontweight="bold", color=AZUL_FGE)
    ax.legend()
    ax.yaxis.set_major_locator(mticker.MaxNLocator(integer=True))
    plt.tight_layout()
    return fig


def _grafico_temporal(resumen: dict, periodos) -> plt.Figure:
    """Gráfico de distribución temporal de accesos."""
    m = resumen["General"]["desglose_temporal"]
    etiquetas = [p[0] for p in periodos]
    valores = [m.get(e, 0) for e in etiquetas]

    # Filtrar los que tienen valor > 0 para el pie
    datos = [(e, v) for e, v in zip(etiquetas, valores) if v > 0]
    if not datos:
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.text(0.5, 0.5, "Sin datos de acceso", ha="center", va="center", fontsize=14)
        ax.set_axis_off()
        return fig

    etqs, vals = zip(*datos)
    colores_pie = [VERDE, AZUL_CLARO, AZUL_FGE, NARANJA, ROJO][:len(vals)]

    fig, ax = plt.subplots(figsize=(7, 5))
    wedges, texts, autotexts = ax.pie(
        vals, labels=etqs, autopct="%1.1f%%", colors=colores_pie,
        startangle=90, textprops={"fontsize": 9},
    )
    ax.set_title("Distribución Temporal de Accesos", fontsize=12,
                 fontweight="bold", color=AZUL_FGE)
    plt.tight_layout()
    return fig


def generar_pdf(
    df: pd.DataFrame,
    resumen: dict,
    periodos: list[tuple],
    ruta_salida: Path,
    fecha_ref: datetime,
) -> Path:
    """Genera el reporte PDF completo con visualizaciones."""
    doc = SimpleDocTemplate(
        str(ruta_salida), pagesize=letter,
        topMargin=1*cm, bottomMargin=1*cm,
        leftMargin=2*cm, rightMargin=2*cm,
    )
    estilos = getSampleStyleSheet()
    estilos.add(ParagraphStyle(
        "TituloFGE", parent=estilos["Title"],
        fontSize=20, textColor=HexColor(AZUL_FGE), spaceAfter=6,
    ))
    estilos.add(ParagraphStyle(
        "SubtituloFGE", parent=estilos["Heading2"],
        fontSize=14, textColor=HexColor(AZUL_CLARO), spaceAfter=12,
    ))
    estilos.add(ParagraphStyle(
        "Normal_FGE", parent=estilos["Normal"],
        fontSize=10, spaceAfter=6,
    ))

    elementos = []

    # ---- Portada ----
    elementos.append(Spacer(1, 3*cm))
    elementos.append(Paragraph(
        "FISCALÍA GENERAL DEL ESTADO DE MICHOACÁN", estilos["TituloFGE"]
    ))
    elementos.append(Spacer(1, 0.5*cm))
    elementos.append(Paragraph(
        "Reporte de Adopción de Correos Institucionales", estilos["SubtituloFGE"]
    ))
    elementos.append(Paragraph(
        "Análisis de La Triada: PDI, Peritos y Ministerio Público", estilos["SubtituloFGE"]
    ))
    elementos.append(Spacer(1, 2*cm))
    elementos.append(Paragraph(
        f"Fecha de generación: {fecha_ref.strftime('%d de %B de %Y, %H:%M')}",
        estilos["Normal_FGE"],
    ))
    elementos.append(PageBreak())

    # ---- Resumen Ejecutivo ----
    elementos.append(Paragraph("Resumen Ejecutivo", estilos["TituloFGE"]))
    elementos.append(Spacer(1, 0.3*cm))

    # Tabla resumen
    tabla_data = [
        ["Grupo", "Total", "Con correo", "% Correo", "Con acceso", "% Acceso"],
    ]
    for grupo, m in resumen.items():
        tabla_data.append([
            grupo, str(m["total"]), str(m["con_correo"]),
            f"{m['pct_correo']}%", str(m["con_acceso"]), f"{m['pct_acceso']}%",
        ])

    t = Table(tabla_data, colWidths=[2.5*cm, 1.8*cm, 2.2*cm, 2*cm, 2.2*cm, 2*cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HexColor(AZUL_FGE)),
        ("TEXTCOLOR", (0, 0), (-1, 0), HexColor("#FFFFFF")),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#CCCCCC")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#F2F2F2"), HexColor("#FFFFFF")]),
    ]))
    elementos.append(t)
    elementos.append(Spacer(1, 1*cm))

    # ---- Embudo General ----
    elementos.append(Paragraph("Embudo General de Adopción", estilos["SubtituloFGE"]))
    fig = _grafico_embudo(resumen["General"], "Embudo General – La Triada", periodos)
    elementos.append(_fig_a_imagen(fig))
    elementos.append(PageBreak())

    # ---- Embudos por tipo ----
    for tipo in [k for k in resumen if k != "General"]:
        elementos.append(Paragraph(f"Embudo: {tipo}", estilos["SubtituloFGE"]))
        fig = _grafico_embudo(resumen[tipo], f"Embudo – {tipo}", periodos)
        elementos.append(_fig_a_imagen(fig))
        elementos.append(Spacer(1, 0.5*cm))

    elementos.append(PageBreak())

    # ---- Comparativo ----
    elementos.append(Paragraph("Comparativo por Tipo", estilos["SubtituloFGE"]))
    fig = _grafico_comparativo(resumen, periodos)
    elementos.append(_fig_a_imagen(fig))
    elementos.append(Spacer(1, 0.5*cm))

    # ---- Distribución temporal ----
    elementos.append(Paragraph("Distribución Temporal de Accesos", estilos["SubtituloFGE"]))
    fig = _grafico_temporal(resumen, periodos)
    elementos.append(_fig_a_imagen(fig))
    elementos.append(PageBreak())

    # ---- Tabla de Alertas ----
    elementos.append(Paragraph("Alertas: Empleados Sin Correo o Sin Acceso", estilos["SubtituloFGE"]))

    df_alerta = df[~df["tiene_correo"] | ~df["ha_accedido"]].head(30)
    if not df_alerta.empty:
        alert_data = [["Nombre", "Tipo", "Correo", "Estado"]]
        for _, r in df_alerta.iterrows():
            estado = "Sin correo" if not r["tiene_correo"] else "Nunca accedió"
            alert_data.append([
                str(r["Nombre"])[:35],
                str(r["tipo_triada"]),
                str(r["email"] if pd.notna(r.get("email")) else "—"),
                estado,
            ])
        at = Table(alert_data, colWidths=[6*cm, 2.5*cm, 5*cm, 3*cm])
        at.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), HexColor(ROJO)),
            ("TEXTCOLOR", (0, 0), (-1, 0), HexColor("#FFFFFF")),
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#CCCCCC")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#FFF2F2"), HexColor("#FFFFFF")]),
        ]))
        elementos.append(at)
    else:
        elementos.append(Paragraph("¡Todos los empleados tienen correo y han accedido!", estilos["Normal_FGE"]))

    doc.build(elementos)
    print(f"  → PDF guardado: {ruta_salida.name}")
    return ruta_salida
