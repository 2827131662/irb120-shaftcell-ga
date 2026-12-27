# Third-party notices

## TSP-GA

- Repository: <https://github.com/lccasagrande/TSP-GA>
- Author: Lucas C. Casagrande
- License: MIT (Copyright (c) 2018 Lucas C. Casagrande)
- Snapshot used: `master`, git tree `cd72ff44dd95f550384662d60364bdbb462d0262`
- Archive SHA-256: `0D5E0D8F1EDDF394892158DE040FBEAB42D98FA5C78E56CB09995D2A6522F6B3`

An unmodified repository snapshot is included under `third_party/TSP-GA/` for provenance and comparison. The upstream README, `src/tsp_ga.py`, `src/main.py`, `src/utils.py`, LICENSE and sample data are retained. The upstream project solves a geographic TSP with `haversine` distances and a `Gene`/`Individual`/`Population` object model. It does **not** contain shaft assemblies, ABB kinematics, press scheduling, buffers or the course report.

The present project's `shaftcell` code is an application-layer reimplementation. It reuses the teaching idea of a modular GA but changes the representation to a precedence-safe multiset permutation and replaces the distance objective with a resource-constrained production schedule. It is not a line-by-line port of the upstream numerical model.

## Public data and standards

ABB product information, ISO standards, journal papers and books are cited in the report; no paid standard text or ABB PDF is redistributed. The generated figures are original diagrams authored for this project and are released under the repository's MIT license.
