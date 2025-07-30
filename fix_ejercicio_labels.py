import sqlite3

DB_PATH = "C:/Users/Scott/Dropbox/__PROJECTS__/BERNSTEIN/sqlite/bmcdatabase.db"

# Mapping based on suffix
suffix_to_ejercicio = {
    "_1": "flexionextension",
    "_2": "abduccionaduccion",
    "_3": "rotacionintrotacionext",
}

def clean_ejercicio_values():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT resultado_id, ejercicio FROM PruebaResultados")
    rows = cursor.fetchall()

    for resultado_id, ejercicio in rows:
        suffix = ejercicio[-2:]
        new_ejercicio = suffix_to_ejercicio.get(suffix)

        if new_ejercicio:
            print(f"✅ Updating resultado_id={resultado_id}: {ejercicio} → {new_ejercicio}")
            cursor.execute("""
                UPDATE PruebaResultados
                SET ejercicio = ?
                WHERE resultado_id = ?
            """, (new_ejercicio, resultado_id))
        else:
            print(f"⚠️ Could not map ejercicio: {ejercicio}")

    conn.commit()
    conn.close()
    print("🎉 Update complete.")

if __name__ == "__main__":
    clean_ejercicio_values()
