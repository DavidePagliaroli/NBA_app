def riepilogo(df):
    righe = df.count()
    partite = df.select("game_id").distinct().count()
    return {"eventi": righe, "partite": partite, "eventi_per_partita": round(righe / partite, 1)}


def valori_distinti(df, colonna):
    """Per esempio "actionType" o "subType"."""
    return df.select(colonna).distinct()
