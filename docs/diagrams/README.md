# Діаграми

| Файл | Що показує | Джерело |
|---|---|---|
| `use_cases.png` | Use Case діаграма системи | `src/use_cases.py` (matplotlib) |
| `class_overview.png/.svg` | Діаграма класів системи в цілому, GoF-патерни позначені кольорами | `src/class_diagrams.py` (Graphviz) |
| `class_*.png/.svg` | Детальні фрагменти діаграми класів за підсистемами | `src/class_diagrams.py` |
| `architecture.png` | Багатошарова архітектура | `src/architecture.py` |
| `er_diagram.png/.svg` | ER-діаграма бази даних | `src/er_diagram.py` |
| `sequence_booking.png/.svg` | Послідовність запису на прийом | `src/sequence_booking.mmd` (Mermaid) |
| `state_diagram.png/.svg` | Життєвий цикл запису (патерн State) | `src/state_diagram.mmd` (Mermaid) |

Перегенерувати: `cd docs/diagrams/src && python3 class_diagrams.py && python3 er_diagram.py && python3 use_cases.py && python3 architecture.py`
(потрібні Graphviz і matplotlib); Mermaid-діаграми: `mmdc -i state_diagram.mmd -o ../state_diagram.png`.
