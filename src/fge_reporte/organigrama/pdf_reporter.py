"""Generación del reporte PDF ejecutivo del organigrama."""
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from datetime import datetime
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak

from src.fge_reporte.common import pdf_theme as theme
from src.fge_reporte.common.text import formatear_fecha_es
from src.fge_reporte.organigrama.hierarchy import etiqueta_ambito_nivel


def _grafico_embudo_niveles(resumen: dict) -> plt.Figure:
    keys = [k for k in ("UR", "UE", "UI") if k in resumen]
    labels = {"UR": "Unidad Responsable", "UE": "Unidad Ejecutora", "UI": "Unidad Informante"}
    data = [[resumen[k]["total"], resumen[k]["con_correo"], resumen[k]["con_acceso"]] for k in keys]
    df_plot = pd.DataFrame(data, index=[labels[k] for k in keys],
                           columns=["Universo", "Correo área en GW", "Cuentas activas"])
    fig, ax = plt.subplots(figsize=(6.5, 2.8))
    x = range(len(keys))
    width = 0.24
    rects1 = ax.bar([xi - width for xi in x], df_plot["Universo"], width, label="Universo", color=theme.AZUL_FGE)
    rects2 = ax.bar(x, df_plot["Correo área en GW"], width, label="Correo área en GW", color=theme.AZUL_CLARO)
    rects3 = ax.bar([xi + width for xi in x], df_plot["Cuentas activas"], width, label="Cuentas activas", color=theme.VERDE)
    max_val = float(df_plot.values.max()) if len(df_plot) else 1.0
    ax.set_ylim(0, max(max_val * 1.18, 1))
    ax.set_ylabel("Cantidad de Unidades", fontsize=8, fontweight="bold", color="#333333")
    theme.titulo_grafico(fig, "Embudo por Nivel Jerárquico", y=0.97)
    ax.set_xticks(x)
    ax.set_xticklabels([labels[k] for k in keys], fontsize=8, fontweight="bold")
    ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=3)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    sns.despine(left=True, bottom=True)
    for rect in rects1 + rects2 + rects3:
        h = rect.get_height()
        if h > 0:
            ax.annotate(f"{int(h)}", xy=(rect.get_x() + rect.get_width() / 2, h),
                        xytext=(0, 4), textcoords="offset points", ha="center", va="bottom",
                        fontsize=9, fontweight="bold", color="#333333")
    fig.subplots_adjust(bottom=0.22, top=0.82)
    return fig


def _grafico_brecha_area(cobertura: dict) -> plt.Figure:
    total = cobertura["total_unidades"]
    con = cobertura["con_correo_area"]
    solo_nom = cobertura["solo_nominal"]
    sin = cobertura["sin_correo_area"] - solo_nom
    vals = [con, solo_nom, max(sin, 0)]
    labels = ["Con correo de área", "Solo nominal", "Sin correo de área"]
    colores = [theme.AZUL_CLARO, theme.NARANJA, theme.ROJO]
    pcts = [v / total * 100 if total else 0 for v in vals]
    fig, ax = plt.subplots(figsize=(6.5, 2.6))
    y = range(len(labels))
    ax.barh(y, pcts, color=colores, height=0.65)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8, fontweight="bold")
    ax.set_xlabel("Porcentaje del organigrama (%)", fontsize=8, fontweight="bold", color="#333333", labelpad=10)
    theme.titulo_grafico(fig, "Brecha de Correo Institucional de Área", y=0.97)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    sns.despine(left=True, bottom=True)
    ax.set_xlim(0, max(pcts) * 1.3 if pcts else 100)
    for i, (v, p) in enumerate(zip(vals, pcts)):
        if p > 0:
            theme.etiqueta_segmento_barra(ax, p / 2, i, p, f"{v} ({p:.1f}%)")
    fig.subplots_adjust(top=0.84)
    return fig


def _grafico_ur_top(resumen: dict) -> plt.Figure:
    items = [(k.replace("UR::", ""), v) for k, v in resumen.items() if k.startswith("UR::")]
    items.sort(key=lambda x: x[1]["pct_correo"])
    if not items:
        fig, ax = plt.subplots(figsize=(6.5, 2.5))
        ax.text(0.5, 0.5, "Sin datos", ha="center")
        return fig
    labels = [i[0][:35] for i in items]
    pcts = [i[1]["pct_correo"] for i in items]
    fig, ax = plt.subplots(figsize=theme.figsize_con_aspect(theme.ASPECT_COBERTURA_UR))
    bars = ax.barh(labels, pcts, color=theme.AZUL_CLARO, height=0.72)
    theme.titulo_grafico(fig, "Cobertura por Unidad Responsable (menor a mayor)", y=0.98)
    ax.set_xlabel("Cobertura con correo de área (%)", fontsize=9, fontweight="bold", color="#333333", labelpad=6)
    ax.tick_params(axis="y", labelsize=9)
    for tick in ax.get_yticklabels():
        tick.set_fontweight("bold")
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    sns.despine(left=True, bottom=True)
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    for bar, (_, metrics) in zip(bars, items):
        w = bar.get_width()
        if w <= 0:
            continue
        texto = f"{metrics['con_correo']}/{metrics['total']} ({metrics['pct_correo']}%)"
        y_pos = bar.get_y() + bar.get_height() / 2
        ax.text(w / 2, y_pos, texto, va="center", ha="center",
                fontsize=9.5, fontweight="bold", color="white", clip_on=False)
    fig.subplots_adjust(left=0.38, top=0.91, bottom=0.07, right=0.97)
    return fig


def _grafico_frecuencia(resumen: dict, periodos) -> plt.Figure:
    m = resumen["General"]["desglose_temporal"]
    etiquetas = [p[0] for p in periodos]
    valores = [m.get(e, 0) for e in etiquetas]
    total = resumen["General"]["con_acceso"]
    pcts = [(v / total * 100) if total else 0 for v in valores]
    fig, ax = plt.subplots(figsize=(6.5, 2.3))
    y = range(len(etiquetas))
    colores = [theme.VERDE, theme.AZUL_CLARO, "#4472C4", theme.ORO, theme.ROJO]
    bars = ax.barh(y, pcts, color=colores[:len(etiquetas)], height=0.5)
    ax.set_yticks(y)
    ax.set_yticklabels(etiquetas, fontsize=8, fontweight="bold")
    ax.invert_yaxis()
    ax.set_xlabel("Porcentaje de cuentas activas (%)", fontsize=8, fontweight="bold", color="#333333")
    theme.titulo_grafico(fig, "Antigüedad del Último Acceso (correos de área)", y=0.97)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    sns.despine(left=True, bottom=True)
    ax.set_xlim(0, max(pcts) * 1.25 if pcts else 100)
    for bar, val, pct in zip(bars, valores, pcts):
        w = bar.get_width()
        if w > 0:
            ax.text(w + 1, bar.get_y() + bar.get_height() / 2,
                    f"{val} ({pct:.1f}%)", va="center", ha="left",
                    fontsize=8.5, fontweight="bold", color="#333333")
    fig.subplots_adjust(top=0.84)
    return fig


def generar_pdf(resumen, cobertura, periodos, ruta_salida: Path, fecha_ref: datetime, nivel_config: str = "UI") -> Path:
    doc = SimpleDocTemplate(str(ruta_salida), pagesize=letter, topMargin=72, bottomMargin=72,
                            leftMargin=54, rightMargin=54)
    s = theme.crear_estilos_pdf(getSampleStyleSheet())
    elementos = []

    header = Paragraph("<font color='white'><b>FISCALÍA GENERAL DEL ESTADO DE MICHOACÁN</b></font>",
                       ParagraphStyle("H", fontName="Helvetica-Bold", fontSize=11, alignment=TA_CENTER))
    t = Table([[header]], colWidths=[504], rowHeights=[35])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), HexColor(theme.AZUL_FGE)), ("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    elementos.extend([Spacer(1, 30), t, Spacer(1, 100)])
    elementos.append(Paragraph("DIAGNÓSTICO DE CORREOS INSTITUCIONALES<br/>POR ESTRUCTURA ORGÁNICA", s["title"]))
    elementos.append(Spacer(1, 15))
    elementos.append(Paragraph("Evaluación de cobertura, verificación y adopción<br/>de correos de área del organigrama FGE", s["subtitle"]))
    elementos.append(Spacer(1, 130))
    meta = (
        f"<b>Fecha de emisión:</b> {formatear_fecha_es(fecha_ref)}<br/>"
        f"<b>Ámbito:</b> {etiqueta_ambito_nivel(nivel_config)}"
    )
    elementos.append(Table([[Paragraph(meta, ParagraphStyle("M", fontSize=9, textColor=HexColor(theme.GRIS)))]]))
    elementos.append(PageBreak())

    m = resumen["General"]
    elementos.append(Paragraph("Resumen Ejecutivo", s["h1"]))
    elementos.append(Paragraph(
        "Este informe evalúa si las unidades del organigrama cuentan con un correo institucional propio del área "
        "(no nominal de titular o colaborador), si está verificado en Google Workspace y si registra uso real.",
        s["normal"]))
    elementos.append(Spacer(1, 10))
    elementos.extend([
        theme.tabla_kpis_resumen([
            (f"{cobertura['total_unidades']:,}", "<b>UNIVERSO</b><br/>Unidades organigrama"),
            (f"{cobertura['con_correo_area']:,}", f"<b>CORREO DE ÁREA</b><br/>Cobertura: <b>{cobertura['pct_correo_area']}%</b>"),
            (f"{m['con_acceso']:,}", f"<b>CUENTAS ACTIVAS</b><br/>Uso Real: <b>{m['pct_acceso']}%</b>"),
        ], s),
        Spacer(1, 20),
        Paragraph("Métricas de Adopción por Nivel Jerárquico", s["h2"]),
    ])

    header_cells = [
        Paragraph("Nivel", s["tabla_header"]),
        Paragraph("Universo", s["tabla_header"]),
        Paragraph("Correo<br/>área", s["tabla_header"]),
        Paragraph("Cobertura", s["tabla_header"]),
        Paragraph("Con<br/>Acceso", s["tabla_header"]),
        Paragraph("Adopción<br/>/ Correo", s["tabla_header"]),
        Paragraph("Adopción<br/>/ Universo", s["tabla_header"]),
    ]
    nivel_rows = [
        ("UR", "Unidad Responsable"), ("UE", "Unidad Ejecutora"),
        ("UI", "Unidad Informante"), ("UF", "Unidad Final"), ("General", "Total General"),
    ]
    data_rows = []
    total_idx = None
    for key, name in nivel_rows:
        if key not in resumen:
            continue
        rm = resumen[key]
        is_total = key == "General"
        if is_total:
            total_idx = len(data_rows) + 1
        data_rows.append([
            Paragraph(f"<b>{name}</b>", s["tabla_bold"]) if is_total else Paragraph(name, s["tabla"]),
            Paragraph(f"{rm['total']:,}", s["tabla_center"]),
            Paragraph(f"{rm['con_correo']:,}", s["tabla_center"]),
            Paragraph(f"{rm['pct_correo']}%", s["tabla_center"]),
            Paragraph(f"{rm['con_acceso']:,}", s["tabla_center"]),
            Paragraph(f"{rm['pct_acceso_de_correo']}%", s["tabla_center"]),
            Paragraph(f"{rm['pct_acceso']}%", s["tabla_center"]),
        ])
    elementos.append(theme.tabla_metricas_adopcion(
        header_cells, data_rows, s,
        col_widths=[118, 54, 54, 50, 54, 68, 68],
        total_row_index=total_idx,
    ))
    elementos.append(PageBreak())

    elementos.append(Paragraph("Embudo y Brecha de Correo de Área", s["h1"]))
    elementos.append(theme.fig_to_image(_grafico_embudo_niveles(resumen), aspect_ratio=0.43))
    elementos.append(Spacer(1, 10))
    elementos.append(Paragraph(
        f"El {cobertura['pct_correo_area']}% de las unidades tiene al menos un correo de área identificado. "
        f"{cobertura['solo_nominal']} unidades solo tienen correo nominal y {cobertura['sin_correo_area']} carecen de correo de área.",
        s["normal"]))
    elementos.append(theme.fig_to_image(_grafico_brecha_area(cobertura), aspect_ratio=0.38))
    elementos.append(PageBreak())

    elementos.append(Paragraph("Adopción y Uso de Correos de Área", s["h1"]))
    elementos.append(theme.fig_to_image(_grafico_frecuencia(resumen, periodos), aspect_ratio=0.38))
    elementos.append(Spacer(1, 8))
    elementos.append(theme.fig_to_image(_grafico_ur_top(resumen), aspect_ratio=theme.ASPECT_COBERTURA_UR))
    elementos.append(PageBreak())

    elementos.append(Paragraph("Conclusiones", s["h1"]))
    for t in [
        f"• <b>Cobertura de correo de área:</b> {cobertura['con_correo_area']} de {cobertura['total_unidades']} unidades ({cobertura['pct_correo_area']}%).",
        f"• <b>Correos nominales sin área:</b> {cobertura['solo_nominal']} unidades dependen de cuentas personales.",
        f"• <b>Adopción:</b> {m['con_acceso']} correos de área registran al menos un acceso ({m['pct_acceso_de_correo']}% de los provistos).",
        "• <b>Seguimiento:</b> priorizar unidades sin correo de área y activar cuentas sin acceso registrado.",
    ]:
        elementos.append(Paragraph(t, s["bullet"]))

    doc.build(elementos, canvasmaker=theme.make_numbered_canvas("Diagnóstico de Adopción de Correo – Estructura Orgánica"))
    print(f"  -> PDF guardado: {ruta_salida.name}")
    return ruta_salida
