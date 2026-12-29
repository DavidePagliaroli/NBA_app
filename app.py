import streamlit as st
"""
Punto di avvio per l'applicazione streamlit
configura la pagina e crea il menù a tre sezioni
analisi esplorativa 
query
Machine Learning
"""
st.set_page_config(page_title="NBA Analytics", page_icon="🏀", layout="wide")

p = lambda file, titolo: st.Page(f"pagine/{file}.py", title=titolo)
st.navigation({
    "Analisi esplorativa": [p("panoramica", "Panoramica"), p("andamento", "Andamento")],
    "Query": [p("squadre", "Squadre"), p("giocatori", "Giocatori"), p("partite", "Partite")],
    "Machine learning": [p("live", "Probabilità live"), p("rimonte", "Rimonte")],
}).run()
