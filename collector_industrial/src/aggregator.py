"""
aggregator.py
Puffert eingehende Messwerte und aggregiert sie über ein Zeitfenster.
Thread-safe via asyncio.Lock da mehrere Protokoll-Handler gleichzeitig schreiben.
"""

import time
import statistics
import asyncio
from collections import deque


class Aggregator:
    """
    Hält einen Ringbuffer pro (source, metric)-Kombination.
    Einträge älter als window_seconds werden beim Aggregieren ignoriert.
    """

    def __init__(self, window_seconds: int = 300):
        self.window_seconds = window_seconds
        # { (source, metric): deque([(timestamp, wert), ...]) }
        self._buffers: dict[tuple, deque] = {}
        self._lock = asyncio.Lock()

    async def push(self, source: str, metric: str, value: float) -> None:
        """
        Fügt einen neuen Messwert in den Buffer ein.

        Args:
            source:  Protokollquelle, z.B. "mqtt" oder "opcua"
            metric:  Bezeichnung des Messwerts, z.B. "leistung_teil1"
            value:   Messwert als float
        """
        key = (source, metric)
        ts = time.time()

        async with self._lock:
            if key not in self._buffers:
                self._buffers[key] = deque()
            self._buffers[key].append((ts, value))

    async def aggregate(self, source: str, metric: str) -> dict | None:
        """
        Berechnet min/max/mean über alle Einträge im Zeitfenster.

        Args:
            source: wie in push()
            metric: wie in push()

        Returns:
            Dict mit keys: source, metric, timestamp, min, max, mean
            None wenn der Buffer leer oder kein Eintrag im Fenster ist.
        """
        key = (source, metric)
        now = time.time()
        cutoff = now - self.window_seconds

        async with self._lock:
            if key not in self._buffers:
                return None

            buf = self._buffers[key]

            # Alte Einträge entfernen
            while buf and buf[0][0] < cutoff:
                buf.popleft()

            if not buf:
                return None

            values = [v for _, v in buf]

        return {
            "source": source,
            "metric": metric,
            "timestamp": int(now),
            "min": min(values),
            "max": max(values),
            "mean": statistics.fmean(values),
        }

    def all_keys(self) -> list[tuple]:
        """Gibt alle bekannten (source, metric)-Paare zurück."""
        return list(self._buffers.keys())