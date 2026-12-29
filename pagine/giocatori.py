import plotly.express as px
import streamlit as st
from comuni import TUTTE, scegli_stagione, esegui

st.title("Classifiche giocatori")
stagione = scegli_stagione()
generali, clutch = st.tabs(["Punti, rimbalzi, assist", "Clutch time"])

with generali:
    a, b = st.columns(2)
    voce = a.radio("Statistica", ["punti", "rimbalzi", "assist"], horizontal=True)
    tipo = b.radio("Valore", ["Totale", "Media a partita"], horizontal=True)
    minimo = st.slider("Partite minime (per le medie)", 1, 300,
                       100 if stagione == TUTTE else 40)
    t = esegui("giocatori", stagione)
    colonna = voce
    if tipo == "Media a partita":
        t, colonna = t[t.partite >= minimo], f"media_{voce}"
    top = t.nlargest(15, colonna)
    fig = px.bar(top, x=colonna, y="giocatore", orientation="h",
                 hover_data=["partite"], labels={"giocatore": ""})
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(fig)
with clutch:
    st.caption("Punti segnati negli ultimi 5 minuti a partita in equilibrio")
    st.dataframe(esegui("clutch_giocatori", stagione).head(30).drop(columns="personId"),
                 hide_index=True)
