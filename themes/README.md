# themes/

One folder per Theme Pack: data (items, enemies, floors, reactions' names), sprites, audio and
translations (CSV for `TranslationServer`). No code that changes Core behaviour; a theme that
needs new behaviour asks for a generic Core extension instead (spec §12, M4).

- `b_helpdesk/`: "Have You Tried Turning It Off And On Again" (16+), the vertical slice, first.
- `a_druppel/`: "Druppel" (all ages), after M3, on the same Core.

Each pack has a `theme.json` with at least `id`, `name` and `rating`.
