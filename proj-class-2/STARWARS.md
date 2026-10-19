# Star Wars — Episode IV: A New Hope

A small, undirected weighted network: **22 characters and 60 edges**.
This example is separate from the 9/11 and airport networks.

From the repository root:

```powershell
.\.venv\Scripts\python.exe .\proj-class-2\starwars.py
```

Open `proj-class-2/output/starwars.html`. The file works offline and includes
all data, styles and scripts. The template is `starwars_explorer.html`.

## Ready-made CSV network

Files in `data/starwars/` are unmodified downloads from Pablo Barberá's teaching repository:

- [nodes.csv](https://raw.githubusercontent.com/pablobarbera/data-science-workshop/master/sna/data/star-wars-network-nodes.csv): `name,id`.
- [edges.csv](https://raw.githubusercontent.com/pablobarbera/data-science-workshop/master/sna/data/star-wars-network-edges.csv): `source,target,weight`.

Downloaded on 2026-10-18. Edge endpoints are **character names**, not numeric IDs.
The importer maps these names to the IDs in the node file. It preserves isolated
characters and rejects unknown endpoints, duplicate names/IDs, duplicate undirected
edges, self-loops and nonpositive or noninteger weights.

Original dataset: Evelina Gabasova (2016), *Star Wars social network*,
[DOI: 10.5281/zenodo.1411479](https://doi.org/10.5281/zenodo.1411479).
See the [original methodology](https://github.com/evelinag/star-wars-network-data).
The network represents shared scenes, not necessarily direct dialogue. The original
all-character version adds R2-D2 and Chewbacca using scene mentions.

## Meaning of weights

An edge weight counts the scenes shared by its two characters. For example,
C-3PO and R2-D2 have a weight of 17. An edge is undirected, so source/target
ordering has no narrative meaning.

- **Degree:** number of distinct neighbors.
- **Strength:** sum of incident edge weights. It is not the character's number
  of distinct scenes, because a scene can contribute to multiple pairs.
- **Communities:** weighted greedy modularity, not factions supplied by the source.
- **Layout:** weighted spring layout, seed 42; stronger ties attract more strongly. Components are laid out separately to prevent isolated nodes from compressing the main network.
- **Betweenness and clustering:** unweighted. Shared-scene counts represent relationship strengths.

Global metrics describe the full network. Average path length and diameter of
the entire graph are undefined when it is disconnected. The isolated character GOLD FIVE is retained, and isolated-node labels remain visible regardless of the degree threshold.

## Explorer

Zoom, pan, drag nodes, search characters, click for details, filter communities,
explore one/two-hop neighborhoods, and export the current SVG view. Node and label
size reflect degree. Edge width reflects weight. The minimum-shared-scenes slider
filters edges; component counts and neighborhoods respect that threshold.
The neighbor list and node metrics are explicitly for the full network.

The label threshold defaults to degree 2. Labels that would overlap are hidden
until there is enough space. Reset restores filters, layout and framing.
