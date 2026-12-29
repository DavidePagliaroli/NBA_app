import time
import plotly.graph_objects as go
import streamlit as st
from comuni import dati, modello, scegli_stagione, elenco_partite
from config import MODELLO_LIVE, TEST_SEASON
from core.modelli import probabilita_partita

BLU, ROSSO = "#1d5fbf", "#c8102e"

st.title("Probabilità di vittoria live")
a, b, c = st.columns([1, 1, 3])
with a:
    stagione = scegli_stagione(tutte=False)
partite = elenco_partite(stagione)
squadra = b.selectbox("Squadra", ["Tutte"] + sorted(set(partite.home_team)))
if squadra != "Tutte":
    partite = partite[(partite.home_team == squadra) | (partite.away_team == squadra)]
gid = c.selectbox("Partita (casa - ospite)", partite.index,
                  format_func=lambda g: partite.nome[g])
casa, ospite = partite.home_team[gid], partite.away_team[gid]
if stagione != TEST_SEASON:
    st.caption("Stagione usata per l'addestramento: il modello ha già visto queste partite.")


@st.cache_data(show_spinner="Calcolo le probabilità…")
def curva(game_id):
    t = probabilita_partita(dati(), game_id, modello(MODELLO_LIVE)).toPandas()
    t["minuto"] = t.elapsed / 60
    return t


punti = curva(gid)
durata = float(punti.minuto.max())


def grafico(t):
    y = t.prob_casa * 100
    fig = go.Figure()
    for valori, colore in [(y.clip(lower=50), BLU), (y.clip(upper=50), ROSSO)]:
        fig.add_scatter(x=t.minuto, y=[50] * len(t), line_width=0, line_shape="hv",
                        hoverinfo="skip")
        fig.add_scatter(x=t.minuto, y=valori, line_width=0, line_shape="hv",
                        fill="tonexty", fillcolor=colore, opacity=0.3, hoverinfo="skip")
    punteggio = [f"{int(h)} - {int(o)}" for h, o in zip(t.score_home, t.score_away)]
    fig.add_scatter(x=t.minuto, y=y, line=dict(color="#222", width=1.5, shape="hv"),
                    customdata=punteggio,
                    hovertemplate=f"{casa} %{{y:.0f}}%<br>%{{customdata}}<extra></extra>")
    fig.add_hline(y=50, line_dash="dash", line_color="grey")
    for m in [12, 24, 36, 48] + list(range(53, int(durata), 5)):
        fig.add_vline(x=m, line_color="#ccc", line_width=1)
    fig.update_layout(showlegend=False, height=420, margin=dict(t=10),
                      xaxis=dict(title="minuti giocati", range=[0, durata]),
                      yaxis=dict(title=f"vittoria {casa} (%)", range=[0, 100]))
    return fig


minuto = st.slider("Rivivi la partita fino al minuto", 0.0, durata, durata, 0.5,
                   key=f"minuto_{gid}")
rigioca = st.button("Rigioca la partita")
riquadro = st.empty()


def mostra(m, chiave):
    t = punti[punti.minuto <= m]
    ora = t.iloc[-1]
    with riquadro.container():
        x, y, z = st.columns(3)
        x.metric("Punteggio", f"{casa} {int(ora.score_home)} - {int(ora.score_away)} {ospite}")
        y.metric(f"Vittoria {casa}", f"{ora.prob_casa:.0%}")
        z.metric(f"Vittoria {ospite}", f"{1 - ora.prob_casa:.0%}")
        st.plotly_chart(grafico(t), key=chiave)


if rigioca:
    for passo in range(int(durata) + 1):
        mostra(passo, f"replay_{passo}")
        time.sleep(0.3)
mostra(minuto, "grafico")
