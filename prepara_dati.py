"""Unisce i file delle 5 stagioni"""
from config import CARTELLA_DATI, DATASET
from core.spark import crea_spark

spark = crea_spark()
spark.read.parquet(f"{CARTELLA_DATI}/features_*.parquet").write.mode("overwrite").parquet(DATASET)
spark.read.parquet(DATASET).groupBy("season").count().orderBy("season").show()
