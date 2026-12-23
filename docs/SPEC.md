# The song format

A song is a folder of JSON files. The kit reads them as notes and plays them on recorded instruments (strings, winds, brass, percussion, piano, organ, guitars through amps, bass), Surge XT synths, drum kits and effect hits.

This page is the core. The other pages add to it; read the ones you use:

| page | what it adds |
|---|---|
| `SPEC-MIX.md`, then `SPEC-FX.md` | `mix.json`: levels, EQ, reverbs, delays; then effects, groups, sidechains, automation, edits, the master |
| `SPEC-PATCHES.md` | choosing synth sounds, a sound per note, the kick duck |
| `SPEC-DRUMS.md`, `SPEC-DRUMS5.md` | the electronic kit, more kicks, snares and claps |
| `SPEC-FXSOUNDS.md` | risers, impacts, reverse swells, sweeps and scratches, written as drum hits |
| `SPEC-ORCH5.md`, `SPEC-RIFF-ORCH.md` | sharper attacks for strings, brass and choir; the riff guitar, piccolo and mallets |
| `SPEC-GAPS.md` | nylon guitar, solo violin and cello with slides, a growling bass voice, hand and ensemble drums |
| `SPEC-VOICES.md` | the choir, vocal syllables and the talking instrument |
| `../catalogue/CATALOGUE.md`, `../catalogue/SYNTH-PALETTE.md` | every sound with a line on what it's like; clips are in `packs/audition/` |

`songs/example/` is a tiny song that passes every check.

## The files
- `piece.json`: the header and the opening.
  - `title`, `bpm` (50 to 200), `beats_per_bar` (2 to 7), `key`.
  - Optional, for the whole song: `patches`, `duck`, `levels`, `pan`.
  - `opening`: one section object, 1 to 8 bars.
- `section-1.json`, `section-2.json` and so on: one section object each, 4 to 32 bars, up to 24 files. They play in number order. Every `section-*.json` in the folder counts, so remove one you no longer want.
- `mix.json` (optional): the mix.

A section object:
```
{ "name": "chorus", "use": "the tune, full band", "bars": 8, "kit": "power",
  "chords": [ one entry per bar ], "notes": [ ... ], "drums": [ ... ],
  "repeat": [ ... ], "patches": { ... }, "duck": { ... } }
```
- `name` (short, unique; `mix.json` uses it) and `use` (a line on what it's for) are required in the section files.
- `bars`: a whole number. Bars count from 1 in each file.
- `kit`: `standard`, `room`, `power` (a big rock kit), `orchestra` (concert bass drum, concert snare, orchestral cymbals) or `electro`. Default `standard`. Electronic and effect hits play their own sound in any kit.

Each file is cut and mixed on its own, and the joins are seamless: tails ring over into the next section.

## Notes
A note is `[part, pitch, bar, beat, beats, vel, shape, art, patch]`.
- `pitch`: a name with octave, like "D3", "F#4", "Bb2" (middle C is C4).
- `beat`: where in the bar it starts, from 1. 1.5 is the "and" of beat 1, 1.25 the second sixteenth, 1.333 and 1.667 the triplet eighths.
- `beats`: how long, in beats, up to 32. It may cross bar lines.
- `vel`: how hard, 0.05 to 1. Default 0.8.
- `shape`: `flat`, `swell` (in and out), `cresc`, `dim` or `accent`. Default `flat`.
- `art`: `legato` (default), `short`, `pizz` (strings, harp), `trem` (strings), `palm` (guitars and bass), and each part's own arts in the table below.
- `patch`: on `synbass`, `synth`, `synth2` and `pad` only (`SPEC-PATCHES.md`). To give one, write `vel`, `shape` and `art` out in full.

Items after `beats` may be left off from the end. A chord is several notes at the same time.

## Drums
A hit is `[hit, bar, beat, vel]`.
- Kit hits: kick, snare, rim, clap, hat, pedalhat, openhat, crash, crash2, ride, ridebell, china, splash, tom1 (high), tom2, tom3, floortom, lowfloortom, woodblock, lowwoodblock, claves, tambourine, cowbell, shaker, triangle.
- Electronic and effect hits (`SPEC-DRUMS.md`, `SPEC-DRUMS5.md`, `SPEC-FXSOUNDS.md`, `SPEC-GAPS.md`) play their own sound in any kit.

## Parts and ranges
| part | what it is | range | its own arts |
|---|---|---|---|
| vln1, vln2 | first and second violins | G3 to E7, G3 to C7 | stab, spic, stacc, marc, marc-long, bloom, harm |
| vla | violas | C3 to E6 | the same, and bow |
| vc | cellos | C2 to A5 | the same, and bow |
| cb | double basses (sounding pitch) | E1 to G3 | stab, spic, stacc, marc, marc-long, bloom |
| vlnsolo, vcsolo | solo violin, solo cello | G3 to C7, C2 to A5 | slide, slide-long |
| fl, ob, cl | flute, oboe, clarinet | C4 to C7, Bb3 to A6, D3 to Bb6 | |
| bsn, picc | bassoon, piccolo | Bb1 to E5, C5 to C8 | stab (bsn) |
| hn | French horns | B1 to F5 | stab, stacc, marc, marc-long, bloom, fall |
| tpt | trumpets | F#3 to C6 | stacc, marc, marc-long, marc-ease, bloom, fall |
| tbn, tuba | trombones, tuba | E2 to F5, D1 to F4 | stab, stacc, marc, marc-long, bloom, fall |
| timp | timpani | D2 to A3 | |
| glock, xylo, marimba | glockenspiel, xylophone, marimba | G5 to C8, G4 to C8, C2 to C7 | damp |
| celesta, harp | celesta, harp | C4 to C8, C1 to C7 | |
| piano, organ | grand piano, rock organ | A0 to C8, C2 to C7 | |
| lgtr | lead electric guitar | E2 to E6 | |
| rgtr | rhythm electric guitar, double-tracked left and right | E2 to E5 | heavy, heavy-palm, chug |
| cgtr, agtr | clean electric, steel-string acoustic | E2 to E6, E2 to C6 | |
| ngtr | nylon guitar | E2 to B5 | strum, strumup, fp, fp-short |
| riff | the riff guitar, a synth and a guitar through one amp | E2 to E6 | ka, snarl, scratch |
| bass | electric bass, picked | E1 to G3 | |
| synbass | synth bass | E1 to G3 | |
| growl | a talking, tearing bass voice | E1 to C4 | grind, hold, knock, shout, bark, yell, sub |
| synth | synth lead | C2 to C7 | |
| synth2 | second synth, a wide saw stack unless patched | C1 to C8 | |
| pad | synth pad | C2 to C7 | |
| choir, vox, talk | choir, vocal syllables, the talking instrument | see `SPEC-VOICES.md` | see `SPEC-VOICES.md` |

A lead guitar line reads more like a guitar an octave lower than a synth or violin lead would sit.

## Chords
`chords` has one entry per bar: the harmony you mean, so the checker can point at notes outside it. One or two chords a bar ("Gm C" splits the bar), or "N" for none. A symbol is a root (C to B, with # or b), then optionally m, dim, aug, sus2, sus4 or 5, then optionally 7, maj7, 6, add9, 9 or 11, then optionally a bass note after a slash: Dm, F, Bb, Gm7, Bbmaj7, Dm/C, Asus4, A7, Fadd9, E5.

## Repeats
`repeat` (optional, per section): `{"from": 1, "to": 4, "at": 9, "parts": "all"}` copies bars 1 to 4 so they start at bar 9. `parts` is "all" or a list of part names ("drums" for the drums). Notes written directly in the repeated bars are added on top.

## Levels and pan
`levels` (dB, per part or per hit) and `pan` (-1 left to 1 right) go in `piece.json` and hold for the whole song. The defaults are a balanced mix with the orchestra seated left to right and the band in the middle. For balance that changes over the song, use rides in `mix.json`.

## Game loops
`./kit render <song> --loops` reads the same files as game music: the opening plays once, every section but the last is a seamless loop, and the last is an ending that can come in at any bar line. It takes 1 to 5 loops of 4 to 32 bars and an ending of 4 to 16. In a loop, every effect and ride runs round the seam, so a ride must end where it starts.
