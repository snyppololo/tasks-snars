"""Compute node degrees for the undirected weighted graph from task4.py."""

n = 6  # number of nodes
vertices = list(range(n))

# Same graph as task4.py; repeated so this script runs independently
# Importing task4.py would also open its plot window
edges = [
    (0, 1, 3),
    (1, 2, 5),
    (2, 3, 2),
    (3, 4, 7),
    (4, 5, 4),
    (5, 0, 6),
    (0, 3, 8),
]

# Start every degree at zero
degrees = [0] * n

# Every undirected edge contributes one to each endpoint's degree
# We count edges, not their weights
for i, j, weight in edges:
    degrees[i] += 1
    degrees[j] += 1

# Display labels starting at 1, as in task4.py
for i in vertices:
    print(f"Node {i + 1}: degree {degrees[i]}")

# Sum of degrees equals twice the number of undirected edges
print(f"Sum of degrees: {sum(degrees)} = 2 x {len(edges)} edges")
