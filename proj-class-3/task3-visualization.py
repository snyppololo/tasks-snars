from time import sleep

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation


# I started by using forces but quickly learned that computation with forces gets stuck in local minima
# Annealing simulation instead is an approximation technique that tries to test different "valleys" of the function
# and it does so by accepting new configurations even when worse with a certain (decreasing) probability

# Repulsion: potential C / d, which gives force C / d^2
# Spring: potential 1/2 * k (d - L)^2, which gives force k (d - L)

def energy(pos, edges, k=1.0, C=0.5, L=1):
    # This function computes the total current energy of the system, our objective is to reduce the energy overall
    # @params:
    # pos: array of pairs (x,y) containing nodes positions in the 2nd space [0,1) x [0,1)
    # edges: array of pairs (i, j), each element represents an edge between node i and node j
    # k: elastic constant for the spring (all springs have the same k)
    # C: charge of a node (all nodes have the same charge)
    # L: length at rest of the spring (default = 0)
    E = 0.0
    n = len(pos)
    for i in range(n):
        for j in range(i + 1, n):
            d = np.linalg.norm(pos[i] - pos[j]) + 1e-9 # the term 1e-9 is to avoid having d=0 (would divide by 0 later)
            E = E + C / d
    for i, j in edges:
        d = np.linalg.norm(pos[i] - pos[j])
        E += 0.5 * k * (d - L) ** 2
    return E

def node_energy(pos, i, adj, k=1.0, C=0.5, L=1):
    d = np.linalg.norm(pos - pos[i], axis=1)
    d[i] = np.inf                                  # skip self (C/inf = 0)
    E = np.sum(C / (d + 1e-9))
    for j in adj[i]:
        E += 0.5 * k * (d[j] - L) ** 2
    return E

def anneal(pos, edges, iterations=20000, T0=1.0, T_end=1e-3, sigma0=0.3, snap_every=300):
    # Annealing algorithm works by accepting even when the energy grows (we aim at minimizing it)
    # with a certain percentage that depends on the temperature T. Temperature T decreases at each step.
    # Sigma0 is the minimum move size, used because sigma (actual move size) decreases at each step
    pos = pos.copy()
    E = energy(pos, edges) #compute total energy ones at the start
    n = len(pos)

    snapshots = [pos.copy()]  # layouts over time
    snap_iters = [0]
    E_hist = [E]  # energy at every iteration

    # build adj matrix before the loop
    adj = [[] for _ in range(n)]
    for a, b in edges:
        adj[a].append(b);
        adj[b].append(a)

    for it in range(iterations):
        frac = it / iterations
        T = T0 * ((T_end / T0) ** frac)            # temperature decreases smoothly
        sigma = sigma0 * (1 - frac) + 0.01       # move size decreases too

        i = rng.integers(n)                      # pick a random node
        E_old_i = node_energy(pos, i, adj)
        old = pos[i].copy()
        pos[i] += rng.normal(0, sigma, size=2)   # random proposal (from gaussian distr.)

        E_new_i = node_energy(pos, i, adj) # compute new energy of the node after movement
        dE = E_new_i - E_old_i
        print(dE)
        if dE < 0 or rng.random() < np.exp(-dE / T): # if we reduced the energy or we accepted because of the exploration rule
            E = E + dE                          # accept
        else:
            pos[i] = old                        # reject, undo

        E_hist.append(E)
        if (it + 1) % snap_every == 0:
            snapshots.append(pos.copy())
            snap_iters.append(it + 1)
    return pos, snapshots, snap_iters, np.array(E_hist)

def draw_animated_annealing(snapshots, snap_iters, edges, on_finish=None):
    fig, ax = plt.subplots(figsize=(6, 6))
    # fixed limits computed from all snapshots, so the view doesn't jump
    allpts = np.vstack(snapshots)
    margin = 0.5
    ax.set_xlim(allpts[:, 0].min() - margin, allpts[:, 0].max() + margin)
    ax.set_ylim(allpts[:, 1].min() - margin, allpts[:, 1].max() + margin)
    ax.set_aspect("equal")
    ax.axis("off")

    # graphical objects (nodes, edges, text, labels) created once, updated every frame
    p0 = snapshots[0]
    lines = [ax.plot([p0[i, 0], p0[j, 0]], [p0[i, 1], p0[j, 1]],
                     color="gray", zorder=1)[0] for i, j in edges]
    dots = ax.scatter(p0[:, 0], p0[:, 1], s=300, zorder=2)
    labels = [ax.text(*p0[i], str(i), ha="center", va="center",
                      color="white", zorder=3) for i in range(n)]
    title = ax.set_title("")
    last = len(snapshots) - 1
    finished = False  # guard: call on_finish only once

    def update(frame):
        nonlocal finished
        p = snapshots[frame]
        for line, (i, j) in zip(lines, edges):
            line.set_data([p[i, 0], p[j, 0]], [p[i, 1], p[j, 1]])
        dots.set_offsets(p)
        for i, lab in enumerate(labels):
            lab.set_position(p[i])
        title.set_text(f"iteration {snap_iters[frame]}")
        if frame == last and not finished and on_finish is not None:
            finished = True
            on_finish()

    return FuncAnimation(fig, update, frames=len(snapshots),
                        interval=60, repeat=False)

def plot_energy(E_hist):
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(E_hist)
    ax.set_yscale("log")
    ax.set_xlabel("iteration")
    ax.set_ylabel("energy")
    ax.set_title("Energy during annealing")
    return fig

def show_energy():
    fig = plot_energy(E_hist)
    fig.show()

if __name__ == "__main__":
    # graph as an edge list
    n = 8
    # edges = [(1, 2), (3, 4), (5, 6), (6, 7), (7, 0), (0, 4)]
    edges = [(0, 1), (1, 2), (2, 3), (3, 0),  # quadrato A
             (4, 5), (5, 6), (6, 7), (7, 4),  # quadrato B
             (0, 4), (2, 6)]  # collegamenti

    rng = np.random.default_rng(seed=42)
    pos = rng.random((n, 2)) * np.sqrt(n)  # array with random (x,y) positions for nodes in the range [0,1)*sqrt(n)
    iters = 3500 * n - 800
    final, snapshots, snap_iters, E_hist = anneal(pos=pos, edges=edges, iterations=iters)

    def show_energy():
        sleep(0.5)
        fig = plot_energy(E_hist)
        fig.show()

    ani = draw_animated_annealing(snapshots, snap_iters, edges, on_finish=show_energy)
    plt.show()  # shows both figures

