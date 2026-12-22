from database import get_connection

try:
    conn = get_connection()

    if conn.is_connected():
        print("Successfully connected to pji_chatbot!")

        cursor = conn.cursor()
        cursor.execute("SHOW TABLES")

        print("\nAvailable tables:")

        for table in cursor.fetchall():
            print(table[0])

        cursor.close()
        conn.close()

except Exception as e:
    print("Database connection failed:")
    print(e)