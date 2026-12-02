
from pathlib import Path

from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import DecimalType

from processing.spark_session import get_spark_session


BRONZE_DIR = Path("data/bronze")
SILVER_DIR = Path("data/silver")


# Primary key for each dataset
PRIMARY_KEYS = {
    "customers": "customer_id",
    "products": "product_id",
    "orders": "order_id",
    "order_items": "order_item_id",
    "payments": "payment_id"
}


def clean_string_columns(df: DataFrame) -> DataFrame:
    """Trim string columns and replace empty strings with null."""

    for column_name, data_type in df.dtypes:

        if data_type == "string":
            df = df.withColumn(
                column_name,
                F.when(
                    F.trim(F.col(column_name)) == "",
                    F.lit(None)
                ).otherwise(F.trim(F.col(column_name)))
            )

    return df


def remove_duplicates(df: DataFrame, primary_key: str) -> DataFrame:
    """Remove records with missing primary keys and duplicates."""

    df = df.filter(
        F.col(primary_key).isNotNull()
    )

    df = df.dropDuplicates([primary_key])

    return df


def standardize_data_types(df: DataFrame, dataset: str) -> DataFrame:
    """Convert columns into suitable data types."""

    if dataset == "customers":

        df = (
            df
            .withColumn("phone", F.col("phone").cast("string"))
            .withColumn("pincode", F.col("pincode").cast("string"))
            .withColumn(
                "signup_date",
                F.to_date("signup_date", "yyyy-MM-dd")
            )
        )

    elif dataset == "products":

        df = (
            df
            .withColumn(
                "price",
                F.col("price").cast(DecimalType(12, 2))
            )
            .withColumn(
                "stock_quantity",
                F.col("stock_quantity").cast("integer")
            )
            .withColumn(
                "created_at",
                F.to_timestamp("created_at", "yyyy-MM-dd HH:mm:ss")
            )
        )

    elif dataset == "orders":

        df = (
            df
            .withColumn(
                "order_date",
                F.to_timestamp("order_date", "yyyy-MM-dd HH:mm:ss")
            )
            .withColumn(
                "updated_at",
                F.to_timestamp("updated_at", "yyyy-MM-dd HH:mm:ss")
            )
            .withColumn(
                "subtotal",
                F.col("subtotal").cast(DecimalType(12, 2))
            )
            .withColumn(
                "discount_amount",
                F.col("discount_amount").cast(DecimalType(12, 2))
            )
            .withColumn(
                "shipping_fee",
                F.col("shipping_fee").cast(DecimalType(12, 2))
            )
            .withColumn(
                "total_amount",
                F.col("total_amount").cast(DecimalType(12, 2))
            )
        )

    elif dataset == "order_items":

        df = (
            df
            .withColumn("quantity", F.col("quantity").cast("integer"))
            .withColumn(
                "unit_price",
                F.col("unit_price").cast(DecimalType(12, 2))
            )
            .withColumn(
                "item_total",
                F.col("item_total").cast(DecimalType(12, 2))
            )
        )

    elif dataset == "payments":

        df = (
            df
            .withColumn(
                "amount",
                F.col("amount").cast(DecimalType(12, 2))
            )
            .withColumn(
                "payment_date",
                F.to_timestamp("payment_date", "yyyy-MM-dd HH:mm:ss")
            )
        )

    return df


def transform_dataset(spark, dataset: str) -> DataFrame:
    """Apply Silver transformations to one Bronze dataset."""

    bronze_path = BRONZE_DIR / f"{dataset}.parquet"

    if not bronze_path.exists():
        raise FileNotFoundError(
            f"Bronze dataset not found: {bronze_path}"
        )

    print(f"\nProcessing dataset: {dataset}")

    df = spark.read.parquet(str(bronze_path))

    original_count = df.count()

    print("Original records:", original_count)

    # Step 1: Clean string columns
    df = clean_string_columns(df)

    # Step 2: Remove null primary keys and duplicates
    primary_key = PRIMARY_KEYS[dataset]
    df = remove_duplicates(df, primary_key)

    # Step 3: Standardize data types
    df = standardize_data_types(df, dataset)

    cleaned_count = df.count()

    # Step 4: Save Silver dataset
    output_path = SILVER_DIR / dataset

    df.write.mode("overwrite").parquet(str(output_path))

    print("Cleaned records:", cleaned_count)
    print("Records removed:", original_count - cleaned_count)
    print("Saved to:", output_path)

    print("Final schema:")
    df.printSchema()

    return df


def main():

    spark = get_spark_session()

    SILVER_DIR.mkdir(parents=True, exist_ok=True)

    datasets = [
        "customers",
        "products",
        "orders",
        "order_items",
        "payments"
    ]

    try:

        print("\n================================")
        print("SHOPSTREAM SILVER TRANSFORMATION")
        print("================================")

        silver_dataframes = {}

        for dataset in datasets:

            silver_df = transform_dataset(
                spark,
                dataset
            )

            silver_dataframes[dataset] = silver_df

        print("\n================================")
        print("SILVER TRANSFORMATION COMPLETED")
        print("================================")

        print("\nFinal Silver Record Counts:")

        for dataset, df in silver_dataframes.items():
            print(f"{dataset}: {df.count()} records")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
