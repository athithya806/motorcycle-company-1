import psycopg2

def get_db_connection():
    try:
        conn = psycopg2.connect(
            host="127.0.0.1",
            database="motorcycle_db",
            user="postgres",
            password="admin123",
            port="5432"
        )
        return conn

    except Exception as e:
        print("Database Connection Error:", e)
        return None
