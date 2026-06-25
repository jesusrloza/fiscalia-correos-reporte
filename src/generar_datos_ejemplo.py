"""Genera datos de ejemplo realistas para pruebas del sistema."""
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import INPUTS_DIR

random.seed(42)


def main() -> None:
    INPUTS_DIR.mkdir(parents=True, exist_ok=True)

    # --- Datos de ejemplo RRHH ---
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
        # Directivos (deben ser excluidos)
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
        if i >= len(nombres) - 2:  # directivos
            puesto = puestos_excl[i - (len(nombres) - 2)]
        else:
            puesto = random.choice(puestos_triada)
        registros.append({
            "N°": i + 1,
            "Región": random.choice(regiones),
            "Área": "Coordinación de Policía de Investigación" if "POLIC" in puesto else "Servicios Periciales",
            "Nombre": nombre,
            "CURP": f"{nombre[:4].upper()}{random.randint(700000,990000)}HMNCBB{random.randint(10,99):02d}",
            "telefono": f"443{random.randint(1000000,9999999)}",
            "Puesto": puesto,
            "Es titular": random.choice(["Sí", "No"]),
            "Estatus": "Activo" if i < len(nombres) - 3 else random.choice(["Activo", "Inactivo"]),
            "Fecha de Ingreso": (datetime(2015, 1, 1) + timedelta(days=random.randint(0, 3500))).strftime("%d/%m/%Y"),
            "Dato general": "",
        })

    df_rrhh = pd.DataFrame(registros)

    # Escribir con 6 filas de encabezado (como el archivo real)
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
    wb.save(INPUTS_DIR / "rrhh.xlsx")
    print(f"rrhh.xlsx: {len(df_rrhh)} registros")

    # --- Datos de ejemplo User Download ---
    gw_registros = []
    hoy = datetime(2026, 6, 23)
    for i, nombre in enumerate(nombres[:-2]):  # excluir directivos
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
            dias = random.randint(0, 6)
            fecha = hoy - timedelta(days=dias)
            last_sign_in = fecha.strftime("%Y/%m/%d %H:%M:%S")
        elif i < 18:
            dias = random.randint(8, 29)
            fecha = hoy - timedelta(days=dias)
            last_sign_in = fecha.strftime("%Y/%m/%d %H:%M:%S")
        elif i < 25:
            dias = random.randint(31, 179)
            fecha = hoy - timedelta(days=dias)
            last_sign_in = fecha.strftime("%Y/%m/%d %H:%M:%S")
        elif i < 30:
            dias = random.randint(181, 364)
            fecha = hoy - timedelta(days=dias)
            last_sign_in = fecha.strftime("%Y/%m/%d %H:%M:%S")
        else:
            dias = random.randint(366, 800)
            fecha = hoy - timedelta(days=dias)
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

    df_gw = pd.DataFrame(gw_registros)
    df_gw.to_csv(INPUTS_DIR / "user_download.csv", index=False)
    print(f"user_download.csv: {len(df_gw)} registros")
    print(f"\nDatos de ejemplo generados en {INPUTS_DIR}/")


if __name__ == "__main__":
    main()
