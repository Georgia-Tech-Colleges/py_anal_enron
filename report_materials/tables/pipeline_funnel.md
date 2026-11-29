| step | count | unit | source | status |
| --- | --- | --- | --- | --- |
| Raw corpus | 251734 | JSON email files | dataset.json; extracted directory | Reproduced during this run |
| Deduplicated | 242552 | emails | DuckDB emails | Reproduced during this run |
| Date window | 240617 | emails | Date predicate on emails; verified against stats | Reproduced during this run |
| Network scope | 89580 | emails | DuckDB scope | Reproduced during this run |
| Ranking eligible | 85589 | emails | filtered.rank_eligible (flagged rows remain stored) | Reproduced during this run |
| Subject groups | 51963 | normalized-subject groups | Original thread_key on eligible messages; verified against stats | Reproduced during this run |
| Top candidates | 50 | group representatives | DuckDB top_threads | Reproduced during this run |
| Checklist qualified | 6 | reviewed representatives | Aligned committed judgments replayed by Stage 6 | Replayed saved judgments |
| Final selection | 5 | selected email references | DuckDB final_five; saved human judgments | Replayed saved judgments |
