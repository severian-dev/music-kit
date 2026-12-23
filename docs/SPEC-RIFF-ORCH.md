# The riff and the orchestra: what to write on (an addition to SPEC.md)

## Which part plays each role

| Role | Part | `art` and `shape` | Register | Notes |
|---|---|---|---|---|
| Barking lead call | `riff` | `legato`; `accent` shape for the hard barks | A3 to A5 | Single notes. Short pickups, long accented barks, quick lower notes between. |
| Chopped chord punches, ka-wah | `riff` | `short`, `ka`, `snarl`; `scratch` between | power chords, root E2 to D3 | 0.25 to 0.5 beats each, with gaps. Doubled wide. Mix the four: see "The chop range". |
| Grinding held chord layer | `riff` | `legato`, 1.5 beats or more | power chords | Doubled wide. |
| Low strut | `vc`, `bsn`, `tbn` on the line; `vla`, `hn` an octave up; `cb`, `tuba` an octave down on accents only | `bow` on `vla` and `vc`, `stab` on the rest; `accent` shape on the pushes | line D3 to D4 | `levels`: horns -4, tuba +2, basses +1. Leave rests for the answers. |
| Brass and string stabs | `tpt` `short`; `hn`, `tbn`, `tuba`, strings `stab` | `stab` / `short`; `accent` shape for hits | see the voicings in `stabs` | Off the beat. Marcato hit: `legato` + `accent`. Swell: `legato` + `cresc`, 1 beat, straight into a stab. |
| Fast high runs and pickups | `vln1`, `vln2` an octave under, `fl` an octave over (to C7) | `legato` at 0.25 or 0.125 beats | D5 to A6 | The main set plays fast `vln1` legato on VSCO spiccato. Land on a `stab` with brass. |
| High answers, woodwind-like | `picc`; also `fl`, `ob` | `picc` `legato` at 0.125 for turns, `short` for single pops | A5 to C7 | Tiny, after something big. |
| Mallet answers | `xylo` (hard), `marimba` (round), `glock` | any; `damp` for a short ring | `xylo` G4 up, `marimba` C4 to C6 | One-shot: `beats` doesn't hold them, except on `damp`. Keep the bright ones under the winds (velocity 0.7). |
| Long high string line | `vln1`, then `vln2` an octave under, then `vla` | `legato`, 2 to 4 beats, `swell` and `cresc`; `trem` at the peak | A5 to A6 | Build by adding sections and register, not only velocity. Under it, `choir` `legato` chords. |
| Digital answers | `synth` with a ninth item | `short`; ninth item `arcade`, `blip`, `blip-hard`, `beep`, `beep-ring`, `beep-ring-short` (for dense mixes), `beep-pulse`, `squeak`, `squeak-reed` | A5 to C7 | `arcade` is the flicked arcade answer. |

## The riff part

`riff` is one instrument: a Surge saw and narrow pulse (brass and reed) with the guitar DI under it, both through the main set's gx_amp lead amp. After the amp: a choke and a vowel per note. Range E2 to E6.

- **`legato`: bark.** A pick scratch, a scoop up a semitone, a short choke, then it opens; vibrato after 0.3 s. Centre.
- **`legato` with `accent` shape: hard bark.** Longer scratch, scoop of a tone, deeper choke, brighter opening.
- **`short`: chop.** A closed attack that opens like a wah and closes, gated hard at the note's end. Double-tracked, left and right.
- **`ka`: dead chop.** Starts closed and barely opens. Partly pitched, more pick than note. Doubled.
- **`snarl`: open chop.** Starts half open and opens nearly to a snarl, with more drive. It closes late. Doubled.
- **`scratch`: muted scrape.** Friction noise and the palm-muted guitar, with no synth tone. It sounds for at most 0.16 s and falls away. The written pitch moves the noise: D3 scrapes, A4 and up are choked-off upper noise. Write one note, not a chord. Doubled.
- **`legato`, 1.5 beats or more: grind.** A detuned saw pair, breathing slowly. Double-tracked.
- **Chords:** write power chords (root, fifth, octave). Triads through this much gain turn to mud.
- **Velocity** sets the level after the amp (0.5 is about 6 dB under 0.8). The tone stays dirty at any velocity. On the chops it also sets how far the vowel opens.
- **Level** sits with the lead guitar's (`MIX` -4). `levels` and `pan` work on it. The held body of barks and grinds sits 2.5 dB under their attack (after about 0.16 s), so the riff no longer covers the bass and voice when it holds. The scrape, pitch and choke are as before.
- **Extreme chops** (velocity over 0.8, or `accent`) open no higher than about 2.9 kHz, with a lower, wider resonance, so the most open ones stay open without a laser-like "peew". `snarl` at 0.93 or more, or `accent`, also uses a less resonant patch.
- **Space:** give it 4 or 8 bars, then take it away.

### The chop range

`short`, `ka` and `snarl` each have a vowel, a wah after the amp, with three separate controls per note:
- **Start:** the art. `ka` starts closed, `short` starts low, `snarl` starts half open.
- **Depth:** velocity. At 0.8 the vowel opens as written. At 0.5 it barely moves; at 1.0 it opens further. Level follows too.
- **Close:** the shape. `flat` as written, `dim` closes twice as fast, `swell` and `cresc` twice as slow, `accent` opens faster and harder.

Use `scratch` between them for the dead strokes. A ka-wah bar uses all of them, for example: scratch, `ka`, scratch, `short` at 0.6 `dim`, `short` at 0.85, a high scratch with `accent`, `short` at 0.95 `swell`, scratch, `snarl` `accent`.

## The `stab` articulation

A new `art` for `vln1`, `vln2`, `vla`, `vc`, `cb`, `hn`, `tbn`, `tuba` and `bsn`.
- What it is: Sonatina's staccato with VSCO's closer, brighter spiccato or staccato on top, a 2.2 kHz lift, a push on each note's first 40 ms, and the room tail cut 50 ms after the note.
- Level: about 1 dB over the part's own `short`, so swapping one for the other changes the bite, not the balance.
- Use it for anything clipped and rhythmic in the low and middle orchestra. Keep `short` for soft, airy staccato.
- `tpt` has no `stab`: its main-set `short` already layers VSCO's staccato.

### The voice duck (opt-in)

When the riff plays against `talk`, add `"riff_duck": true` at the theme's top level. While a talk note sounds, the riff's body dips 3 dB between 250 and 1600 Hz (in 30 ms, back over 150 ms after the note). Fields: `by` (the trigger part, default `talk`), `depth_db` (0.5 to 12), `lo` and `hi` (Hz), `attack_ms`, `release_ms`. Themes without it render as before.

## The `bow` articulation

A new `art` for `vla` and `vc`: the `stab`, with a close bow layer riding the first part of each note.
- What it is: Sonatina's solo viola or cello marcato, cut to its nasal band and scrape. Its pitch starts 15 to 45 cents flat and is pushed up into the note.
- Each note develops in one of three ways. `bite` hits and falls away; `dig` grows into the note; `lean` holds through most of it. `accent` notes always dig, harder. Flat notes take the three in turn, and a re-render gives the same result.
- Level: the bow adds on top of the stab in the attack, so the violas and cellos come forward against the brass. Lift `tuba` and `cb` a little to keep the low weight (the strut uses +2 and +1).
- Use it on the low strut line. Keep plain `stab` in tutti chords and hits.

## The `damp` articulation

A new `art` for `xylo`, `marimba` and `glock`. The note rings for its written length, at most 0.15 s, then fades over 40 ms; the room still rings. Use it where several answers fall close together, or in a dense mix.

## New parts

| part | sound | range | arts |
|---|---|---|---|
| `picc` | Sonatina solo piccolo | C5 to C8 | `legato` (sustain), `short` (staccato) |
| `xylo` | Sonatina xylophone, hard and hollow | G4 to C8 | any (one-shot) |
| `marimba` | Sonatina marimba hits, round | C2 to C7 | any (one-shot) |

Their levels are set so one short answer reads over the electro kit's kick.

## Writing the orchestra

- **Punchy, not a bed.** Short notes, accents, rests. Hold a chord only at an arrival or the end of a phrase.
- **Answer the groove.** Put orchestral figures in the holes the riff and bass leave. Let the high answers come after the big sounds.
- **Take turns.** Drop the orchestra for whole sections, then bring it back.
- **Low strut:** keep the bottom light. Basses and tuba on the accents only. Every note in octaves sounds muddy.
