"""Generación del reporte PDF ejecutivo con visualizaciones avanzadas."""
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
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.pdfgen import canvas

# ── Colores institucionales ────────────────────────────
AZUL_FGE = "#1F4E79"       # Azul Marino Principal
AZUL_CLARO = "#2E75B6"     # Azul Medio
VERDE = "#548235"          # Verde Muted (Activo)
NARANJA = "#ED7D31"        # Naranja Muted (Sin Acceso)
ROJO = "#C00000"           # Rojo Muted (Sin Correo / Alertas)
GRIS = "#5F5F5F"           # Gris para texto secundario
GRIS_TENUE = "#F9FBFD"     # Fondo zebra
ORO = "#D4AF37"            # Dorado para divisor de portada

# Configuración de Seaborn y Matplotlib
sns.set_theme(style="whitegrid")
plt.rcParams.update({
    "font.sans-serif": "DejaVu Sans",
    "font.family": "sans-serif",
    "figure.dpi": 200,
    "savefig.bbox": "tight"
})


# ── Canvas de dos pasos para numeración dinámica ────────
class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        # Omitir cabecera y pie de página en la portada (página 1)
        if self._pageNumber == 1:
            return
            
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(HexColor(GRIS))
        
        # ── Cabecera ──
        self.setStrokeColor(HexColor("#E2E2E2"))
        self.setLineWidth(0.5)
        self.line(54, 735, 558, 735) # Línea horizontal superior
        
        self.drawString(54, 742, "FISCALÍA GENERAL DEL ESTADO DE MICHOACÁN")
        self.drawRightString(558, 742, "Diagnóstico de Adopción de Correo – La Triada")
        
        # ── Pie de Página ──
        self.line(54, 55, 558, 55) # Línea horizontal inferior
        self.drawString(54, 42, f"Generado: {datetime.now().strftime('%d/%m/%Y')}")
        self.drawRightString(558, 42, f"Página {self._pageNumber} de {page_count}")
        self.restoreState()


# ── Funciones de Gráficos ─────────────────────────────

def _fig_to_image(fig, width_points=468, aspect_ratio=0.45) -> Image:
    """Convierte una figura Matplotlib en un objeto Image de ReportLab."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=200)
    plt.close(fig)
    buf.seek(0)
    return Image(buf, width=width_points, height=width_points * aspect_ratio)


def _grafico_embudo_grupos(resumen: dict) -> plt.Figure:
    """Grouped bar chart: Universo vs Con Correo vs Con Acceso por grupo."""
    roles = ["MP", "PDI", "Perito"]
    roles_labels = ["Agentes MP (AMP)", "Policías Inv (PDI)", "Serv Periciales (SP)"]
    stages = ["Universo RH", "Correos Creados", "Cuentas Activas"]
    
    data = []
    for r in roles:
        m = resumen[r]
        data.append([m["total"], m["con_correo"], m["con_acceso"]])
        
    df_plot = pd.DataFrame(data, index=roles_labels, columns=stages)
    
    fig, ax = plt.subplots(figsize=(6.5, 2.8))
    x = range(len(roles_labels))
    width = 0.24
    
    rects1 = ax.bar([xi - width for xi in x], df_plot["Universo RH"], width, label="Universo RH", color=AZUL_FGE)
    rects2 = ax.bar(x, df_plot["Correos Creados"], width, label="Correos Creados", color=AZUL_CLARO)
    rects3 = ax.bar([xi + width for xi in x], df_plot["Cuentas Activas"], width, label="Cuentas Activas", color=VERDE)
    
    ax.set_ylabel("Cantidad de Personal", fontsize=8, fontweight="bold", color="#333333")
    ax.set_title("Embudo de Adopción de Correo por Puesto", fontsize=10, fontweight="bold", color=AZUL_FGE, pad=12)
    ax.set_xticks(x)
    ax.set_xticklabels(roles_labels, fontsize=8, fontweight="bold")
    ax.legend(frameon=True, facecolor="white", edgecolor="none", fontsize=7.5, loc="upper right")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    sns.despine(left=True, bottom=True)
    
    # Agregar etiquetas en los rectángulos
    for rect in rects1 + rects2 + rects3:
        h = rect.get_height()
        if h > 0:
            ax.annotate(f"{int(h)}",
                        xy=(rect.get_x() + rect.get_width() / 2, h),
                        xytext=(0, 2),
                        textcoords="offset points",
                        ha="center", va="bottom", fontsize=7.5, fontweight="bold")
    plt.tight_layout()
    return fig


def _grafico_brecha_creacion(resumen: dict) -> plt.Figure:
    """Stacked bar chart: Creados vs Faltantes (Brecha del área de TI)."""
    roles = ["MP", "PDI", "Perito"]
    roles_labels = ["AMP", "PDI", "SP"]
    
    creados_pct = []
    faltantes_pct = []
    creados_val = []
    faltantes_val = []
    
    for r in roles:
        m = resumen[r]
        creados_pct.append(m["pct_correo"])
        faltantes_pct.append(100.0 - m["pct_correo"])
        creados_val.append(m["con_correo"])
        faltantes_val.append(m["total"] - m["con_correo"])
        
    fig, ax = plt.subplots(figsize=(6.5, 2.3))
    y = range(len(roles_labels))
    
    bars1 = ax.barh(y, creados_pct, height=0.45, label="Creado", color=AZUL_CLARO)
    bars2 = ax.barh(y, faltantes_pct, left=creados_pct, height=0.45, label="Pendiente de Crear (Brecha)", color=ROJO)
    
    ax.set_yticks(y)
    ax.set_yticklabels(roles_labels, fontsize=8, fontweight="bold")
    ax.set_xlabel("Porcentaje (%)", fontsize=8, fontweight="bold", color="#333333")
    ax.set_title("Brecha de Creación de Correos (Responsabilidad del Área)", fontsize=10, fontweight="bold", color=AZUL_FGE, pad=12)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.32), ncol=2, frameon=False, fontsize=8)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    sns.despine(left=True, bottom=True)
    
    for i, (bar1, bar2) in enumerate(zip(bars1, bars2)):
        w1 = bar1.get_width()
        w2 = bar2.get_width()
        if w1 > 10:
            ax.text(w1 / 2, bar1.get_y() + bar1.get_height()/2, f"{creados_val[i]} ({w1:.1f}%)", 
                    va="center", ha="center", color="white", fontsize=7.5, fontweight="bold")
        if w2 > 10:
            ax.text(w1 + w2 / 2, bar2.get_y() + bar2.get_height()/2, f"{faltantes_val[i]} ({w2:.1f}%)", 
                    va="center", ha="center", color="white", fontsize=7.5, fontweight="bold")
               
    plt.tight_layout()
    return fig


def _grafico_adopcion_uso(resumen: dict) -> plt.Figure:
    """Stacked bar chart: Activos vs Inactivos (Problema de adopción)."""
    roles = ["MP", "PDI", "Perito"]
    roles_labels = ["AMP", "PDI", "SP"]
    
    activos_pct = []
    nunca_pct = []
    activos_val = []
    nunca_val = []
    
    for r in roles:
        m = resumen[r]
        con_correo = m["con_correo"]
        if con_correo > 0:
            act_pct = (m["con_acceso"] / con_correo) * 100.0
            activos_pct.append(act_pct)
            nunca_pct.append(100.0 - act_pct)
        else:
            activos_pct.append(0.0)
            nunca_pct.append(0.0)
        activos_val.append(m["con_acceso"])
        nunca_val.append(con_correo - m["con_acceso"])
        
    fig, ax = plt.subplots(figsize=(6.5, 2.3))
    y = range(len(roles_labels))
    
    bars1 = ax.barh(y, activos_pct, height=0.45, label="Ha Accedido (Activo)", color=VERDE)
    bars2 = ax.barh(y, nunca_pct, left=activos_pct, height=0.45, label="Nunca ha Accedido (Inactivo)", color=NARANJA)
    
    ax.set_yticks(y)
    ax.set_yticklabels(roles_labels, fontsize=8, fontweight="bold")
    ax.set_xlabel("Porcentaje (%) del total de correos creados", fontsize=8, fontweight="bold", color="#333333")
    ax.set_title("Nivel de Adopción de las Cuentas Creadas (Uso Real)", fontsize=10, fontweight="bold", color=AZUL_FGE, pad=12)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.32), ncol=2, frameon=False, fontsize=8)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    sns.despine(left=True, bottom=True)
    
    for i, (bar1, bar2) in enumerate(zip(bars1, bars2)):
        w1 = bar1.get_width()
        w2 = bar2.get_width()
        if w1 > 10:
            ax.text(w1 / 2, bar1.get_y() + bar1.get_height()/2, f"{activos_val[i]} ({w1:.1f}%)", 
                    va="center", ha="center", color="white", fontsize=7.5, fontweight="bold")
        if w2 > 10:
            ax.text(w1 + w2 / 2, bar2.get_y() + bar2.get_height()/2, f"{nunca_val[i]} ({w2:.1f}%)", 
                    va="center", ha="center", color="white", fontsize=7.5, fontweight="bold")
               
    plt.tight_layout()
    return fig


def _grafico_frecuencia_acceso(resumen: dict, periodos) -> plt.Figure:
    """Frecuencias de acceso en las cuentas activas."""
    m = resumen["General"]["desglose_temporal"]
    etiquetas = [p[0] for p in periodos]
    valores = [m.get(e, 0) for e in etiquetas]
    total_acceso = resumen["General"]["con_acceso"]
    
    pcts = [(v / total_acceso * 100.0) if total_acceso else 0.0 for v in valores]
    
    fig, ax = plt.subplots(figsize=(6.5, 2.3))
    y = range(len(etiquetas))
    
    colores = [VERDE, AZUL_CLARO, "#4472C4", ORO, ROJO]
    bars = ax.barh(y, pcts, color=colores[:len(etiquetas)], height=0.5)
    
    ax.set_yticks(y)
    ax.set_yticklabels(etiquetas, fontsize=8, fontweight="bold")
    ax.invert_yaxis()
    ax.set_xlabel("Porcentaje de cuentas activas (%)", fontsize=8, fontweight="bold", color="#333333")
    ax.set_title("Recencia del Último Acceso (Cuentas Activas)", fontsize=10, fontweight="bold", color=AZUL_FGE, pad=12)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    sns.despine(left=True, bottom=True)
    
    for bar, val, pct in zip(bars, valores, pcts):
        w = bar.get_width()
        if w > 0:
            ax.text(w + 1, bar.get_y() + bar.get_height()/2, f"{val} ({pct:.1f}%)", 
                    va="center", ha="left", fontsize=7.5, fontweight="bold", color="#333333")
            
    plt.tight_layout()
    return fig


# ── Generación de PDF Principal ────────────────────────

def generar_pdf(
    df: pd.DataFrame,
    resumen: dict,
    periodos: list[tuple],
    ruta_salida: Path,
    fecha_ref: datetime,
) -> Path:
    """Genera el reporte PDF ejecutivo de 5 páginas consolidando el diagnóstico."""
    doc = SimpleDocTemplate(
        str(ruta_salida), pagesize=letter,
        topMargin=72, bottomMargin=72,  # 1 pulgada (72 pt) de margen para cabecera/pie
        leftMargin=54, rightMargin=54,  # 0.75 pulgadas (54 pt) de margen lateral
    )
    
    estilos = getSampleStyleSheet()
    
    # Estilos de texto personalizados
    style_normal = ParagraphStyle(
        "Normal_FGE", parent=estilos["Normal"],
        fontName="Helvetica", fontSize=9.5, leading=13.5,
        textColor=HexColor("#333333"), spaceAfter=8
    )
    style_bullet = ParagraphStyle(
        "Bullet_FGE", parent=style_normal,
        leftIndent=15, bulletIndent=5, spaceAfter=5
    )
    style_title = ParagraphStyle(
        "Titulo_FGE", fontName="Helvetica-Bold",
        fontSize=22, leading=26, textColor=HexColor(AZUL_FGE),
        alignment=TA_CENTER, spaceAfter=15
    )
    style_subtitle = ParagraphStyle(
        "Subtitulo_FGE", fontName="Helvetica",
        fontSize=12, leading=16, textColor=HexColor(AZUL_CLARO),
        alignment=TA_CENTER, spaceAfter=30
    )
    style_h1 = ParagraphStyle(
        "H1_FGE", fontName="Helvetica-Bold",
        fontSize=14, leading=18, textColor=HexColor(AZUL_FGE),
        spaceBefore=8, spaceAfter=8, keepWithNext=True
    )
    style_h2 = ParagraphStyle(
        "H2_FGE", fontName="Helvetica-Bold",
        fontSize=11, leading=15, textColor=HexColor(AZUL_CLARO),
        spaceBefore=6, spaceAfter=6, keepWithNext=True
    )
    style_kpi_num = ParagraphStyle(
        "KPI_Num", fontName="Helvetica-Bold",
        fontSize=18, leading=20, textColor=HexColor(AZUL_FGE),
        alignment=TA_CENTER
    )
    style_kpi_label = ParagraphStyle(
        "KPI_Label", fontName="Helvetica",
        fontSize=7.5, leading=9.5, textColor=HexColor(GRIS),
        alignment=TA_CENTER
    )

    elementos = []

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # PÁGINA 1: PORTADA
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    elementos.append(Spacer(1, 30))
    
    # Bloque superior azul FGE
    header_para = Paragraph(
        "<font color='white'><b>FISCALÍA GENERAL DEL ESTADO DE MICHOACÁN</b></font>",
        ParagraphStyle("CoverHeader", fontName="Helvetica-Bold", fontSize=11, alignment=TA_CENTER)
    )
    t_header = Table([[header_para]], colWidths=[504], rowHeights=[35])
    t_header.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), HexColor(AZUL_FGE)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ]))
    elementos.append(t_header)
    
    elementos.append(Spacer(1, 100))
    elementos.append(Paragraph("DIAGNÓSTICO DE ADOPCIÓN<br/>Y USO DE CORREO INSTITUCIONAL", style_title))
    elementos.append(Spacer(1, 10))
    
    # Divisor dorado
    t_divider = Table([[""]], colWidths=[120], rowHeights=[3])
    t_divider.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), HexColor(ORO)),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ]))
    elementos.append(t_divider)
    elementos.append(Spacer(1, 15))
    
    elementos.append(Paragraph("Evaluación de Avance y Adopción en la Triada Investigadora<br/>(AMP, PDI, SP)", style_subtitle))
    elementos.append(Spacer(1, 130))
    
    # Bloque de Metadatos
    meta_text = """
    <b>Elaborado por:</b> Dirección de Tecnologías de la Información y Comunicación<br/>
    <b>En colaboración con:</b> Dirección General de Recursos Humanos<br/>
    <b>Fecha de emisión:</b> %s<br/>
    <b>Ámbito:</b> Personal operativo activo de la Triada Investigadora
    """ % fecha_ref.strftime('%d de %B de %Y')
    
    t_meta = Table([[Paragraph(meta_text, ParagraphStyle("MetaText", fontName="Helvetica", fontSize=9, leading=14, textColor=HexColor(GRIS)))]], colWidths=[400])
    t_meta.setStyle(TableStyle([
        ("LINELEFT", (0, 0), (0, -1), 2, HexColor(AZUL_FGE)),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
    ]))
    elementos.append(t_meta)
    elementos.append(PageBreak())

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # PÁGINA 2: RESUMEN EJECUTIVO
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    elementos.append(Paragraph("Resumen Ejecutivo", style_h1))
    elementos.append(Paragraph(
        "El presente informe describe el estado actual de cobertura y adopción del correo institucional en la triada "
        "investigadora de la Fiscalía General del Estado de Michoacán (FGE). La triada investigadora constituye el núcleo "
        "operativo de procuración de justicia de la institución, abarcando a los <b>Agentes del Ministerio Público (AMP)</b>, "
        "<b>Policías de Investigación (PDI)</b> y <b>Servicios Periciales (SP)</b>.",
        style_normal
    ))
    elementos.append(Paragraph(
        "Este diagnóstico busca determinar con precisión dos vertientes críticas: primero, la <b>cobertura de creación</b> de cuentas, "
        "que refleja la capacidad de provisión del área de TI; segundo, la <b>adopción y uso</b> real de la herramienta por parte "
        "de los usuarios operativos, lo cual apunta a necesidades de concientización y requerimiento normativo por parte de los titulares.",
        style_normal
    ))
    elementos.append(Spacer(1, 10))

    # KPI Cards (3 cajas)
    m_gen = resumen["General"]
    kpi_universo = [
        Paragraph(f"<b>{m_gen['total']:,}</b>", style_kpi_num),
        Paragraph("<b>UNIVERSO TRIADA</b><br/>Personal activo en RH", style_kpi_label)
    ]
    kpi_creados = [
        Paragraph(f"<b>{m_gen['con_correo']:,}</b>", style_kpi_num),
        Paragraph(f"<b>CORREOS CREADOS</b><br/>Cobertura: <b>{m_gen['pct_correo']}%</b>", style_kpi_label)
    ]
    kpi_activos = [
        Paragraph(f"<b>{m_gen['con_acceso']:,}</b>", style_kpi_num),
        Paragraph(f"<b>CUENTAS ACTIVAS</b><br/>Uso Real: <b>{m_gen['pct_acceso']}%</b>", style_kpi_label)
    ]
    
    t_kpis = Table([[kpi_universo, kpi_creados, kpi_activos]], colWidths=[160, 160, 160], rowHeights=[55])
    t_kpis.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), HexColor(GRIS_TENUE)),
        ("BOX", (0, 0), (0, 0), 1, HexColor(AZUL_CLARO)),
        ("BOX", (1, 0), (1, 0), 1, HexColor(AZUL_CLARO)),
        ("BOX", (2, 0), (2, 0), 1, HexColor(AZUL_CLARO)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    elementos.append(t_kpis)
    elementos.append(Spacer(1, 20))
    
    elementos.append(Paragraph("Métricas de Adopción por Grupo Operativo", style_h2))
    
    # Tabla resumen por grupo
    summary_data = [
        ["Puesto de la Triada", "Universo RH", "Con Correo", "Cobertura", "Con Acceso", "Adopción / Correo", "Adopción / Universo"]
    ]
    roles_order = [
        ("MP", "Agente del Ministerio Público (AMP)"),
        ("PDI", "Policía de Investigación (PDI)"),
        ("Perito", "Servicios Periciales (SP)"),
        ("General", "Total General"),
    ]
    for key, name in roles_order:
        m = resumen[key]
        is_total = (key == "General")
        summary_data.append([
            name if not is_total else "<b>Total General</b>",
            f"{m['total']:,}",
            f"{m['con_correo']:,}",
            f"{m['pct_correo']}%",
            f"{m['con_acceso']:,}",
            f"{m['pct_acceso_de_correo']}%",
            f"{m['pct_acceso']}%",
        ])
        
    t_summary = Table(summary_data, colWidths=[154, 55, 60, 55, 55, 65, 60])
    t_summary.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HexColor(AZUL_FGE)),
        ("TEXTCOLOR", (0, 0), (-1, 0), HexColor("#FFFFFF")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("ALIGN", (0, 1), (0, -1), "LEFT"),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#CCCCCC")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [HexColor(GRIS_TENUE), HexColor("#FFFFFF")]),
        ("BACKGROUND", (0, -1), (-1, -1), HexColor(GRIS_TENUE)),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("LINEABOVE", (0, -1), (-1, -1), 1, HexColor(AZUL_FGE)),
        ("LINEBELOW", (0, -1), (-1, -1), 1.5, HexColor(AZUL_FGE)),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    elementos.append(t_summary)
    elementos.append(PageBreak())

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # PÁGINA 3: EMBUDO GENERAL Y BRECHA DE CREACIÓN
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    elementos.append(Paragraph("Embudo de Adopción y Brecha de Creación", style_h1))
    elementos.append(Paragraph(
        "El análisis del embudo ilustra la caída en la adopción desde el universo de personal activo, pasando por "
        "cuántos ya cuentan con correo institucional, hasta llegar a los que registran al menos un inicio de sesión. "
        "Este flujo revela una doble brecha: la de provisión (cuentas no creadas) y la de apropiación (cuentas no utilizadas).",
        style_normal
    ))
    
    # Gráfico 1: Embudo de adopción agrupado
    fig1 = _grafico_embudo_grupos(resumen)
    elementos.append(_fig_to_image(fig1, aspect_ratio=0.43))
    elementos.append(Spacer(1, 10))
    
    elementos.append(Paragraph(
        "La <b>Brecha de Creación</b> (representada en rojo) cuantifica el rezago del área responsable de TI en proveer "
        "las cuentas. La situación más crítica se localiza en <b>Servicios Periciales (SP)</b>, donde el <b>45.0%</b> del "
        "personal activo (189 peritos) no posee un correo electrónico. En el caso de la <b>PDI</b>, la brecha es del <b>32.7%</b> (291 agentes).",
        style_normal
    ))
    
    # Gráfico 2: Brecha de creación
    fig2 = _grafico_brecha_creacion(resumen)
    elementos.append(_fig_to_image(fig2, aspect_ratio=0.33))
    elementos.append(PageBreak())

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # PÁGINA 4: ADOPCIÓN Y USO DE CUENTAS CREADAS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    elementos.append(Paragraph("Diagnóstico de Adopción y Frecuencia de Uso", style_h1))
    elementos.append(Paragraph(
        "La creación del correo institucional es solo el primer paso. El análisis de las cuentas creadas revela "
        "que la <b>adopción real es deficiente en ciertos sectores</b>. Destaca de forma alarmante el caso de la <b>PDI</b>: "
        "a pesar de contar con 598 cuentas creadas, el <b>62.5% de ellas (374 agentes) NUNCA ha iniciado sesión</b>. "
        "Esto denota una preocupante falta de adopción de la herramienta institucional por parte de la fuerza de investigación.",
        style_normal
    ))
    
    # Gráfico 3: Adopción y uso
    fig3 = _grafico_adopcion_uso(resumen)
    elementos.append(_fig_to_image(fig3, aspect_ratio=0.33))
    elementos.append(Spacer(1, 10))
    
    elementos.append(Paragraph(
        "Por otro lado, al analizar la recencia del último acceso de las <b>888 cuentas activas</b>, se observa "
        "un comportamiento positivo de uso frecuente: el <b>78.0% (693 usuarios) accedió en el último mes</b> y un "
        "<b>6.9%</b> lo hizo en la última semana. Esto demuestra que los usuarios que sí han adoptado la herramienta "
        "la emplean como un canal constante de comunicación.",
        style_normal
    ))
    
    # Gráfico 4: Frecuencia de acceso
    fig4 = _grafico_frecuencia_acceso(resumen, periodos)
    elementos.append(_fig_to_image(fig4, aspect_ratio=0.33))
    elementos.append(PageBreak())

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # PÁGINA 5: CONCLUSIONES Y ALERTAS CRÍTICAS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    elementos.append(Paragraph("Conclusiones y Acciones Recomendadas", style_h1))
    
    # Puntos clave con viñetas
    elementos.append(Paragraph(
        "• <b>Priorizar Creación en SP:</b> El área de Servicios Periciales exhibe la mayor brecha de creación (45% de rezago). "
        "Se debe implementar un programa intensivo de generación de correos para los 189 peritos faltantes.",
        style_bullet
    ))
    elementos.append(Paragraph(
        "• <b>Campaña de Activación en PDI:</b> La Policía de Investigación presenta el principal reto de adopción: "
        "374 agentes tienen correo creado pero nunca han accedido. El Comisario de la PDI debe emitir una directiva "
        "para requerir la activación y uso inmediato del correo como canal oficial de comunicación.",
        style_bullet
    ))
    elementos.append(Paragraph(
        "• <b>Consolidación en AMP:</b> El Ministerio Público es el sector con mejores indicadores (87.8% de cobertura y "
        "89.2% de adopción). Sirve como referente de adopción y se debe mantener su ritmo operativo.",
        style_bullet
    ))
    elementos.append(Paragraph(
        "• <b>Medidas de Control:</b> Implementar reportes mensuales automáticos a los titulares de las áreas operativas "
        "para que den seguimiento puntual a la adopción en sus respectivas coordinaciones.",
        style_bullet
    ))
    
    elementos.append(Spacer(1, 10))
    elementos.append(Paragraph("Alertas de Atención Inmediata (Muestra de Personal sin Correo)", style_h2))
    
    # Obtener una muestra de 11 casos críticos que no tienen correo para la tabla
    df_alertas = df[~df["tiene_correo"]].head(11)
    
    alert_data = [
        ["Nombre del Servidor Público", "Puesto en RRHH", "Región", "Estatus"]
    ]
    for _, r in df_alertas.iterrows():
        puesto_display = str(r["Puesto"])
        if len(puesto_display) > 28:
            puesto_display = puesto_display[:26] + "..."
        nombre_display = str(r["Nombre"])
        if len(nombre_display) > 30:
            nombre_display = nombre_display[:28] + "..."
            
        alert_data.append([
            nombre_display,
            puesto_display,
            str(r["Región"]),
            "Falta Crear Correo",
        ])
        
    t_alerts = Table(alert_data, colWidths=[154, 150, 110, 90])
    t_alerts.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HexColor(ROJO)),
        ("TEXTCOLOR", (0, 0), (-1, 0), HexColor("#FFFFFF")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("ALIGN", (0, 1), (0, -1), "LEFT"),
        ("ALIGN", (1, 1), (1, -1), "LEFT"),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#CCCCCC")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#FFF2F2"), HexColor("#FFFFFF")]),
        ("TEXTCOLOR", (3, 1), (3, -1), HexColor(ROJO)),
        ("FONTNAME", (3, 1), (3, -1), "Helvetica-Bold"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    elementos.append(t_alerts)

    # Construir documento con NumberedCanvas
    doc.build(elementos, canvasmaker=NumberedCanvas)
    print(f"  → PDF guardado: {ruta_salida.name}")
    return ruta_salida
