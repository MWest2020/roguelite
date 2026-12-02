# core/

The gameplay engine shared by every Theme Pack: movement, rooms, the projectile pipeline
(six hooks), statuses and their reaction table, stats, items as data, seeded RNG streams.

The Core knows no themes (spec §7). Nothing in this folder names a theme, loads a path under
`res://themes/`, or contains theme text, sprites or audio. A theme is chosen at runtime and
handed to the Core as data. `tests/run_tests.gd` fails the build if code here mentions a theme.
