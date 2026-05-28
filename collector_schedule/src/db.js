/**
 * db.js
 * SQLite-Wrapper für den Schedule-Collector.
 * Analogon zum aiosqlite-Block in main.py des Industrial Collectors.
 *
 * Tabelle: schedule
 *   id         – Primärschlüssel
 *   scraped_at – Unix-Timestamp des Scrape-Laufs
 *   title      – Veranstaltungsname
 *   type       – Veranstaltungstyp
 *   time       – Zeitstring (z.B. "Mo 08:00–10:00")
 *   prof       – Dozent(in)
 */

"use strict";

const Database = require("better-sqlite3");

class DB {
  /**
   * @param {string} dbPath  Pfad zur SQLite-Datei
   */
  constructor(dbPath) {
    this.db = new Database(dbPath);
    this.db.pragma("journal_mode = WAL");
    this._initSchema();
  }

  // ---------------------------------------------------------------------------
  // Schema
  // ---------------------------------------------------------------------------

  _initSchema() {
    this.db.exec(`
      CREATE TABLE IF NOT EXISTS schedule (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        scraped_at INTEGER NOT NULL,
        title      TEXT    NOT NULL,
        type       TEXT    NOT NULL,
        time       TEXT    NOT NULL,
        prof       TEXT    NOT NULL
      );

      CREATE INDEX IF NOT EXISTS idx_schedule_scraped_at
        ON schedule (scraped_at);
    `);
    console.log(`[DB] Schema initialisiert`);
  }

  // ---------------------------------------------------------------------------
  // Schreiben
  // ---------------------------------------------------------------------------

  /**
   * Speichert einen kompletten Scrape-Batch.
   * Alle Einträge erhalten denselben scraped_at-Timestamp.
   *
   * @param {Array<{title,type,time,prof}>} events
   * @returns {number} Anzahl eingefügter Zeilen
   */
  write(events) {
    const scrapedAt = Math.floor(Date.now() / 1000);

    const insert = this.db.prepare(`
      INSERT INTO schedule (scraped_at, title, type, time, prof)
      VALUES (@scraped_at, @title, @type, @time, @prof)
    `);

    const insertBatch = this.db.transaction((rows) => {
      for (const row of rows) {
        insert.run({ scraped_at: scrapedAt, ...row });
      }
    });

    insertBatch(events);
    return events.length;
  }

  // ---------------------------------------------------------------------------
  // Retention
  // ---------------------------------------------------------------------------

  /**
   * Löscht alte Batches, behält die letzten `keepBatches` Scrape-Läufe.
   * Hält die DB-Größe begrenzt (analog zur Retention-Policy im Industrial Collector).
   *
   * @param {number} keepBatches
   */
  cleanup(keepBatches = 20) {
    this.db.prepare(`
      DELETE FROM schedule
      WHERE scraped_at NOT IN (
        SELECT DISTINCT scraped_at FROM schedule
        ORDER BY scraped_at DESC
        LIMIT ?
      )
    `).run(keepBatches);
  }
}

module.exports = DB;
