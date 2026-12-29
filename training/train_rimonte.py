from pyspark.sql import functions as F
from pyspark.ml.evaluation import (BinaryClassificationEvaluator,
                                   MulticlassClassificationEvaluator)
from config import MODELLO_RIMONTE
from core.spark import crea_spark, leggi_dati
from core.feature import dati_rimonte, FEATURES_RIMONTE
from core.modelli import dividi, addestra

df = leggi_dati(crea_spark())
train, test = dividi(dati_rimonte(df))

for nome, d in [("train", train), ("test", test)]:
    print(nome)
    d.agg(F.count("*").alias("righe"), F.countDistinct("game_id").alias("partite"),
          F.countDistinct(F.when(F.col("label") == 1, F.col("game_id"))).alias("partite_rimontate"),
          F.round(F.avg("label") * 100, 1).alias("pct_righe_rimontate")).show()

modello = addestra(train, FEATURES_RIMONTE)
print("AUC media per configurazione:", modello.avgMetrics)

auc = BinaryClassificationEvaluator()
for nome, d in [("test", test), ("training", train)]:
    pred = modello.transform(d)
    print(f"AUC on {nome} data", auc.evaluate(pred))
    for metrica in ["accuracy", "f1", "weightedPrecision", "weightedRecall"]:
        ev = MulticlassClassificationEvaluator(metricName=metrica)
        print(f"{metrica} on {nome} data", ev.evaluate(pred))

(modello.transform(test)
    .select("game_id", "seconds_remaining", "svantaggio", "probability", "prediction", "label")
    .orderBy("game_id", F.desc("seconds_remaining")).show(60, truncate=False))

modello.bestModel.write().overwrite().save(MODELLO_RIMONTE)
