
import sqlite3
import os
import mysql.connector
from database.db import DB_CONFIG


import sqlite3
import os

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "../sqlite/bmcdatabase.db")


def get_column_names_and_data(paciente_id, db_choice="SQLite"):
    if db_choice != "SQLite":
        raise ValueError("Only SQLite is supported for this loader.")

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    query = '''
        SELECT 
            p.paciente_id, p.nombre, p.apellido_1, p.apellido_2,
            p.cedula, p.genero, p.consentimiento_informado, p.updated_at,
            e.nombre AS entidad_nombre,
            e.nit AS entidad_nit,
            e.direccion AS entidad_direccion,
            e.telefono AS entidad_telefono,
            e.correo_electronico AS entidad_correo,
            e.numero_de_contrato,
            e.fecha_del_contrato
        FROM Pacientes p
        LEFT JOIN EntidadContratante e ON p.entidad_id = e.entidad_id
        WHERE p.paciente_id = ?
    '''
    cursor.execute(query, (paciente_id,))
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return [], []

    column_names = rows[0].keys()
    data = [dict(row) for row in rows]
    return column_names, data
