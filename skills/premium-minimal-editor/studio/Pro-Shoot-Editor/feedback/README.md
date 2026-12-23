# Feedback memory

- `preferences.json`: lasting wishes from the user ("always", "never", "hamesha"). Read before every set of five directions.
- `project_notes.json`: corrections that count for one video only.

Add with `pse.py feedback global "..."` or `pse.py feedback <project> "..."`. Only the user's own words go in here. A newer wish wins over an older one.
