/**
 * main.js
 * Entry Point des Schedule Collectors.
 *
 * Startet eine periodische Scrape-Loop:
 *   1. Scraper holt DOM-Daten via Puppeteer
 *   2. DB schreibt Ergebnisse in SQLite
 *   3. DB bereinigt alte Batches
 *
 * Konfiguration via Umgebungsvariablen:
 *   DB_PATH            – Pfad zur SQLite-Datei   (default: /data/schedule.db)
 *   SCRAPE_INTERVAL_S  – Pause zwischen Läufen   (default: 300 = 5 min)
 *   KEEP_BATCHES       – Anzahl aufbewahrter Runs (default: 20)
 */

"use strict";

const { scrape } = require("./scraper");
const DB = require("./db");

// ---------------------------------------------------------------------------
// Konfiguration
// ---------------------------------------------------------------------------

const DB_PATH         = process.env.DB_PATH           || "/data/schedule.db";
const INTERVAL_S      = parseInt(process.env.SCRAPE_INTERVAL_S || "300", 10);
const KEEP_BATCHES    = parseInt(process.env.KEEP_BATCHES      || "20",  10);

// ---------------------------------------------------------------------------
// Logging
// ---------------------------------------------------------------------------

function log(level, msg) {
  console.log(`${new Date().toISOString()} [${level}] ${msg}`);
}

// ---------------------------------------------------------------------------
// DB initialisieren
// ---------------------------------------------------------------------------

const db = new DB(DB_PATH);
log("INFO", `DB initialisiert: ${DB_PATH}`);

// ---------------------------------------------------------------------------
// Scrape-Loop
// ---------------------------------------------------------------------------

async function scrapeOnce() {
  log("INFO", "Scrape gestartet…");
  try {
    const events = await scrape();

    if (events.length === 0) {
      log("INFO", "Keine Einträge gefunden (leerer Raumplan oder Seite nicht erreichbar)");
      return;
    }

    const written = db.write(events);
    db.cleanup(KEEP_BATCHES);
    log("INFO", `${written} Einträge gespeichert (behalte letzte ${KEEP_BATCHES} Batches)`);

    // Einträge zur Kontrolle ausgeben
    events.forEach((e) => {
      log("DEBUG", `  ${e.time} | ${e.title} | ${e.type} | ${e.prof}`);
    });

  } catch (err) {
    log("ERROR", `Scrape fehlgeschlagen: ${err.message} – nächster Versuch in ${INTERVAL_S}s`);
  }
}

// ---------------------------------------------------------------------------
// Entry Point
// ---------------------------------------------------------------------------

(async () => {
  log("INFO", `Schedule Collector gestartet (Intervall: ${INTERVAL_S}s)`);

  // Sofort beim Start einen Lauf durchführen
  await scrapeOnce();

  // Danach periodisch
  setInterval(scrapeOnce, INTERVAL_S * 1000);
})();
