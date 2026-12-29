"""Caricamento e cache condivisi dalle pagine."""
from pathlib import Path
import streamlit as st
from pyspark.sql import functions as F
from config import TEST_SEASON
from core import query as q, modelli
from core.spark import crea_spark, leggi_dati
from pyspark.sql import SparkSession
TUTTE = "Tutte"
"""
Ponte tra l'interfaccia streamlit e spark
avvio delle cache per conservare data frame e tabelle pandas evitando che
ad ogni interazione vengano effettuati vli stessi calcoli
"""

@st.cache_resource(show_spinner="Avvio di Spark…")
def dati():
    # la memoria va impostata prima che Spark si avvii
    SparkSession.builder.config("spark.driver.memory", "4g").getOrCreate()
    return leggi_dati(crea_spark())

@st.cache_resource(show_spinner="Carico il modello…")
def _carica(percorso):
    return modelli.carica(percorso)


def modello(percorso):
    if not Path(percorso).exists():
        st.error(f"Modello non trovato in {percorso}: lancia prima l'addestramento.")
        st.stop()
    return _carica(percorso)



#se sull'interfaccia selezioniamo tutte le stagioni si ritorna tutto il dataframe
#altrimenti si seleziona solo una colonna
def filtra(stagione):
    return dati() if stagione == TUTTE else dati().filter(F.col("season") == stagione)

#vengono estratti i valori distinti della colonna season 
#2021-2022, 2022.2023 ecc ecc
@st.cache_data
def stagioni():
    return sorted((r["season"] for r in dati().select("season").distinct().collect()), reverse=True)


#necessario per il menù a tendina per la scelta delle stagioni
def scegli_stagione(tutte=True):
    voci = ([TUTTE] if tutte else []) + stagioni()
    inizio = voci.index(TEST_SEASON) if not tutte and TEST_SEASON in voci else 0
    return st.selectbox("Stagione", voci, index=inizio)


#esegue le query filtrate per stagione
#le query sono in core/query.py, restituisce tabelle pandas
@st.cache_data(show_spinner="Calcolo con Spark…")
def esegui(nome, stagione):
    d = filtra(stagione)
    if nome == "giocatori": #caso particolare del metodo per eseguire le query relative ai giocatori
        return q.totali_giocatori(q.statistiche_giocatori(d)).toPandas()
    r = getattr(q, nome)(d)
    return tuple(x.toPandas() for x in r) if isinstance(r, tuple) else r.toPandas()


#estrae le partite univoche della stagione, le converte in tabelle pandas e le ordina cronologicamente
@st.cache_data
def elenco_partite(stagione):
    cols = ["game_id", "game_date", "home_team", "away_team"]
    t = filtra(stagione).select(*cols).distinct().toPandas().sort_values(["game_date", "game_id"])
    t["nome"] = t.game_date.astype(str).str[:10] + "  " + t.home_team + " - " + t.away_team
    return t.set_index("game_id")
