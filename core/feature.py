from pyspark.sql import functions as F

FEATURES_LIVE = ["score_margin", "seconds_remaining", "margin_per_minute_left", "elo_pesato",
                 "form_diff", "momentum", "possesso", "home_timeouts_left", "away_timeouts_left"]
FEATURES_RIMONTE = ["seconds_remaining", "svantaggio", "svantaggio_al_minuto", "momentum_sotto",
                    "elo_sotto", "forma_sotto", "timeout_sotto", "casa_sotto"]


def crea_feature(d):
    radice = F.sqrt(F.col("seconds_remaining") / 2880 + 0.005)
    return (d
        #.withColumn("margine_pesato", F.col("score_margin") / radice)
        .withColumn("elo_pesato", F.col("elo_diff") * radice)
        .withColumn("possesso", F.when(F.col("home_has_ball") == True, 1)
                                 .when(F.col("home_has_ball") == False, -1).otherwise(0)))


def _intervallo():
    sr = F.col("seconds_remaining")
    return F.when(sr < 180, F.floor(sr / 30)).otherwise(F.floor(sr / 60) + 3)


def _ultimo_evento(d, chiavi, cols):
    return (d.groupBy(*chiavi).agg(F.max(F.struct("_seq", *cols)).alias("r"))
             .select("game_id", "r.*"))


def dati_live(df):
    cols = ["season", "period", "seconds_remaining", "score_margin", "margin_per_minute_left", "elo_diff", "form_diff",
            "momentum", "home_has_ball", "home_timeouts_left", "away_timeouts_left", "home_win"]
    d = (df.filter(F.col("seconds_remaining") > 0)
           .withColumn("blocco", F.when(F.col("period") <= 4, 0).otherwise(F.col("period")))
           .withColumn("intervallo", _intervallo()))
    snap = _ultimo_evento(d, ["game_id", "blocco", "intervallo"], cols)
    return crea_feature(snap).withColumn("label", F.col("home_win").cast("double"))


def dati_rimonte(df, min_secondi=30, con_overtime=False):
    cols = ["seconds_remaining", "score_margin", "momentum", "margin_per_minute_left", "elo_diff",
            "form_diff", "home_timeouts_left", "away_timeouts_left", "period", "season", "home_win",
            "elapsed"]
    regolari = df.filter(F.col("period") <= 4)
    snap = _ultimo_evento(
        (df if con_overtime else regolari)
            .filter(F.col("seconds_remaining") >= min_secondi)
            .withColumn("blocco", F.when(F.col("period") <= 4, 0).otherwise(F.col("period")))
            .withColumn("intervallo", _intervallo()),
        ["game_id", "blocco", "intervallo"], cols)
    # soglia: sotto di 20 a fine 1° quarto, di 15 a fine 2°, di 10 a fine 3°
    fine_quarto = (regolari.filter(F.col("period") <= 3)
        .groupBy("game_id", "period")
        .agg(F.max(F.struct("_seq", "score_margin")).alias("r"))
        .select("game_id", "period", F.col("r.score_margin").alias("margine")))
    soglia = F.when(F.col("period") == 1, 20).when(F.col("period") == 2, 15).otherwise(10)
    situazioni = (fine_quarto.filter(F.abs("margine") >= soglia)
        .withColumn("s", F.when(F.col("margine") < 0, 1).otherwise(-1))
        .withColumn("da_secondi", 2880 - F.col("period") * 720)
        .groupBy("game_id", "s").agg(F.max("da_secondi").alias("da_secondi")))
    s = F.col("s")
    return (snap.join(situazioni, "game_id")
        .filter(F.col("seconds_remaining") <= F.col("da_secondi"))
        .select("game_id", "season", "period", "seconds_remaining", "elapsed",
            (-F.col("score_margin") * s).alias("svantaggio"),
            (-F.col("margin_per_minute_left") * s).alias("svantaggio_al_minuto"),
            (F.col("momentum") * s).alias("momentum_sotto"),
            (F.col("elo_diff") * s).alias("elo_sotto"),
            (F.col("form_diff") * s).alias("forma_sotto"),
            ((F.col("home_timeouts_left") - F.col("away_timeouts_left")) * s).alias("timeout_sotto"),
            (s == 1).cast("int").alias("casa_sotto"),
            ((s == 1) == (F.col("home_win") == 1)).cast("double").alias("label")))
