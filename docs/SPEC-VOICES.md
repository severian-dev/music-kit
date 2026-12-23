# Voices: the choir, vox and talk parts

Three parts carry human voices. Write them as notes like any other part, in the same `[part, pitch, bar, beat, beats, vel, shape, art]` form. They work in every instrument set.

- `choir`: a mixed choir on open vowels, held or exclaimed.
- `vox`: short vocal sounds. The core is a set of pitched syllables ("ho", "ha", "hu", "huh") for rhythmic figures; around them sit breaths, grunts, a chuckle and a few big shouts kept for effects.
- `talk`: the talking instrument. Each note starts as breath and turns into a rough, growled voice at the written pitch, for figures between a vocal chop and a formant synth; a bright, clean version of it serves as a high answer.

There are no lyrics and no words, and none can be made. The choir sings vowels only; vox and talk are syllables and noises. Don't ask for words, names or phrases: nothing here can say them, and they are not wanted.

## choir

A mixed choir, men and women together, on an open "ah". Range E2 to C6. Men sing up to F#4 and women from G4 up, so a chord spread across G4 gets both. Below G2 the lowest men's note is pitched down and thins out; keep the bass of a choir chord at G2 or above.

Each note is sung by three groups: a centre group that lands on the beat, and two groups either side that arrive a few hundredths of a second later, slightly off pitch, scooping up to the note and opening the vowel at their own pace. A breath comes just before each note.

`art` picks how it sings:

| art | what you hear | use it for |
|---|---|---|
| `legato` (default) | a held "ah" that follows the note's shape (swell, cresc and dim really move it); the groups let go at different times | held chords, long rising lines, pads behind a lead |
| `short` | an exclamation, "hah!", breath first: a few open-throated shouters start the note and the choir comes in through them over about 0.1 s, scooping and opening; each take lets go differently (a fall, a breathy close, a clipped end); about 0.9 s | exclamations on the beat, stabs, hits with the drums |
| `short-hard` | the same, led by a dark consonant ("g", "d" or "b") | harder hits |
| `short-open` | the same, straight onto the vowel, no breath or consonant | the plainest, most sung hit |
| `short-bright` | a brighter exclamation: a bright breath and crowd shout in front of the choir, "CHOW!" | an exaggerated, cartoonish hit |
| `oo` | the held vowel darkened toward "oo", softer and rounder | quiet beds, low sustained chords, under a lead |
| `hiss` | a held "ah" let go section by section: breath and soft "s" and "sh" start while the vowel is still dying away, over about 0.4 s; the men's release is mostly breath, the women's more "s" | the end of a phrase, a held chord let go |

- A `legato` note with shape `accent` gets the `short` attack on top of the held vowel: a struck, held chord.
- Mix the three attacks in one passage (`short`, `short-hard`, `short-open`) so a run of hits doesn't repeat one sound.
- A `short` note sounds the same length whatever its `beats`; write it 0.5 beats. Its vowel lands on the beat: the breath before it is placed early for you.
- A `hiss` note's consonants come at the note's end, so its `beats` sets when they land.
- Notes of 1.5 beats or more on `legato` start slower (the choir's own swell). For a held note that should hit at once, give it shape `accent`.
- Velocity sets the level, as for other parts. A choir chord of four or five notes is normal; the level is set per note, so a five-note chord is louder than one note, as it should be.
- Each note of a `hiss` chord takes a different release in turn, so a chord's release spreads out rather than landing as one hiss.
- `pizz`, `trem` and `palm` are errors on choir.

Default level, pan and reverb: -10 dB in the mix, centre, a big reverb send (it sits with the strings). Move it with `levels` and `pan`, or in mix.json, as any other part.

## vox

`art` names the sound. Velocity sets its level. Write the pitch within an octave of the sound's home note; further is an error. The rhythm checker leaves vox out of chord fit: write the pitch that sounds best, not one from the chord.

### The core: syllables for figures

| art | what it is | home note |
|---|---|---|
| `ho` | rounded "ho", about 0.2 s | A4 |
| `ha` | open "ha", about 0.18 s | A4 |
| `hu` | closed, rounded "hu", about 0.17 s | A4 |
| `huh` | closed "huh", about 0.11 s | A4 |
| `ho-air`, `ha-air`, `hu-air`, `huh-air` | the same, led by a breath (the voice still lands on the beat) | A4 |
| `ho-dry`, `ha-dry`, `hu-dry`, `huh-dry` | the same without the chain | A4 |

- These sing the written pitch exactly, in any key, with almost no pitch travel; the mouth opens fast and closes quickly at the end. Write them on the chord's root or fifth for a figure that sits in the harmony.
- Each is a recorded syllable with a growled vowel under it at the same pitch, so it keeps a throat even when short.
- The plain names start straight on the voice; `-air` names start with a breath. Mix them in a figure.
- The plain and `-air` names go through a chain: a little saturation, a broad low-mid lift and a very short room. The `-dry` names skip it.
- `ho`, `hu` and `huh` have a slightly lower mouth (formants) than `ha`, without lowering the pitch, so `ho` against `ha` changes colour, not note.
- Each note picks one of two or three recorded takes, so a repeated `ho` doesn't sound like one sample.
- Their `beats` doesn't change their length; write 0.5.

### Breath and texture

| art | what it is | home note |
|---|---|---|
| `breath` | a sharp breath in | C4 |
| `pant` | a short pant, in and out by turns, about 0.1 s | C4 |
| `out` | a breath out, a breathy "hh" | C4 |
| `grunt` | a short effort grunt, its mouth roughened | C4 |
| `chuckle` | a low, rounded chuckle, its mouth roughened and fast-changing, about 0.4 s | A3 |
| `hiss` | a hiss, "sh" or "ss" | C4 |
| `hey` | a growled, distorted "hey!" call | C4 |
| `argh` | a growled, distorted "argh" or "ugh" | C4 |
| `growl` | a low, rough creature growl | C4 |

These have no pitch of their own: the home note plays them as recorded, a lower note makes them darker and longer, a higher one brighter and shorter. Treat their pitch as a colour. Each plays to its end whatever its `beats`.

### Effects: use rarely

| art | what it is | home note |
|---|---|---|
| `yell` | a big forceful shout on an open vowel, "ha!" | F#4 |
| `yell-ho` | the same on a rounder vowel, "ho!" | F#4 |
| `shout` | a longer, high battle shout | F#5 |
| `laugh` | a "ha-ha-ha" laugh, about 2 s | E4 |
| `squeal` | a high squeal bent upward over 0.6 s | D6 |

These are loud and recognisable. One in a section at most; a repeated `yell` stops sounding like a voice and starts sounding like a sample.

Default level, pan and reverb: -10 dB in the mix, a little right of centre, a short reverb send.

## talk

The talking instrument. Range A2 to A5, best A3 to A5. Every note starts as breath and turns voiced over about 40 ms, holds for the whole of `beats`, and stops at the note's end. Unlike vox, length matters: write the length you want to hear.

The voice is a throat, not a clean tone: two recorded voices at the written pitch (the second slightly detuned and with a lower mouth; both with an uneven, strained vibration that adds a rough undertone an octave down) over a growled vowel that pulses at the note's pitch, then saturation, a low-mid lift and a very short room. Its loudest resonance sits low (around 0.8 to 1.6 kHz) whatever the note.

| art | what you hear |
|---|---|
| `ho` (default, also `legato` and `short`) | a held "ho" |
| `hu` | a held "hu" |
| `ha` | a held "ha" |
| `huh` | a held, closed "huh" |
| `hoha` | "ho" opening to "ha" halfway through the note |
| `hohu` | "ho" closing to "hu" halfway through the note |
| `breath` | a whispered vowel, breath only |
| `chuckle` | a low laugh made by a machine: uneven growled pulses and half-voiced breaths, each with its own attack and length, speeding up; write it low (A2 to E3) and 1 to 2 beats long |
| `tear` | a rising tear: the voice climbs an octave and strains, a second rough pitch and air rise under it, the saturation deepens; loudest at the top, where it is least stable; 1.5 to 3 beats |
| `ho-bright`, `hu-bright`, `ha-bright`, `huh-bright`, `hoha-bright`, `hohu-bright` | the clean, bright version of each vowel: a pitched, reed-like voice | a high electronic answer, E5 to A5, a note or two at a time |

- The `-bright` arts are not the main talking voice: keep them for short high answers.
- Shapes work: `swell` and `cresc` on a held `ho` make it grow.
- A figure in 8ths on one or two pitches (`ho`, `hu`, `ho`, `ha`...) is its main use. `short` is the same as `ho`, shortened to just over half the note.
- Exposed, with no drums, it should read as a creature or machine speaking and laughing.
- `pizz`, `trem` and `palm` are errors on talk.

Default level, pan and reverb: -12 dB in the mix, a little left of centre, a short reverb send.

### The throat control: `talk-throat`

Each talk vowel (and, more lightly, the tear) carries a dry throat layer: its voiced lower middle (about 180 Hz to 1.4 kHz, the voices and growl together, lightly saturated, no room). The note is brought back to the same level afterwards, so raising the throat lowers the breath, the bright attack and the room by a little, without making the voice brighter or louder.

- Set it per theme in `levels`, in dB from the default: `"levels": {"talk": 0, "talk-throat": 3}`. Range -24 to +12; -24 turns the layer off.
- The default (0) suits dense mixes: some throat, less air on top.
- In a dense mix (riff and bass with it), try +3 to +6 before raising `talk` itself. Exposed, 0 or lower keeps more air.

## How to write them well

- Exclamations: choir `short` chords on the strong beats, with the kick. Two or three a bar at most, or they turn into a pattern.
- A rising held line: choir `legato` with shape `swell` or `cresc`, one chord per bar stepping up, ending in a `hiss` chord. Leave it some bars without other loud parts: its detail is in the attacks and releases.
- A rhythmic figure between kicks: vox `ho`, `ha`, `hu` and `huh` (some `-air`) on the 8ths the kick leaves free, all on one pitch (A4 in D minor). Or the same figure on `talk` with longer notes and `hoha`/`hohu` for vowel turns.
- An opening of air: vox `pant` on 8ths, a `breath`, then the first voiced note.
- A mechanical turn: `talk` `chuckle` low, straight into a `tear` that rises out of it.
- An answer: a `chuckle` or `grunt` in the last bar of a phrase, in a gap the band leaves.
- Keep the voices under the drums and choir: they work as texture. The effects (`yell`, `shout`, `laugh`, `squeal`) are occasional.

## Checking

`./kit check <song>` checks every note: ranges, arts, vox names and the octave limit.
