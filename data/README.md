# Data

Nothing in this tree is tracked by git. The folders and their README files are tracked so the
layout survives a clone.

| Folder | Holds |
| --- | --- |
| `raw/` | data as delivered or downloaded, untouched |
| `interim/` | buffered routing inputs and preserved source-grid snapshots; not serving outputs |
| `derived/` | analysis outputs and final cubes |

Dataset configuration lives under `config/datasets/`; it records source and acquisition dates.
Generated run metadata records when a derived output was created.
