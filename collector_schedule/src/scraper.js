"use strict";

const puppeteer = require("puppeteer-core");

const SCHEDULE_URL =
  "https://portal.hs-harz.de:443/qisserver/pages/startFlow.xhtml" +
  "?_flowId=roomSchedule-flow&roomId=2336&roomType=3&time=" +
  "&navigationPosition=organisation,searchroom";

const CHROMIUM_PATH   = process.env.CHROMIUM_PATH      || "/usr/bin/chromium";
const SCRAPE_TIMEOUT  = parseInt(process.env.SCRAPE_TIMEOUT_S || "45",  10) * 1000;
const ELEMENT_TIMEOUT = parseInt(process.env.ELEMENT_TIMEOUT_S || "20", 10) * 1000;

// ---------------------------------------------------------------------------
// Öffentliche API
// ---------------------------------------------------------------------------

/**
 * Scraped den aktuellen Raumplan.
 * @returns {Promise<Array<{title:string, type:string, time:string, prof:string}>>}
 */
async function scrape() {
  const browser = await puppeteer.launch({
    executablePath: CHROMIUM_PATH,
    headless: "new",
    args: [
      "--no-sandbox",
      "--disable-setuid-sandbox",
      "--disable-dev-shm-usage",
      "--disable-gpu",
      "--ignore-certificate-errors",
    ],
  });

  try {
    const page = await browser.newPage();

    // Als echter Chrome-Browser auftreten (viele Portale blocken bekannte Bot-UAs)
    await page.setUserAgent(
      "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 " +
      "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    );
    await page.setExtraHTTPHeaders({ "Accept-Language": "de-DE,de;q=0.9" });

    // Bilder, Fonts, Media blockieren → schneller
    await page.setRequestInterception(true);
    page.on("request", (req) => {
      if (["image", "font", "media"].includes(req.resourceType())) {
        req.abort();
      } else {
        req.continue();
      }
    });

    await page.goto(SCHEDULE_URL, {
      waitUntil: "networkidle2",
      timeout: SCRAPE_TIMEOUT,
    });

    // Diagnose: Wohin hat das Portal uns gelenkt?
    const finalUrl   = page.url();
    const pageTitle  = await page.title();
    console.log(`[scraper] Seite: "${pageTitle}" — URL: ${finalUrl}`);

    // Warte auf mindestens einen Eintrag (oder Timeout)
    const foundElements = await page
      .waitForSelector("div.scheduleItemInnerContent", { timeout: ELEMENT_TIMEOUT })
      .then(() => true)
      .catch(() => false);

    if (!foundElements) {
      // Inhaltsfetch für Diagnose (erste 800 Zeichen)
      const bodyText = await page
        .evaluate(() => document.body?.innerText?.trim().slice(0, 800) ?? "")
        .catch(() => "(Fehler beim Lesen des Body)");
      console.warn("[scraper] Keine scheduleItemInnerContent-Elemente nach Warten gefunden.");
      console.warn(`[scraper] Seiten-Inhalt (Auszug):\n${bodyText}`);
      return [];
    }

    // -----------------------------------------------------------------------
    // DOM-Extraktion — identisch mit dem im Browser getesteten JS-Snippet
    // -----------------------------------------------------------------------
    const events = await page.evaluate(() => {
      const results = [];

      document.querySelectorAll("div.scheduleItemInnerContent").forEach((e) => {
        try {
          const title =
            e.querySelector("span.textblock-bold:nth-of-type(2)")?.innerText.trim() ?? "";

          const typeA =
            e.querySelector("div ~ span")?.innerText.trim() ?? "";
          const typeB =
            e.querySelector("div ~ span:nth-of-type(2)")?.innerText.trim() ?? "";
          // Direkte Konkatenation wie im Browser-Snippet (typeB enthält ggf. führendes Komma)
          const type = (typeA + typeB).trim();

          const time =
            e.querySelector("div.scheduleTimes > span")?.innerText.trim() ?? "";

          const prof =
            e.querySelector("div > div:last-of-type")?.innerText.trim() ?? "";

          if (title || time) {
            results.push({ title, type, time, prof });
          }
        } catch (_) {
          // Fehlerhafte Einzeleinträge überspringen
        }
      });

      return results;
    });

    console.log(`[scraper] ${events.length} Einträge extrahiert`);
    return events;

  } finally {
    await browser.close();
  }
}

module.exports = { scrape };
