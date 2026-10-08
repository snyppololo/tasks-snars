import matplotlib.pyplot as plt
import numpy as np

# Set the grid parameters
grid_size = 17  # Number of points along each axis (from -5 to 5)
spacing = 1.0  # Distance between adjacent lattice points (lattice constant a)

# Take interval [-grid_size // 2 +1, grid_size // 2 +1] and generate coordinates for the points evenly spaced in this interval
coords = np.arange(-grid_size // 2 + 1, grid_size // 2 + 1) * spacing

# Create 2D coordinate arrays for all lattice points
x, y = np.meshgrid(coords, coords)

fig, ax = plt.subplots(figsize=(9, 9))

# Draw horizontal and vertical grid lines connecting nearest neighbors
for val in coords:
    ax.axhline(val, color="lightgray", linestyle="--", linewidth=1, zorder=1)
    ax.axvline(val, color="lightgray", linestyle="--", linewidth=1, zorder=1)

# Plot the lattice points
ax.scatter(x, y, color="navy", s=60, zorder=2, label="Lattice points")

# Formatting
ax.set_aspect("equal")
ax.set_title("Square Lattice")
ax.set_xlabel("x")
ax.set_ylabel("y")
ax.legend(loc="upper right")
plt.tight_layout()
plt.show()