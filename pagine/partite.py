import streamlit as st
from comuni import scegli_stagione, esegui

st.title("Partite")
stagione = scegli_stagione()
punteggi, vantaggi, sorprese = st.tabs(["Punteggi", "Vantaggi sprecati", "Favorite sconfitte"])

with punteggi:
    scelta = st.radio("Mostra", ["Più punti", "Meno punti", "Scarto maggiore"], horizontal=True)
    t = esegui("finali", stagione)
    colonna = "final_diff" if scelta == "Scarto maggiore" else "total_pts"
    t = t.sort_values(colonna, ascending=scelta == "Meno punti").head(20)
    st.dataframe(t[["season", "game_date", "home_team", "score_home", "score_away",
                    "away_team", "total_pts", "final_diff"]], hide_index=True)
with vantaggi:
    casa, ospite = esegui("vantaggi_sprecati", stagione)
    st.subheader("Casa avanti, poi sconfitta")
    st.dataframe(casa.head(10), hide_index=True)
    st.subheader("Ospite avanti, poi sconfitto")
    st.dataframe(ospite.head(10), hide_index=True)
with sorprese:
    tutte, upsets = esegui("favorite_sconfitte", stagione)
    st.metric("Favorite sconfitte", f"{len(upsets) / len(tutte):.1%}")
    st.dataframe(upsets.drop(columns=["game_id", "p_home", "home_win"]), hide_index=True)
