## 0.3.3

- **A pause now shows.** Each flock has a **Paused** switch (`switch.chickens_paused`): on while the
  averages are paused, with the day the pause started as its `since` attribute. Turn it on to pause that
  flock from today, off to resume, the same as `egg_track.pause` and `egg_track.resume`. The card says
  **Paused since** and the date, in every layout, only while a pause is still going. Before this nothing
  showed a pause, and one that was never resumed quietly left every later day out of the averages, the
  lay rate and the days in a row.
- **Midnight refresh where the clocks change at midnight.** "Today" starts again at the start of each
  local day, even on a day that has no 00:00 because the clocks go forward then. Before, the refresh
  was missed on such a day until something was logged.
- The card's own checks run again: their stand-in store was missing the pause list.

## 0.3.2

- **No change to the integration.** The automatic tests now use Home Assistant's own test package
  (`pytest-homeassistant`) in place of `pytest-homeassistant-custom-component`, which has been discontinued. They
  run against the current Home Assistant (2026.12) again, and the habluetooth pin is gone.

## 0.3.1

- **No change to the integration.** The automatic tests now keep habluetooth below version 10. Version 10
  removed something Home Assistant's test tools patch before every test, so every test run failed.

## 0.3.0

- **Pause and resume.** `egg_track.pause` and `egg_track.resume` leave days out of the averages, the
  lay rate and the days in a row, for when you're away and nobody collects. A week away no longer
  drags the 7-day average down. Eggs logged on paused days still count in the totals. Every flock is
  paused unless you name one, and a pause carries over a restart.

## 0.2.2

- **The dashboards' resource list is read once.** Adding the card to it now marks the list loaded, as
  Home Assistant does itself, so the first dashboard to ask for it doesn't read it from storage again.

## 0.2.1

- The compact layout's popup is solid even when the card it comes from is see-through, so the
  dashboard no longer shows through it.

## 0.2.0

- **The compact layout is a single strip**: today's count with its buttons, the 7-day average, and
  a calendar button that opens the grid of days in a popup. The popup takes its look from the card.

## 0.1.2

- card-mod styling now applies to the card. card-mod adds its styling inside the card as the
  dashboard loads, and the card's first draw was wiping it.

## 0.1.1

- The card keeps one frame for its whole life and only redraws what's inside it, so styling attached
  to the card by a theme or card-mod no longer flickers when a count changes.

## 0.1.0

First release.

- **A flock per config entry**, with an optional hen count for the lay rate.
- **The card**, in three layouts. Full: minus and plus buttons, type an exact total, step back
  through past days or tap a bar, a note per day, a 7 to 60 day chart, totals for the week, month,
  year and all time, and a CSV export. Grid: an egg for each day over 2 to 12 weeks, each carrying
  its count. Compact: just today's count and the buttons.
- **Sensors** for today, yesterday, the last 7 days, this month, the running total, the 7-day
  average, the lay rate and the last day logged.
- **A number and two buttons** for today's count, and the `egg_track.add_eggs` and
  `egg_track.set_eggs` actions.
- Open cards update when the log changes anywhere, and catch up after the app has been in the
  background or the connection dropped.
- A day counts as logged once it has a count, even zero. A note on its own doesn't log it.
- Needs Home Assistant 2025.2 or newer.
