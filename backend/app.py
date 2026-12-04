from flask import Flask, request, jsonify
from flask_cors import CORS
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import date, datetime
from decimal import Decimal

app = Flask(__name__)
CORS(app)

# =====================================
# DATABASE CONFIGURATION
# =====================================

DB_CONFIG = {
    "host": "127.0.0.1",
    "database": "motorcycle_db",
    "user": "postgres",
    "password": "Motorcycle@123",
    "port": 5432
}


def get_db_connection():
    return psycopg2.connect(**DB_CONFIG)


def get_data(query, values=None):
    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(query, values or ())
        data = cur.fetchall()
        cur.close()
        return data
    finally:
        if conn:
            conn.close()


# =====================================
# HOME API
# =====================================

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "success": True,
        "message": "Motorcycle Company API is running"
    })


# =====================================
# DATABASE TEST API
# =====================================

@app.route("/test-db", methods=["GET"])
def test_db():
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT version()")
        result = cur.fetchone()
        cur.close()
        conn.close()

        return jsonify({
            "success": True,
            "message": "Database connected successfully",
            "version": result[0]
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


# =====================================
# CUSTOMER MANAGEMENT
# =====================================

@app.route("/customers", methods=["GET"])
def get_customers():
    try:
        customers = get_data("""
            SELECT *
            FROM customers
            ORDER BY customer_id DESC
        """)

        return jsonify(customers)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/customers", methods=["POST"])
def add_customer():
    conn = None
    try:
        data = request.get_json()

        customer_name = data.get("customer_name")
        phone = data.get("phone")
        email = data.get("email")
        address = data.get("address")

        if not customer_name or not phone:
            return jsonify({
                "error": "Customer name and phone are required"
            }), 400

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            INSERT INTO customers
            (customer_name, phone, email, address)
            VALUES (%s, %s, %s, %s)
            RETURNING *
        """, (customer_name, phone, email, address))

        customer = cur.fetchone()
        conn.commit()

        cur.close()

        return jsonify(customer), 201

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        if conn:
            conn.close()


# =====================================
# BIKE MANAGEMENT
# =====================================

@app.route("/bikes", methods=["GET"])
def get_bikes():
    try:
        bikes = get_data("""
            SELECT *
            FROM bikes
            ORDER BY bike_id DESC
        """)

        return jsonify(bikes)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/bikes", methods=["POST"])
def add_bike():
    conn = None
    try:
        data = request.get_json()

        brand = data.get("brand")
        model = data.get("model")
        engine_cc = data.get("engine_cc")
        price = data.get("price")
        stock = data.get("stock")

        if not all([
            brand, model,
            engine_cc is not None,
            price is not None,
            stock is not None
        ]):
            return jsonify({
                "error": "All bike fields are required"
            }), 400

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            INSERT INTO bikes
            (brand, model, engine_cc, price, stock)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING *
        """, (brand, model, engine_cc, price, stock))

        bike = cur.fetchone()
        conn.commit()
        cur.close()

        return jsonify(bike), 201

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        if conn:
            conn.close()


@app.route("/bikes/<int:bike_id>", methods=["DELETE"])
def delete_bike(bike_id):
    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            DELETE FROM bikes
            WHERE bike_id = %s
        """, (bike_id,))

        if cur.rowcount == 0:
            conn.rollback()
            return jsonify({
                "error": "Bike not found"
            }), 404

        conn.commit()
        cur.close()

        return jsonify({
            "success": True,
            "message": "Bike deleted successfully"
        })

    except psycopg2.errors.ForeignKeyViolation:
        if conn:
            conn.rollback()
        return jsonify({
            "error": "Cannot delete bike because sales or services are linked to it"
        }), 409

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        if conn:
            conn.close()


# =====================================
# SALES MANAGEMENT
# =====================================

@app.route("/sales", methods=["GET"])
def get_sales():
    try:
        sales = get_data("""
            SELECT
                s.sale_id,
                s.customer_id,
                c.customer_name,
                s.bike_id,
                b.brand,
                b.model,
                s.quantity,
                s.selling_price,
                s.total_amount,
                s.sale_date
            FROM sales s
            LEFT JOIN customers c
                ON s.customer_id = c.customer_id
            LEFT JOIN bikes b
                ON s.bike_id = b.bike_id
            ORDER BY s.sale_id DESC
        """)

        return jsonify(sales)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/sales", methods=["POST"])
def add_sale():
    conn = None
    try:
        data = request.get_json()

        customer_id = data.get("customer_id")
        bike_id = data.get("bike_id")
        quantity = data.get("quantity")
        selling_price = data.get("selling_price")

        if not all([
            customer_id is not None,
            bike_id is not None,
            quantity is not None,
            selling_price is not None
        ]):
            return jsonify({
                "error": "All sale fields are required"
            }), 400

        quantity = int(quantity)
        selling_price = Decimal(str(selling_price))

        if quantity <= 0 or selling_price < 0:
            return jsonify({
                "error": "Invalid quantity or selling price"
            }), 400

        total_amount = selling_price * quantity

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        # Check customer
        cur.execute("""
            SELECT customer_id
            FROM customers
            WHERE customer_id = %s
        """, (customer_id,))

        if not cur.fetchone():
            conn.rollback()
            return jsonify({
                "error": "Customer not found"
            }), 404

        # Check bike stock
        cur.execute("""
            SELECT stock
            FROM bikes
            WHERE bike_id = %s
            FOR UPDATE
        """, (bike_id,))

        bike = cur.fetchone()

        if not bike:
            conn.rollback()
            return jsonify({
                "error": "Bike not found"
            }), 404

        if bike["stock"] < quantity:
            conn.rollback()
            return jsonify({
                "error": "Insufficient bike stock"
            }), 400

        # Save sale
        cur.execute("""
            INSERT INTO sales
            (
                customer_id,
                bike_id,
                quantity,
                selling_price,
                total_amount
            )
            VALUES (%s, %s, %s, %s, %s)
            RETURNING *
        """, (
            customer_id,
            bike_id,
            quantity,
            selling_price,
            total_amount
        ))

        sale = cur.fetchone()

        # Reduce stock
        cur.execute("""
            UPDATE bikes
            SET stock = stock - %s
            WHERE bike_id = %s
        """, (quantity, bike_id))

        conn.commit()
        cur.close()

        return jsonify(sale), 201

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        if conn:
            conn.close()


# =====================================
# SERVICE MANAGEMENT
# =====================================

@app.route("/services", methods=["GET"])
def get_services():
    try:
        services = get_data("""
            SELECT
                s.service_id,
                s.customer_id,
                c.customer_name,
                s.bike_id,
                b.brand,
                b.model,
                s.vehicle_number,
                s.service_date,
                s.service_type,
                s.problem_description,
                s.service_charge,
                s.service_status,
                s.created_at
            FROM services s
            LEFT JOIN customers c
                ON s.customer_id = c.customer_id
            LEFT JOIN bikes b
                ON s.bike_id = b.bike_id
            ORDER BY s.service_id DESC
        """)

        return jsonify(services)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/services", methods=["POST"])
def add_service():
    conn = None
    try:
        data = request.get_json()

        customer_id = data.get("customer_id")
        bike_id = data.get("bike_id")
        vehicle_number = data.get("vehicle_number")
        service_date = data.get("service_date")
        service_type = data.get("service_type")
        problem_description = data.get("problem_description")
        service_charge = data.get("service_charge", 0)
        service_status = data.get("service_status", "Pending")

        if not all([
            customer_id,
            bike_id,
            vehicle_number,
            service_date,
            service_type
        ]):
            return jsonify({
                "error": "Please provide all required service fields"
            }), 400

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            INSERT INTO services
            (
                customer_id,
                bike_id,
                vehicle_number,
                service_date,
                service_type,
                problem_description,
                service_charge,
                service_status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING *
        """, (
            customer_id,
            bike_id,
            vehicle_number,
            service_date,
            service_type,
            problem_description,
            service_charge,
            service_status
        ))

        service = cur.fetchone()
        conn.commit()
        cur.close()

        return jsonify(service), 201

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        if conn:
            conn.close()


@app.route("/services/<int:service_id>/status", methods=["PUT"])
def update_service_status(service_id):
    conn = None
    try:
        data = request.get_json()
        status = data.get("service_status")

        allowed_statuses = [
            "Pending",
            "In Progress",
            "Completed"
        ]

        if status not in allowed_statuses:
            return jsonify({
                "error": "Invalid service status"
            }), 400

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            UPDATE services
            SET service_status = %s
            WHERE service_id = %s
            RETURNING *
        """, (status, service_id))

        service = cur.fetchone()

        if not service:
            conn.rollback()
            return jsonify({
                "error": "Service record not found"
            }), 404

        conn.commit()
        cur.close()

        return jsonify(service)

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        if conn:
            conn.close()

# =====================================
# SPARE PARTS MANAGEMENT
# =====================================

@app.route("/spare-parts", methods=["GET"])
def get_spare_parts():
    try:
        parts = get_data("""
            SELECT *
            FROM spare_parts
            ORDER BY part_id DESC
        """)
        return jsonify(parts)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/spare-parts", methods=["POST"])
def add_spare_part():
    conn = None
    try:
        data = request.get_json() or {}

        part_name = data.get("part_name")
        part_code = data.get("part_code")
        category = data.get("category")
        brand = data.get("brand")
        purchase_price = data.get("purchase_price")
        selling_price = data.get("selling_price")
        stock_quantity = data.get("stock_quantity", 0)
        minimum_stock = data.get("minimum_stock", 5)
        supplier_name = data.get("supplier_name")

        if not part_name or not part_code:
            return jsonify({
                "error": "Part name and part code are required"
            }), 400

        if purchase_price is None or selling_price is None:
            return jsonify({
                "error": "Purchase price and selling price are required"
            }), 400

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            INSERT INTO spare_parts (
                part_name, part_code, category, brand,
                purchase_price, selling_price,
                stock_quantity, minimum_stock, supplier_name
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING *
        """, (
            part_name, part_code, category, brand,
            purchase_price, selling_price,
            stock_quantity, minimum_stock, supplier_name
        ))

        part = cur.fetchone()
        conn.commit()
        cur.close()

        return jsonify(part), 201

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        if conn:
            conn.close()


@app.route("/spare-parts/<int:part_id>", methods=["PUT"])
def update_spare_part(part_id):
    conn = None
    try:
        data = request.get_json() or {}

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            UPDATE spare_parts
            SET part_name = %s,
                part_code = %s,
                category = %s,
                brand = %s,
                purchase_price = %s,
                selling_price = %s,
                stock_quantity = %s,
                minimum_stock = %s,
                supplier_name = %s
            WHERE part_id = %s
            RETURNING *
        """, (
            data.get("part_name"),
            data.get("part_code"),
            data.get("category"),
            data.get("brand"),
            data.get("purchase_price"),
            data.get("selling_price"),
            data.get("stock_quantity", 0),
            data.get("minimum_stock", 5),
            data.get("supplier_name"),
            part_id
        ))

        part = cur.fetchone()

        if not part:
            conn.rollback()
            return jsonify({"error": "Spare part not found"}), 404

        conn.commit()
        cur.close()
        return jsonify(part)

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        if conn:
            conn.close()


@app.route("/spare-parts/<int:part_id>", methods=["DELETE"])
def delete_spare_part(part_id):
    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            DELETE FROM spare_parts
            WHERE part_id = %s
        """, (part_id,))

        if cur.rowcount == 0:
            conn.rollback()
            return jsonify({"error": "Spare part not found"}), 404

        conn.commit()
        cur.close()

        return jsonify({
            "success": True,
            "message": "Spare part deleted successfully"
        })

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        if conn:
            conn.close()


@app.route("/spare-parts/low-stock", methods=["GET"])
def get_low_stock_parts():
    try:
        parts = get_data("""
            SELECT *
            FROM spare_parts
            WHERE stock_quantity <= minimum_stock
            ORDER BY stock_quantity ASC
        """)
        return jsonify(parts)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# =====================================
# RUN FLASK SERVER
# =====================================

if __name__ == "__main__":


    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
