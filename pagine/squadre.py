import plotly.express as px
import streamlit as st
from comuni import scegli_stagione, esegui

st.title("Classifiche squadre")
stagione = scegli_stagione()
vinte, clutch, rimonte = st.tabs(["Vittorie", "Clutch time", "Rimonte"])


def barre(t, x, y):
    fig = px.bar(t, x=x, y=y, orientation="h", labels={y: ""})
    fig.update_yaxes(autorange="reversed", type="category")
    st.plotly_chart(fig)


with vinte:
    t = esegui("vittorie", stagione)
    barre(t.head(15), "totale", "team")
    st.dataframe(t, hide_index=True)
with clutch:
    st.caption("Ultimi 5 minuti con al massimo 5 punti di distacco")
    st.dataframe(esegui("clutch_squadre", stagione), hide_index=True)
with rimonte:
    st.caption("Partite vinte dopo essere stati sotto di almeno 15 punti")
    r = esegui("rimonte_15", stagione)
    for col, colonna, titolo in zip(st.columns(2), ["rimonta_di", "subita_da"],
                                    ["Rimonte effettuate", "Rimonte subite"]):
        with col:
            st.subheader(titolo)
            barre(r[colonna].value_counts().head(10).reset_index(), "count", colonna)
