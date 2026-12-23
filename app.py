import json, time
import numpy as np
import streamlit as st
import plotly.graph_objects as go
from scipy.interpolate import RBFInterpolator
import paho.mqtt.client as mqtt

st.set_page_config(page_title="AC Room Digital Twin", layout="wide")
st.title("AC Room Live Quasi-Steady Digital Twin (Python ROM)")

# 1. Load the pre-trained ROM once and cache in memory
@st.cache_resource
def load_rom():
    data = np.load("ac_room_rom.npz")
    rbf = RBFInterpolator(data["inputs"], data["mode_weights"], kernel="thin_plate_spline")
    return data["coords"], data["mean_field"], data["modes"], rbf

coords, mean_field, modes, rbf = load_rom()

# 2. Sidebar controls: Choose Live MQTT Stream or Manual What-If Sliders
mode = st.sidebar.radio("Input Source", ["Manual What-If Sliders", "Live IoT MQTT Stream"])

if mode == "Manual What-If Sliders":
    t_ac = st.sidebar.slider("AC Supply Temp (°C)", 18.0, 26.0, 21.0, 0.2)
    v_ac = st.sidebar.slider("AC Airflow Velocity (m/s)", 1.0, 3.0, 2.0, 0.1)
    q_rack = st.sidebar.slider("Server Rack Heat Load (W)", 1000, 3500, 2200, 100)
else:
    broker = st.sidebar.text_input("HiveMQ Broker URL", "your-cluster.s1.eu.hivemq.cloud")
    user = st.sidebar.text_input("MQTT Username", "s25003270")
    pwd = st.sidebar.text_input("MQTT Password", type="password")
    
    # Fetch latest MQTT message stored in session state
    if "iot_data" not in st.session_state:
        st.session_state.iot_data = {"T_ac": 21.0, "V_ac": 2.0, "Q_rack": 2200.0}

    if st.sidebar.button("Poll Latest IoT Packet"):
        def on_message(client, userdata, msg):
            st.session_state.iot_data = json.loads(msg.payload.decode())
            client.disconnect()

        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        client.tls_set()
        client.username_pw_set(user, pwd)
        client.on_message = on_message
        client.connect(broker, 8883, 60)
        client.subscribe("ac_room/sensors")
        client.loop_start()
        time.sleep(1.5)
        client.loop_stop()

    t_ac = st.session_state.iot_data["T_ac"]
    v_ac = st.session_state.iot_data["V_ac"]
    q_rack = st.session_state.iot_data["Q_rack"]

# 3. Evaluate ROM in <1 millisecond
pred_weights = rbf(np.array([[t_ac, v_ac, q_rack]]))
temp_3d = (mean_field + modes @ pred_weights.T).ravel()

# 4. Display KPI Metrics & Interactive 3D Room Thermal Map
c1, c2, c3, c4 = st.columns(4)
c1.metric("AC Supply (°C)", f"{t_ac:.1f}")
c2.metric("Rack Load (W)", f"{q_rack:.0f}")
c3.metric("Predicted Max Temp (°C)", f"{temp_3d.max():.2f}")
c4.metric("Predicted Avg Temp (°C)", f"{temp_3d.mean():.2f}")

fig = go.Figure(data=[go.Scatter3d(
    x=coords[:, 0], y=coords[:, 1], z=coords[:, 2],
    mode="markers",
    marker=dict(size=4, color=temp_3d, colorscale="Turbo", colorbar=dict(title="Temp (°C)"), opacity=0.8)
)])
fig.update_layout(scene=dict(xaxis_title="X (m)", yaxis_title="Y (m)", zaxis_title="Z (m)"), height=550)
st.plotly_chart(fig, use_container_width=True)
