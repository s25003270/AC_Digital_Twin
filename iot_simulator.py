import json, time, random
import paho.mqtt.client as mqtt

BROKER = "b63e9cf0.aka.ap-southeast-1.emqxsl.com"  # <-- Paste your exact EMQX Address here
USER = "twin_device"
PASS = "TwinPass123"                            # <-- Paste your EMQX password here

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.tls_set()
client.username_pw_set(USER, PASS)
client.connect(BROKER, 8883, 60)
client.loop_start()  # Required so paho-mqtt sends packets over TLS

while True:
    payload = {
        "T_ac": round(random.uniform(19.0, 24.5), 2),
        "V_ac": round(random.uniform(1.4, 2.6), 2),
        "Q_rack": round(random.uniform(1500, 3200), 1)
    }
    info = client.publish("ac_room/sensors", json.dumps(payload), qos=1, retain=True)
    info.wait_for_publish()
    print("Confirmed delivered to EMQX:", payload)
    time.sleep(3)
