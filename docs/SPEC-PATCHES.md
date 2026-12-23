# Choosing synth sounds (an addition to SPEC.md)

The synth parts can play other synth patches. Pick them by id, for the whole piece or for one section.

## The `patches` field
- **Top level:** `"patches": {"synth": "<id>", "synbass": "<id>", "pad": "<id>", "synth2": "<id>"}`. It holds for the whole piece. Name only the parts you want to change.
- **Per section:** the opening or any section in `loops` may have its own `"patches"`. It holds for that section only and overrides the top level for the parts it names. Other parts keep the top-level choice.
- **Back to the usual sound:** use `"default"` as the id.
- **In split files:** put the top-level `patches` in `piece.json`. A section file's own `patches` applies to that section.
- Each patch plays at its part's usual level, so changing a patch doesn't change the balance. `levels` and `pan` work as before.

Example:
```
"patches": {"synbass": "synbass-edm-fm-bass-2-mw", "synth": "synth-edm-screamer", "synth2": "synth-edm-anthemish-1-mw"},
"loops": [
  { "name": "drop", ... },
  { "name": "second drop", "patches": {"synbass": "synbass-edm-crush-bass-mw", "synth2": "synth-edm-mega-mega"}, ... }
]
```

## Wobble and growl rates
Our own patches (`synbass-wf-*`, `synth-wf-*` in `SYNTH-PALETTE.md`) fill what the factory set lacks: two wobble basses, two growl basses, a reese and a chop lead.
- The wobbles and growls move in time with your piece. Add the rate to the id: `"synbass": "synbass-wf-wobble-a@1/8"`.
- Rates: `1/4` (quarter notes), `1/8` (eighths), `1/8T` (eighth-note triplets), `1/16` (sixteenths). Without one, the patch's own rate.
- The movement restarts on every note. An eighth note on a `1/8` wobble gets one sweep; a held note gets a sweep every eighth.
- Change the rate per section like any patch: `{"name": "second drop", "patches": {"synbass": "synbass-wf-wobble-a@1/16"}}`.
- Only ids marked "takes @rate" in `SYNTH-PALETTE.md` take a rate. A rate on any other id is an error.

## Per-note patches
A synth part can switch sound note by note. Put the sound as the note's ninth item, after `art`:
`[part, pitch, bar, beat, beats, vel, shape, art, patch]`.
- **What goes there:** a short articulation name (`"grunt"`), any id the part takes (`"synbass-edm-crush-bass-mw"`, with `@rate` where the id takes one), or `"default"` for the part's usual sound.
- **Names:** the bass family on synbass and the high answers on synth or synth2. `SYNTH-PALETTE.md`, "Bass family (switch per note)", says what each sounds like.
  - **Basses, one instrument with many mouths:** `grunt` (the plain note, a full grinding pulse even when short), `grunt-ghost` (a light short wup for ghost notes), `snarl` (wide open, tearing), `honk` (nasal, closed to open), `scoop` (glides in), `tear` (scratchy, catches inside the note), `buzz` (long notes), `wah` (ka-wah), `wah-short` (a small one), `wah-fx` (the loud laser wah, an effect), `rubber` (soft groove, same weight), `bend` (explosive rubber bend), `drop`, `drop-short`, `drop-deep`, `drop-hold` (pitch falls).
  - **High answers:** `beep`, `beep-ring`, `beep-ring-short` (a 100 ms ring for dense mixes), `beep-pulse`, `blip`, `blip-hard`, `squeak`, `squeak-reed`, `arcade`.
- **Notes without one** play the section's patch (its `patches`, or the top level's, or the usual sound).
- **To use it,** write `shape` and `art` out in full, since the patch comes after them.
- **Levels:** a switch changes the timbre, not the balance. The basses share one body and all play at the level grunt gets on the same notes, so the low end holds and an open mouth adds brightness on top. Other sounds play at the part's usual loudness on the notes they get. `levels` still sets the part as a whole.
- **Works on** synbass, synth, synth2 and pad. Any other part with a ninth item is an error. So is an unknown name or an id of another part. `./kit check` reports both.
- **Nothing sweeps at a fixed rate.** Every move starts with its note: envelopes that run once, and small random steps that start fresh on every note, so long notes keep changing and no two notes are quite alike.

Example: kicks on the beat, the bass blossoming after each one, a gap filled by a tiny high answer:
```
"notes": [
  ["synbass", "E1", 1, 1.25, 0.5, 0.95, "accent", "short", "grunt"],
  ["synbass", "E1", 1, 2.25, 0.5, 0.9, "flat", "short", "grunt"],
  ["synbass", "E2", 1, 3.25, 0.75, 0.95, "accent", "legato", "snarl"],
  ["synth", "B5", 1, 4, 0.25, 0.8, "flat", "short", "blip"],
  ["synbass", "D2", 2, 4.25, 0.75, 0.95, "accent", "legato", "scoop"],
  ["synbass", "E1", 3, 1.25, 1.0, 0.95, "accent", "legato", "rubber"],
  ["synbass", "E1", 3, 2.5, 0.75, 0.95, "accent", "legato", "bend"]
]
```

## Kick duck
Optional. Ducks parts under every kick, so the kick reads clearly and the bass swells into the space behind it. Off unless you write it.
- **Turn it on** at the top level: `"duck": {}` (the defaults) or `"duck": true`.
- **Per section:** a section's `"duck"` overrides the top level field by field. `"duck": false` turns it off there, and a section can have one when the top level has none.
- **Fields** (all optional):
  - `parts`: the parts to duck. Default `["synbass"]`. Drums can't be ducked.
  - `depth_db`: how far the sub (below 150 Hz) goes down. Default 35, from 3 to 60.
  - `upper_db`: how far the rest (the growl) goes down. Default 16, from 0 to 60, so some of the rough voice survives under the kick.
  - `attack_ms`: how fast it goes down after the kick starts. Default 10, from 1 to 100.
  - `hold_ms`: how long after the kick it stays down. Default 100, from 0 to 500.
  - `release_ms`: how long it takes to come back. Default 80, from 10 to 1000.
  - `gentle_db`: the gentle duck's sub depth (the growl goes down half that). Default 12, from 0 to 60.
- **Gentle duck:** a kick that lands inside a note already sounding (started half a beat or more before), and every kick under `rubber`, `bend` or `buzz`, gets a gentler duck: `gentle_db`, half the hold, a slower release. Long notes keep their character through the kick.
- **Writing for it:** a bass note a sixteenth after the kick starts inside the duck and swells in. A short note on the kick itself loses most of its sub for its first 100 ms.
- **Keyed to** every `kick` hit in the section, in any kit. Other hits don't duck.
- **For now it counts only rows named `kick`**. After swapping kicks to a drums5 kick (`kfall` and the rest, SPEC-DRUMS5.md), the duck finds no kicks and does nothing. Duck with a mix sidechain from `hit:<new kick>` instead (SPEC-FX.md).
- `./kit check` reports a bad field or value.

Example:
```
"duck": {"parts": ["synbass"], "depth_db": 30, "release_ms": 120}
```

## Which ids
- `SYNTH-PALETTE.md` lists sounds picked for electro-house and complextro: gritty basses, acid lines, screaming leads, supersaws, brass stabs, risers. Each has a line on what it sounds like.
- `CATALOGUE.md` lists more Surge XT sounds under pad, synth and synbass (the ids with `surge` in them).
- **Which part takes which ids:**
  - synbass takes synbass ids
  - synth takes synth ids
  - synth2 takes synth ids or pad ids
  - pad takes pad ids
- An unknown id, or an id for another part, is an error: `./kit check` reports it.

## Hearing them first
Every id has an 8 s clip in `packs/audition/<id>.mp3`. The clips are dry and at the same loudness within a part, so compare them by sound, not by level.

## synth2: a second synth part
For layering: a supersaw stack under the lead, or a riser or effect voice of its own.

| part | what it is | range |
|---|---|---|
| synth2 | second synth: a wide, detuned saw stack unless you pick another patch | C1 to C8 |

- It sits in the middle, a little under synth, and keeps its patch's own stereo width.
- `levels` and `pan` work on it like any part.
- Use it like synth: chords, stabs, long notes and lines all work.

## Limits
- `patches` is per section. To change sound inside a section, use per-note patches (above).
- The renderer sends the synths no tempo. A factory patch that pulses in time may not follow your tempo. Only our timed patches (`@rate`) do.
