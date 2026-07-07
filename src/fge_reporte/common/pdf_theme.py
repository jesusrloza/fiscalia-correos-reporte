"""Tema visual compartido para reportes PDF."""
import io
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime

from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Image, Paragraph, Table, TableStyle
from reportlab.pdfgen import canvas

AZUL_FGE = "#1F4E79"
AZUL_CLARO = "#2E75B6"
VERDE = "#548235"
NARANJA = "#ED7D31"
ROJO = "#C00000"
GRIS = "#5F5F5F"
GRIS_TENUE = "#F9FBFD"
ORO = "#D4AF37"

FIG_ANCHO_IN = 6.5
ASPECT_COBERTURA_UR = 0.64


def figsize_con_aspect(aspect: float) -> tuple[float, float]:
    return (FIG_ANCHO_IN, FIG_ANCHO_IN * aspect)


def titulo_grafico(fig, texto: str, y: float = 0.98) -> None:
    fig.suptitle(texto, fontsize=10, fontweight="bold", color=AZUL_FGE, y=y, ha="center")

sns.set_theme(style="whitegrid")
plt.rcParams.update({
    "font.sans-serif": "DejaVu Sans",
    "font.family": "sans-serif",
    "figure.dpi": 200,
    "savefig.bbox": "tight",
})


def crear_estilos_pdf(estilos_base):
    """Retorna dict de estilos Paragraph reutilizables."""
    return {
        "normal": ParagraphStyle(
            "Normal_FGE", parent=estilos_base["Normal"],
            fontName="Helvetica", fontSize=9.5, leading=13.5,
            textColor=HexColor("#333333"), spaceAfter=8,
        ),
        "bullet": ParagraphStyle(
            "Bullet_FGE", parent=estilos_base["Normal"],
            fontName="Helvetica", fontSize=9.5, leading=13.5,
            textColor=HexColor("#333333"), leftIndent=15, bulletIndent=5, spaceAfter=5,
        ),
        "title": ParagraphStyle(
            "Titulo_FGE", fontName="Helvetica-Bold",
            fontSize=22, leading=26, textColor=HexColor(AZUL_FGE),
            alignment=1, spaceAfter=15,
        ),
        "subtitle": ParagraphStyle(
            "Subtitulo_FGE", fontName="Helvetica",
            fontSize=12, leading=16, textColor=HexColor(AZUL_CLARO),
            alignment=1, spaceAfter=30,
        ),
        "h1": ParagraphStyle(
            "H1_FGE", fontName="Helvetica-Bold",
            fontSize=14, leading=18, textColor=HexColor(AZUL_FGE),
            spaceBefore=8, spaceAfter=8, keepWithNext=True,
        ),
        "h2": ParagraphStyle(
            "H2_FGE", fontName="Helvetica-Bold",
            fontSize=11, leading=15, textColor=HexColor(AZUL_CLARO),
            spaceBefore=6, spaceAfter=6, keepWithNext=True,
        ),
        "kpi_num": ParagraphStyle(
            "KPI_Num", fontName="Helvetica-Bold",
            fontSize=20, leading=22, textColor=HexColor(AZUL_FGE), alignment=1,
        ),
        "kpi_label": ParagraphStyle(
            "KPI_Label", fontName="Helvetica",
            fontSize=7.5, leading=9.5, textColor=HexColor(GRIS), alignment=1,
        ),
        "tabla": ParagraphStyle(
            "Tabla_FGE", fontName="Helvetica",
            fontSize=8.5, leading=11, textColor=HexColor("#333333"), alignment=0,
        ),
        "tabla_bold": ParagraphStyle(
            "TablaBold_FGE", fontName="Helvetica-Bold",
            fontSize=8.5, leading=11, textColor=HexColor("#333333"), alignment=0,
        ),
        "tabla_center": ParagraphStyle(
            "TablaCenter_FGE", fontName="Helvetica",
            fontSize=8.5, leading=11, textColor=HexColor("#333333"), alignment=1,
        ),
        "tabla_header": ParagraphStyle(
            "TablaHeader_FGE", fontName="Helvetica-Bold",
            fontSize=7, leading=9, textColor=HexColor("#FFFFFF"), alignment=1,
        ),
    }


def tabla_kpis_resumen(celdas_kpi: list, styles: dict, col_widths: list | None = None) -> Table:
    """Tres cajas KPI con borde azul (estilo triada/organigrama)."""
    col_widths = col_widths or [160, 160, 160]
    data = [[
        [Paragraph(f"<b>{num}</b>", styles["kpi_num"]), Paragraph(label, styles["kpi_label"])]
        for num, label in celdas_kpi
    ]]
    t = Table(data, colWidths=col_widths, rowHeights=[55])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), HexColor(GRIS_TENUE)),
        ("BOX", (0, 0), (0, 0), 1, HexColor(AZUL_CLARO)),
        ("BOX", (1, 0), (1, 0), 1, HexColor(AZUL_CLARO)),
        ("BOX", (2, 0), (2, 0), 1, HexColor(AZUL_CLARO)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ]))
    return t


def tabla_metricas_adopcion(
    header_cells: list,
    data_rows: list[list],
    styles: dict,
    col_widths: list,
    total_row_index: int | None = None,
) -> Table:
    """Tabla de métricas con header azul, grid y fila total resaltada."""
    summary_data = [header_cells] + data_rows
    row_heights = [30] + [None] * len(data_rows)
    t = Table(summary_data, colWidths=col_widths, rowHeights=row_heights)
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), HexColor(AZUL_FGE)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#CCCCCC")),
    ]
    if total_row_index is not None and total_row_index > 0:
        style_cmds.extend([
            ("ROWBACKGROUNDS", (0, 1), (-1, total_row_index - 1), [HexColor(GRIS_TENUE), HexColor("#FFFFFF")]),
            ("BACKGROUND", (0, total_row_index), (-1, total_row_index), HexColor(GRIS_TENUE)),
            ("LINEABOVE", (0, total_row_index), (-1, total_row_index), 1, HexColor(AZUL_FGE)),
        ])
    else:
        style_cmds.append(("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor(GRIS_TENUE), HexColor("#FFFFFF")]))
    t.setStyle(TableStyle(style_cmds))
    return t


def make_numbered_canvas(header_right: str):
    """Factory de canvas con subtítulo de cabecera configurable."""

    class _NumberedCanvas(canvas.Canvas):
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
                self._draw_decorations(num_pages)
                super().showPage()
            super().save()

        def _draw_decorations(self, page_count):
            if self._pageNumber == 1:
                return
            self.saveState()
            self.setFont("Helvetica", 8)
            self.setFillColor(HexColor(GRIS))
            self.setStrokeColor(HexColor("#E2E2E2"))
            self.setLineWidth(0.5)
            self.line(54, 735, 558, 735)
            self.drawString(54, 742, "FISCALÍA GENERAL DEL ESTADO DE MICHOACÁN")
            self.drawRightString(558, 742, header_right)
            self.line(54, 55, 558, 55)
            self.drawString(54, 42, f"Generado: {datetime.now().strftime('%d/%m/%Y')}")
            self.drawRightString(558, 42, f"Página {self._pageNumber} de {page_count}")
            self.restoreState()

    return _NumberedCanvas


def etiqueta_segmento_barra(ax, x_centro, y_centro, ancho_pct, texto, color_interior="white"):
    if ancho_pct >= 18:
        ax.text(x_centro, y_centro, texto, va="center", ha="center",
                color=color_interior, fontsize=8.5, fontweight="bold")
    else:
        ax.text(x_centro + ancho_pct / 2 + 1, y_centro, texto, va="center", ha="left",
                color="#333333", fontsize=8.5, fontweight="bold")


def aplicar_leyenda_inferior(fig, ax, ncol: int = 2, bottom: float = 0.30):
    handles, labels = ax.get_legend_handles_labels()
    if ax.get_legend():
        ax.get_legend().remove()
    fig.subplots_adjust(left=0.30, bottom=bottom, right=0.97, top=0.86)
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.55, 0.04),
               ncol=ncol, frameon=False, fontsize=8)


def _aspect_ratio_png(buf) -> float:
    buf.seek(16)
    width = int.from_bytes(buf.read(4), "big")
    height = int.from_bytes(buf.read(4), "big")
    buf.seek(0)
    return height / width if width else 0.45


def fig_to_image(fig, width_points=468, aspect_ratio=0.45) -> Image:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=200)
    plt.close(fig)
    buf.seek(0)
    if aspect_ratio is None:
        aspect_ratio = _aspect_ratio_png(buf)
    return Image(buf, width=width_points, height=width_points * aspect_ratio)
