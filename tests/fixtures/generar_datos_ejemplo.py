"""Genera datos de ejemplo realistas para pruebas locales del sistema.

Uso:
    python tests/fixtures/generar_datos_ejemplo.py
    python tests/fixtures/generar_datos_ejemplo.py --dest inputs

Por defecto escribe en tests/fixtures/sample_inputs/ (no pisa inputs/ operativos).
"""
import argparse
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
from openpyxl import Workbook

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DEST = Path(__file__).resolve().parent / "sample_inputs"

sys.path.insert(0, str(REPO_ROOT))

random.seed(42)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Genera RRHH y User Download de ejemplo.")
    parser.add_argument(
        "--dest",
        type=Path,
        default=DEFAULT_DEST,
        help="Directorio raíz de salida (default: tests/fixtures/sample_inputs/)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    dest = args.dest.resolve()
    rrhh_dir = dest / "rrhh"
    gw_dir = dest / "google_workspace"
    rrhh_dir.mkdir(parents=True, exist_ok=True)
    gw_dir.mkdir(parents=True, exist_ok=True)

    nombres = [
        "ABELINO GOCHI GABRIEL", "ADOLFO GAONA OROZCO", "GERARDO GUERRERO CONTRERAS",
        "GUSTAVO OROZCO PEREZ", "JESUS MANUEL MARTINEZ ESPITIA",
        "JONATHAN IVAN RAMIREZ MALDONADO", "MARIA ELENA LOPEZ HERNANDEZ",
        "CARLOS ALBERTO SANCHEZ ESQUIVEL", "ANA PATRICIA MENDOZA RIOS",
        "JUAN PABLO CERVANTES LUNA", "ROSA MARIA GUTIERREZ SOTO",
        "FRANCISCO JAVIER MORENO DIAZ", "LETICIA FERNANDEZ VARGAS",
        "PEDRO ANTONIO RUIZ CASTILLO", "MARTHA ALICIA TORRES GARCIA",
        "ROBERTO CARLOS VEGA DOMINGUEZ", "CLAUDIA INES PAREDES JIMENEZ",
        "MIGUEL ANGEL FLORES AGUILAR", "DIANA LAURA HERRERA CRUZ",
        "JOSE LUIS NAVARRO RAMOS", "SANDRA PATRICIA DELGADO ORTIZ",
        "ANTONIO RAFAEL IBARRA SILVA", "LAURA BEATRIZ CAMPOS MEDINA",
        "RICARDO ENRIQUE SOLIS BAUTISTA", "VERONICA ELENA ROJAS PINEDA",
        "FERNANDO ARTURO MONTES RIVERA", "GABRIELA MARIA OCHOA ESPINOZA",
        "HECTOR DANIEL PONCE LEON", "ADRIANA LUCIA DUARTE REYES",
        "OSCAR ERNESTO VALENCIA TREJO", "PATRICIA NAYELI CORONA ZEPEDA",
        "DAVID ALEXIS MEJIA TAPIA", "CARMEN SOFIA AVILA FUENTES",
        "LUIS FERNANDO BERNAL CONTRERAS", "ELENA GUADALUPE SALAZAR MEZA",
        "RAUL ALEJANDRO ZAMORA ACOSTA", "MARIA FERNANDA VILLA LOZANO",
        "SERGIO IVAN PEREZ CARDENAS", "ALICIA DANIELA QUINTERO BRAVO",
        "JORGE ARTURO MIRANDA GALLEGOS",
        "RAMON VILLALOBOS DIRECTOR GENERAL", "JULIA COORDINADORA MARTINEZ",
    ]

    puestos_triada = [
        'AGENTE DE POLICÍA DE INVESTIGACIÓN "A"', 'AGENTE DE POLICÍA DE INVESTIGACIÓN "B"',
        'AGENTE DE POLICÍA DE INVESTIGACIÓN "C"', 'PERITO "A"', 'PERITO "B"',
        'PERITO "C"', 'AGENTE DEL MINISTERIO PÚBLICO "A"',
        'AGENTE DEL MINISTERIO PÚBLICO "B"', 'AGENTE DEL MINISTERIO PÚBLICO "C"',
    ]
    puestos_excl = ["COORDINADOR DE PDI", "DIRECTOR DE PERITOS"]
    regiones = ["Morelia", "Uruapan", "Lázaro Cárdenas", "Zamora", "Zitácuaro"]

    registros = []
    for i, nombre in enumerate(nombres):
        if i >= len(nombres) - 2:
            puesto = puestos_excl[i - (len(nombres) - 2)]
        else:
            puesto = random.choice(puestos_triada)
        registros.append({
            "N°": i + 1,
            "Región": random.choice(regiones),
            "Área": "Coordinación de Policía de Investigación" if "POLIC" in puesto else "Servicios Periciales",
            "Nombre": nombre,
            "CURP": f"{nombre[:4].upper()}{random.randint(700000, 990000)}HMNCBB{random.randint(10, 99):02d}",
            "telefono": f"443{random.randint(1000000, 9999999)}",
            "Puesto": puesto,
            "Es titular": random.choice(["Sí", "No"]),
            "Estatus": "Activo" if i < len(nombres) - 3 else random.choice(["Activo", "Inactivo"]),
            "Fecha de Ingreso": (datetime(2015, 1, 1) + timedelta(days=random.randint(0, 3500))).strftime("%d/%m/%Y"),
            "Dato general": "",
        })

    df_rrhh = pd.DataFrame(registros)

    wb = Workbook()
    ws = wb.active
    ws.title = "Personal"
    ws.merge_cells("A2:F3")
    ws["A2"] = "FISCALÍA GENERAL DEL ESTADO DE MICHOACÁN"
    ws["A5"] = "Listado de Personal"
    for j, col in enumerate(df_rrhh.columns, 1):
        ws.cell(row=7, column=j, value=col)
    for i, (_, row) in enumerate(df_rrhh.iterrows(), 8):
        for j, val in enumerate(row, 1):
            ws.cell(row=i, column=j, value=val)

    ruta_rrhh = rrhh_dir / "UsuariosActivos RH.xlsx"
    wb.save(ruta_rrhh)
    print(f"{ruta_rrhh.relative_to(REPO_ROOT)}: {len(df_rrhh)} registros")

    gw_registros = []
    hoy = datetime(2026, 6, 23)
    for i, nombre in enumerate(nombres[:-2]):
        partes = nombre.split()
        if len(partes) >= 3:
            first_name = partes[0]
            last_name = " ".join(partes[1:])
        else:
            first_name = partes[0]
            last_name = partes[-1] if len(partes) > 1 else ""

        if i % 5 == 0:
            first_name = first_name.title()
        if i % 7 == 0:
            last_name = last_name.title()

        tiene_correo = i < 35
        if not tiene_correo:
            continue

        if i < 5:
            last_sign_in = "Never logged in"
        elif i < 10:
            fecha = hoy - timedelta(days=random.randint(0, 6))
            last_sign_in = fecha.strftime("%Y/%m/%d %H:%M:%S")
        elif i < 18:
            fecha = hoy - timedelta(days=random.randint(8, 29))
            last_sign_in = fecha.strftime("%Y/%m/%d %H:%M:%S")
        elif i < 25:
            fecha = hoy - timedelta(days=random.randint(31, 179))
            last_sign_in = fecha.strftime("%Y/%m/%d %H:%M:%S")
        elif i < 30:
            fecha = hoy - timedelta(days=random.randint(181, 364))
            last_sign_in = fecha.strftime("%Y/%m/%d %H:%M:%S")
        else:
            fecha = hoy - timedelta(days=random.randint(366, 800))
            last_sign_in = fecha.strftime("%Y/%m/%d %H:%M:%S")

        email_base = first_name[0].lower() + last_name.split()[0].lower() if last_name else first_name.lower()
        email_base = email_base.replace(" ", "").replace("á", "a").replace("é", "e").replace("í", "i").replace("ó", "o").replace("ú", "u").replace("ñ", "n")

        gw_registros.append({
            "First Name [Required]": first_name,
            "Last Name [Required]": last_name,
            "Email Address [Required]": f"{email_base}@fiscaliamichoacan.gob.mx",
            "Status [READ ONLY]": "Active",
            "Last Sign In [READ ONLY]": last_sign_in,
        })

    ruta_gw = gw_dir / "User_Download_ejemplo.csv"
    pd.DataFrame(gw_registros).to_csv(ruta_gw, index=False)
    print(f"{ruta_gw.relative_to(REPO_ROOT)}: {len(gw_registros)} registros")
    print(f"\nDatos de ejemplo generados en {dest.relative_to(REPO_ROOT)}/")


if __name__ == "__main__":
    main()
