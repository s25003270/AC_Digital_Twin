import numpy as np
from scipy.interpolate import RBFInterpolator

# 1. Create a 3D grid of room coordinates (replace with your Fluent X,Y,Z nodes later)
x = np.linspace(0, 4.0, 20)   # 4m room length
y = np.linspace(0, 3.0, 15)   # 3m room width
z = np.linspace(0, 2.8, 10)   # 2.8m room height
X_grid, Y_grid, Z_grid = np.meshgrid(x, y, z, indexing="ij")
coords = np.column_stack([X_grid.ravel(), Y_grid.ravel(), Z_grid.ravel()]) # 3,000 spatial points

# 2. Simulate 20 Fluent CFD training runs across 3 inputs: [T_ac, V_ac, Q_rack]
np.random.seed(42)
n_runs = 20
inputs = np.column_stack([
    np.random.uniform(18, 26, n_runs),     # T_ac (°C)
    np.random.uniform(1.0, 3.0, n_runs),   # V_ac (m/s)
    np.random.uniform(1000, 3500, n_runs)  # Q_rack (W)
])

# Build synthetic 3D temperature snapshots (hotter near racks at x=3m, cooler near AC at x=0.5m)
snapshots = np.zeros((len(coords), n_runs))
for i, (t_ac, v_ac, q_rack) in enumerate(inputs):
    dist_rack = np.sqrt((coords[:, 0] - 3.0)**2 + (coords[:, 1] - 1.5)**2)
    hot_plume = (q_rack / (450 * v_ac)) * np.exp(-0.8 * dist_rack) * (coords[:, 2] / 2.8)
    snapshots[:, i] = t_ac + hot_plume

# 3. POD Compression (SVD) — keep top 6 dominant spatial modes
mean_field = snapshots.mean(axis=1, keepdims=True)
U, S, Vt = np.linalg.svd(snapshots - mean_field, full_matrices=False)
n_modes = 6
modes = U[:, :n_modes]
mode_weights = (S[:n_modes, None] * Vt[:n_modes, :]).T  # Shape: (20 runs, 6 weights)

# 4. Save compressed ROM data (~150 KB) for cloud deployment
np.savez("ac_room_rom.npz", coords=coords, mean_field=mean_field,
         modes=modes, inputs=inputs, mode_weights=mode_weights)
print("Saved ac_room_rom.npz successfully!")
