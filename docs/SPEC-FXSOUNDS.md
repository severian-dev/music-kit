# Transition and texture sounds (an addition to SPEC-DRUMS.md)

The sounds a producer drags in from an FX folder: risers, booms, reverse cymbals, suction, noise sweeps, scratches, pumping air, glitches, darker zaps and a resonant wobble. They are effect hits. Write them in `drums` like any other hit: `[hit, bar, beat, vel]`. They play in any kit, so an orchestra section can take a `boom`, and a standard-kit section can take an `air`.

## Lengths and where the peak lands
- **The number in a name is bars; a `b` after it is beats.** `noiserise4` is 4 bars, `suck2b` is 2 beats, `revcym1` is 1 bar.
- **Every sound with a length is fitted to your tempo.** A 4-bar riser lasts 16 beats at any bpm.
- **Sounds that lead into a beat** (risers, reverse sounds, sucks, sweep-ups) peak at their end and stop dead on the beat their length reaches. Write them on their first beat: `["noiserise2", 7, 1, 0.8]` runs bars 7 and 8 and stops exactly on bar 9's downbeat. Put the landing (kick, `crash`, `impact`, `boom`) on that downbeat.
- **Sounds that land** (booms, downlifters, sweep-downs, zaps, glitches, scratches) peak at their start. Write them on the beat they hit.
- **Pumps** (`air` and the wash) are quietest on the beat and loudest about two thirds of the way through it.
- **A section's last bars:** a sound that runs past the section's end rings on into the next section in a linear piece, and into bar 1 in a loop.

## Level and velocity
- Each sound has a default level set for a dense mix: a riser's last beat is about as loud as a kick, the air lifts a drop's top end, and the wobble leads a break.
- Velocity sets the level: 0.5 is about 8 dB under 0.8. It doesn't change the sound.
- `levels` works on each name like on any hit: `"levels": {"airbar": -3}`.
- They ring over each other and over themselves. Nothing cuts them off, so keep long ones from piling up.
- Repeats vary. Each name has four takes, used in turn, with different noise, scratch positions or glitch slices.

## Risers: lead into a downbeat
| hit | sounds like | lengths |
|---|---|---|
| `noiserise1`, `2`, `4`, `8` | White noise opening from dark to bright. A whistling band rides the edge, and a gate speeds up from 8ths to 16ths to 32nds while it digs deeper. It widens from the middle to wide, and its last 16th is open so it arrives full. | 1, 2, 4, 8 bars |
| `synthrise1`, `2`, `4`, `8` | A seven-saw supersaw and a fifth climbing two octaves. The detune spreads and the filter opens as it climbs, gated 8ths, then 16ths, then 32nds, over a quieter noise rise. | 1, 2, 4, 8 bars |
| `rollrise1`, `2`, `4` | A snare-roll rush on the grid: quarters, then 8ths, 16ths and 32nds, each a quarter of the length. The hits get higher, brighter and louder, over a faint noise rise. | 1, 2, 4 bars |

The kit's older `riser1`, `riser2` and `riser4` (SPEC-DRUMS.md) still work. They sit about 11 dB under these at their last beat. Stack a riser with a `revcym` or a `suck` for more pull.

Example, the build into a drop on bar 9 that cuts to silence on bar 8 beat 4:
```
["noiserise2", 6, 4, 0.8], ["rollrise1", 7, 4, 0.75], ["suck1b", 8, 4, 0.85], ["boom", 9, 1, 0.85], ["crash", 9, 1, 0.9]
```

## Landings: peak at their start
| hit | sounds like | length |
|---|---|---|
| `boom` | A boom for a drop. A hard low thump and click, then a sub falling from about 60 to 32 Hz, held a moment and decaying. | about 1.8 s |
| `boomdeep` | Deeper and longer: the sub falls from about 55 to 26 Hz and rings about 3 s, with a softer attack and a low rumble. | about 3.2 s |
| `subdrop1`, `subdrop2` | A pure sub drop with no click, falling from 70 to 28 Hz over its length. Put it under an `impact` or a `crash` for weight. | 1, 2 bars |
| `hitwide` | A huge wide hit: the boom, a broadband noise blast, a metal shimmer, a low-mid body and a long, wide, darkening tail. Save it for the biggest moments. | about 3.4 s |
| `downlift2b`, `downlift1`, `downlift2` | A downlifter. Noise and a dark tone fall from bright to low, fading from full to silent and closing from wide to the middle. Use it after a drop's first hit, or to empty a bar into a breakdown. | 2 beats, 1, 2 bars |

## Reverse sounds and suction: end on their beat
| hit | sounds like | lengths |
|---|---|---|
| `revcym1b`, `revcym2b`, `revcym1`, `revcym2` | A reverse cymbal: a bright crash played backwards, swelling steeply into the beat. | 1, 2 beats, 1, 2 bars |
| `revswell2b`, `revswell1`, `revswell2` | A reverse swell, fuller and lower than the cymbal: a reverb tail played backwards. Low and dark first, the top end arrives last, ending on a reversed burst. | 2 beats, 1, 2 bars |
| `revsnare1b`, `revsnare2b` | A reverse snare and its room: a pickup that sucks into the beat. | 1, 2 beats |
| `suck1b`, `suck2b`, `suck1` | Suction, a reverse-reverb inhale into a hit. Nearly silent at first, then air drawn in over the last third, brightening, with a hollow vowel-like resonance rising and a reversed crack at the very end. Good over a gap: an interruption's last beat before the drop returns. | 1, 2 beats, 1 bar |
| `suckup1`, `suckup2` | The tail's suction: airy noise left after everything cuts, rising. It opens slowly from dark to airy, with a hollow resonance sliding up, and a low rumble swells into the end. For a piece's last bar. Add `revswell1` under it for more low swell. | 1, 2 bars |

## Noise sweeps
| hit | sounds like | lengths | peak |
|---|---|---|---|
| `sweepup1b`, `sweepup2b`, `sweepup1`, `sweepup2` | A white-noise band sweeping from low to very high, getting louder, stopping dead on its beat. | 1, 2 beats, 1, 2 bars | end |
| `sweepdown1b`, `sweepdown2b`, `sweepdown1`, `sweepdown2` | The same from very high to low, full at its start and fading. | 1, 2 beats, 1, 2 bars | start |
| `whoosh2b`, `whoosh1` | A whoosh passing by: the band rises and falls back, moving left to right. | 2 beats, 1 bar | middle |

## Scratches and vinyl friction
Turntable scratches on a growled vowel (a recording). The level follows the record's speed, as on a real deck. Each starts on its note.

| hit | sounds like | length |
|---|---|---|
| `scratch` | One baby scratch: forward, then back. | half a beat |
| `scratch2` | Two quick baby scratches. | half a beat |
| `scratchchirp` | A chirp: the forward stroke, with the fader cutting the way back. | a quarter beat |
| `scratchlong` | A slow forward drag, then a fast rip back, chopped in 16ths. | 1 beat |
| `scratchwash` | Quiet, fast, random scratching across the stereo field, with friction noise. Use it behind a riff for its grainy edge, not as a solo. | 1 beat |
| `vinyl` | A hand dragging on the record: a rough rub, the vowel smeared slow under it, a few crackles. | half a beat |

## Pumping air and wash: behind the beat
The breathy offbeat wash behind a drop. Each pump is about 13 dB down on the beat, back up by two thirds of it and easing off before the next one.

| hit | sounds like | length |
|---|---|---|
| `air` | One breath pump: a soft "hhh" with a few formants over broad hiss, wide. | 1 beat |
| `airhi` | The pump on bright hiss with a slowly moving shimmer. Lighter, for busier tops. | 1 beat |
| `washpump` | The pump on a cymbal wash (noise and a metal shimmer). | 1 beat |
| `airbar` | Four `air` pumps, one a beat. | 1 bar |
| `washbar` | Four `washpump` pumps. | 1 bar |

Write `airbar` and `washbar` on beat 1 of every bar of a drop. They fill the space between the kick, the hats and the snare without adding hits. Leave them out of breakdowns and drop them for a bar before a return so the return lands.
```
["airbar", 9, 1, 0.75], ["washbar", 9, 1, 0.6], ["airbar", 10, 1, 0.75], ["washbar", 10, 1, 0.6]
```

## Glitches and bursts: interruptions
| hit | sounds like | length |
|---|---|---|
| `glitch` | A digital glitch: four to seven crushed slices (noise, a square tone or a buzz), hard-gated, jumping in pitch and place. | a quarter beat |
| `glitchroll` | A crushed grain repeated in 8ths, then 16ths, then 32nds, rising as it speeds up. Stops dead on the next beat. | 1 beat |
| `burst` | A white-noise burst, hard on, about 45 ms. | 60 ms |
| `tearburst` | A tearing burst: noise ripped through a sweeping comb, with a gritty rasp and crackles inside. The friction at an interruption. | a quarter beat |

## Darker zaps: sit behind a mix
Breathier, darker relatives of `downlaser`. Their filters sit close to the pitch, with breath noise on top. Use them where a clean laser would poke out.

| hit | sounds like | length |
|---|---|---|
| `darkzap` | A short falling zap, dark, with breath. | about 0.14 s |
| `darkzap2` | Lower and a little longer. | about 0.2 s |
| `breathzap` | A whispered laser: only breath, a band falling from high to low. | about 0.22 s |
| `darklaser` | The `downlaser` fall over one beat, dark, breathy and wide. | 1 beat |
| `pewdark` | A dark zap with two echoes an 8th apart, each darker. | half a beat |

## The connected resonant wobble
| hit | sounds like | lengths |
|---|---|---|
| `wobble2b`, `wobble1`, `wobble2` | A resonant filter sweeping up and back down every 8th note over a dense buzz. It is connected and steady, with no gaps between sweeps. | 2 beats, 1, 2 bars |
| `wobblefast1` | The same every 16th. | 1 bar |
| `wobbledown1`, `wobbledown2` | The sweep's top falls as it goes, so the wobble winds down. | 1, 2 bars |

- **It has no key of its own.** It carries the wobble and the resonance, not a note, and sits above 150 Hz. Give it its pitch with one held `synbass` note under it, `buzz` or the `synbass-wf-wobble-a@1/8` id (SPEC-PATCHES.md).
- **Chain them.** Each starts and ends at the bottom of a sweep, so back-to-back wobbles join without a seam: `wobble1` on bar 50 and `wobble2b` on bar 51 give 6 beats of wobble ending on bar 51 beat 3.
- **Keep it in front:** clear other parts out of the break and let the wobble carry it, then land a hard pickup on its end.
```
["synbass", "E1", 50, 1, 6, 0.9, "flat", "legato", "buzz"],
["wobble1", 50, 1, 0.85], ["wobble2b", 51, 1, 0.85], ["revsnare1b", 51, 4, 0.8]
```

## Not here
- Mix processing (insert effects, sidechain, automation, stutter and tape-stop edits, the master) is the mix layer, SPEC-FX.md.
- A pitched wobble that follows your notes is a synbass patch (SPEC-PATCHES.md), not a hit.
