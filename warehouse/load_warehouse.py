
import os
import sys
import logging
from datetime import date, datetime
from decimal import Decimal

import pandas as pd
import mysql.connector
from dotenv import load_dotenv


# ==========================================
# CONFIGURATION
# ==========================================

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(PROJECT_ROOT)

load_dotenv(".env")

SILVER_DIR = "data/silver"
CLICKSTREAM_DIR = "data/bronze/clickstream"

BATCH_SIZE = 1000

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/warehouse_load.log")
    ]
)

logger = logging.getLogger(__name__)

os.makedirs("logs", exist_ok=True)


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_connection():

    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", 3306)),
        database=os.getenv("MYSQL_DATABASE", "shopstream_dw"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD")
    )


# ==========================================
# GENERAL HELPERS
# ==========================================

def read_silver(dataset):

    path = os.path.join(SILVER_DIR, dataset)

    if not os.path.exists(path):
        raise FileNotFoundError(f"Silver dataset missing: {path}")

    df = pd.read_parquet(path)

    logger.info(
        "Read Silver dataset %s: %s records",
        dataset,
        len(df)
    )

    return df


def clean_value(value):

    if value is None:
        return None

    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass

    if hasattr(value, "item"):
        value = value.item()

    return value


def to_datetime(value):

    value = clean_value(value)

    if value is None:
        return None

    parsed = pd.to_datetime(value, errors="coerce")

    if pd.isna(parsed):
        return None

    if parsed.tzinfo is not None:
        parsed = parsed.tz_convert("UTC").tz_localize(None)

    return parsed.to_pydatetime()


def to_date(value):

    parsed = to_datetime(value)

    if parsed is None:
        return None

    return parsed.date()


def to_text(value):

    value = clean_value(value)

    if value is None:
        return None

    return str(value)


def date_key(value):

    parsed = to_date(value)

    if parsed is None:
        return None

    return int(parsed.strftime("%Y%m%d"))


def get_column(df, column):

    if column not in df.columns:
        raise ValueError(f"Required source column missing: {column}")

    return df[column]


def execute_many(cursor, sql, rows):

    rows = list(rows)

    if not rows:
        return

    for start in range(0, len(rows), BATCH_SIZE):

        batch = rows[start:start + BATCH_SIZE]

        cursor.executemany(sql, batch)


def get_lookup(cursor, table, key_column, value_column):

    cursor.execute(
        f"SELECT {key_column}, {value_column} FROM {table}"
    )

    return {
        value: key
        for key, value in cursor.fetchall()
    }


# ==========================================
# 1. CUSTOMER DIMENSION
# ==========================================

def load_customers(cursor, customers):

    logger.info("Loading customer dimension...")

    sql = """
        INSERT INTO dim_customer (
            customer_id,
            customer_name,
            email,
            phone,
            gender,
            city,
            state,
            pincode,
            signup_date
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON DUPLICATE KEY UPDATE
            customer_name = VALUES(customer_name),
            email = VALUES(email),
            phone = VALUES(phone),
            gender = VALUES(gender),
            city = VALUES(city),
            state = VALUES(state),
            pincode = VALUES(pincode),
            signup_date = VALUES(signup_date)
    """

    rows = []

    for row in customers.to_dict("records"):

        rows.append((
            to_text(row["customer_id"]),
            to_text(row["customer_name"]),
            to_text(row["email"]),
            to_text(row["phone"]),
            to_text(row["gender"]),
            to_text(row["city"]),
            to_text(row["state"]),
            to_text(row["pincode"]),
            to_date(row["signup_date"])
        ))

    execute_many(cursor, sql, rows)

    logger.info("Customer dimension loaded: %s", len(rows))


# ==========================================
# 2. PRODUCT DIMENSION
# ==========================================

def load_products(cursor, products):

    logger.info("Loading product dimension...")

    sql = """
        INSERT INTO dim_product (
            product_id,
            product_name,
            brand,
            category,
            price,
            stock_quantity,
            product_created_at
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s)
        ON DUPLICATE KEY UPDATE
            product_name = VALUES(product_name),
            brand = VALUES(brand),
            category = VALUES(category),
            price = VALUES(price),
            stock_quantity = VALUES(stock_quantity),
            product_created_at = VALUES(product_created_at)
    """

    rows = []

    for row in products.to_dict("records"):

        rows.append((
            to_text(row["product_id"]),
            to_text(row["product_name"]),
            to_text(row["brand"]),
            to_text(row["category"]),
            clean_value(row["price"]),
            clean_value(row["stock_quantity"]),
            to_datetime(row["created_at"])
        ))

    execute_many(cursor, sql, rows)

    logger.info("Product dimension loaded: %s", len(rows))


# ==========================================
# 3. DATE DIMENSION
# ==========================================

def load_dates(cursor, datasets):

    logger.info("Generating date dimension...")

    all_dates = []

    date_columns = {
        "customers": ["signup_date"],
        "products": ["created_at"],
        "orders": ["order_date", "updated_at"],
        "payments": ["payment_date"]
    }

    for dataset_name, columns in date_columns.items():

        df = datasets[dataset_name]

        for column in columns:

            for value in df[column]:

                parsed = to_date(value)

                if parsed:
                    all_dates.append(parsed)

    clickstream_path = CLICKSTREAM_DIR

    if os.path.exists(clickstream_path):

        clickstream = pd.read_parquet(clickstream_path)

        for value in clickstream["event_timestamp"]:

            parsed = to_date(value)

            if parsed:
                all_dates.append(parsed)

    if not all_dates:
        logger.warning("No dates found for date dimension")
        return

    start_date = min(all_dates)
    end_date = max(all_dates)

    dates = pd.date_range(start_date, end_date, freq="D")

    sql = """
        INSERT INTO dim_date (
            date_key,
            full_date,
            day,
            month,
            month_name,
            quarter,
            year,
            day_of_week,
            week_of_year,
            is_weekend
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON DUPLICATE KEY UPDATE
            full_date = VALUES(full_date)
    """

    rows = []

    for timestamp in dates:

        current = timestamp.date()

        rows.append((
            int(current.strftime("%Y%m%d")),
            current,
            current.day,
            current.month,
            current.strftime("%B"),
            (current.month - 1) // 3 + 1,
            current.year,
            current.strftime("%A"),
            current.isocalendar().week,
            current.weekday() >= 5
        ))

    execute_many(cursor, sql, rows)

    logger.info("Date dimension loaded: %s dates", len(rows))


# ==========================================
# 4. PAYMENT METHOD DIMENSION
# ==========================================

def load_payment_methods(cursor, payments):

    logger.info("Loading payment method dimension...")

    methods = sorted({
        to_text(value)
        for value in payments["payment_method"]
        if to_text(value) is not None
    })

    sql = """
        INSERT INTO dim_payment_method (payment_method)
        VALUES (%s)
        ON DUPLICATE KEY UPDATE
            payment_method = VALUES(payment_method)
    """

    execute_many(cursor, sql, [(method,) for method in methods])

    logger.info("Payment methods loaded: %s", len(methods))


# ==========================================
# 5. DEVICE AND EVENT DIMENSIONS
# ==========================================

def load_clickstream_dimensions(cursor, clickstream):

    logger.info("Loading clickstream dimensions...")

    devices = sorted({
        to_text(value)
        for value in clickstream["device_type"]
        if to_text(value) is not None
    })

    event_types = sorted({
        to_text(value)
        for value in clickstream["event_type"]
        if to_text(value) is not None
    })

    device_sql = """
        INSERT INTO dim_device (device_type)
        VALUES (%s)
        ON DUPLICATE KEY UPDATE
            device_type = VALUES(device_type)
    """

    event_sql = """
        INSERT INTO dim_event_type (event_type)
        VALUES (%s)
        ON DUPLICATE KEY UPDATE
            event_type = VALUES(event_type)
    """

    execute_many(cursor, device_sql, [(x,) for x in devices])
    execute_many(cursor, event_sql, [(x,) for x in event_types])

    logger.info("Devices loaded: %s", len(devices))
    logger.info("Event types loaded: %s", len(event_types))


# ==========================================
# 6. ORDERS FACT
# ==========================================

def load_orders(cursor, orders, customer_lookup):

    logger.info("Loading orders fact...")

    sql = """
        INSERT INTO fact_orders (
            order_id,
            customer_key,
            customer_id,
            order_date_key,
            order_date,
            order_status,
            subtotal,
            discount_amount,
            shipping_fee,
            total_amount,
            updated_at
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON DUPLICATE KEY UPDATE
            customer_key = VALUES(customer_key),
            customer_id = VALUES(customer_id),
            order_date_key = VALUES(order_date_key),
            order_date = VALUES(order_date),
            order_status = VALUES(order_status),
            subtotal = VALUES(subtotal),
            discount_amount = VALUES(discount_amount),
            shipping_fee = VALUES(shipping_fee),
            total_amount = VALUES(total_amount),
            updated_at = VALUES(updated_at)
    """

    rows = []

    for row in orders.to_dict("records"):

        customer_id = to_text(row["customer_id"])

        rows.append((
            to_text(row["order_id"]),
            customer_lookup.get(customer_id),
            customer_id,
            date_key(row["order_date"]),
            to_datetime(row["order_date"]),
            to_text(row["status"]),
            clean_value(row["subtotal"]),
            clean_value(row["discount_amount"]),
            clean_value(row["shipping_fee"]),
            clean_value(row["total_amount"]),
            to_datetime(row["updated_at"])
        ))

    execute_many(cursor, sql, rows)

    logger.info("Orders fact loaded: %s", len(rows))


# ==========================================
# 7. ORDER ITEMS FACT
# ==========================================

def load_order_items(
    cursor,
    order_items,
    orders,
    customer_lookup,
    product_lookup
):

    logger.info("Loading order items fact...")

    order_lookup = {}

    for row in orders.to_dict("records"):

        order_id = to_text(row["order_id"])
        customer_id = to_text(row["customer_id"])

        order_lookup[order_id] = {
            "customer_key": customer_lookup.get(customer_id),
            "date_key": date_key(row["order_date"])
        }

    sql = """
        INSERT INTO fact_order_items (
            order_item_id,
            order_id,
            customer_key,
            product_key,
            order_date_key,
            quantity,
            unit_price,
            item_total
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        ON DUPLICATE KEY UPDATE
            order_id = VALUES(order_id),
            customer_key = VALUES(customer_key),
            product_key = VALUES(product_key),
            order_date_key = VALUES(order_date_key),
            quantity = VALUES(quantity),
            unit_price = VALUES(unit_price),
            item_total = VALUES(item_total)
    """

    rows = []

    for row in order_items.to_dict("records"):

        order_id = to_text(row["order_id"])
        product_id = to_text(row["product_id"])

        order_info = order_lookup.get(order_id, {})

        rows.append((
            to_text(row["order_item_id"]),
            order_id,
            order_info.get("customer_key"),
            product_lookup.get(product_id),
            order_info.get("date_key"),
            clean_value(row["quantity"]),
            clean_value(row["unit_price"]),
            clean_value(row["item_total"])
        ))

    execute_many(cursor, sql, rows)

    logger.info("Order items fact loaded: %s", len(rows))


# ==========================================
# 8. PAYMENTS FACT
# ==========================================

def load_payments(cursor, payments, payment_lookup):

    logger.info("Loading payments fact...")

    sql = """
        INSERT INTO fact_payments (
            payment_id,
            order_id,
            payment_method_key,
            payment_date_key,
            payment_date,
            payment_status,
            amount
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s)
        ON DUPLICATE KEY UPDATE
            order_id = VALUES(order_id),
            payment_method_key = VALUES(payment_method_key),
            payment_date_key = VALUES(payment_date_key),
            payment_date = VALUES(payment_date),
            payment_status = VALUES(payment_status),
            amount = VALUES(amount)
    """

    rows = []

    for row in payments.to_dict("records"):

        method = to_text(row["payment_method"])

        rows.append((
            to_text(row["payment_id"]),
            to_text(row["order_id"]),
            payment_lookup.get(method),
            date_key(row["payment_date"]),
            to_datetime(row["payment_date"]),
            to_text(row["payment_status"]),
            clean_value(row["amount"])
        ))

    execute_many(cursor, sql, rows)

    logger.info("Payments fact loaded: %s", len(rows))


# ==========================================
# 9. CLICKSTREAM FACT
# ==========================================

def load_clickstream(
    cursor,
    clickstream,
    customer_lookup,
    product_lookup,
    device_lookup,
    event_lookup
):

    logger.info("Loading clickstream fact...")

    sql = """
        INSERT INTO fact_clickstream (
            event_id,
            customer_key,
            product_key,
            device_key,
            event_type_key,
            event_date_key,
            session_id,
            event_timestamp,
            page_url,
            search_query,
            quantity,
            kafka_topic,
            kafka_partition,
            kafka_offset,
            ingestion_timestamp
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON DUPLICATE KEY UPDATE
            customer_key = VALUES(customer_key),
            product_key = VALUES(product_key),
            device_key = VALUES(device_key),
            event_type_key = VALUES(event_type_key),
            event_date_key = VALUES(event_date_key),
            session_id = VALUES(session_id),
            event_timestamp = VALUES(event_timestamp),
            page_url = VALUES(page_url),
            search_query = VALUES(search_query),
            quantity = VALUES(quantity),
            kafka_topic = VALUES(kafka_topic),
            kafka_partition = VALUES(kafka_partition),
            kafka_offset = VALUES(kafka_offset),
            ingestion_timestamp = VALUES(ingestion_timestamp)
    """

    rows = []

    for row in clickstream.to_dict("records"):

        customer_id = to_text(row["customer_id"])
        product_id = to_text(row["product_id"])
        device = to_text(row["device_type"])
        event_type = to_text(row["event_type"])

        rows.append((
            to_text(row["event_id"]),
            customer_lookup.get(customer_id),
            product_lookup.get(product_id),
            device_lookup.get(device),
            event_lookup.get(event_type),
            date_key(row["event_timestamp"]),
            to_text(row["session_id"]),
            to_datetime(row["event_timestamp"]),
            to_text(row["page_url"]),
            to_text(row["search_query"]),
            clean_value(row["quantity"]),
            to_text(row["kafka_topic"]),
            clean_value(row["kafka_partition"]),
            clean_value(row["kafka_offset"]),
            to_datetime(row["ingestion_timestamp"])
        ))

    execute_many(cursor, sql, rows)

    logger.info("Clickstream fact loaded: %s", len(rows))


# ==========================================
# 10. MAIN WAREHOUSE PIPELINE
# ==========================================

def main():

    logger.info("========================================")
    logger.info("SHOPSTREAM WAREHOUSE LOADING STARTED")
    logger.info("========================================")

    connection = None

    try:

        # Read batch datasets
        customers = read_silver("customers")
        products = read_silver("products")
        orders = read_silver("orders")
        order_items = read_silver("order_items")
        payments = read_silver("payments")

        datasets = {
            "customers": customers,
            "products": products,
            "orders": orders,
            "payments": payments
        }

        # Read streaming data
        clickstream = pd.read_parquet(CLICKSTREAM_DIR)

        logger.info(
            "Clickstream records found: %s",
            len(clickstream)
        )

        connection = get_connection()
        cursor = connection.cursor()

        # Load dimensions first
        load_customers(cursor, customers)
        load_products(cursor, products)
        load_dates(cursor, datasets)
        load_payment_methods(cursor, payments)
        load_clickstream_dimensions(cursor, clickstream)

        connection.commit()

        # Build surrogate key lookups
        customer_lookup = get_lookup(
            cursor, "dim_customer",
            "customer_key", "customer_id"
        )

        product_lookup = get_lookup(
            cursor, "dim_product",
            "product_key", "product_id"
        )

        payment_lookup = get_lookup(
            cursor, "dim_payment_method",
            "payment_method_key", "payment_method"
        )

        device_lookup = get_lookup(
            cursor, "dim_device",
            "device_key", "device_type"
        )

        event_lookup = get_lookup(
            cursor, "dim_event_type",
            "event_type_key", "event_type"
        )

        # Load facts
        load_orders(cursor, orders, customer_lookup)

        load_order_items(
            cursor,
            order_items,
            orders,
            customer_lookup,
            product_lookup
        )

        load_payments(
            cursor,
            payments,
            payment_lookup
        )

        load_clickstream(
            cursor,
            clickstream,
            customer_lookup,
            product_lookup,
            device_lookup,
            event_lookup
        )

        connection.commit()

        logger.info("========================================")
        logger.info("WAREHOUSE LOADING COMPLETED")
        logger.info("========================================")

        # Print final record counts
        tables = [
            "dim_customer",
            "dim_product",
            "dim_date",
            "dim_payment_method",
            "dim_device",
            "dim_event_type",
            "fact_orders",
            "fact_order_items",
            "fact_payments",
            "fact_clickstream"
        ]

        for table in tables:

            cursor.execute(f"SELECT COUNT(*) FROM {table}")

            count = cursor.fetchone()[0]

            logger.info("%-25s : %s", table, count)

        cursor.close()

    except Exception:

        if connection and connection.is_connected():
            connection.rollback()

        logger.exception("Warehouse loading failed")

        raise

    finally:

        if connection and connection.is_connected():
            connection.close()

            logger.info("MySQL connection closed")


if __name__ == "__main__":
    main()
