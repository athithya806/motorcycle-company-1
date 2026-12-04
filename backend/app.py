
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
# RUN FLASK SERVER
# =====================================

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )

from flask import Flask, request, jsonify
from flask_cors import CORS
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import date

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
    conn = None

    try:
        conn = get_db_connection()

        return jsonify({
            "success": True,
            "message": "PostgreSQL connected successfully"
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if conn:
            conn.close()


# =====================================
# CUSTOMER GET API
# =====================================

@app.route("/customers", methods=["GET"])
def get_customers():
    conn = None
    cur = None

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            SELECT *
            FROM customers
            ORDER BY customer_id DESC
        """)

        customers = cur.fetchall()

        return jsonify(customers)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# =====================================
# CUSTOMER SAVE API
# =====================================

@app.route("/customers", methods=["POST"])
def add_customer():
    conn = None
    cur = None

    try:
        data = request.get_json(silent=True)

        if not data:
            return jsonify({
                "success": False,
                "message": "No customer data received"
            }), 400

        customer_name = data.get("customer_name")
        phone = data.get("phone")
        email = data.get("email")
        address = data.get("address")

        if not customer_name or not phone:
            return jsonify({
                "success": False,
                "message": "Customer name and phone are required"
            }), 400

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            INSERT INTO customers
            (customer_name, phone, email, address)
            VALUES (%s, %s, %s, %s)
            RETURNING *
        """, (
            customer_name,
            phone,
            email,
            address
        ))

        customer = cur.fetchone()

        conn.commit()

        return jsonify({
            "success": True,
            "message": "Customer saved successfully",
            "customer": customer
        }), 201

    except Exception as e:
        if conn:
            conn.rollback()

        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# =====================================
# BIKE GET API
# =====================================

@app.route("/bikes", methods=["GET"])
def get_bikes():
    conn = None
    cur = None

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            SELECT *
            FROM bikes
            ORDER BY bike_id DESC
        """)

        bikes = cur.fetchall()

        return jsonify(bikes)

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# =====================================
# BIKE SAVE API
# CORRECTED INSERT QUERY
# =====================================

@app.route("/bikes", methods=["POST"])
def add_bike():
    conn = None
    cur = None

    try:
        data = request.get_json(silent=True)

        if not data:
            return jsonify({
                "success": False,
                "message": "No bike data received"
            }), 400

        brand = data.get("brand")
        model = data.get("model")
        engine_cc = data.get("engine_cc")
        price = data.get("price")
        stock = data.get("stock", 0)

        if not brand or not model:
            return jsonify({
                "success": False,
                "message": "Brand and model are required"
            }), 400

        engine_cc = int(engine_cc)
        price = float(price)
        stock = int(stock)

        if engine_cc <= 0 or price <= 0 or stock < 0:
            return jsonify({
                "success": False,
                "message": "Enter valid engine CC, price and stock"
            }), 400

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            INSERT INTO bikes
            (brand, model, engine_cc, price, stock)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING *
        """, (
            brand.strip(),
            model.strip(),
            engine_cc,
            price,
            stock
        ))

        bike = cur.fetchone()

        conn.commit()

        return jsonify({
            "success": True,
            "message": "Bike saved successfully",
            "bike": bike
        }), 201

    except (ValueError, TypeError) as e:
        return jsonify({
            "success": False,
            "message": "Invalid bike values",
            "error": str(e)
        }), 400

    except Exception as e:
        if conn:
            conn.rollback()

        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# =====================================
# BIKE DELETE API
# =====================================

@app.route("/bikes/<int:bike_id>", methods=["DELETE"])
def delete_bike(bike_id):
    conn = None
    cur = None

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            DELETE FROM bikes
            WHERE bike_id = %s
            RETURNING bike_id
        """, (bike_id,))

        deleted = cur.fetchone()

        if not deleted:
            conn.rollback()

            return jsonify({
                "success": False,
                "message": "Bike not found"
            }), 404

        conn.commit()

        return jsonify({
            "success": True,
            "message": "Bike deleted successfully"
        })

    except Exception as e:
        if conn:
            conn.rollback()

        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# =====================================
# SALES GET API
# =====================================

@app.route("/sales", methods=["GET"])
def get_sales():
    conn = None
    cur = None

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            SELECT *
            FROM sales
            ORDER BY sale_id DESC
        """)

        sales = cur.fetchall()

        return jsonify(sales)

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# =====================================
# SALES SAVE API
# =====================================

@app.route("/sales", methods=["POST"])
def add_sale():
    conn = None
    cur = None

    try:
        data = request.get_json(silent=True)

        if not data:
            return jsonify({
                "success": False,
                "message": "No sales data received"
            }), 400

        customer_id = data.get("customer_id")
        bike_id = data.get("bike_id")
        quantity = int(data.get("quantity", 0))
        selling_price = float(
            data.get("selling_price", data.get("price", 0))
        )

        if not customer_id or not bike_id or quantity <= 0:
            return jsonify({
                "success": False,
                "message": "Customer, bike and valid quantity are required"
            }), 400

        if selling_price <= 0:
            return jsonify({
                "success": False,
                "message": "Valid selling price is required"
            }), 400

        total_amount = quantity * selling_price

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            SELECT stock
            FROM bikes
            WHERE bike_id = %s
            FOR UPDATE
        """, (bike_id,))

        bike = cur.fetchone()

        if not bike:
            return jsonify({
                "success": False,
                "message": "Bike not found"
            }), 404

        if bike["stock"] < quantity:
            return jsonify({
                "success": False,
                "message": "Insufficient bike stock"
            }), 400

        cur.execute("""
            INSERT INTO sales
            (customer_id, bike_id, quantity,
             selling_price, total_amount, sale_date)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING *
        """, (
            customer_id,
            bike_id,
            quantity,
            selling_price,
            total_amount,
            date.today()
        ))

        sale = cur.fetchone()

        cur.execute("""
            UPDATE bikes
            SET stock = stock - %s
            WHERE bike_id = %s
        """, (quantity, bike_id))

        conn.commit()

        return jsonify({
            "success": True,
            "message": "Sale saved successfully",
            "sale": sale
        }), 201

    except (ValueError, TypeError) as e:
        if conn:
            conn.rollback()

        return jsonify({
            "success": False,
            "message": "Invalid sales values",
            "error": str(e)
        }), 400

    except Exception as e:
        if conn:
            conn.rollback()

        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# =====================================
# RUN FLASK SERVER
# =====================================

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )


# =====================================
# SERVICE MANAGEMENT API
# =====================================

# GET ALL SERVICE RECORDS
@app.route("/services", methods=["GET"])
def get_services():
    conn = None
    cur = None

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            SELECT
                s.service_id,
                s.customer_id,
                s.bike_id,
                c.customer_name,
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

        services = cur.fetchall()

        return jsonify(services), 200

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# SAVE NEW SERVICE
@app.route("/services", methods=["POST"])
def save_service():
    conn = None
    cur = None

    try:
        data = request.get_json()

        if not data:
            return jsonify({
                "success": False,
                "message": "Service data is required"
            }), 400

        customer_id = data.get("customer_id")
        bike_id = data.get("bike_id")
        vehicle_number = data.get("vehicle_number")
        service_date = data.get("service_date")
        service_type = data.get("service_type")
        problem_description = data.get("problem_description", "")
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
                "success": False,
                "message": "Please enter all required service details"
            }), 400

        customer_id = int(customer_id)
        bike_id = int(bike_id)
        service_charge = float(service_charge)

        if service_charge < 0:
            return jsonify({
                "success": False,
                "message": "Service charge cannot be negative"
            }), 400

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            INSERT INTO services (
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

        return jsonify({
            "success": True,
            "message": "Service saved successfully!",
            "service": service
        }), 201

    except (ValueError, TypeError) as e:
        if conn:
            conn.rollback()

        return jsonify({
            "success": False,
            "message": "Invalid service details",
            "error": str(e)
        }), 400

    except Exception as e:
        if conn:
            conn.rollback()

        return jsonify({
            "success": False,
            "message": "Service saving failed",
            "error": str(e)
        }), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# UPDATE SERVICE STATUS
@app.route("/services/<int:service_id>/status", methods=["PUT"])
def update_service_status(service_id):
    conn = None
    cur = None

    try:
        data = request.get_json()
        service_status = data.get("service_status") if data else None

        if not service_status:
            return jsonify({
                "success": False,
                "message": "Service status is required"
            }), 400

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            UPDATE services
            SET service_status = %s
            WHERE service_id = %s
            RETURNING *
        """, (service_status, service_id))

        service = cur.fetchone()

        if not service:
            conn.rollback()
            return jsonify({
                "success": False,
                "message": "Service record not found"
            }), 404

        conn.commit()

        return jsonify({
            "success": True,
            "message": "Service status updated successfully!",
            "service": service
        }), 200

    except Exception as e:
        if conn:
            conn.rollback()

        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

from flask import Flask, request, jsonify
from flask_cors import CORS
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import date, datetime
from decimal import Decimal

app = Flask(__name__)
CORS(app)

# DATABASE CONNECTION
DB_CONFIG = {
    "host": "127.0.0.1",
    "database": "motorcycle_db",
    "user": "postgres",
    "password": "Motorcycle@123",
    "port": 5432
}


def get_db_connection():
    return psycopg2.connect(**DB_CONFIG)


def json_safe(row):
    if row is None:
        return None

    result = dict(row)

    for key, value in result.items():
        if isinstance(value, (date, datetime)):
            result[key] = value.isoformat()
        elif isinstance(value, Decimal):
            result[key] = float(value)

    return result


# HOME API
@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "success": True,
        "message": "Motorcycle Company API is running"
    })


# TEST DATABASE
@app.route("/test-db", methods=["GET"])
def test_db():
    conn = None
    cur = None

    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT version()")
        result = cur.fetchone()

        return jsonify({
            "success": True,
            "database": result[0]
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# =========================
# CUSTOMERS API
# =========================

# GET CUSTOMERS
@app.route("/customers", methods=["GET"])
def get_customers():
    conn = None
    cur = None

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            SELECT *
            FROM customers
            ORDER BY customer_id DESC
        """)

        rows = cur.fetchall()

        return jsonify([json_safe(row) for row in rows])

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# ADD CUSTOMER
@app.route("/customers", methods=["POST"])
def add_customer():
    conn = None
    cur = None

    try:
        data = request.get_json() or {}

        customer_name = data.get("customer_name")
        phone = data.get("phone")
        email = data.get("email")
        address = data.get("address")

        if not customer_name:
            return jsonify({
                "success": False,
                "error": "Customer name is required"
            }), 400

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            INSERT INTO customers
            (customer_name, phone, email, address)
            VALUES (%s, %s, %s, %s)
            RETURNING *
        """, (customer_name, phone, email, address))

        row = cur.fetchone()
        conn.commit()

        return jsonify({
            "success": True,
            "message": "Customer saved successfully",
            "customer": json_safe(row)
        }), 201

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# =========================
# BIKES API
# =========================

# GET BIKES
@app.route("/bikes", methods=["GET"])
def get_bikes():
    conn = None
    cur = None

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            SELECT *
            FROM bikes
            ORDER BY bike_id DESC
        """)

        rows = cur.fetchall()

        return jsonify([json_safe(row) for row in rows])

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# ADD BIKE
@app.route("/bikes", methods=["POST"])
def add_bike():
    conn = None
    cur = None

    try:
        data = request.get_json() or {}

        brand = data.get("brand")
        model = data.get("model")
        engine_cc = data.get("engine_cc")
        price = data.get("price")
        stock = data.get("stock", 0)

        if not brand or not model:
            return jsonify({
                "success": False,
                "error": "Brand and model are required"
            }), 400

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            INSERT INTO bikes
            (brand, model, engine_cc, price, stock)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING *
        """, (brand, model, engine_cc, price, stock))

        row = cur.fetchone()
        conn.commit()

        return jsonify({
            "success": True,
            "message": "Bike saved successfully",
            "bike": json_safe(row)
        }), 201

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# =========================
# SERVICES API
# =========================

# GET ALL SERVICES
@app.route("/services", methods=["GET"])
def get_services():
    conn = None
    cur = None

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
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

        rows = cur.fetchall()

        return jsonify([json_safe(row) for row in rows])

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# ADD SERVICE
@app.route("/services", methods=["POST"])
def add_service():
    conn = None
    cur = None

    try:
        data = request.get_json() or {}

        customer_id = data.get("customer_id")
        bike_id = data.get("bike_id")
        vehicle_number = data.get("vehicle_number")
        service_date = data.get("service_date")
        service_type = data.get("service_type")
        problem_description = data.get("problem_description")
        service_charge = data.get("service_charge", 0)
        service_status = data.get("service_status", "Pending")

        if not service_date or not service_type:
            return jsonify({
                "success": False,
                "error": "Service date and service type are required"
            }), 400

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            INSERT INTO services (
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
            customer_id or None,
            bike_id or None,
            vehicle_number,
            service_date,
            service_type,
            problem_description,
            service_charge,
            service_status
        ))

        row = cur.fetchone()
        conn.commit()

        return jsonify({
            "success": True,
            "message": "Service saved successfully",
            "service": json_safe(row)
        }), 201

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# UPDATE SERVICE STATUS
@app.route("/services/<int:service_id>", methods=["PUT"])
def update_service(service_id):
    conn = None
    cur = None

    try:
        data = request.get_json() or {}
        service_status = data.get("service_status")

        allowed_statuses = ["Pending", "In Progress", "Completed"]

        if service_status not in allowed_statuses:
            return jsonify({
                "success": False,
                "error": "Invalid service status"
            }), 400

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            UPDATE services
            SET service_status = %s
            WHERE service_id = %s
            RETURNING *
        """, (service_status, service_id))

        row = cur.fetchone()

        if row is None:
            conn.rollback()
            return jsonify({
                "success": False,
                "error": "Service not found"
            }), 404

        conn.commit()

        return jsonify({
            "success": True,
            "message": "Service status updated",
            "service": json_safe(row)
        })

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# DELETE SERVICE
@app.route("/services/<int:service_id>", methods=["DELETE"])
def delete_service(service_id):
    conn = None
    cur = None

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            DELETE FROM services
            WHERE service_id = %s
        """, (service_id,))

        if cur.rowcount == 0:
            conn.rollback()
            return jsonify({
                "success": False,
                "error": "Service not found"
            }), 404

        conn.commit()

        return jsonify({
            "success": True,
            "message": "Service deleted successfully"
        })

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# RUN FLASK SERVER
if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)

from flask import Flask, request, jsonify
from flask_cors import CORS
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import date, datetime
from decimal import Decimal

app = Flask(__name__)
CORS(app)

# =========================================
# DATABASE CONFIGURATION
# =========================================

DB_CONFIG = {
    "host": "127.0.0.1",
    "database": "motorcycle_db",
    "user": "postgres",
    "password": "Motorcycle@123",
    "port": 5432
}


def get_db_connection():
    return psycopg2.connect(**DB_CONFIG)


def make_json_safe(row):
    if row is None:
        return None

    result = dict(row)

    for key, value in result.items():
        if isinstance(value, (date, datetime)):
            result[key] = value.isoformat()
        elif isinstance(value, Decimal):
            result[key] = float(value)

    return result


# =========================================
# HOME
# =========================================

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "success": True,
        "message": "Motorcycle Company API Running"
    })


# =========================================
# TEST DATABASE
# =========================================

@app.route("/test-db", methods=["GET"])
def test_db():
    conn = None
    cur = None

    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT version()")

        version = cur.fetchone()[0]

        return jsonify({
            "success": True,
            "message": "PostgreSQL Connected",
            "version": version
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# =========================================
# CUSTOMERS
# =========================================

@app.route("/customers", methods=["GET"])
def get_customers():
    conn = None
    cur = None

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            SELECT *
            FROM customers
            ORDER BY customer_id DESC
        """)

        rows = cur.fetchall()

        return jsonify([make_json_safe(row) for row in rows])

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


@app.route("/customers", methods=["POST"])
def add_customer():
    conn = None
    cur = None

    try:
        data = request.get_json() or {}

        customer_name = data.get("customer_name")

        if not customer_name:
            return jsonify({
                "success": False,
                "error": "Customer name is required"
            }), 400

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            INSERT INTO customers
            (customer_name, phone, email, address)
            VALUES (%s, %s, %s, %s)
            RETURNING *
        """, (
            customer_name,
            data.get("phone"),
            data.get("email"),
            data.get("address")
        ))

        row = cur.fetchone()
        conn.commit()

        return jsonify({
            "success": True,
            "message": "Customer saved successfully",
            "customer": make_json_safe(row)
        }), 201

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# =========================================
# BIKES
# =========================================

@app.route("/bikes", methods=["GET"])
def get_bikes():
    conn = None
    cur = None

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            SELECT *
            FROM bikes
            ORDER BY bike_id DESC
        """)

        rows = cur.fetchall()

        return jsonify([make_json_safe(row) for row in rows])

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


@app.route("/bikes", methods=["POST"])
def add_bike():
    conn = None
    cur = None

    try:
        data = request.get_json() or {}

        brand = data.get("brand")
        model = data.get("model")

        if not brand or not model:
            return jsonify({
                "success": False,
                "error": "Brand and model are required"
            }), 400

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            INSERT INTO bikes
            (brand, model, engine_cc, price, stock)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING *
        """, (
            brand,
            model,
            data.get("engine_cc"),
            data.get("price"),
            data.get("stock", 0)
        ))

        row = cur.fetchone()
        conn.commit()

        return jsonify({
            "success": True,
            "message": "Bike saved successfully",
            "bike": make_json_safe(row)
        }), 201

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# =========================================
# SALES
# =========================================

@app.route("/sales", methods=["GET"])
def get_sales():
    conn = None
    cur = None

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            SELECT *
            FROM sales
            ORDER BY sale_id DESC
        """)

        rows = cur.fetchall()

        return jsonify([make_json_safe(row) for row in rows])

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# =========================================
# SERVICES
# =========================================

@app.route("/services", methods=["GET"])
def get_services():
    conn = None
    cur = None

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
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

        rows = cur.fetchall()

        return jsonify([make_json_safe(row) for row in rows])

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


@app.route("/services", methods=["POST"])
def add_service():
    conn = None
    cur = None

    try:
        data = request.get_json() or {}

        service_date = data.get("service_date")
        service_type = data.get("service_type")

        if not service_date or not service_type:
            return jsonify({
                "success": False,
                "error": "Service date and type are required"
            }), 400

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("""
            INSERT INTO services (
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
            data.get("customer_id") or None,
            data.get("bike_id") or None,
            data.get("vehicle_number"),
            service_date,
            service_type,
            data.get("problem_description"),
            data.get("service_charge", 0),
            data.get("service_status", "Pending")
        ))

        row = cur.fetchone()
        conn.commit()

        return jsonify({
            "success": True,
            "message": "Service saved successfully",
            "service": make_json_safe(row)
        }), 201

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


@app.route("/services/<int:service_id>", methods=["PUT"])
def update_service(service_id):
    conn = None
    cur = None

    try:
        data = request.get_json() or {}
        status = data.get("service_status")

        allowed_statuses = [
            "Pending",
            "In Progress",
            "Completed"
        ]

        if status not in allowed_statuses:
            return jsonify({
                "success": False,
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

        row = cur.fetchone()

        if row is None:
            conn.rollback()
            return jsonify({
                "success": False,
                "error": "Service not found"
            }), 404

        conn.commit()

        return jsonify({
            "success": True,
            "message": "Service updated successfully",
            "service": make_json_safe(row)
        })

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


@app.route("/services/<int:service_id>", methods=["DELETE"])
def delete_service(service_id):
    conn = None
    cur = None

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            DELETE FROM services
            WHERE service_id = %s
        """, (service_id,))

        if cur.rowcount == 0:
            conn.rollback()
            return jsonify({
                "success": False,
                "error": "Service not found"
            }), 404

        conn.commit()

        return jsonify({
            "success": True,
            "message": "Service deleted successfully"
        })

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


# =========================================
# RUN FLASK SERVER
# =========================================

if __name__ == "__main__":
    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )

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
# RUN FLASK SERVER
# =====================================

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
