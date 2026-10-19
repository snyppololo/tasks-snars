# Week 2 — 9/11 association network

Task **2.1**: import a network from an external source and draw it clearly.
This project imports two CSV files and produces a single interactive HTML file
that works offline. The computed metrics can also support the discussion of
network characteristics in task **2.3**.

## Getting started

From the repository root, using the existing Python environment:

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\proj-class-2\requirements.txt
.\.venv\Scripts\python.exe .\proj-class-2\task1.py
```

Open `proj-class-2/output/network_911.html` in a browser. No server, internet
connection, or external JavaScript libraries are required. If the HTML file
already exists, open it directly: Python is only needed to regenerate it from the CSV files.

Options:

```powershell
.\.venv\Scripts\python.exe .\proj-class-2\task1.py --data-dir .\proj-class-2\data --output .\proj-class-2\output\network_911.html --seed 42
```

The seed makes the layout reproducible within the same software environment.
The `--data-dir` option requires the CSV schema described below, rather than arbitrary CSV files.

## Data and provenance

- **62 nodes**, **152 edges**; a simple, undirected, unweighted network.
- Node: a person included in the historical reconstruction.
- Edge: a social association reported by the source; it does not measure relationship strength.
- [Dataset page on Netzschleuder](https://networks.skewed.de/net/terrorists_911).
- [CSV archive used by this project](https://networks.skewed.de/net/terrorists_911/files/terrorists_911.csv.zip).
- [Original archive maintained by Aaron Clauset](https://aaronclauset.github.io/datacode.htm),
  which states that the data published on that page are in the public domain.
- Citation requested by the original archive: V. Krebs, *Mapping networks of
  terrorist cells*, Connections 24, 43–52 (2002).

The three files in `data/` are preserved **unchanged** from the CSV archive.
`gprops.csv` retains the source description, citation, and metadata.

| File / column | Purpose |
| --- | --- |
| `nodes.csv`: `index` | Node key referenced by edges, from 0 to 61 |
| `nodes.csv`: `id` | Historical person identifier; **not** the key used by edges |
| `nodes.csv`: `name` | Name; underscores and control characters are cleaned only for display |
| `nodes.csv`: `group` | Original code 0–4, separate from detected communities |
| `nodes.csv`: `_pos` | Catalogue positions, ignored; Python computes the layout |
| `edges.csv`: `source`, `target` | Two values from the **`index`** column |

For example, edge `0,1` connects **Samir Kashk** to **Essid Sami Ben Khemais**,
whose historical IDs are 1 and 5 respectively. Confusing `index` with `id`
would produce an incorrect network. The CSV header has a `#` prefix.

The source describes the original groups as metadata about the aircraft, if any.
The consulted archives do not include an explicit mapping from codes to flight names,
so the interface retains the labels **Group 0…4** without inventing a mapping.
Tarek Maaroufi's name contains a U+0003 control character in the source; it is
removed from the HTML label while the original CSV is preserved.

This reconstruction uses public information collected after the events.
Inclusion in the network, degree, and community membership **do not establish
individual responsibility**, and the data do not necessarily capture every relationship.

## What Python does

1. Reads and validates the CSV files: required columns, unique indices, existing
   endpoints, no self-loops, and no duplicate edges, including reversed pairs.
2. Builds a `networkx.Graph`, preserving any isolated nodes.
3. Computes degree, normalized betweenness, connected components, density,
   average clustering, average shortest-path length, and diameter. Average
   shortest-path length and diameter of the full graph remain undefined if it is disconnected.
4. Detects communities using `greedy_modularity_communities`, without weights.
5. Computes a force-directed layout using `spring_layout` with seed 42.
6. Embeds data, coordinates, and metrics into the `explorer.html` template to
   generate `output/network_911.html`.

With the current data and environment: one component, five communities, density
0.08038, average clustering 0.48637, average shortest-path length 2.94553, diameter 5.
Panel metrics always describe the full graph; filters do not recalculate them.
The counter below the drawing describes the current view instead.

## Interactions

- Use the mouse wheel or `+`/`−` buttons to zoom; drag the background to pan.
- Drag individual nodes to adjust the layout. `Fit` frames the visible nodes.
- Search by name or click a ranking entry. Results hidden by filters are made visible.
- Click a node to see its details, degree, betweenness, groups, and neighbors.
- View the full network or a neighborhood within one or two steps.
- Color nodes and edges by detected community or original group; use the clickable legend and filter.
- Show names above an adjustable degree threshold (default: 5). Label size reflects
  degree; overlap detection hides some labels when space is limited. Zooming in
  can reveal more names. Hover over any node to see its name.
- Small nodes have varying sizes, with thin, curved edges. Gradients connect the
  colors of their endpoints; curves do not represent direction or weight.
- `Reset network` restores filters, selection, original coordinates, and framing.
- Export the current view to SVG, including colors, selections, and visible labels.
- Keyboard: use `Tab` and `Enter` to select nodes, and `Esc` to clear selection.
  When the drawing has focus, use `+`/`−` to zoom and arrow keys to pan.

## Files

```text
proj-class-2/
  data/nodes.csv
  data/edges.csv
  data/gprops.csv
  task1.py                 # import, analysis, generation
  explorer.html            # HTML/CSS/JavaScript template with no dependencies
  output/network_911.html  # complete standalone result
  requirements.txt
  test_task1.py
```

## Import checks

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s .\proj-class-2 -p "test_*.py" -v
```

The tests check network size, correct mapping between indices and people, label
cleanup, rejection of inconsistent CSV files, isolated nodes, and safe embedding
of data in the HTML document.

## Airport routes example

A second CSV example adds 3,503 airports and 46,389 directed, distance-weighted routes. See [AIRPORTS.md](AIRPORTS.md) for generation commands and methods, and open [the airport explorer](output/airports.html).


## Star Wars example

Episode IV: A New Hope adds a small weighted CSV network with 22 characters and 60 edges. See [STARWARS.md](STARWARS.md) for generation commands and methods, and open [the Star Wars explorer](output/starwars.html).

