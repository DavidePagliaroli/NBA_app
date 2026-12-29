from pyspark.sql import SparkSession
from config import DATASET


def crea_spark():
    spark = SparkSession.builder.appName("NBA").getOrCreate()
    spark.conf.set("spark.sql.shuffle.partitions", 8)
    return spark


def leggi_dati(spark):
    return spark.read.parquet(DATASET)
