# Rainbow Road Trip: handoff

Phone-first web app for the Graham family's road-trip game.
Live: https://artificialfear.github.io/rainbow-road-trip/ (repo `artificialfear/rainbow-road-trip`, Pages from main / root).

## Rules (decided by Mat)
- Rainbow colors, any order, on one shared team board.
- Indigo rule, set per trip in Settings: 7 colors (navy or dark blue counts as indigo) or 6 colors (blue and indigo combined).
- A Cybertruck resets every color for everyone. The button resets **instantly**, with no confirmation (Mat asked for this in v1.1). Undo covers mis-taps, and the pop-up afterward lets you tag who saw it (the "Cybertruck curse").
- Moving cars only. The app shows this as a reminder and doesn't enforce it.
- Win = every color before arriving. "We arrived" ends the trip as a loss.

## Files
- `index.html`: the whole app (inline CSS and JS).
- `vendor/mqtt.min.js`: MQTT.js 5.16.1, bundled locally (no CDN).
- `sw.js`: offline service worker (network first, cache fallback). **Bump `CACHE` whenever you ship.**
- `manifest.webmanifest` and the icons: install-to-home-screen support.
- `tests/smoke.py`: Playwright tests for solo play plus two-phone sync through a local broker (`tests/broker.js`, Aedes). Setup: `cd tests && npm install`, then run `python3 tests/smoke.py`. Screenshots go to `tests/shots/` (gitignored).

## Data model (v2)
- localStorage key `rainbowRoadTrip.v2`. Settings, players and history are migrated from `.v1` on first load.
- `trip = {id, startedAt, meta:{destination, deadline, players, colorMode, at}, status:{value, at, endedAt}, events:{id:{type:'found'|'cyber', color, at, by, byAt, undone}}}`
- The board is **derived** from events: colors whose `found` event is after the last non-undone `cyber` event. Nothing stores "the current board" directly.
- Undo never deletes anything. It sets `undone: true` on an event, or adds a new event to undo a removal.
- Merge (`mergeTrips`) never depends on order:
  - Different trip ids: the trip with the later `startedAt` wins.
  - `meta` and `status`: the copy with the later `at` wins.
  - Events are unioned; `undone` is OR'd; `by` is last-write-wins by `byAt`.
- `reconcile()` handles the auto-win when every color is found, and upserts or removes this trip's history entry.

## Sync
- One room = MQTT topic `rainbow-road-trip/v2/<CODE>`, with a 5-character code.
- Each phone publishes its full trip as a retained message (QoS 1) to **both** public brokers, `wss://broker.emqx.io:8084/mqtt` and `wss://broker.hivemq.com:8884/mqtt`. Because the merge is idempotent, it doesn't matter which broker a phone reaches or whether it gets duplicates.
- A phone republishes after receiving only if its merged copy differs from the message, so the phones converge without looping.
- Joining a room adopts the room's retained trip. If no trip arrives within 6 seconds, the joining phone's own trip becomes the room's trip.
- `?broker=ws://...` overrides the broker list (used by the tests). `?room=CODE` opens a prompt to join that room.
- Privacy: public brokers are readable by anyone who knows the topic. A room exposes only first names, a destination and colors.
- **Not yet verified on the real public brokers.** The sandbox can't reach them; sync was tested against a local broker only.
- History and all-time stats are kept per phone. Every phone records the shared trip when it ends.

## Open ideas
- Sound effects (Mat could record his own).
- Hard mode (colors in strict order) and an easy mode (a Cybertruck removes only the latest color).
- Fastest rainbow per destination.
