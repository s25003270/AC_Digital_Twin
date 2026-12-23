import json, time, random
import paho.mqtt.client as mqtt

BROKER = "your-cluster.s1.eu.hivemq.cloud"
USER = "twin_device"
PASS = "YourPassword123"

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.tls_set()
client.username_pw_set(USER, PASS)
client.connect(BROKER, 8883, 60)

while True:
    payload = {
        "T_ac": round(random.uniform(19.0, 24.5), 2),
        "V_ac": round(random.uniform(1.4, 2.6), 2),
        "Q_rack": round(random.uniform(1500, 3200), 1)
    }
    client.publish("ac_room/sensors", json.dumps(payload), retain=True)
    print("Published IoT packet:", payload)
    time.sleep(3)
