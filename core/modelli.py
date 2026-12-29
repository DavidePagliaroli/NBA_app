from pyspark.sql import functions as F
from pyspark.ml import Pipeline, PipelineModel
from pyspark.ml.classification import LogisticRegression
from pyspark.ml.evaluation import BinaryClassificationEvaluator
from pyspark.ml.feature import VectorAssembler
from pyspark.ml.functions import vector_to_array
from pyspark.ml.tuning import CrossValidator, ParamGridBuilder
from config import TEST_SEASON
from core.feature import crea_feature


def dividi(data):
    """Train con un fold per stagione, test sulla stagione TEST_SEASON."""
    train = (data.filter(F.col("season") < TEST_SEASON)
        .withColumn("fold", F.substring("season", 1, 4).cast("int") - 2021).cache())
    return train, data.filter(F.col("season") == TEST_SEASON).cache()


def addestra(train, features):
    assembler = VectorAssembler(inputCols=features, outputCol="features")
    lr = LogisticRegression()
    griglia = (ParamGridBuilder()
        .addGrid(lr.maxIter, [10, 100])
        .addGrid(lr.regParam, [0.1, 0.01, 0.001, 0.0001]).build())
    cv = (CrossValidator()
        .setEstimator(Pipeline().setStages([assembler, lr]))
        .setEstimatorParamMaps(griglia)
        .setEvaluator(BinaryClassificationEvaluator())
        .setNumFolds(4).setFoldCol("fold"))
    return cv.fit(train)


def carica(percorso):
    return PipelineModel.load(percorso)


def probabilita_partita(df, game_id, modello):
    """Probabilità di vittoria della casa, evento per evento."""
    partita = crea_feature(df.filter(F.col("game_id") == game_id))
    return (modello.transform(partita)
        .withColumn("prob_casa", vector_to_array("probability")[1])
        .select("_seq", "period", "elapsed", "seconds_remaining",
                "score_home", "score_away", "prob_casa")
        .orderBy("_seq"))
