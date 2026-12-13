"""ER diagram of the MedBook database (Graphviz)."""
import subprocess
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent
TABLES = {
    "users": ("#B3E5FC", [("PK", "id", "INTEGER"), ("", "email", "TEXT UNIQUE"), ("", "password_hash", "TEXT"),
                          ("", "role", "patient | doctor | admin"), ("", "full_name", "TEXT"), ("", "phone", "TEXT"),
                          ("", "is_active", "INTEGER"), ("", "created_at", "TEXT")]),
    "patients": ("#C8E6C9", [("PK, FK", "user_id", "→ users.id"), ("", "birth_date", "TEXT"),
                             ("", "preferred_channel", "email | sms | both")]),
    "doctors": ("#C8E6C9", [("PK, FK", "user_id", "→ users.id"), ("FK", "specialization_id", "→ specializations.id"),
                            ("", "bio", "TEXT"), ("", "room", "TEXT"), ("", "experience_years", "INTEGER"),
                            ("", "slot_minutes", "INTEGER (10..120)")]),
    "specializations": ("#FFE0B2", [("PK", "id", "INTEGER"), ("", "name", "TEXT UNIQUE"), ("", "description", "TEXT")]),
    "working_hours": ("#FFE0B2", [("PK", "id", "INTEGER"), ("FK", "doctor_id", "→ doctors.user_id"),
                                  ("", "weekday", "INTEGER (0..6)"), ("", "start_time", "TEXT «HH:MM»"),
                                  ("", "end_time", "TEXT «HH:MM»"), ("", "UNIQUE (doctor_id, weekday)", "")]),
    "appointments": ("#FFF59D", [("PK", "id", "INTEGER"), ("FK", "patient_id", "→ patients.user_id"),
                                 ("FK", "doctor_id", "→ doctors.user_id"), ("", "starts_at, ends_at", "TEXT (ISO 8601)"),
                                 ("", "status", "scheduled | confirmed |"), ("", "", "completed | cancelled | no_show"),
                                 ("", "reason", "TEXT"), ("", "doctor_notes", "TEXT NULL"),
                                 ("", "cancelled_by", "TEXT NULL"), ("", "reminder_sent_at", "TEXT NULL"),
                                 ("", "created_at, updated_at", "TEXT"),
                                 ("", "UNIQUE (doctor_id, starts_at) WHERE status IN (scheduled, confirmed)", "")]),
    "notifications": ("#D1C4E9", [("PK", "id", "INTEGER"), ("FK", "user_id", "→ users.id"),
                                  ("", "channel", "email | sms | in_app"), ("", "recipient", "TEXT"),
                                  ("", "subject, body", "TEXT"), ("", "status", "sent | failed"),
                                  ("", "event", "TEXT"), ("", "created_at", "TEXT")]),
    "audit_log": ("#CFD8DC", [("PK", "id", "INTEGER"), ("", "event", "TEXT"), ("", "payload", "TEXT (JSON)"),
                              ("", "created_at", "TEXT")]),
    "settings": ("#CFD8DC", [("PK", "key", "TEXT"), ("", "value", "TEXT")]),
}

def table(name, color, cols):
    rows = [f'<TR><TD BGCOLOR="{color}" COLSPAN="3"><B>{name}</B></TD></TR>']
    for key, col, typ in cols:
        port = col.split(",")[0].strip() or "x"
        if not typ and col.startswith("UNIQUE"):
            rows.append(f'<TR><TD></TD><TD ALIGN="LEFT" COLSPAN="2"><I><FONT POINT-SIZE="9">{col}</FONT></I></TD></TR>')
            continue
        name_html = f"<B>{col}</B>" if "PK" in key else col
        rows.append((f'<TR><TD ALIGN="LEFT" PORT="{port}_l"><FONT COLOR="#78909C">{key}</FONT></TD>' if key else f'<TR><TD PORT="{port}_l"> </TD>')
                    + f'<TD ALIGN="LEFT">{name_html or " "}</TD><TD ALIGN="LEFT" PORT="{port}_r">{typ}</TD></TR>')
    return (f'{name} [label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="3" COLOR="#37474F">'
            + "".join(rows) + "</TABLE>>];")

lines = ['digraph ER {',
         '  graph [rankdir=LR, fontname="DejaVu Sans", nodesep=0.5, ranksep=1.3, pad=0.3, dpi=200];',
         '  node [shape=plaintext, fontname="DejaVu Sans Condensed", fontsize=10.5];',
         '  edge [color="#455A64", fontname="DejaVu Sans Condensed", fontsize=9, fontcolor="#37474F", dir=both, arrowsize=0.9];']
lines += ["  " + table(n, c, cols) for n, (c, cols) in TABLES.items()]
lines += [
    '  appointments:patient_id_r:e -> patients:user_id_l:w [arrowtail=crow, arrowhead=teetee, label="N : 1"];',
    '  appointments:doctor_id_r:e -> doctors:user_id_l:w [arrowtail=crow, arrowhead=teetee, label="N : 1"];',
    '  working_hours:doctor_id_r:e -> doctors:user_id_l:w [arrowtail=crow, arrowhead=teetee, label="0..7 : 1"];',
    '  patients:user_id_r:e -> users:id_l:w [arrowtail=teetee, arrowhead=teetee, label="1 : 1"];',
    '  doctors:user_id_r:e -> users:id_l:w [arrowtail=teetee, arrowhead=teetee, label="1 : 1"];',
    '  doctors:specialization_id_r:e -> specializations:id_l:w [arrowtail=crow, arrowhead=teetee, label="N : 1"];',
    '  notifications:user_id_r:e -> users:id_l:w [arrowtail=crow, arrowhead=teetee, label="N : 1"];',
    '  {rank=same; appointments; working_hours;}',

    '  {rank=same; patients; doctors; notifications;}',
    '  {rank=same; users; specializations; audit_log; settings;}',
    
    '}']
src = OUT / "src" / "er_diagram.dot"
src.write_text("\n".join(lines), encoding="utf-8")
for fmt in ("png", "svg"):
    subprocess.run(["dot", f"-T{fmt}", str(src), "-o", str(OUT / f"er_diagram.{fmt}")], check=True)
