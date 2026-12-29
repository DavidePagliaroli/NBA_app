from pyspark.sql import functions as F
from pyspark.ml.evaluation import (BinaryClassificationEvaluator,
                                   MulticlassClassificationEvaluator)
from pyspark.ml.functions import vector_to_array
from config import MODELLO_LIVE
from core.spark import crea_spark, leggi_dati
from core.feature import dati_live, FEATURES_LIVE
from core.modelli import dividi, addestra

df = leggi_dati(crea_spark())
train, test = dividi(dati_live(df))
modello = addestra(train, FEATURES_LIVE)
print("AUC media per configurazione:", modello.avgMetrics)

pred = modello.transform(test).cache()
auc = BinaryClassificationEvaluator()
accuracy = MulticlassClassificationEvaluator(metricName="accuracy")
periodo = F.col("period")
fasi = [("tutta la partita", F.lit(True))] + \
       [(f"{n}° quarto", periodo == n) for n in range(1, 5)] + [("overtime", periodo > 4)]
for nome, condizione in fasi:
    parte = pred.filter(condizione)
    if parte.select("label").distinct().count() == 2:
        print(f"{nome}: AUC {auc.evaluate(parte):.3f}, accuracy {accuracy.evaluate(parte):.3f}")

# calibrazione
(pred.withColumn("p", vector_to_array("probability")[1])
     .withColumn("fascia", F.least(F.floor(F.col("p") * 10), F.lit(9)) / 10)
     .groupBy("fascia")
     .agg(F.count("*").alias("righe"), F.round(F.avg("p"), 3).alias("prevista"),
          F.round(F.avg("label"), 3).alias("reale"))
     .orderBy("fascia").show())

modello.bestModel.write().overwrite().save(MODELLO_LIVE)
