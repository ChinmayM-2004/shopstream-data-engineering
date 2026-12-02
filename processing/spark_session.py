
from pyspark.sql import SparkSession


def get_spark_session():

    spark = (
        SparkSession.builder
        .appName("ShopStream Data Engineering Platform")
        .master("local[*]")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.sql.adaptive.enabled", "true")
        .config("spark.driver.memory", "2g")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("WARN")

    return spark


if __name__ == "__main__":

    spark = get_spark_session()

    print("================================")
    print("ShopStream Spark Session Started")
    print("Spark Version:", spark.version)
    print("Master:", spark.sparkContext.master)
    print("================================")

    spark.stop()
