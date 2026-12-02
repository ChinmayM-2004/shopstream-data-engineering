
import os
import sys
import logging
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
os.chdir(PROJECT_ROOT)

load_dotenv(PROJECT_ROOT / ".env")

LOG_DIR = PROJECT_ROOT / "logs"
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(LOG_DIR / "data_quality.log")
    ]
)

logger = logging.getLogger(__name__)


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        database=os.getenv("MYSQL_DATABASE", "shopstream_dw"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD")
    )


# --------------------------------------------------
# DATA QUALITY CHECKS
# Each query returns the number of problematic rows.
# --------------------------------------------------

QUALITY_CHECKS = [
    (
        "Duplicate orders",
        """
        SELECT COUNT(*) FROM (
            SELECT order_id
            FROM fact_orders
            GROUP BY order_id
            HAVING COUNT(*) > 1
        ) duplicates
        """
    ),
    (
        "Duplicate order items",
        """
        SELECT COUNT(*) FROM (
            SELECT order_item_id
            FROM fact_order_items
            GROUP BY order_item_id
            HAVING COUNT(*) > 1
        ) duplicates
        """
    ),
    (
        "Duplicate payments",
        """
        SELECT COUNT(*) FROM (
            SELECT payment_id
            FROM fact_payments
            GROUP BY payment_id
            HAVING COUNT(*) > 1
        ) duplicates
        """
    ),
    (
        "Duplicate clickstream events",
        """
        SELECT COUNT(*) FROM (
            SELECT event_id
            FROM fact_clickstream
            GROUP BY event_id
            HAVING COUNT(*) > 1
        ) duplicates
        """
    ),
    (
        "Orders with missing customer keys",
        """
        SELECT COUNT(*)
        FROM fact_orders
        WHERE customer_key IS NULL
        """
    ),
    (
        "Order items with missing product keys",
        """
        SELECT COUNT(*)
        FROM fact_order_items
        WHERE product_key IS NULL
        """
    ),
    (
        "Orders with missing date keys",
        """
        SELECT COUNT(*)
        FROM fact_orders
        WHERE order_date_key IS NULL
        """
    ),
    (
        "Clickstream events with missing dimension keys",
        """
        SELECT COUNT(*)
        FROM fact_clickstream
        WHERE customer_key IS NULL
           OR product_key IS NULL
           OR device_key IS NULL
           OR event_type_key IS NULL
           OR event_date_key IS NULL
        """
    ),
    (
        "Order items referencing nonexistent orders",
        """
        SELECT COUNT(*)
        FROM fact_order_items oi
        LEFT JOIN fact_orders o
            ON oi.order_id = o.order_id
        WHERE o.order_id IS NULL
        """
    ),
    (
        "Payments referencing nonexistent orders",
        """
        SELECT COUNT(*)
        FROM fact_payments p
        LEFT JOIN fact_orders o
            ON p.order_id = o.order_id
        WHERE o.order_id IS NULL
        """
    ),
    (
        "Orders referencing nonexistent customers",
        """
        SELECT COUNT(*)
        FROM fact_orders f
        LEFT JOIN dim_customer d
            ON f.customer_key = d.customer_key
        WHERE d.customer_key IS NULL
        """
    ),
    (
        "Order items referencing nonexistent products",
        """
        SELECT COUNT(*)
        FROM fact_order_items f
        LEFT JOIN dim_product d
            ON f.product_key = d.product_key
        WHERE d.product_key IS NULL
        """
    ),
    (
        "Payments referencing nonexistent payment methods",
        """
        SELECT COUNT(*)
        FROM fact_payments f
        LEFT JOIN dim_payment_method d
            ON f.payment_method_key = d.payment_method_key
        WHERE d.payment_method_key IS NULL
        """
    ),
    (
        "Orders with invalid monetary values",
        """
        SELECT COUNT(*)
        FROM fact_orders
        WHERE subtotal < 0
           OR discount_amount < 0
           OR shipping_fee < 0
           OR total_amount < 0
        """
    ),
    (
        "Order items with invalid monetary values",
        """
        SELECT COUNT(*)
        FROM fact_order_items
        WHERE quantity <= 0
           OR unit_price < 0
           OR item_total < 0
        """
    ),
    (
        "Order total calculation mismatches",
        """
        SELECT COUNT(*)
        FROM fact_orders
        WHERE ABS(
            total_amount -
            (subtotal - discount_amount + shipping_fee)
        ) > 0.01
        """
    ),
    (
        "Order item calculation mismatches",
        """
        SELECT COUNT(*)
        FROM fact_order_items
        WHERE ABS(item_total - (quantity * unit_price)) > 0.01
        """
    )
]


# --------------------------------------------------
# RUN QUALITY CHECKS
# --------------------------------------------------

def run_quality_checks():

    connection = None
    cursor = None

    passed = 0
    failed = 0

    logger.info("=" * 65)
    logger.info("SHOPSTREAM DATA QUALITY VALIDATION STARTED")
    logger.info("=" * 65)

    try:
        connection = get_connection()
        cursor = connection.cursor()

        logger.info("Connected to MySQL successfully")
        logger.info("Database: %s", os.getenv("MYSQL_DATABASE"))

        for check_name, query in QUALITY_CHECKS:

            cursor.execute(query)
            result = cursor.fetchone()[0]

            if result == 0:
                passed += 1
                status = "PASS"
            else:
                failed += 1
                status = "FAIL"

            logger.info(
                "%-55s | %s | Problematic rows: %s",
                check_name,
                status,
                result
            )

        total = passed + failed

        logger.info("=" * 65)
        logger.info("DATA QUALITY VALIDATION SUMMARY")
        logger.info("Total checks : %s", total)
        logger.info("Passed       : %s", passed)
        logger.info("Failed       : %s", failed)
        logger.info("=" * 65)

        if failed == 0:
            logger.info("ALL DATA QUALITY CHECKS PASSED")
        else:
            logger.warning(
                "DATA QUALITY VALIDATION COMPLETED WITH FAILURES"
            )

        return failed == 0

    except mysql.connector.Error:
        logger.exception("MySQL database error")
        return False

    except Exception:
        logger.exception("Unexpected validation error")
        return False

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
            logger.info("MySQL connection closed")


# --------------------------------------------------
# MAIN
# --------------------------------------------------

if __name__ == "__main__":

    success = run_quality_checks()

    if not success:
        sys.exit(1)
