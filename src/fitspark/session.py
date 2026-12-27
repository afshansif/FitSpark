"""One place that decides how Spark is started."""
import os

from pyspark.sql import SparkSession


def get_spark(app_name: str, cores: int = 4) -> SparkSession:
    # 8 shuffle partitions instead of 200: the data is about 20,000 rows.
    # UTC keeps streaming windows from shifting with the machine's time zone.
    spark = (
        SparkSession.builder.appName(app_name)
        .master(f"local[{cores}]")
        .config("spark.driver.memory", os.environ.get("FITSPARK_DRIVER_MEMORY", "3g"))
        .config("spark.sql.shuffle.partitions", "8")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    return spark
