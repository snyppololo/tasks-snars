# Airport routes — weighted, directed CSV network

Run from the repository root:

```powershell
.\.venv\Scripts\python.exe .\proj-class-2\airports.py
```

Open `proj-class-2/output/airports.html`. The generated file is self-contained,
works offline, and has no external JavaScript dependencies. The 9/11 example
remains available at `output/network_911.html`.

## Source and import

Original CSVs are preserved in `data/airports/`:

- [airport-node-list.csv](https://github.com/neo4j-graph-examples/airport-routes/blob/main/data/airport-node-list.csv)
- [iroutes-edges.csv](https://github.com/neo4j-graph-examples/airport-routes/blob/main/data/iroutes-edges.csv)

Downloaded on 2026-10-18 from Neo4j's airport-routes example, based on Kelvin
Lawrence's air-routes dataset. This is a historical snapshot, not current flight
availability. The [dataset documentation](https://kelvinlawrence.net/book/PracticalGremlin.html)
defines route distances in miles. The viewer retains these weights in miles.

The nodes CSV contains 3,503 airports keyed by `iata`, including names, cities,
country and continent codes, and latitude/longitude. The edge columns are `src`,
`dest`, and `dist`. Edges are directed; reverse routes remain separate.

The route CSV has 46,399 rows. Ten rows use numeric endpoints such as `1` and `3`
rather than IATA codes. These do not match the node keys, so they are excluded
without guessing replacements. `output/airports_import_report.json` records
their source line numbers and original fields. The resulting graph contains
**3,503 airports and 46,389 directed routes**. The importer rejects duplicate
airports, invalid coordinates, duplicate routes, self-loops, and nonpositive or
nonfinite distances. Isolated airports are retained.

## Analysis and interaction

Python builds a `networkx.DiGraph` and computes incoming/outgoing degree,
outgoing strength (sum of route distances), density, and weak/strong component
counts. A high distance sum does not imply high passenger or flight traffic.

Canvas renders the network using geographic coordinates, with a longitude/latitude
grid rather than a basemap. Curved lines are schematic, not actual flight paths.
Date-line crossings wrap at the boundary. Colors indicate the departure continent;
node size reflects outgoing degree. Edge widths can encode distance. Highlighted
routes include direction arrows.

- Search by IATA code, airport name, or city; click nodes for details.
- Zoom with the wheel/buttons, pan by dragging, and use `Fit` to frame the view.
- Filter by continent (both endpoints must belong to the chosen continent) and
  maximum distance per leg. The label slider affects only label visibility.
- Select incoming, outgoing, or both directions for a selected airport.
- Export the current canvas view as PNG; reset restores the initial controls.
- Keyboard: search and controls are keyboard accessible; focus the canvas to
  zoom with `+`/`−` and pan with arrow keys.

All imported edges are rendered, with no random sampling. Labels are reduced
to avoid overlap, and selection fades unrelated edges. Global metrics and node
degrees describe the full imported graph; the bottom counter shows the filtered view.

## Files

`airports.py` generates the output from `airports_explorer.html` and the two CSVs.
It uses the same Python requirements as the existing example.

```powershell
.\.venv\Scripts\python.exe .\proj-class-2\airports.py --data-dir .\proj-class-2\data\airports --output .\proj-class-2\output\airports.html
```
