"""Generación del reporte PDF ejecutivo de la triada."""
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from datetime import datetime
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak

from src.fge_reporte.common import pdf_theme as theme
from src.fge_reporte.common.text import formatear_fecha_es


def _grafico_embudo_grupos(resumen: dict) -> plt.Figure:
    roles = ["MP", "PDI", "Perito"]
    roles_labels = ["Ministerio Público", "Policía de Investigación", "Servicios Periciales"]
    data = [[resumen[r]["total"], resumen[r]["con_correo"], resumen[r]["con_acceso"]] for r in roles]
    df_plot = pd.DataFrame(data, index=roles_labels, columns=["Universo RH", "Correos Creados", "Cuentas Activas"])
    fig, ax = plt.subplots(figsize=(6.5, 2.8))
    x = range(len(roles_labels))
    width = 0.24
    rects1 = ax.bar([xi - width for xi in x], df_plot["Universo RH"], width, label="Universo RH", color=theme.AZUL_FGE)
    rects2 = ax.bar(x, df_plot["Correos Creados"], width, label="Correos Creados", color=theme.AZUL_CLARO)
    rects3 = ax.bar([xi + width for xi in x], df_plot["Cuentas Activas"], width, label="Cuentas Activas", color=theme.VERDE)
    ax.set_ylabel("Cantidad de Personal", fontsize=8, fontweight="bold", color="#333333")
    ax.set_title("Embudo de Adopción de Correo por Puesto", fontsize=10, fontweight="bold", color=theme.AZUL_FGE, pad=12)
    ax.set_xticks(x)
    ax.set_xticklabels(roles_labels, fontsize=8, fontweight="bold")
    ax.legend(frameon=True, facecolor="white", edgecolor="none", fontsize=7.5, loc="upper right")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    sns.despine(left=True, bottom=True)
    for rect in rects1 + rects2 + rects3:
        h = rect.get_height()
        if h > 0:
            ax.annotate(f"{int(h)}", xy=(rect.get_x() + rect.get_width() / 2, h),
                        xytext=(0, 2), textcoords="offset points", ha="center", va="bottom",
                        fontsize=7.5, fontweight="bold")
    plt.tight_layout()
    return fig


def _grafico_brecha_creacion(resumen: dict) -> plt.Figure:
    roles = ["MP", "PDI", "Perito"]
    roles_labels = ["Ministerio Público", "Policía de Investigación", "Servicios Periciales"]
    creados_pct, faltantes_pct, creados_val, faltantes_val = [], [], [], []
    for r in roles:
        m = resumen[r]
        creados_pct.append(m["pct_correo"])
        faltantes_pct.append(100.0 - m["pct_correo"])
        creados_val.append(m["con_correo"])
        faltantes_val.append(m["total"] - m["con_correo"])
    fig, ax = plt.subplots(figsize=(6.5, 2.6))
    y = range(len(roles_labels))
    bars1 = ax.barh(y, creados_pct, height=0.45, label="Creado", color=theme.AZUL_CLARO)
    bars2 = ax.barh(y, faltantes_pct, left=creados_pct, height=0.45, label="Pendiente de crear", color=theme.ROJO)
    ax.set_yticks(y)
    ax.set_yticklabels(roles_labels, fontsize=8, fontweight="bold")
    ax.set_xlabel("Porcentaje (%)", fontsize=8, fontweight="bold", color="#333333", labelpad=10)
    ax.set_title("Brecha de Creación de Correos", fontsize=10, fontweight="bold", color=theme.AZUL_FGE, pad=12)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    sns.despine(left=True, bottom=True)
    ax.set_xlim(0, 108)
    for i, (bar1, bar2) in enumerate(zip(bars1, bars2)):
        w1, w2 = bar1.get_width(), bar2.get_width()
        y_pos = bar1.get_y() + bar1.get_height() / 2
        if w1 > 0:
            theme.etiqueta_segmento_barra(ax, w1 / 2, y_pos, w1, f"{creados_val[i]} ({w1:.1f}%)")
        if w2 > 0:
            theme.etiqueta_segmento_barra(ax, w1 + w2 / 2, y_pos, w2, f"{faltantes_val[i]} ({w2:.1f}%)")
    theme.aplicar_leyenda_inferior(fig, ax)
    return fig


def _grafico_adopcion_uso(resumen: dict) -> plt.Figure:
    roles = ["MP", "PDI", "Perito"]
    roles_labels = ["Ministerio Público", "Policía de Investigación", "Servicios Periciales"]
    activos_pct, nunca_pct, activos_val, nunca_val = [], [], [], []
    for r in roles:
        m = resumen[r]
        con_correo = m["con_correo"]
        act_pct = (m["con_acceso"] / con_correo * 100.0) if con_correo else 0.0
        activos_pct.append(act_pct)
        nunca_pct.append(100.0 - act_pct)
        activos_val.append(m["con_acceso"])
        nunca_val.append(con_correo - m["con_acceso"])
    fig, ax = plt.subplots(figsize=(6.5, 2.6))
    y = range(len(roles_labels))
    bars1 = ax.barh(y, activos_pct, height=0.45, label="Con acceso registrado", color=theme.VERDE)
    bars2 = ax.barh(y, nunca_pct, left=activos_pct, height=0.45, label="Sin acceso registrado", color=theme.NARANJA)
    ax.set_yticks(y)
    ax.set_yticklabels(roles_labels, fontsize=8, fontweight="bold")
    ax.set_xlabel("Porcentaje (%) del total de correos creados", fontsize=8, fontweight="bold", color="#333333", labelpad=10)
    ax.set_title("Nivel de Adopción de las Cuentas Creadas", fontsize=10, fontweight="bold", color=theme.AZUL_FGE, pad=12)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    sns.despine(left=True, bottom=True)
    ax.set_xlim(0, 108)
    for i, (bar1, bar2) in enumerate(zip(bars1, bars2)):
        w1, w2 = bar1.get_width(), bar2.get_width()
        y_pos = bar1.get_y() + bar1.get_height() / 2
        if w1 > 0:
            theme.etiqueta_segmento_barra(ax, w1 / 2, y_pos, w1, f"{activos_val[i]} ({w1:.1f}%)")
        if w2 > 0:
            theme.etiqueta_segmento_barra(ax, w1 + w2 / 2, y_pos, w2, f"{nunca_val[i]} ({w2:.1f}%)")
    theme.aplicar_leyenda_inferior(fig, ax, bottom=0.32)
    return fig


def _grafico_frecuencia_acceso(resumen: dict, periodos) -> plt.Figure:
    m = resumen["General"]["desglose_temporal"]
    etiquetas = [p[0] for p in periodos]
    valores = [m.get(e, 0) for e in etiquetas]
    total_acceso = resumen["General"]["con_acceso"]
    pcts = [(v / total_acceso * 100.0) if total_acceso else 0.0 for v in valores]
    fig, ax = plt.subplots(figsize=(6.5, 2.3))
    y = range(len(etiquetas))
    colores = [theme.VERDE, theme.AZUL_CLARO, "#4472C4", theme.ORO, theme.ROJO]
    bars = ax.barh(y, pcts, color=colores[:len(etiquetas)], height=0.5)
    ax.set_yticks(y)
    ax.set_yticklabels(etiquetas, fontsize=8, fontweight="bold")
    ax.invert_yaxis()
    ax.set_xlabel("Porcentaje de cuentas activas (%)", fontsize=8, fontweight="bold", color="#333333")
    ax.set_title("Antigüedad del Último Acceso", fontsize=10, fontweight="bold", color=theme.AZUL_FGE, pad=12)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    sns.despine(left=True, bottom=True)
    ax.set_xlim(0, max(pcts) * 1.25 if pcts else 100)
    for bar, val, pct in zip(bars, valores, pcts):
        w = bar.get_width()
        if w > 0:
            ax.text(w + 1, bar.get_y() + bar.get_height() / 2, f"{val} ({pct:.1f}%)",
                    va="center", ha="left", fontsize=8.5, fontweight="bold", color="#333333")
    plt.tight_layout()
    return fig


def generar_pdf(df, resumen, periodos, ruta_salida: Path, fecha_ref: datetime) -> Path:
    doc = SimpleDocTemplate(str(ruta_salida), pagesize=letter, topMargin=72, bottomMargin=72,
                            leftMargin=54, rightMargin=54)
    s = theme.crear_estilos_pdf(getSampleStyleSheet())
    elementos = []

    header_para = Paragraph(
        "<font color='white'><b>FISCALÍA GENERAL DEL ESTADO DE MICHOACÁN</b></font>",
        ParagraphStyle("CoverHeader", fontName="Helvetica-Bold", fontSize=11, alignment=TA_CENTER),
    )
    t_header = Table([[header_para]], colWidths=[504], rowHeights=[35])
    t_header.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), HexColor(theme.AZUL_FGE)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ]))
    elementos.extend([Spacer(1, 30), t_header, Spacer(1, 100)])
    elementos.append(Paragraph("DIAGNÓSTICO DE ADOPCIÓN<br/>Y USO DE CORREO INSTITUCIONAL", s["title"]))
    elementos.append(Spacer(1, 10))
    t_divider = Table([[""]], colWidths=[120], rowHeights=[3])
    t_divider.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), HexColor(theme.ORO)), ("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    elementos.extend([t_divider, Spacer(1, 15)])
    elementos.append(Paragraph("Evaluación de Avance y Adopción en la Triada Investigadora<br/>(AMP, PDI, SP)", s["subtitle"]))
    elementos.append(Spacer(1, 130))
    meta = f"""<b>Elaborado por:</b> Dirección de Tecnologías de Seguridad<br/>
    <b>Fecha de emisión:</b> {formatear_fecha_es(fecha_ref)}<br/>
    <b>Ámbito:</b> Personal operativo activo de la Triada Investigadora"""
    t_meta = Table([[Paragraph(meta, ParagraphStyle("MetaText", fontName="Helvetica", fontSize=9, leading=14, textColor=HexColor(theme.GRIS)))]], colWidths=[400])
    t_meta.setStyle(TableStyle([("LINELEFT", (0, 0), (0, -1), 2, HexColor(theme.AZUL_FGE)), ("LEFTPADDING", (0, 0), (-1, -1), 12)]))
    elementos.extend([t_meta, PageBreak()])

    elementos.append(Paragraph("Resumen Ejecutivo", s["h1"]))
    elementos.append(Paragraph(
        "El presente informe describe el estado actual de cobertura y adopción del correo institucional en la triada "
        "investigadora de la Fiscalía General del Estado de Michoacán (FGE).", s["normal"]))
    elementos.append(Spacer(1, 10))

    m_gen = resumen["General"]
    t_kpis = Table([[
        [Paragraph(f"<b>{m_gen['total']:,}</b>", s["kpi_num"]), Paragraph("<b>UNIVERSO TRIADA</b><br/>Personal activo en RH", s["kpi_label"])],
        [Paragraph(f"<b>{m_gen['con_correo']:,}</b>", s["kpi_num"]), Paragraph(f"<b>CORREOS CREADOS</b><br/>Cobertura: <b>{m_gen['pct_correo']}%</b>", s["kpi_label"])],
        [Paragraph(f"<b>{m_gen['con_acceso']:,}</b>", s["kpi_num"]), Paragraph(f"<b>CUENTAS ACTIVAS</b><br/>Uso Real: <b>{m_gen['pct_acceso']}%</b>", s["kpi_label"])],
    ]], colWidths=[160, 160, 160], rowHeights=[55])
    t_kpis.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), HexColor(theme.GRIS_TENUE)),
        ("BOX", (0, 0), (0, 0), 1, HexColor(theme.AZUL_CLARO)),
        ("BOX", (1, 0), (1, 0), 1, HexColor(theme.AZUL_CLARO)),
        ("BOX", (2, 0), (2, 0), 1, HexColor(theme.AZUL_CLARO)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ]))
    elementos.extend([t_kpis, Spacer(1, 20), Paragraph("Métricas de Adopción por Grupo Operativo", s["h2"])])

    summary_data = [[
        Paragraph("Puesto de<br/>la Triada", s["tabla_header"]),
        Paragraph("Universo<br/>RH", s["tabla_header"]),
        Paragraph("Con<br/>Correo", s["tabla_header"]),
        Paragraph("Cobertura", s["tabla_header"]),
        Paragraph("Con<br/>Acceso", s["tabla_header"]),
        Paragraph("Adopción<br/>/ Correo", s["tabla_header"]),
        Paragraph("Adopción<br/>/ Universo", s["tabla_header"]),
    ]]
    for key, name in [("MP", "Ministerio Público"), ("PDI", "Policía de Investigación"), ("Perito", "Servicios Periciales"), ("General", "Total General")]:
        m = resumen[key]
        is_total = key == "General"
        summary_data.append([
            Paragraph(f"<b>{name}</b>", s["tabla_bold"]) if is_total else Paragraph(name, s["tabla"]),
            Paragraph(f"{m['total']:,}", s["tabla_center"]),
            Paragraph(f"{m['con_correo']:,}", s["tabla_center"]),
            Paragraph(f"{m['pct_correo']}%", s["tabla_center"]),
            Paragraph(f"{m['con_acceso']:,}", s["tabla_center"]),
            Paragraph(f"{m['pct_acceso_de_correo']}%", s["tabla_center"]),
            Paragraph(f"{m['pct_acceso']}%", s["tabla_center"]),
        ])
    t_summary = Table(summary_data, colWidths=[118, 54, 54, 50, 54, 68, 68], rowHeights=[30, None, None, None, None])
    t_summary.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HexColor(theme.AZUL_FGE)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#CCCCCC")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [HexColor(theme.GRIS_TENUE), HexColor("#FFFFFF")]),
        ("BACKGROUND", (0, -1), (-1, -1), HexColor(theme.GRIS_TENUE)),
        ("LINEABOVE", (0, -1), (-1, -1), 1, HexColor(theme.AZUL_FGE)),
    ]))
    elementos.extend([t_summary, PageBreak()])

    m_sp, m_pdi, m_mp = resumen["Perito"], resumen["PDI"], resumen["MP"]
    sp_sin, sp_pct_sin = m_sp["total"] - m_sp["con_correo"], round(100.0 - m_sp["pct_correo"], 1)
    pdi_sin, pdi_pct_sin = m_pdi["total"] - m_pdi["con_correo"], round(100.0 - m_pdi["pct_correo"], 1)
    pdi_sin_acceso = m_pdi["con_correo"] - m_pdi["con_acceso"]
    pdi_pct_sin_acceso = round((pdi_sin_acceso / m_pdi["con_correo"] * 100) if m_pdi["con_correo"] else 0, 1)
    total_activos = m_gen["con_acceso"]
    desglose = m_gen["desglose_temporal"]
    ultimo_mes = desglose.get("Último mes", 0)
    pct_ultimo_mes = round((ultimo_mes / total_activos * 100) if total_activos else 0, 1)

    elementos.append(Paragraph("Embudo de Adopción y Brecha de Creación", s["h1"]))
    elementos.append(theme.fig_to_image(_grafico_embudo_grupos(resumen), aspect_ratio=0.43))
    elementos.append(Spacer(1, 10))
    elementos.append(Paragraph(
        f"La brecha de creación más crítica está en <b>Servicios Periciales</b> ({sp_pct_sin}%, {sp_sin:,} personas) "
        f"y <b>Policía de Investigación</b> ({pdi_pct_sin}%, {pdi_sin:,} personas).", s["normal"]))
    elementos.append(theme.fig_to_image(_grafico_brecha_creacion(resumen), aspect_ratio=0.42))
    elementos.append(PageBreak())

    elementos.append(Paragraph("Diagnóstico de Adopción y Frecuencia de Uso", s["h1"]))
    elementos.append(Paragraph(
        f"En <b>Policía de Investigación</b>, el {pdi_pct_sin_acceso}% de las cuentas creadas ({pdi_sin_acceso:,}) "
        f"nunca ha iniciado sesión.", s["normal"]))
    elementos.append(theme.fig_to_image(_grafico_adopcion_uso(resumen), aspect_ratio=0.42))
    elementos.append(Spacer(1, 10))
    elementos.append(Paragraph(
        f"De las {total_activos:,} cuentas activas, el {pct_ultimo_mes}% accedió en el último mes.", s["normal"]))
    elementos.append(theme.fig_to_image(_grafico_frecuencia_acceso(resumen, periodos), aspect_ratio=0.38))
    elementos.append(PageBreak())

    elementos.append(Paragraph("Conclusiones y Acciones Recomendadas", s["h1"]))
    for texto in [
        f"• <b>Priorizar creación en Servicios Periciales:</b> brecha del {sp_pct_sin}% ({sp_sin:,} personas).",
        f"• <b>Activación en Policía de Investigación:</b> {pdi_sin_acceso:,} cuentas sin acceso registrado.",
        f"• <b>Consolidación en Ministerio Público:</b> {m_mp['pct_correo']}% cobertura y {m_mp['pct_acceso_de_correo']}% adopción.",
        "• <b>Seguimiento periódico:</b> reportes mensuales automáticos por grupo operativo.",
    ]:
        elementos.append(Paragraph(texto, s["bullet"]))

    doc.build(elementos, canvasmaker=theme.make_numbered_canvas("Diagnóstico de Adopción de Correo – La Triada"))
    print(f"  -> PDF guardado: {ruta_salida.name}")
    return ruta_salida
