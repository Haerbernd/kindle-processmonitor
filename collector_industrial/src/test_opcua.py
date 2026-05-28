import asyncio, sys
sys.path.insert(0, '.')
from aggregator import Aggregator
from client import run_opcua_client

async def test():
    agg = Aggregator(window_seconds=60)
    config = {
        'endpoint': 'opc.tcp://localhost:48400/testserver/',
        'subscription_interval_ms': 500,
        'nodes': [
            {'node_id': 'ns=2;i=2', 'metric': 'gesamtleistung'},
            {'node_id': 'ns=2;i=3', 'metric': 'waage1'},
            {'node_id': 'ns=2;i=4', 'metric': 'waage2'},
        ]
    }
    try:
        await asyncio.wait_for(run_opcua_client(config, agg), timeout=8)
    except asyncio.TimeoutError:
        pass
    keys = agg.all_keys()
    print('Empfangene Metriken:', keys)
    for source, metric in keys:
        r = await agg.aggregate(source, metric)
        print('  ' + metric + ': mean=' + str(round(r['mean'], 2)))
    print('OPC-UA OK' if keys else 'FEHLER: Keine Daten')

asyncio.run(test())
