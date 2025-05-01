
import sqlite3
import os
import mysql.connector
from database.db import DB_CONFIG


import sqlite3
import os


import sqlite3
import os


def get_column_names_and_data(paciente_id, db_choice="SQLite"):
    if db_choice == "MySQL":
        raise NotImplementedError("MySQL not supported yet.")
    else:
        db_path = os.path.join(os.path.dirname(
            __file__), "../sqlite/bmcdatabase.db")
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query = """
        SELECT 
            p.paciente_id,
            p.nombre,
            p.apellido_1,
            p.apellido_2,
            p.fecha_de_nacimiento,
            pr.prueba_contador_id,
            pr.paciente_prueba_numero,
            pr.fecha_realizacion,
            pr.tipo,
            pr.simetria,
            pr.hombro_afectado,
            COALESCE(r.ejercicio, '') AS ejercicio,
            COALESCE(r.frecuencia_muestreo, '') AS frecuencia_muestreo,
            COALESCE(r.motion_file, '') AS motion_file
        FROM Pacientes p
        JOIN Pruebas pr ON p.paciente_id = pr.paciente_id
        LEFT JOIN PruebaResultados r ON pr.prueba_contador_id = r.prueba_contador_id
        WHERE p.paciente_id = ?
        ORDER BY pr.fecha_realizacion DESC
        """

        cursor.execute(query, (paciente_id,))
        rows = cursor.fetchall()
        conn.close()

        if not rows:
            return [], []

        column_names = rows[0].keys()
        data = [dict(row) for row in rows]
        return column_names, data


# def get_column_names_and_data(paciente_id, db_choice="SQLite"):
#     if db_choice == "MySQL":
#         raise NotImplementedError("MySQL not supported yet.")
#     else:
#         db_path = os.path.join(os.path.dirname(
#             __file__), "../sqlite/bmcdatabase.db")
#         conn = sqlite3.connect(db_path)
#         conn.row_factory = sqlite3.Row
#         cursor = conn.cursor()

#         query = """
#         SELECT
#             p.paciente_id,
#             p.nombre,
#             p.apellido_1,
#             p.apellido_2,
#             p.fecha_de_nacimiento,
#             pr.prueba_contador_id,
#             pr.paciente_prueba_numero,
#             pr.fecha_realizacion,
#             pr.tipo,
#             pr.simetria,
#             pr.hombro_afectado,
#             r.ejercicio,
#             r.frecuencia_muestreo,
#             r.motion_file
#         FROM Pacientes p
#         JOIN Pruebas pr ON p.paciente_id = pr.paciente_id
#         LEFT JOIN PruebaResultados r ON pr.prueba_contador_id = r.prueba_contador_id
#         WHERE p.paciente_id = ?
#         ORDER BY pr.fecha_realizacion DESC
#         """

#         cursor.execute(query, (paciente_id,))
#         rows = cursor.fetchall()
#         conn.close()

#         if not rows:
#             return [], []

#         column_names = rows[0].keys()
#         data = [dict(row) for row in rows]
#         return column_names, data


# def get_column_names_and_data(paciente_id, db_choice="SQLite"):

#     from database.db import get_connection

#     if db_choice == "MySQL":
#         conn = get_connection()
#         cursor = conn.cursor(dictionary=True)
#         cursor.execute(
#             "SELECT * FROM Pacientes WHERE paciente_id = %s", (paciente_id,))
#         data = cursor.fetchall()
#         conn.close()
#         if data:
#             columns = list(data[0].keys())
#         else:
#             columns = []
#         return columns, data

#     elif db_choice == "SQLite":
#         db_path = os.path.join(os.path.dirname(
#             __file__), "../sqlite/bmcdb.db")  # Adjust path if needed
#         conn = sqlite3.connect(db_path)
#         conn.row_factory = sqlite3.Row
#         cursor = conn.cursor()
#         cursor.execute(
#             "SELECT * FROM Pacientes WHERE paciente_id = ?", (paciente_id,))
#         rows = cursor.fetchall()
#         conn.close()
#         if rows:
#             data_dicts = [dict(row) for row in rows]
#             columns = list(data_dicts[0].keys())
#         else:
#             data_dicts = []
#             columns = []
#         return columns, data_dicts

#     else:
#         raise ValueError(f"Unsupported db_choice: {db_choice}")
