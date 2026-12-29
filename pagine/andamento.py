import plotly.express as px
import streamlit as st
from comuni import TUTTE, esegui

st.title("Andamento nelle stagioni")
finali = esegui("finali", TUTTE)
media = finali.groupby("season", as_index=False).total_pts.mean()
st.subheader("Media dei punti totali a partita")
st.plotly_chart(px.line(media, x="season", y="total_pts", markers=True,
                        labels={"season": "", "total_pts": "punti"}))

st.subheader("Partite vinte recuperando almeno 15 punti")
conteggio = esegui("rimonte_15", TUTTE).groupby("season", as_index=False).size()
st.plotly_chart(px.bar(conteggio, x="season", y="size", labels={"season": "", "size": "rimonte"}))

st.subheader("Percentuale di rimonte per quarto e svantaggio")
quarti = esegui("rimonte_per_quarto", TUTTE)
quarti["quarto"] = "fine " + quarti.period.astype(int).astype(str) + "° quarto"
st.plotly_chart(px.bar(quarti, x="quarto", y="pct_rimonte", color="fascia", barmode="group",
                       hover_data=["casi"], labels={"quarto": "", "pct_rimonte": "% rimonte"}))
