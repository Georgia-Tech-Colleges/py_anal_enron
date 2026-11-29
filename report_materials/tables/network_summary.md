| measurement | value | status |
| --- | --- | --- |
| underlying_nodes | 1802 | Reconstructed from reproduced database |
| underlying_edges | 2890 | Reconstructed from reproduced database |
| admitted_seeds | 15 | Reconstructed from reproduced database |
| admitted_neighbors | 213 | Reconstructed from reproduced database |
| displayed_nodes | 25 | Reconstructed from reproduced database |
| displayed_edges | 90 | Reconstructed from reproduced database |
| participant_set_and_neighbor_weights_match | True | Reconstructed from reproduced database |
| selection | All inferred seed addresses plus ten admitted neighbors with greatest maximum edge weight to an expansion seed; ties by address. Induced edges from the Stage 2 ego graph. | Reconstructed from reproduced database |
| graph_source | emails with date_ok; no investigation-window restriction, matching src/s2_scope.py:60-105 | Reconstructed from reproduced database |
| layout | Deterministic two columns: seeds sorted by configured role/address; neighbors ordered by descending strongest-seed weight then address. Seed-to-seed edges curve left. No random procedure. | Reconstructed from reproduced database |
| random_seed | not applicable (deterministic layout) | Reconstructed from reproduced database |
| node_sizes | 100 + 28*log(1 + displayed weighted degree) | Reconstructed from reproduced database |
| edge_widths | 0.35 + 1.8*log(1+messages)/log(1+largest displayed edge) | Reconstructed from reproduced database |
| labels | Address local parts; nodes represent addresses, not identity-resolved people | Reconstructed from reproduced database |
