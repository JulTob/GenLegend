# The Spanish catalogue

Each file maps English to Spanish. A key is the inner HTML of one block of the sheet, with inline tags stripped of their attributes and numbers folded to `{0}`, `{1}`…:

```json
"You gain <b>{0}</b> Hit Points.": "Ganas <b>{0}</b> Puntos de Golpe."
```

| File | Holds |
|---|---|
| `01.json` to `15.json` | Rules text, split only to keep each file a readable size |
| `spells.json` | Spell names |
| `templates.json` | Sentences with slots, and `slots.json` the values that fill them |
| `items.json` | Pieces of item names and descriptions |
| `story.json`, `story_titles.json` | Pieces of the backstory and of its titles |
| `npc.json` | The sheet of an NPC, piece by piece: creatures, weapons, tags, conditions and texts |
| `ui.json` | Buttons, labels and notices |

When an English sentence changes, its key must change with it. `make verify-spanish` lists what is missing and fails below 95%.
