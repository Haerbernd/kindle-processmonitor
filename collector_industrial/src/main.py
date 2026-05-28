"""
main.py
Entry Point des Industrial Collectors.

Startet parallel:
  1. OPC-UA Client Task
  2. MQTT Client Task
  3. Aggregations-Loop (schreibt periodisch in SQLite)

Alle drei laufen als asyncio Tasks via asyncio.gather().
"""

import asyncio
import logging
import os
import aiosqlite
import yaml
from dotenv import load_dotenv

from aggregator import Aggregator
from client import run_opcua_client, run_mqtt_client

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

def load_config(path: str = None) -> dict:
    if path is None:
        path = os.environ.get("CONFIG_PATH", "/app/config.yaml")
    with open(path) as f:
        return yaml.safe_load(f)


# ---------------------------------------------------------------------------
# SQLite Setup
# ---------------------------------------------------------------------------

async def init_db(db_path: str) -> None:
    """
    Erstellt die Tabelle falls nicht vorhanden und setzt WAL-Mode.
    Wird einmalig beim Start aufgerufen.
    """
    async with aiosqlite.connect(db_path) as db:
        await db.execute("PRAGMA journal_mode=WAL")
        await db.execute("""
            CREATE TABLE IF NOT EXISTS measurements (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                source    TEXT    NOT NULL,
                metric    TEXT    NOT NULL,
                timestamp INTEGER NOT NULL,
                min       REAL    NOT NULL,
                max       REAL    NOT NULL,
                mean      REAL    NOT NULL
            )
        """)
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_source_metric_ts
            ON measurements (source, metric, timestamp)
        """)
        await db.commit()
    logger.info(f"DB initialisiert: {db_path}")


# ---------------------------------------------------------------------------
# Aggregations-Loop
# ---------------------------------------------------------------------------

async def aggregation_loop(aggregator: Aggregator, db_path: str, interval: int) -> None:
    """
    Läuft periodisch, aggregiert alle bekannten (source, metric)-Paare
    und schreibt das Ergebnis in SQLite.

    Args:
        aggregator:  Aggregator-Instanz
        db_path:     Pfad zur SQLite-Datei
        interval:    Schreib-Intervall in Sekunden
    """
    logger.info(f"Aggregations-Loop gestartet (Intervall: {interval}s)")

    async with aiosqlite.connect(db_path) as db:
        await db.execute("PRAGMA journal_mode=WAL")

        while True:
            await asyncio.sleep(interval)

            keys = aggregator.all_keys()
            if not keys:
                logger.debug("Buffer noch leer, warte...")
                continue

            for source, metric in keys:
                result = await aggregator.aggregate(source, metric)
                if result is None:
                    continue

                await db.execute(
                    """
                    INSERT INTO measurements (source, metric, timestamp, min, max, mean)
                    VALUES (:source, :metric, :timestamp, :min, :max, :mean)
                    """,
                    result,
                )
                logger.debug(f"Geschrieben: {source}/{metric} mean={result['mean']:.2f}")

            await db.commit()

            # Optional: alte Einträge löschen um SQLite-Wachstum zu begrenzen
            # PLATZHALTER – Retention-Policy aus config lesen
            # await db.execute("DELETE FROM measurements WHERE timestamp < ?", (cutoff,))
            # await db.commit()


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

async def main() -> None:
    load_dotenv()
    config = load_config()

    db_path = os.environ.get("DB_PATH", "/data/industrial.db")
    write_interval = int(os.environ.get("WRITE_INTERVAL", "30"))
    window_seconds = int(os.environ.get("WINDOW_SECONDS", "300"))

    await init_db(db_path)

    aggregator = Aggregator(window_seconds=window_seconds)

    # Protokoll-Configs aus config.yaml ziehen
    # PLATZHALTER – passe die Schlüssel an deine finale config.yaml Struktur an
    opcua_config = config["collectors"]["industrial"]["opcua"]
    mqtt_config = config["collectors"]["industrial"]["mqtt"]

    # Alle Tasks parallel starten – wenn einer abstürzt, fliegen alle
    # (return_exceptions=False ist Default)
    await asyncio.gather(
        run_opcua_client(opcua_config, aggregator),
        run_mqtt_client(mqtt_config, aggregator),
        aggregation_loop(aggregator, db_path, write_interval),
    )


if __name__ == "__main__":
    asyncio.run(main())