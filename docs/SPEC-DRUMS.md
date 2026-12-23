# The electro kit and effect hits (an addition to SPEC.md)

A programmed electronic dance kit and a set of effect hits, written in `drums` like any other hit: `[hit, bar, beat, vel]`.

## The electro kit
Set `"kit": "electro"` on a section. Its hits:

| hit | sounds like |
|---|---|
| `kick` | Compact low punch: a short knock on the attack, then a dense, settled low body (no audible "pyoong" glide). About a quarter of a second, and each kick cuts the last, so fast repeats and sixteenth rolls stay clear. Not boomy. |
| `snare` | The main snare, an explosive "KSHACK": a centre hit, three quick clap attacks spread left, right and centre, and a bright, wide splash decaying behind them (about 0.5 s). Cuts through distorted bass and guitars. |
| `snare2` | The second snare, one violent, papery "PTSSHH": a rough, broad snare crack with the noise exploding at the same moment. Holds up when retriggered fast. For a contrast groove or a broken half-time section. |
| `clap` | A hand clap on its own: four quick bursts and a short tail. |
| `rim` | A short drum-machine rimshot click. |
| `tok` | An object struck rather than a note: a side-stick and rim attack, a little metal chatter behind it, a short hollow knock under it. Plays in the gaps between kick and snare, sitting inside the drums. |
| `toklight` | A lighter tok: a rim click instead of the side stick, less chatter. Mix it with `tok` so a line of toks breathes. |
| `tokdbl` | The tok struck twice very close together (about 20 ms), two slightly different impacts on the same object, the second softer. |
| `lowtok` | The same sound a fourth lower. `lowtok` then `tok` is the "ka-tok". |
| `hat` | Bright, tight closed tick with a fine metallic edge. Each hit rings a little shorter or longer. |
| `openhat` | Short open hat (about 0.3 s) with a shivering sizzle. Hit to hit it rings out or closes with a soft chick. A `hat` or `pedalhat` cuts it off. |
| `halfhat` | A half-open hat: a sizzle about 0.15 s long that closes with a chick. |
| `pedalhat` | A softer, darker closed tick. |
| `shaker` | A shaker stroke of tiny uneven particles, spread wide left and right (the hats stay in the centre). Use it in sixteenths, quietly, for a continuous bustle under the hats. |
| `crash` | A metallic, shattering splash and wash, about 2.5 s. |
| `crash2` | A darker, longer wash with a softer attack. |
| `splash` | A short, bright splash, about 1 s. |
| `tom1`, `tom2`, `tom3`, `floortom`, `lowfloortom` | Short pitched electronic toms, high to low. |

Other hits (`ride`, `ridebell`, `china`, `woodblock`, `cowbell` and so on) play the standard kit's sound in an electro section.

**How it plays.** Like a drum machine, each sound cuts off its own last hit. A kick on every sixteenth stays tight instead of piling up; the same goes for snares, toms, hats and tok. Cymbals and effects ring over each other. Velocity sets the level (0.5 is about 8 dB under 0.8) and harder hits are brighter. Repeated hits vary a little, so a line of sixteenths doesn't sound like a copy-paste.

**Level.** The kit is set to sit loud and clear over the synth bass: the kick's attack stands about 5 dB over the bass. `levels` works on these hits like on any other.

## Hits that work in any kit
`snare2`, `tok`, `lowtok`, `toklight`, `tokdbl`, `halfhat` and every effect below play their own sound in any kit. An orchestra section can take an `impact`, and a power section can take a `tok`.

## Effect hits
| hit | sounds like | length |
|---|---|---|
| `impact` | The landing: a short, hard low impact, a mechanical metal clank on the attack, then a shattering crash with metal debris scattering through it, over a noise tail. | about 2.5 s |
| `clunk` | A short metal clunk. | 0.3 s |
| `crackle` | Static: electrical crackles over a flickering hiss, thinning out. | 1.5 s |
| `scrape` | Metal scraped: a ringing, gritty scrape sliding up. | 0.8 s |
| `riser1`, `riser2`, `riser4` | A pitched riser that speeds up (a sweep up four and a half octaves, shooting up at the very end, with a pulse getting faster), over a rising noise sweep, with air sucked in over its last beat. Stops dead at its end. | 1, 2 or 4 bars |
| `downlaser` | A resonant laser falling from high to low. | 1 beat |
| `spindown` | A resonant spin-down: a buzzing pitch falling from high to very low while it pulses, the pulses slowing down, like a machine winding down. For a breakdown. | 1 bar |
| `noisetail` | Rising noise on its own, fading at the end. For an exposed ending or a breakdown. | 2 bars |
| `stutter` | A digital stutter: one beat cut into 32nd-note bursts on jumping pitches, gated. | 1 beat |

The metal and mechanical family, for small hits between the drums. These are built from recorded hits on real metal, so they sound like objects, not notes:

| hit | sounds like | length |
|---|---|---|
| `clank` | A mechanical clank, parts colliding: a hammer on metal, two or three smaller impacts settling, a low thunk. | 0.35 s |
| `rattle` | A rattling cluster: six to ten small metal collisions, uneven in spacing, loudness and pitch, settling out. | 0.5 s |
| `slam` | A small metal impact, a hatch slammed: a short, trashy crash and a thump, then debris scattering wide. | 0.9 s |
| `pull` | A reverse pull: a metal hit played backwards, swelling into the next beat and stopping dead on it. Write it on the beat before the hit it leads into. | 1 beat |
| `rasp` | Metal friction: a cymbal scraped under uneven pressure, catching and grinding. | 0.4 s |
| `plink` | A pitched electronic metal "tchk", for when you want a clean little electronic click rather than a physical one. | 0.3 s |

**Writing risers.** Put the riser on beat 1 of the bar where the rise starts. It is fitted to your tempo, so it ends exactly on the downbeat it leads to. Put your crash, `impact` and kick on that downbeat. A riser in a section's last bars ends on the next section's downbeat (in a loop played over and over, on its own bar 1).
- `riser2` for a landing on bar 9: `["riser2", 7, 1, 0.85]`, then `["crash", 9, 1, 0.9]`, `["impact", 9, 1, 0.9]`.
- A bar here is 4 beats. In another meter a `riser2` still lasts 8 beats.

`downlaser`, `noisetail`, `stutter`, `pull` and `spindown` are fitted to the tempo too: 1 beat, 2 bars, 1 beat, 1 beat and 1 bar.

## Not here
- The pure, high "censor" beep and the interruption tones are another set of sounds (synth patches).
- Radio or underwater filtering is a mix effect (`mix.json`), not a hit.
