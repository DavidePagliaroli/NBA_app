import os
from pathlib import Path

CARTELLA_DATI = os.environ.get("NBA_DATI", "/home/davide/Universita/Big data/NBA")
DATASET = f"{CARTELLA_DATI}/all_seasons.parquet"
RADICE = Path(__file__).parent
MODELLO_LIVE = str(RADICE / "modelli" / "live")
MODELLO_RIMONTE = str(RADICE / "modelli" / "rimonte")
TEST_SEASON = "2025-26"
SOGLIA_SFAVORITA = 0.75
