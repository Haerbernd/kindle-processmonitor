"""
testserver_opcua.py
Lokaler OPC-UA Testserver mit simulierten Messwerten.
Separat starten: python testserver_opcua.py

Simuliert:
  - Gesamtleistung (Sinuskurve)
  - Waage 1 + 2 (Zufallswerte)

Die ausgegebenen Node-IDs in die config.yaml eintragen.
"""

import asyncio
import math
import random
import logging
from asyncua import Server

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def main():
    server = Server()
    await server.init()

    server.set_endpoint("opc.tcp://0.0.0.0:48400/testserver/")

    # Namespace registrieren – gibt den Index zurück der in Node-IDs auftaucht
    namespace_uri = "http://hackathon.industrial/testserver"
    idx = await server.register_namespace(namespace_uri)
    logger.info(f"Namespace Index: {idx}  → Node-IDs beginnen mit ns={idx};...")

    # Objekt-Knoten anlegen (Ordner im Adressraum)
    anlage = await server.nodes.objects.add_object(idx, "Anlage")

    # Variablen anlegen – Typ wird aus dem Initialwert abgeleitet (float)
    gesamtleistung = await anlage.add_variable(idx, "Gesamtleistung", 0.0)
    waage1 = await anlage.add_variable(idx, "Waage1", 0.0)
    waage2 = await anlage.add_variable(idx, "Waage2", 0.0)

    await gesamtleistung.set_writable()
    await waage1.set_writable()
    await waage2.set_writable()

    # Node-IDs ausgeben damit du sie in config.yaml eintragen kannst
    logger.info(f"Gesamtleistung Node-ID: {gesamtleistung.nodeid.to_string()}")
    logger.info(f"Waage1        Node-ID: {waage1.nodeid.to_string()}")
    logger.info(f"Waage2        Node-ID: {waage2.nodeid.to_string()}")

    async with server:
        logger.info("OPC-UA Testserver läuft auf opc.tcp://localhost:48400/testserver/")
        t = 0
        while True:
            # Gesamtleistung: Sinuskurve 50–150 kW
            leistung = 100 + 50 * math.sin(t * 0.1)
            # Waagen: Zufallswerte 800–1200 kg
            w1 = random.uniform(800, 1200)
            w2 = random.uniform(800, 1200)

            await gesamtleistung.write_value(round(leistung, 2))
            await waage1.write_value(round(w1, 2))
            await waage2.write_value(round(w2, 2))

            t += 1
            await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(main())