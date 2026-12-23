# Orchestra and choir attacks (orch5)

New articulations for strings, brass and choir that give a note a real attack and more players behind it. You use them by changing one word on a note you already have. Pitch, timing, length, velocity and shape stay as written; only the sound changes.

## How to use them

The articulation is the note's eighth item, `art` (the same slot as `short`, `legato` or `stab`):

```
["vc", "D3", 3, 1.0, 0.5, 0.9, "accent", "stab"]   before
["vc", "D3", 3, 1.0, 0.5, 0.9, "accent", "marc"]   after: the same note, a hard bow attack
```

- Write `shape` out in full, since `art` comes after it.
- Each one plays at about the level of the articulation it replaces on the same part (matched in energy when it is first used), so swapping changes the attack and the weight, not the balance. `levels` and `pan` work on the part as before.
- A part can mix them freely with its other articulations, note by note.
- `render_theme3.py` knows them. A name on the wrong part is an error.

## Strings: vln1, vln2, vla, vc, cb

| art | what it is | attack | how long it rings | use it for | replaces |
|---|---|---|---|---|---|
| `spic` | spiccato: a bounced, very short bow stroke, the whole section on it, with a little wood (col legno) in the click | 12 to 28 ms | 0.16 s at most, then a 35 ms tail | fast repeated eighths and sixteenths, a scurrying strut | `short`, `stab` on quick notes |
| `stacc` | staccato with mass: two string sections together, with a quiet pizzicato under them for the pluck | 40 to 50 ms | the written length, 0.32 s at most | ordinary short notes that should sound like a big section, not a thin one | `short`, `stab` (flat notes) |
| `marc` | short marcato: a hard, biting bow attack that falls away about 5 dB over the note | 17 to 24 ms | the written length, 0.6 s at most | accents, stabs on the beat, the orchestral punches between blows | `stab`, `bow` (accent notes) |
| `marc-long` | accented long: `marc`'s attack, then both sections holding the note, with a small dip after the hit so the attack stands out | 28 to 37 ms | the written length | held notes that must start with a blow: the soar, big chords | `legato` with shape `accent` |
| `bloom` | a swell into a cut: from 20 dB down up to 3 dB over, the top end opening as it grows, stopped dead at the written end | grows over the whole note | the written length, then a 30 ms cut | waves that come forward and stop on the next hit | `legato` with shape `cresc` |

All five: two sample libraries layered (Sonatina and VSCO 2), each layer in its own place in the stereo field; the longs also have a second, slightly delayed and gently moving copy under them for width.

## Brass: hn, tpt, tbn, tuba

| art | what it is | attack | how long it rings | use it for | replaces |
|---|---|---|---|---|---|
| `stacc` | a stab: section staccato with the first 0.18 s of a marcato, driven into a soft clip so it blares, lifted at 1.6 kHz | 36 to 43 ms | the written length, 0.3 s at most | short brass hits, the oompah figures | `short`, `stab` (flat notes) |
| `marc` | short marcato with blare: falls about 6 dB over the note | 11 to 23 ms | the written length, 0.7 s at most | accented hits, the "big, bright" punches | `stab`, `short` (accent notes) |
| `marc-long` | marcato attack into the held note, blared | 27 to 37 ms | the written length | held brass chords that start with a blow | `legato` with shape `accent` |
| `bloom` | a swell into a cut that gets brighter as it gets louder (the drive grows with the level) | grows over the whole note | the written length, then a 30 ms cut | swelling waves into a downbeat | `legato` with shape `cresc` |
| `fall` | hit, a small dip, back up, then the pitch falls off at the end (down 9 semitones over the last 0.45 s, or the last 60% of a short note, fading out) | 13 to 19 ms | the written length; the fall ends on it | a falling brass gesture at the end of a phrase or before a break | `legato` (accent or flat) |

Brass marcato has a fast attack in the samples but a dark tone: the blare (a soft clip) adds the upper harmonics a loud brass section has. Horns and tuba stay darker than trumpets and trombones, as they should.

## Choir: choir

Wordless only. Every sound is the open "ah" of Sonatina's choir; nothing here can sing a word or a syllable.

| art | what it is | attack | how long it rings | use it for | replaces |
|---|---|---|---|---|---|
| `mass-short` | a massed choir hit: three recordings per note (other singers), all landing straight on the full vowel, a few ms apart; a cloud of very short unvoiced clicks spread over 30 ms around the onset, the noise a large choir's consonants make, high-passed so no vowel or syllable is heard in them | about 55 ms for the whole crowd to arrive | the written length (0.15 s at least), then a quick 0.35 s release | choir stabs with the band, the choir break | `short`, `short-hard`, `short-open`, `short-bright` |
| `mass-long` | the same onset, quieter clicks, into a held vowel; the note's shape works as on `legato` | about 60 ms | the written length, then a 0.8 s release | held choir chords that start together, not swelling in | `legato` (any shape but `cresc`) |
| `mass-bloom` | the held vowel swelling from 22 dB down into a cut at the written end; no clicks | grows over the note | the written length, then a 35 ms cut | choir waves into a downbeat | `legato` with shape `cresc` |

The choir is wider than before (each recording in its own place) and a little brighter (a 2 dB lift at 3 kHz). The clicks are texture under the attack, never a sung "ha" or "ho".

## What is not here

- Bassoons, oboes, flutes, piccolo and the mallets keep their own articulations. If an oompah figure sounds reedy, the bassoon line is the reedy part: give its weight to `stacc` on tuba and trombones instead (a note change, not a swap).
- Runs stay on `legato`: `spic` makes every note separate, which breaks a fast run.
- Nothing sweeps or pulses by itself; every movement starts with its note.
