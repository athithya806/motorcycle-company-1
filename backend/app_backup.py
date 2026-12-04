
from flask import Flask, request, jsonify
from flask_cors import CORS
import psycopg2

app = Flask(__name__)
CORS(app)


# ==================================
# DATABASE CONNECTION
# ==================================

def get_db_connection():
    return psycopg2.connect(
        host="localhost",
        database="motorcycle_db",
        user="motorcycle_user",
        password="motorcycle123"
    )


# ==================================
# HOME API
# ==================================

@app.route('/')
def home():
    return jsonify({
        "message": "Motorcycle Company API Running Successfully"
    })


# ==================================
# BIKE MANAGEMENT - SAVE
# ==================================

@app.route('/bikes', methods=['POST'])
def save_bike():
    data = request.get_json()

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO bikes
            (brand, model, engine_cc, price, stock)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            data['brand'],
            data['model'],
            data['engine_cc'],
            data['price'],
            data['stock']
        ))

        conn.commit()
        cur.close()
        conn.close()

        return jsonify({
            "message": "Bike saved successfully!"
        }), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ==================================
# BIKE MANAGEMENT - VIEW
# ==================================

@app.route('/bikes', methods=['GET'])
def get_bikes():
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            SELECT bike_id, brand, model,
                   engine_cc, price, stock
            FROM bikes
            ORDER BY bike_id DESC
        """)

        rows = cur.fetchall()

        bikes = []

        for row in rows:
            bikes.append({
                "bike_id": row[0],
                "brand": row[1],
                "model": row[2],
                "engine_cc": row[3],
                "price": float(row[4]),
                "stock": row[5]
            })

        cur.close()
        conn.close()

        return jsonify(bikes)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ==================================
# CUSTOMER MANAGEMENT - SAVE
# ==================================

@app.route('/customers', methods=['POST'])
def save_customer():
    data = request.get_json()

    if not data:
        return jsonify({"error": "Customer data is required"}), 400

    name = data.get('customer_name', '').strip()
    phone = data.get('phone', '').strip()
    email = data.get('email', '').strip()
    address = data.get('address', '').strip()

    if not name or not phone:
        return jsonify({
            "error": "Customer name and phone are required"
        }), 400

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO customers
            (customer_name, phone, email, address)
            VALUES (%s, %s, %s, %s)
            RETURNING customer_id
        """, (name, phone, email or None, address or None))

        customer_id = cur.fetchone()[0]

        conn.commit()
        cur.close()
        conn.close()

        return jsonify({
            "message": "Customer saved successfully!",
            "customer_id": customer_id
        }), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ==================================
# CUSTOMER MANAGEMENT - VIEW
# ==================================

@app.route('/customers', methods=['GET'])
def get_customers():
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            SELECT customer_id, customer_name,
                   phone, email, address, created_at
            FROM customers
            ORDER BY customer_id DESC
        """)

        rows = cur.fetchall()

        customers = []

        for row in rows:
            customers.append({
                "customer_id": row[0],
                "customer_name": row[1],
                "phone": row[2],
                "email": row[3],
                "address": row[4],
                "created_at": row[5].isoformat() if row[5] else None
            })

        cur.close()
        conn.close()

        return jsonify(customers)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ==================================
# RUN SERVER
# ==================================

if __name__ == '__main__':
    app.run(debug=True, port=5000)
# ==============================
# CUSTOMER API
# ==============================

@app.route('/customers', methods=['GET'])
def get_customers():

    try:
        cur = conn.cursor()

        cur.execute("""
            SELECT customer_id, customer_name, phone, email, address
            FROM customers
            ORDER BY customer_id DESC
        """)

        rows = cur.fetchall()

        customers = []

        for row in rows:
            customers.append({
                'customer_id': row[0],
                'customer_name': row[1],
                'phone': row[2],
                'email': row[3],
                'address': row[4]
            })

        cur.close()

        return jsonify(customers)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/customers', methods=['POST'])
def add_customer():

    try:
        data = request.get_json()

        cur = conn.cursor()

        cur.execute("""
            INSERT INTO customers
            (customer_name, phone, email, address)
            VALUES (%s, %s, %s, %s)
        """, (
            data['customer_name'],
            data['phone'],
            data.get('email', ''),
            data.get('address', '')
        ))

        conn.commit()
        cur.close()

        return jsonify({
            'message': 'Customer saved successfully!'
        }), 201

    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500


@app.route('/customers/<int:customer_id>', methods=['DELETE'])
def delete_customer(customer_id):

    try:
        cur = conn.cursor()

        cur.execute(
            "DELETE FROM customers WHERE customer_id = %s",
            (customer_id,)
        )

        conn.commit()

        deleted = cur.rowcount

        cur.close()

        if deleted == 0:
            return jsonify({'error': 'Customer not found'}), 404

        return jsonify({
            'message': 'Customer deleted successfully!'
        })

    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    @app.route('/sales', methods=['POST'])