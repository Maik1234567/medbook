# Diagrams

| File | What it shows | Source |
|---|---|---|
| `use_cases.png` | System use case diagram | `src/use_cases.py` (matplotlib) |
| `class_overview.png/.svg` | Class diagram of the whole system, GoF patterns marked by colour | `src/class_diagrams.py` (Graphviz) |
| `class_*.png/.svg` | Detailed class diagram fragments per subsystem | `src/class_diagrams.py` |
| `architecture.png` | Layered architecture | `src/architecture.py` |
| `er_diagram.png/.svg` | Database ER diagram | `src/er_diagram.py` |
| `sequence_booking.png/.svg` | Booking an appointment, step by step | `src/sequence_booking.mmd` (Mermaid) |
| `state_diagram.png/.svg` | Appointment lifecycle (State pattern) | `src/state_diagram.mmd` (Mermaid) |

To regenerate: `cd docs/diagrams/src && python3 class_diagrams.py && python3 er_diagram.py && python3 use_cases.py && python3 architecture.py`
(requires Graphviz and matplotlib); Mermaid diagrams: `mmdc -i state_diagram.mmd -o ../state_diagram.png`.
