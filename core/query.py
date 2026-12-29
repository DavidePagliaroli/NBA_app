from pyspark.sql import functions as F
from config import SOGLIA_SFAVORITA

PARTITA = ["game_id", "season", "game_date", "home_team", "away_team"]


def finali(df):
    """Punteggio finale di ogni partita."""
    return (df.filter((F.col("actionType") == "period") & (F.col("subType") == "end"))
        .groupBy("game_id")
        .agg(F.max(F.struct("period", "season", "game_date", "home_team", "away_team",
                            "score_home", "score_away", "score_margin")).alias("last"))
        .select("game_id", "last.*")
        .withColumn("total_pts", F.col("score_home") + F.col("score_away"))
        .withColumn("final_diff", F.abs("score_margin")))


def vantaggi_sprecati(df):
    """Due tabelle: la casa era avanti e ha perso; l'ospite era avanti e ha perso."""
    leads = df.groupBy(*PARTITA).agg(
        F.max("score_margin").alias("max_margin"), F.min("score_margin").alias("min_margin"),
        F.max("score_home").alias("pts_home"), F.max("score_away").alias("pts_away"),
        F.first("home_win").alias("home_win"))
    cols = ["season", "game_date", "home_team", "away_team", "pts_home", "pts_away"]
    casa = leads.filter("home_win = 0").select(*cols, "max_margin").orderBy(F.desc("max_margin"))
    ospite = leads.filter("home_win = 1").select(*cols, "min_margin").orderBy("min_margin")
    return casa, ospite


def favorite_sconfitte(df):
    """Restituisce (tutte le partite, partite in cui la favorita ha perso)."""
    pre = df.groupBy(*PARTITA).agg(
        F.first("elo_home_win_prob").alias("p_home"), F.first("home_win").alias("home_win"),
        F.max("score_home").alias("pts_home"), F.max("score_away").alias("pts_away"))
    p, s = F.col("p_home"), SOGLIA_SFAVORITA
    upsets = (pre
        .withColumn("favorita", F.when(p > 0.5, F.col("home_team")).otherwise(F.col("away_team")))
        .withColumn("prob_favorita", F.round(F.greatest("p_home", 1 - p), 3))
        .filter(((p > s) & (F.col("home_win") == 0)) | ((p < 1 - s) & (F.col("home_win") == 1)))
        .orderBy(F.desc("prob_favorita")))
    return pre, upsets


def clutch_squadre(df):
    games = (df.filter((F.col("period") >= 4) & (F.col("clock_seconds") <= 300)
                       & (F.abs("score_margin") <= 5))
        .select("game_id", "season", "home_team", "away_team", "home_win").distinct())
    casa = games.select("season", F.col("home_team").alias("team"), F.col("home_win").alias("win"))
    ospite = games.select("season", F.col("away_team").alias("team"),
                          (1 - F.col("home_win")).alias("win"))
    return (casa.unionAll(ospite).groupBy("season", "team")
        .agg(F.count("*").alias("partite_clutch"), F.sum("win").alias("vittorie"),
             F.round(F.avg("win") * 100, 1).alias("pct_vittorie"))
        .orderBy(F.desc("pct_vittorie")))


def _canestri(df):
    """Canestri e tiri liberi segnati."""
    return df.filter((F.col("actionType") == "Made Shot") |
                     ((F.col("actionType") == "Free Throw") & ~F.col("description").startswith("MISS")))


def _punti():
    return F.when(F.col("actionType") == "Free Throw", 1).otherwise(F.col("shotValue"))


def _rimbalzi(df):
    return (df.filter((F.col("actionType") == "Rebound") & F.col("description").contains(" REBOUND"))
        .withColumn("nome", F.regexp_extract("description", r"^(.*?) REBOUND", 1))
        .select("season", "teamId", "personId", "nome", "game_id"))


def _nomi(df):
    return _rimbalzi(df).groupBy("personId").agg(F.first("nome").alias("giocatore"))


def clutch_giocatori(df):
    scored = (_canestri(df).withColumn("punti", _punti())
        # margine prima del canestro
        .withColumn("margine_prima",
                    F.when(F.col("teamId") == F.col("home_team_id"),
                           F.col("score_margin") - F.col("punti"))
                     .otherwise(F.col("score_margin") + F.col("punti"))))
    return (scored.filter((F.col("period") >= 4) & (F.col("clock_seconds") <= 300)
                          & (F.abs("margine_prima") <= 5))
        .groupBy("season", "personId")
        .agg(F.sum("punti").alias("punti_clutch"), F.countDistinct("game_id").alias("partite"),
             F.sum((F.col("punti") == 3).cast("int")).alias("triple"),
             F.sum((F.col("punti") == 1).cast("int")).alias("liberi"))
        .join(_nomi(df), "personId", "left")
        .orderBy(F.desc("punti_clutch")))


def vittorie(df):
    """Vittorie per squadra, divise per stagione, con il totale."""
    games = df.select("game_id", "season", "home_team", "away_team", "home_win").distinct()
    wins = games.select("season", F.when(F.col("home_win") == 1, F.col("home_team"))
                        .otherwise(F.col("away_team")).alias("team"))
    return (wins.groupBy("team").pivot("season").count()
        .join(wins.groupBy("team").agg(F.count("*").alias("totale")), "team")
        .orderBy(F.desc("totale")))


def statistiche_giocatori(df):
    """Partite, punti, rimbalzi e assist per giocatore e stagione."""
    reb = _rimbalzi(df)
    nomi = _nomi(df)
    # (stagione, squadra, nome) -> personId; per gli omonimi vince chi ha più rimbalzi
    chiavi = (reb.groupBy("season", "teamId", "nome", "personId").count()
        .groupBy("season", "teamId", "nome")
        .agg(F.max(F.struct("count", "personId")).alias("m"))
        .select("season", "teamId", "nome", F.col("m.personId").alias("personId")))
    partite = (df.join(nomi.select("personId"), "personId")
        .groupBy("season", "personId").agg(F.countDistinct("game_id").alias("partite")))
    punti = _canestri(df).groupBy("season", "personId").agg(F.sum(_punti()).alias("punti"))
    rimbalzi = reb.groupBy("season", "personId").agg(F.count("*").alias("rimbalzi"))
    assist = (df.filter(F.col("actionType") == "Made Shot")
        .select("season", "teamId",
                F.regexp_extract("description", r"\(([^()]*?) \d+ AST\)", 1).alias("nome"))
        .filter(F.col("nome") != "")
        .join(chiavi, ["season", "teamId", "nome"])
        .groupBy("season", "personId").agg(F.count("*").alias("assist")))
    stats = partite.join(nomi, "personId")
    for t in [punti, rimbalzi, assist]:
        stats = stats.join(t, ["season", "personId"], "left")
    return stats.fillna(0, subset=["punti", "rimbalzi", "assist"])


def totali_giocatori(stats):
    """Totali e medie sulle 5 stagioni."""
    voci = ["punti", "rimbalzi", "assist", "partite"]
    totali = stats.groupBy("personId", "giocatore").agg(*[F.sum(c).alias(c) for c in voci])
    for c in voci[:3]:
        totali = totali.withColumn(f"media_{c}", F.round(F.col(c) / F.col("partite"), 1))
    return totali


def rimonte_per_quarto(df):
    return (df.filter((F.col("actionType") == "period") & (F.col("subType") == "end")
                      & (F.col("period") <= 3) & (F.col("score_margin") != 0))
        .withColumn("fascia", F.when(F.abs("score_margin") >= 20, "20+")
                               .when(F.abs("score_margin") >= 10, "10-19").otherwise("01-09"))
        .withColumn("rimonta", ((F.col("score_margin") > 0) != (F.col("home_win") == 1)).cast("int"))
        .groupBy("period", "fascia")
        .agg(F.count("*").alias("casi"), F.round(F.avg("rimonta") * 100, 1).alias("pct_rimonte"))
        .orderBy("period", "fascia"))


def rimonte_15(df):
    """Partite vinte dopo essere stati sotto di almeno 15 punti."""
    games = df.groupBy("game_id", "season", "home_team", "away_team", "home_win").agg(
        F.min("score_margin").alias("min_m"), F.max("score_margin").alias("max_m"))
    casa = F.col("home_win") == 1
    return (games
        .filter((casa & (F.col("min_m") <= -15)) | ((F.col("home_win") == 0) & (F.col("max_m") >= 15)))
        .withColumn("rimonta_di", F.when(casa, F.col("home_team")).otherwise(F.col("away_team")))
        .withColumn("subita_da", F.when(casa, F.col("away_team")).otherwise(F.col("home_team"))))
