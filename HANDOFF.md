# Rainbow Road Trip: handoff

Phone-first web app for the Graham family's road-trip game. Hosted on GitHub Pages at
`artificialfear/rainbow-road-trip` (https://artificialfear.github.io/rainbow-road-trip/).

## Rules (decided by Mat)
- 7 colors: red, orange, yellow, green, blue, indigo, violet. (Mat's first list skipped green; he chose to include it.)
- One shared team board. Order doesn't matter.
- A Cybertruck sighting resets every color for everyone. As of v1.1 the button resets immediately with no confirmation (Mat asked to remove it); Undo covers mis-taps. A Cybertruck no longer records who spotted it.
- Moving cars only; parked cars don't count. The app shows this as a reminder and doesn't enforce it.
- Win = all 7 before arriving. "We arrived" ends the trip as a loss.

## Files
- `index.html`: the whole app (inline CSS and JS, no dependencies).
- `sw.js`: service worker for offline use (network first, cache fallback). **Bump `CACHE` when shipping changes.**
- `manifest.webmanifest`, `icon.svg`, `icon-192.png`, `icon-512.png`: install-to-home-screen support.
- `tests/smoke.py`: Playwright smoke test (`python3 tests/smoke.py`); screenshots go to `tests/shots/` (gitignored).

## Technical notes
- All state lives in localStorage key `rainbowRoadTrip.v1`, so it's per device. Each phone keeps its own board; there's no sync between phones.
- The undo stack (20 deep) is kept in memory only and is cleared on reload and on a new trip.
- The screen wake lock is re-acquired whenever the page becomes visible.
- Spotter names are optional (Settings > Family members). With no names, tapping a color marks it immediately.
- `window.__RRT.state` is exposed for tests.

## Open ideas (not built)
- Live sync across several phones (would need a backend such as Firebase).
- Scoring per spotter or a family leaderboard.
- Sound effects.
