import matplotlib.pyplot as plt
import numpy as np


class InfiniteSquareLattice:

    def __init__(self, spacing=1.0):
        self.spacing = spacing
        self.fig, self.ax = plt.subplots(figsize=(7, 7))
        self.ax.set_aspect("equal")

        # Initial view window
        self.ax.set_xlim(-5, 5)
        self.ax.set_ylim(-5, 5)

        # Plot placeholders
        (self.points_scatter,) = self.ax.plot(
            [], [], "o", color="navy", markersize=6
        )

        # Connect axis limit changes (zoom / pan) to updater
        self.ax.callbacks.connect("xlim_changed", self.update_view)
        self.ax.callbacks.connect("ylim_changed", self.update_view)

        self.update_view(None)

    def update_view(self, _):
        # Read current view boundaries
        x_min, x_max = self.ax.get_xlim()
        y_min, y_max = self.ax.get_ylim()

        # Find integer ranges visible in the current viewport
        i_min = int(np.floor(x_min / self.spacing))
        i_max = int(np.ceil(x_max / self.spacing))
        j_min = int(np.floor(y_min / self.spacing))
        j_max = int(np.ceil(y_max / self.spacing))

        # Generate only visible lattice coordinates
        x_vals = np.arange(i_min, i_max + 1) * self.spacing
        y_vals = np.arange(j_min, j_max + 1) * self.spacing
        xx, yy = np.meshgrid(x_vals, y_vals)

        # Update plotted coordinates
        self.points_scatter.set_data(xx.ravel(), yy.ravel())
        self.fig.canvas.draw_idle()


viewer = InfiniteSquareLattice(spacing=1.0)
plt.title("Interactive Infinite Square Lattice")
plt.show()