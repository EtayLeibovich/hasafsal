# Design rules - הספסל

The site looks like matchday, not like a SaaS dashboard. Every new section must fit in.

## Identity
- Picture: the pitch-green band with chalk lines and the 4th official's LED substitution board.
  New "hero" moments reuse stadium objects (board, scoreboard, team sheet, tactics board, ticket) -
  never generic cards with icons.
- Colour: `--grass` (dominant), white / `--alt` grounds, ink. Results always use `--up` (green),
  `--down` (red), `--held` (grey). No other accent colours. No purple, no neon gradients.
- Type: `Karantina` 700 (`var(--display)`) for headings, big numbers and ranks;
  `Assistant` for body. Body 16px, nothing under 13px.
- Dark mode is automatic (`light-dark()` tokens in style.css). Add new colours as tokens there.

## Writing
- Hebrew, RTL. Headings state a finding or ask the fan's question ("מי משנה משחקים...?").
- No "01 ·" section numbers, no tracked-caps eyebrows, no emoji icons, no slogans, no filler.
- Numbers with signs or scores go through `ltr()` in app.js so RTL doesn't flip them.
- Small samples are noise: show n, and use a minimum-appearances threshold.

## Layout
- Full-width `.band` sections alternating `--bg` / `.alt`; content max 1240px.
- Must work at 375px with no sideways scroll; wide tables sit in an overflow-x wrapper.
- Charts: hand-written SVG/HTML in app.js like the existing ones (no chart libraries),
  with tooltips via `bindTips` and a "הצג כטבלה" table view.
- Controls: 44px targets, 16px inputs, visible focus.
