import json, time
import numpy as np
import streamlit as st
import plotly.graph_objects as go
from scipy.interpolate import RBFInterpolator
import paho.mqtt.client as mqtt

st.set_page_config(page_title="AC Room Digital Twin", layout="wide")
st.title("AC Room Live Quasi-Steady Digital Twin (Python ROM)")

# 1. Load pre-trained ROM once
@st.cache_resource
def load_rom():
    data = np.load("ac_room_rom.npz")
    rbf = RBFInterpolator(data["inputs"], data["mode_weights"], kernel="thin_plate_spline")
    return data["coords"], data["mean_field"], data["modes"], rbf

coords, mean_field, modes, rbf = load_rom()

# 2. Sidebar controls
mode = st.sidebar.radio("Input Source", ["Live IoT MQTT Stream", "Manual What-If Sliders"])

if mode == "Manual What-If Sliders":
    t_ac = st.sidebar.slider("AC Supply Temp (°C)", 18.0, 26.0, 21.0, 0.2)
    v_ac = st.sidebar.slider("AC Airflow Velocity (m/s)", 1.0, 3.0, 2.0, 0.1)
    q_rack = st.sidebar.slider("Server Rack Heat Load (W)", 1000, 3500, 2200, 100)
    auto_refresh = False
else:
    broker = st.sidebar.text_input("EMQX Broker URL", "b63e9cf0.aka.ap-southeast-1.emqxsl.com")
    user = st.sidebar.text_input("MQTT Username", "twin_device")
    pwd = st.sidebar.text_input("MQTT Password", type="password")
    auto_refresh = st.sidebar.checkbox("Auto-Refresh every 5s", value=False)

    if "iot_data" not in st.session_state:
        st.session_state.iot_data = {"T_ac": 21.0, "V_ac": 2.0, "Q_rack": 2200.0}
        st.session_state.mqtt_status = "Enter password and click Poll."

    def fetch_mqtt():
        if not pwd:
            st.session_state.mqtt_status = "⚠️ Enter MQTT Password first!"
            return
        received = []

        def on_connect(client, userdata, flags, reason_code, properties):
            if reason_code == 0:
                client.subscribe("ac_room/sensors")
            else:
                st.session_state.mqtt_status = f"❌ Connect failed: {reason_code}"

        def on_message(client, userdata, msg):
            received.append(json.loads(msg.payload.decode()))
            client.disconnect()

        try:
            client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
            client.tls_set()
            client.username_pw_set(user.strip(), pwd)
            client.on_connect = on_connect
            client.on_message = on_message
            client.connect(broker.strip(), 8883, 60)
            client.loop_start()
            for _ in range(30):  # Wait up to 3.0 seconds for retained packet
                if received:
                    break
                time.sleep(0.1)
            client.loop_stop()
            client.disconnect()

            if received:
                st.session_state.iot_data = received[0]
                st.session_state.mqtt_status = f"✅ Updated at {time.strftime('%H:%M:%S')}"
            else:
                st.session_state.mqtt_status = "⚠️ Connected, but no retained message found."
        except Exception as e:
            st.session_state.mqtt_status = f"❌ Error: {e}"

    if st.sidebar.button("Poll Latest IoT Packet") or auto_refresh:
        fetch_mqtt()

    st.sidebar.info(st.session_state.mqtt_status)

    t_ac = float(st.session_state.iot_data["T_ac"])
    v_ac = float(st.session_state.iot_data["V_ac"])
    q_rack = float(st.session_state.iot_data["Q_rack"])

# 3. Evaluate ROM in <1 millisecond
pred_weights = rbf(np.array([[t_ac, v_ac, q_rack]]))
temp_3d = (mean_field + modes @ pred_weights.T).ravel()

# 4. Display KPI Metrics & Interactive 3D Room Thermal Map
c1, c2, c3, c4 = st.columns(4)
c1.metric("AC Supply (°C)", f"{t_ac:.2f}")
c2.metric("AC Velocity (m/s)", f"{v_ac:.2f}")
c3.metric("Rack Load (W)", f"{q_rack:.0f}")
c4.metric("Predicted Max Temp (°C)", f"{temp_3d.max():.2f}")

fig = go.Figure(data=[go.Scatter3d(
    x=coords[:, 0], y=coords[:, 1], z=coords[:, 2],
    mode="markers",
    marker=dict(size=4, color=temp_3d, colorscale="Turbo", colorbar=dict(title="Temp (°C)"), opacity=0.8)
)])
fig.update_layout(scene=dict(xaxis_title="X (m)", yaxis_title="Y (m)", zaxis_title="Z (m)"), height=550)
st.plotly_chart(fig, use_container_width=True)

# 5. Hands-free refresh loop when enabled
if mode == "Live IoT MQTT Stream" and auto_refresh:
    time.sleep(5)
    st.rerun()
