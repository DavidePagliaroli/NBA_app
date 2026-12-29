import plotly.express as px
import streamlit as st
from pyspark.ml.functions import vector_to_array
from comuni import filtra, modello, scegli_stagione, elenco_partite
from config import MODELLO_RIMONTE, TEST_SEASON
from core.feature import dati_rimonte

st.title("Studio delle rimonte")
st.caption("Squadre sotto di 20, 15 o 10 punti alla fine del 1°, 2° o 3° quarto")
stagione = scegli_stagione(tutte=False)
if stagione != TEST_SEASON:
    st.caption("Stagione usata per l'addestramento: il modello ha già visto queste partite.")


@st.cache_data(show_spinner="Applico il modello…")
def previsioni(s):
    return (modello(MODELLO_RIMONTE).transform(dati_rimonte(filtra(s), con_overtime=True))
        .withColumn("prob", vector_to_array("probability")[1])
        .select("game_id", "casa_sotto", "elapsed", "svantaggio", "prob", "label")
        .toPandas())


pred = previsioni(stagione).sort_values("elapsed")
casi = (pred.groupby(["game_id", "casa_sotto"], as_index=False)
        .agg(svantaggio=("svantaggio", "first"), prob_iniziale=("prob", "first"),
             prob_minima=("prob", "min"), rimonta=("label", "max")))
casi = casi.join(elenco_partite(stagione), on="game_id")
casi["squadra"] = casi.home_team.where(casi.casa_sotto == 1, casi.away_team)

a, b, c = st.columns(3)
a.metric("Situazioni di rimonta", len(casi))
b.metric("Rimonte riuscite", f"{int(casi.rimonta.sum())} ({casi.rimonta.mean():.1%})")
c.metric("Probabilità media iniziale", f"{casi.prob_iniziale.mean():.1%}")

st.subheader("Le rimonte più improbabili")
st.dataframe(casi[casi.rimonta == 1].sort_values("prob_minima").head(10)
             [["nome", "squadra", "svantaggio", "prob_iniziale", "prob_minima"]],
             hide_index=True,
             column_config={k: st.column_config.NumberColumn(format="percent")
                            for k in ["prob_iniziale", "prob_minima"]})

st.subheader("Probabilità di rimonta in una partita")
ordinati = casi.sort_values(["rimonta", "prob_minima"], ascending=[False, True]).reset_index(drop=True)
i = st.selectbox("Partita e squadra in svantaggio", ordinati.index,
                 format_func=lambda i: f"{ordinati.nome[i]}  ({ordinati.squadra[i]})")
scelta = ordinati.loc[i]
t = pred[(pred.game_id == scelta.game_id) & (pred.casa_sotto == scelta.casa_sotto)].copy()
t["minuto"] = t.elapsed / 60
t["probabilità (%)"] = t.prob * 100
st.plotly_chart(px.line(t, x="minuto", y="probabilità (%)", hover_data=["svantaggio"],
                        range_y=[0, 100], line_shape="hv"))
st.write("Rimonta riuscita" if scelta.rimonta == 1 else "Rimonta non riuscita")
if t.minuto.max() > 48:
    st.caption("Oltre il 48° minuto (overtime) le probabilità sono indicative: "
               "il modello è addestrato solo sui tempi regolamentari.")
