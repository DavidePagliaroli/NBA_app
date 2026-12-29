import plotly.express as px
import streamlit as st
from comuni import scegli_stagione, filtra, esegui
from core import analisi

st.title("Panoramica del dataset")
stagione = scegli_stagione()


@st.cache_data(show_spinner="Calcolo con Spark…")
def numeri(s):
    d = filtra(s)
    eventi = d.groupBy("actionType").count().orderBy("count").toPandas()
    return analisi.riepilogo(d), eventi


riepilogo, eventi = numeri(stagione)
a, b, c = st.columns(3)
a.metric("Partite", f"{riepilogo['partite']:,}")
b.metric("Eventi", f"{riepilogo['eventi']:,}")
c.metric("Eventi per partita", riepilogo["eventi_per_partita"])

st.subheader("Tipi di evento")
st.plotly_chart(px.bar(eventi, x="count", y="actionType", orientation="h",
                       labels={"count": "eventi", "actionType": ""}))
st.subheader("Punti totali per partita")
st.plotly_chart(px.histogram(esegui("finali", stagione), x="total_pts",
                             labels={"total_pts": "punti totali"}))
