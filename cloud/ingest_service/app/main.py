"""Ingest service: subscribes to the device topics and stores every message.

Configuration (environment):
    MQTT_HOST, MQTT_PORT   broker address          (default mosquitto:1883)
    MQTT_CLIENT_ID         client id               (default aqm-ingest)
    MQTT_TLS_CA            CA certificate file; enables TLS when set
    MQTT_TLS_CERT, MQTT_TLS_KEY   client certificate and key (AWS IoT Core)
    DATABASE_URL           postgresql://... or sqlite:///path
"""

from __future__ import annotations

import logging
import os
from collections import Counter

import paho.mqtt.client as mqtt

from aqm_cloud.storage import Storage

from .handler import handle

log = logging.getLogger("ingest")
TOPIC_FILTER = "aqm/+/+"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

    storage = Storage(os.environ.get("DATABASE_URL", "sqlite:///aqm.db"))
    storage.migrate()
    outcomes: Counter[str] = Counter()

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            log.error("broker refused the connection: %s", reason_code)
            return
        # QoS 1 so that the broker re-delivers what we missed while disconnected.
        client.subscribe(TOPIC_FILTER, qos=1)
        log.info("connected, subscribed to %s", TOPIC_FILTER)

    def on_message(client, userdata, message):
        try:
            outcome = handle(storage, message.topic, message.payload)
        except Exception:
            log.exception("failed to store a message from %s", message.topic)
            outcome = "error"
        outcomes[outcome] += 1
        if sum(outcomes.values()) % 500 == 0:
            log.info("messages so far: %s", dict(outcomes))

    # A fixed client id with a persistent session lets the broker queue
    # QoS 1 messages for us across restarts.
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id=os.environ.get("MQTT_CLIENT_ID", "aqm-ingest"),
                         clean_session=False)
    client.on_connect = on_connect
    client.on_message = on_message
    client.reconnect_delay_set(min_delay=1, max_delay=30)

    # TLS with a client certificate, as required by AWS IoT Core.
    ca_file = os.environ.get("MQTT_TLS_CA")
    if ca_file:
        client.tls_set(ca_certs=ca_file,
                       certfile=os.environ.get("MQTT_TLS_CERT") or None,
                       keyfile=os.environ.get("MQTT_TLS_KEY") or None)
        log.info("TLS enabled")

    client.connect(os.environ.get("MQTT_HOST", "mosquitto"),
                   int(os.environ.get("MQTT_PORT", "1883")), keepalive=30)
    client.loop_forever(retry_first_connection=True)


if __name__ == "__main__":
    main()
