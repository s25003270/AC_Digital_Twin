import numpy as np
import pandas as pd

np.random.seed(42)
n_samples = 120

# Parameterized Inputs (matching an AC / Server Room setup)
T_ac = np.round(np.random.uniform(18.0, 26.0, n_samples), 2)       # AC supply temp (°C)
V_ac = np.round(np.random.uniform(1.0, 3.0, n_samples), 2)         # AC vent velocity (m/s)
Q_rack = np.round(np.random.uniform(1000.0, 3500.0, n_samples), 1) # Server rack heat load (W)
T_wall = np.round(np.random.uniform(28.0, 36.0, n_samples), 2)     # Exterior wall / ambient temp (°C)

# Simulated ROM Outputs (steady-state room metrics with slight numerical noise)
T_room_avg = np.round(T_ac + 0.15 * (T_wall - T_ac) + (Q_rack / (900 * V_ac)) + np.random.normal(0, 0.12, n_samples), 2)
T_rack_max = np.round(T_room_avg + (Q_rack / (550 * V_ac)) + np.random.normal(0, 0.18, n_samples), 2)

df = pd.DataFrame({
    "Design_Point": [f"dp{i+1}" for i in range(n_samples)],
    "T_ac_C": T_ac,
    "V_ac_ms": V_ac,
    "Q_rack_W": Q_rack,
    "T_wall_C": T_wall,
    "T_room_avg_C": T_room_avg,
    "T_rack_max_C": T_rack_max
})

df.to_csv("ac_room_samples.csv", index=False)
print("Saved ac_room_samples.csv with", len(df), "rows!")
print(df.head())
