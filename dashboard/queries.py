
import os
from pathlib import Path

import mysql.connector
import pandas as pd
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


def get_connection():
    """Create a connection to the ShopStream MySQL warehouse."""

    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        database=os.getenv("MYSQL_DATABASE", "shopstream_dw"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
    )


def fetch_dataframe(query, params=None):
    """Execute a SQL query and return its result as a DataFrame."""

    connection = get_connection()

    try:
        return pd.read_sql_query(
            query,
            connection,
            params=params
        )
    finally:
        connection.close()


def get_date_bounds():
    query = """
        SELECT
            MIN(activity_date) AS min_date,
            MAX(activity_date) AS max_date
        FROM (
            SELECT DATE(order_date) AS activity_date
            FROM fact_orders
            WHERE order_status <> 'Cancelled'

            UNION ALL

            SELECT DATE(event_timestamp) AS activity_date
            FROM fact_clickstream
        ) AS activity_dates
    """

    df = fetch_dataframe(query)

    if df.empty or pd.isna(df.iloc[0]["min_date"]):
        raise ValueError("No activity dates found in the warehouse.")

    return (
        pd.to_datetime(df.iloc[0]["min_date"]).date(),
        pd.to_datetime(df.iloc[0]["max_date"]).date()
    )


def get_overview(start_date, end_date):
    query = """
        SELECT
            COUNT(DISTINCT order_id) AS total_orders,
            COALESCE(SUM(total_amount), 0) AS total_sales,
            COALESCE(AVG(total_amount), 0) AS average_order_value,
            COUNT(DISTINCT customer_id) AS active_customers
        FROM fact_orders
        WHERE order_status <> 'Cancelled'
          AND DATE(order_date) BETWEEN %s AND %s
    """

    return fetch_dataframe(query, (start_date, end_date))


def get_sales_trend(start_date, end_date):
    query = """
        SELECT
            DATE(order_date) AS order_date,
            COUNT(DISTINCT order_id) AS total_orders,
            SUM(total_amount) AS total_sales
        FROM fact_orders
        WHERE order_status <> 'Cancelled'
          AND DATE(order_date) BETWEEN %s AND %s
        GROUP BY DATE(order_date)
        ORDER BY order_date
    """

    return fetch_dataframe(query, (start_date, end_date))


def get_monthly_sales(start_date, end_date):
    query = """
        SELECT
            d.year,
            d.month,
            d.month_name,
            COUNT(DISTINCT f.order_id) AS total_orders,
            SUM(f.total_amount) AS total_sales
        FROM fact_orders f
        JOIN dim_date d
            ON f.order_date_key = d.date_key
        WHERE f.order_status <> 'Cancelled'
          AND d.full_date BETWEEN %s AND %s
        GROUP BY d.year, d.month, d.month_name
        ORDER BY d.year, d.month
    """

    return fetch_dataframe(query, (start_date, end_date))


def get_order_status(start_date, end_date):
    query = """
        SELECT
            order_status,
            COUNT(*) AS order_count
        FROM fact_orders
        WHERE DATE(order_date) BETWEEN %s AND %s
        GROUP BY order_status
        ORDER BY order_count DESC
    """

    return fetch_dataframe(query, (start_date, end_date))


def get_product_performance(start_date, end_date):
    query = """
        SELECT
            p.product_name,
            p.category,
            p.brand,
            SUM(oi.quantity) AS units_sold,
            SUM(oi.item_total) AS product_sales,
            COUNT(DISTINCT oi.order_id) AS total_orders
        FROM fact_order_items oi
        JOIN fact_orders o
            ON oi.order_id = o.order_id
        JOIN dim_product p
            ON oi.product_key = p.product_key
        WHERE o.order_status <> 'Cancelled'
          AND DATE(o.order_date) BETWEEN %s AND %s
        GROUP BY
            p.product_key,
            p.product_name,
            p.category,
            p.brand
        ORDER BY product_sales DESC
    """

    return fetch_dataframe(query, (start_date, end_date))


def get_customer_performance(start_date, end_date):
    query = """
        SELECT
            c.customer_id,
            c.customer_name,
            c.city,
            c.state,
            COUNT(DISTINCT o.order_id) AS total_orders,
            SUM(o.total_amount) AS lifetime_sales,
            AVG(o.total_amount) AS average_order_value
        FROM dim_customer c
        JOIN fact_orders o
            ON c.customer_key = o.customer_key
        WHERE o.order_status <> 'Cancelled'
          AND DATE(o.order_date) BETWEEN %s AND %s
        GROUP BY
            c.customer_key,
            c.customer_id,
            c.customer_name,
            c.city,
            c.state
        ORDER BY lifetime_sales DESC
    """

    return fetch_dataframe(query, (start_date, end_date))


def get_customer_cities(start_date, end_date):
    query = """
        SELECT
            c.city,
            COUNT(DISTINCT c.customer_key) AS customers,
            SUM(o.total_amount) AS total_sales
        FROM dim_customer c
        JOIN fact_orders o
            ON c.customer_key = o.customer_key
        WHERE o.order_status <> 'Cancelled'
          AND DATE(o.order_date) BETWEEN %s AND %s
        GROUP BY c.city
        ORDER BY total_sales DESC
    """

    return fetch_dataframe(query, (start_date, end_date))


def get_payment_analytics(start_date, end_date):
    query = """
        SELECT
            pm.payment_method,
            p.payment_status,
            COUNT(*) AS transaction_count,
            SUM(p.amount) AS total_amount
        FROM fact_payments p
        JOIN dim_payment_method pm
            ON p.payment_method_key = pm.payment_method_key
        LEFT JOIN dim_date d
            ON p.payment_date_key = d.date_key
        WHERE DATE(p.payment_date) BETWEEN %s AND %s
        GROUP BY pm.payment_method, p.payment_status
        ORDER BY pm.payment_method, transaction_count DESC
    """

    return fetch_dataframe(query, (start_date, end_date))


def get_payment_summary(start_date, end_date):
    query = """
        SELECT
            COUNT(*) AS total_transactions,
            SUM(CASE WHEN payment_status = 'Success' THEN 1 ELSE 0 END)
                AS successful_transactions,
            SUM(CASE WHEN payment_status = 'Failed' THEN 1 ELSE 0 END)
                AS failed_transactions,
            SUM(CASE WHEN payment_status = 'Refunded' THEN 1 ELSE 0 END)
                AS refunded_transactions
        FROM fact_payments
        WHERE DATE(payment_date) BETWEEN %s AND %s
    """

    return fetch_dataframe(query, (start_date, end_date))


def get_event_analytics(start_date, end_date):
    query = """
        SELECT
            e.event_type,
            COUNT(*) AS event_count
        FROM fact_clickstream f
        JOIN dim_event_type e
            ON f.event_type_key = e.event_type_key
        WHERE DATE(f.event_timestamp) BETWEEN %s AND %s
        GROUP BY e.event_type
        ORDER BY event_count DESC
    """

    return fetch_dataframe(query, (start_date, end_date))


def get_device_analytics(start_date, end_date):
    query = """
        SELECT
            d.device_type,
            COUNT(*) AS event_count,
            COUNT(DISTINCT f.session_id) AS total_sessions
        FROM fact_clickstream f
        JOIN dim_device d
            ON f.device_key = d.device_key
        WHERE DATE(f.event_timestamp) BETWEEN %s AND %s
        GROUP BY d.device_type
        ORDER BY event_count DESC
    """

    return fetch_dataframe(query, (start_date, end_date))


def get_clickstream_summary(start_date, end_date):
    query = """
        SELECT
            COUNT(*) AS total_events,
            COUNT(DISTINCT session_id) AS total_sessions,
            COUNT(DISTINCT customer_key) AS active_visitors
        FROM fact_clickstream
        WHERE DATE(event_timestamp) BETWEEN %s AND %s
    """

    return fetch_dataframe(query, (start_date, end_date))
