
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
# BIKE API - SAVE
# ==================================

@app.route('/bikes', methods=['POST'])
def save_bike():
    data = request.get_json(silent=True) or {}

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO bikes
            (brand, model, engine_cc, price, stock)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING bike_id
        """, (
            data['brand'],
            data['model'],
            data['engine_cc'],
            data['price'],
            data['stock']
        ))

        bike_id = cur.fetchone()[0]
        conn.commit()

        return jsonify({
            "message": "Bike saved successfully!",
            "bike_id": bike_id
        }), 201

    except Exception as e:
        if 'conn' in locals():
            conn.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        if 'cur' in locals():
            cur.close()
        if 'conn' in locals():
            conn.close()


# ==================================
# BIKE API - VIEW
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

        bikes = [{
            "bike_id": r[0],
            "brand": r[1],
            "model": r[2],
            "engine_cc": r[3],
            "price": float(r[4]),
            "stock": r[5]
        } for r in rows]

        return jsonify(bikes)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if 'cur' in locals():
            cur.close()
        if 'conn' in locals():
            conn.close()


# ==================================
# BIKE API - DELETE
# ==================================

@app.route('/bikes/<int:bike_id>', methods=['DELETE'])
def delete_bike(bike_id):
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute(
            "DELETE FROM bikes WHERE bike_id = %s",
            (bike_id,)
        )

        if cur.rowcount == 0:
            conn.rollback()
            return jsonify({"error": "Bike not found"}), 404

        conn.commit()
        return jsonify({"message": "Bike deleted successfully!"})

    except Exception as e:
        if 'conn' in locals():
            conn.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        if 'cur' in locals():
            cur.close()
        if 'conn' in locals():
            conn.close()


# ==================================
# CUSTOMER API - SAVE
# ==================================

@app.route('/customers', methods=['POST'])
def save_customer():
    data = request.get_json(silent=True) or {}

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

        return jsonify({
            "message": "Customer saved successfully!",
            "customer_id": customer_id
        }), 201

    except Exception as e:
        if 'conn' in locals():
            conn.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        if 'cur' in locals():
            cur.close()
        if 'conn' in locals():
            conn.close()


# ==================================
# CUSTOMER API - VIEW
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

        customers = [{
            "customer_id": r[0],
            "customer_name": r[1],
            "phone": r[2],
            "email": r[3],
            "address": r[4],
            "created_at": r[5].isoformat() if r[5] else None
        } for r in rows]

        return jsonify(customers)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if 'cur' in locals():
            cur.close()
        if 'conn' in locals():
            conn.close()


# ==================================
# CUSTOMER API - DELETE
# ==================================

@app.route('/customers/<int:customer_id>', methods=['DELETE'])
def delete_customer(customer_id):
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute(
            "DELETE FROM customers WHERE customer_id = %s",
            (customer_id,)
        )

        if cur.rowcount == 0:
            conn.rollback()
            return jsonify({"error": "Customer not found"}), 404

        conn.commit()

        return jsonify({
            "message": "Customer deleted successfully!"
        })

    except Exception as e:
        if 'conn' in locals():
            conn.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        if 'cur' in locals():
            cur.close()
        if 'conn' in locals():
            conn.close()


# ==================================
# SALES API - SAVE
# ==================================

@app.route('/sales', methods=['POST'])
def save_sale():

    data = request.get_json(silent=True) or {}

    try:
        customer_id = int(data['customer_id'])
        bike_id = int(data['bike_id'])
        quantity = int(data['quantity'])     
Referrer Policy

        selling_price = float(data['selling_price'])

        if quantity <= 0 or selling_price <= 0:
            return jsonify({
                "error": "Quantity and selling price must be greater than zero"
            }), 400

        total_amount = quantity * selling_price
http://127.0.0.1:5000/bikes
Referrer Policy

        conn = get_db_connection()
        cur = conn.cursor()

        # Check customer
        cur.execute("""
            SELECT customer_id
            FROM customers
            WHERE customer_id = %s
        """, (customer_id,))

        if not cur.fetchone():http://127.0.0.1:5000/bikes
Referrer Policy

            conn.rollback()
            return jsonify({"error": "Customer not found"}), 404

        # Check and lock bike stock
        cur.execute("""
            SELECT stock
            FROM bikes
            WHERE bike_id = %shttp://127.0.0.1:5000/bikes
Referrer Policy

            FOR UPDATE
        """, (bike_id,))

        bike = cur.fetchone()

        if not bike:
            conn.rollback()
            return jsonify({"error": "Bike not found"}), 404

        if quantity > bike[0]:
            conn.rollback()
            return jsonify({
                "error": "Insufficient bike stock"
            }), 400

        # Save sale
        cur.execute("""
            INSERT INTO sales
            (customer_id, bike_id, quantity,
             selling_price, total_amount)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING sale_id
        """, (
            customer_id,
            bike_id,
            quantity,
            selling_price,
            total_amount
        ))

        sale_id = cur.fetchone()[0]

        # Reduce bike stock
        cur.execute("""
            UPDATE bikes
            SET stock = stock - %s
            WHERE bike_id = %s
        """, (quantity, bike_id))

        conn.commit()

        return jsonify({
            "message": "Sale saved successfully!",
            "sale_id": sale_id,
            "total_amount": total_amount
        }), 201

    except (ValueError, KeyError, TypeError) as e:
        if 'conn' in locals():
            conn.rollback()
        return jsonify({
            "error": "Invalid or missing sale details",
            "details": str(e)
        }), 400

    except Exception as e:
        if 'conn' in locals():
            conn.rollback()
        return jsonify({
            "error": str(e)
        }), 500

    finally:
        if 'cur' in locals():
            cur.close()
        if 'conn' in locals():
            conn.close()


# ==================================
# SALES API - VIEW
# ==================================

@app.route('/sales', methods=['GET'])
def get_sales():

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            SELECT
                s.sale_id,
                s.customer_id,
                c.customer_name,
                s.bike_id,
                b.brand || ' ' || b.model AS bike_name,
                s.quantity,
                s.selling_price,
                s.total_amount,
                s.sale_date
            FROM sales s
            JOIN customers c
                ON s.customer_id = c.customer_id
            JOIN bikes b
                ON s.bike_id = b.bike_id
            ORDER BY s.sale_id DESC
        """)

        rows = cur.fetchall()

        sales = [{
            "sale_id": r[0],
            "customer_id": r[1],
            "customer_name": r[2],
            "bike_id": r[3],
            "bike_name": r[4],
            "quantity": r[5],
            "selling_price": float(r[6]),
            "total_amount": float(r[7]),
            "sale_date": r[8].isoformat() if r[8] else None
        } for r in rows]

        return jsonify(sales)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if 'cur' in locals():
            cur.close()
        if 'conn' in locals():
            conn.close()


# ==================================
# SALES API - DELETE
# ==================================

@app.route('/sales/<int:sale_id>', methods=['DELETE'])
def delete_sale(sale_id):

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        # Find sale and lock the bike row
        cur.execute("""
            SELECT bike_id, quantity
            FROM sales
            WHERE sale_id = %s
        """, (sale_id,))

        sale = cur.fetchone()

        if not sale:
            return jsonify({"error": "Sale not found"}), 404

        bike_id, quantity = sale

        cur.execute("""
            UPDATE bikes
            SET stock = stock + %s
            WHERE bike_id = %s
        """, (quantity, bike_id))

        cur.execute("""
            DELETE FROM sales
            WHERE sale_id = %s
        """, (sale_id,))

        conn.commit()

        return jsonify({
            "message": "Sale deleted and bike stock restored!"
        })

    except Exception as e:
        if 'conn' in locals():
            conn.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        if 'cur' in locals():
            cur.close()
        if 'conn' in locals():
            conn.close()


# ==================================
# RUN SERVER - KEEP THIS AT THE END
# ==================================

if __name__ == '__main__':
    app.run(debug=True, port=5000)
