import asyncio
import logging
from asyncua import Client as OpcuaClient
import aiomqtt

logger = logging.getLogger(__name__)


class OpcuaDataChangeHandler:
    def __init__(self, aggregator, node_metric_map: dict):
        self.aggregator = aggregator
        self.node_metric_map = node_metric_map

    def datachange_notification(self, node, val, data):
        node_id = node.nodeid.to_string()
        metric = self.node_metric_map.get(node_id)
        if metric is None:
            logger.warning('Unbekannte Node-ID: ' + node_id)
            return
        try:
            value = float(val)
        except (TypeError, ValueError):
            logger.warning('Nicht-numerischer Wert fuer ' + metric)
            return
        loop = asyncio.get_event_loop()
        loop.create_task(self.aggregator.push('opcua', metric, value))

    def event_notification(self, event):
        pass

    def status_change_notification(self, status):
        pass


async def run_opcua_client(config: dict, aggregator) -> None:
    endpoint = config['endpoint']
    node_configs = config['nodes']
    interval_ms = config.get('subscription_interval_ms', 500)
    node_metric_map = {n['node_id']: n['metric'] for n in node_configs}

    while True:
        try:
            logger.info('OPC-UA: Verbinde mit ' + endpoint)
            async with OpcuaClient(url=endpoint) as client:
                handler = OpcuaDataChangeHandler(aggregator, node_metric_map)
                subscription = await client.create_subscription(interval_ms, handler)
                nodes = [client.get_node(n['node_id']) for n in node_configs]
                await subscription.subscribe_data_change(nodes)
                logger.info('OPC-UA: Subscriptions aktiv')
                while True:
                    await asyncio.sleep(10)
        except Exception as e:
            logger.error('OPC-UA Fehler: ' + str(e) + ' - Reconnect in 5s')
            await asyncio.sleep(5)


async def run_mqtt_client(config: dict, aggregator) -> None:
    host = config['host']
    port = config.get('port', 1883)
    topic_configs = config['topics']
    topic_metric_map = {t['topic']: t['metric'] for t in topic_configs}

    while True:
        try:
            logger.info('MQTT: Verbinde mit ' + host + ':' + str(port))
            async with aiomqtt.Client(hostname=host, port=port) as client:
                for topic in topic_metric_map.keys():
                    await client.subscribe(topic)
                async for message in client.messages:
                    topic_str = str(message.topic)
                    metric = topic_metric_map.get(topic_str)
                    if metric is None:
                        continue
                    try:
                        value = float(message.payload.decode())
                    except (ValueError, UnicodeDecodeError):
                        continue
                    await aggregator.push('mqtt', metric, value)
        except Exception as e:
            logger.error('MQTT Fehler: ' + str(e) + ' - Reconnect in 5s')
            await asyncio.sleep(5)
