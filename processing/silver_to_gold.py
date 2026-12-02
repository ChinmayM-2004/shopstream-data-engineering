
from pathlib import Path

from pyspark.sql import functions as F

from processing.spark_session import get_spark_session


SILVER_DIR = Path("data/silver")
GOLD_DIR = Path("data/gold")


def load_silver(spark, dataset):

    path = SILVER_DIR / dataset

    if not path.exists():
        raise FileNotFoundError(f"Silver dataset missing: {path}")

    return spark.read.parquet(str(path))


def save_gold(df, dataset):

    output_path = GOLD_DIR / dataset

    df.write.mode("overwrite").parquet(str(output_path))

    print(f"\nGold dataset saved: {output_path}")
    print("Records:", df.count())

    df.show(10, truncate=False)


def create_daily_sales(orders):

    return (
        orders
        .filter(F.col("status") != "Cancelled")
        .groupBy(F.to_date("order_date").alias("order_day"))
        .agg(
            F.countDistinct("order_id").alias("total_orders"),
            F.sum("total_amount").alias("total_revenue"),
            F.avg("total_amount").alias("average_order_value")
        )
        .orderBy("order_day")
    )


def create_monthly_sales(orders):

    return (
        orders
        .filter(F.col("status") != "Cancelled")
        .groupBy(
            F.date_format("order_date", "yyyy-MM").alias("sales_month")
        )
        .agg(
            F.countDistinct("order_id").alias("total_orders"),
            F.sum("total_amount").alias("total_revenue"),
            F.avg("total_amount").alias("average_order_value")
        )
        .orderBy("sales_month")
    )


def create_product_performance(order_items, products, orders):

    # Identify orders that are not cancelled
    valid_orders = (
        orders
        .filter(F.col("status") != "Cancelled")
        .select("order_id")
        .distinct()
    )

    # Keep only order items belonging to valid orders
    valid_order_items = (
        order_items
        .join(valid_orders, "order_id", "inner")
    )

    return (
        valid_order_items
        .join(products, "product_id", "inner")
        .groupBy(
            "product_id",
            "product_name",
            "category",
            "brand"
        )
        .agg(
            F.sum("quantity").alias("units_sold"),
            F.sum("item_total").alias("total_revenue"),
            F.countDistinct("order_id").alias("total_orders")
        )
        .orderBy(F.desc("total_revenue"))
    )


def create_customer_analytics(orders, customers):

    return (
        orders
        .filter(F.col("status") != "Cancelled")
        .groupBy("customer_id")
        .agg(
            F.countDistinct("order_id").alias("total_orders"),
            F.sum("total_amount").alias("lifetime_spending"),
            F.avg("total_amount").alias("average_order_value"),
            F.max("order_date").alias("last_order_date")
        )
        .join(customers, "customer_id", "inner")
        .select(
            "customer_id",
            "customer_name",
            "city",
            "state",
            "total_orders",
            "lifetime_spending",
            "average_order_value",
            "last_order_date"
        )
        .orderBy(F.desc("lifetime_spending"))
    )


def create_payment_analytics(payments):

    return (
        payments
        .groupBy("payment_method", "payment_status")
        .agg(
            F.count("payment_id").alias("total_transactions"),
            F.sum("amount").alias("total_amount"),
            F.avg("amount").alias("average_payment_amount")
        )
        .orderBy("payment_method", "payment_status")
    )


def main():

    spark = get_spark_session()

    GOLD_DIR.mkdir(parents=True, exist_ok=True)

    try:

        print("\n================================")
        print("SHOPSTREAM GOLD TRANSFORMATION")
        print("================================")

        customers = load_silver(spark, "customers")
        products = load_silver(spark, "products")
        orders = load_silver(spark, "orders")
        order_items = load_silver(spark, "order_items")
        payments = load_silver(spark, "payments")

        gold_datasets = {
            "daily_sales": create_daily_sales(orders),

            "monthly_sales": create_monthly_sales(orders),

            "product_performance": create_product_performance(
                order_items, products, orders
            ),

            "customer_analytics": create_customer_analytics(
                orders, customers
            ),

            "payment_analytics": create_payment_analytics(payments)
        }

        for dataset_name, df in gold_datasets.items():

            print(f"\nProcessing: {dataset_name}")

            save_gold(df, dataset_name)

        print("\n================================")
        print("GOLD TRANSFORMATION COMPLETED")
        print("================================")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
