# mix5: effects, groups, sidechains, automation and edits

`SPEC-MIX.md` shapes levels, EQ, one compressor and the reverb and delay buses. This file adds the processing a modern mix runs on: insert effects on any part, group buses, sidechain ducking, parameter automation, better reverbs and delays, throws, edits at given bars, and a master that can sit at -10 LUFS under -1 dBTP.

Everything in `SPEC-MIX.md` still holds. A mix4 file is a valid mix5 file and renders exactly as before. You add the fields below where you need them.

Check your file before you hand it in:

```
python3 engine/check_mix5.py mix.json theme.json --linear
```

(`--linear` for a piece played once; leave it out for loops.) It prints `ok`, or one error per line, and renders nothing. It needs `check_mix.py` beside it. The renderer refuses any file the checker refuses, with the same messages.

Set `"version": 5` to mark a mix5 file (1 still works).

## Contents

1. What is new, at a glance
2. Order of processing
3. Insert effects (`fx`)
4. The effects, one by one
5. Automation: rides and LFOs on effect parameters
6. Groups
7. Sidechains
   - 7a. Band split (`split`)
   - 7b. The kick duck in the stems (`stem_duck`)
8. Buses: reverbs and delays
9. Throws
10. `fx_set`: change an effect for one section
11. Edits
12. The master
13. Recipes: from what you hear to what you write
14. A worked example
15. Reading fxgap

## 1. What is new, at a glance

| where | new field | what it does |
|---|---|---|
| any part, `hit:<name>`, `kit` | `fx` | a chain of insert effects |
| top level | `groups` | group buses with their own settings and effects |
| top level, or a section | `sidechains` | one sound ducks others (pumping, making room) |
| any numeric effect parameter marked "automate" | `{"ride": ...}`, `{"lfo": ...}` | the value changes over the bars |
| `buses.<name>` | `kind`, `mode`, `fx` | plate, hall, room, chamber, spring reverbs; ping-pong and filtered delays; effects on a return |
| a section | `throws` | send level rides (a delay or reverb throw on one word or hit) |
| a section | `fx_set` | change fields of one effect (by its `id`) in that section |
| a section | `edits` | stutter, tape stop, tape start, reverse swell, chop, cut at given bars |
| a section | `groups` | a group's settings for that section |
| a section's `rides` | `"group:<name>"`, `"bus:<name>"` | level rides on a group or a bus return |
| `master` | `fx`, `limiter.true_peak`, `lufs_after_limiter` | a master chain and a true-peak limiter; loudness measured after it |
| any part, hit, `kit`, group | `split` | split into 2 or 3 bands, each with its own fx, gain, width and ducks (section 7a) |
| an `fx` chain | `formant`, `comb`, `pitch` | a vowel filter that can talk, a tuned comb, a pitch shift (section 4) |
| a section's `edits` | `scrub` | a record worked by hand: speed curves, back and forth, to a stop, repeats (section 11) |
| top level, or a section | `stem_duck` | change or switch off the kick duck that is rendered into the stems (section 7b) |

Swapping a drum hit for a new one (SPEC-DRUMS5.md) renames the node: move its `hit:<old>` settings and sidechain keys to the new name (section 7, and SPEC-DRUMS5.md "The mix file").

## 2. Order of processing

At every node (a part, a hit, the kit, a group):

1. EQ (`eq`), compressor (`comp`), from SPEC-MIX.md
2. the effect chain (`fx`), in the order you list it
2a. the band split (`split`), if any: the bands, each through its own fx, gain, width and ducks, summed again
3. gain and ride, pan, width
4. sidechain ducks aimed at this node
5. edits aimed at this node

Its sends and its share of the mix are taken after step 5. Hits sum into the kit bus (the kit's punch treatment), then the `kit` node runs. Members of a group sum into the group, then the group node runs. Nodes in no group, the groups, and the bus returns sum into the master.

A bus return: the reverb or delay, its `eq`, its `fx`, `return_db` and any `bus:` ride, ducks aimed at it, edits aimed at it.

The master: EQ, compressor, `fx`, master edits, the section's gain, then the limiter. The loudness gain comes first (see section 12).

Levels read as in SPEC-MIX.md: in the final mix's dBFS, before the master's own gain. A part's loud notes sit a few dB above its LUFS in `meters.md`. In a dense mix, the kit's loudest hits sit near -9 dBFS, the bass and riff near -16.

## 3. Insert effects (`fx`)

`fx` is a list. Each entry is one effect:

```json
"synbass": {"fx": [
  {"type": "saturate", "character": "tube", "drive_db": 12},
  {"type": "ott", "mix": 0.4}
]}
```

Where `fx` is allowed: any part (theme-wide or in a section), any `hit:<name>`, `kit`, any group, any bus, and the master. At most 12 effects per chain.

How it combines: like `eq` in SPEC-MIX.md, a section's `fx` replaces the theme-wide list whole. To change one effect for one section without rewriting the list, give it an `id` and use `fx_set` (section 10).

Fields every effect takes:

| field | meaning |
|---|---|
| `type` | which effect (section 4) |
| `mix` | wet against dry, 0 to 1. 1 is fully processed, 0.3 blends 30% of the processed sound into the dry: parallel processing in one field. Every effect with a `mix` row has it; it can be automated. An effect at `mix` 0 costs nothing and does nothing. |
| `bypass` | `true` switches the effect off |
| `id` | a name (letters, digits, - and _), unique in the file, for `fx_set` |
| `notes` | free text |

"Automate: yes" in a table means the field also takes a ride or an LFO (section 5).

Drive-type fields (`saturate.drive_db`, `exciter.drive_db`, `bitcrush.bits`) are relative to the signal: 0 dB drive puts the part's loudest peaks at the knee of the curve, whatever its level. Threshold-type fields (`compress`, `multiband`, `gate`, `clip`) are absolute, in the mix's dBFS.

## 4. The effects, one by one

What each is for, in one line:

| type | use it for |
|---|---|
| `saturate` | warmth, grit, density, a bass that shreds, a riff that tears |
| `bitcrush` | grain, digital dirt, a lo-fi edge |
| `filter` | sweeps, wah, growl, rhythmic filter movement (automate `hz`) |
| `chorus` | thickness and gentle stereo motion |
| `ensemble` | one line into a section: many drifting copies across the stereo field |
| `flanger` | jet sweeps, scratch, metallic movement |
| `phaser` | swirl |
| `transient` | more snap (attack) or less ring (sustain), at any level |
| `compress` | level control, glue, punch; parallel compression with `mix` |
| `multiband` | a compressor per band (tame low mud without touching the top) |
| `ott` | aggressive upward and downward compression in 3 bands: dense, loud, detailed |
| `exciter` | brightness and edge made from the part's own top |
| `width` | mid/side width per band: mono lows, wide mids, narrow tops |
| `stereoize` | make a mono part wide without changing its mono sum |
| `pan` | auto-pan (automate `pan`) |
| `gain` | level inside a chain: swells, drive builds, volume shapes |
| `gate` | cut tails and bleed below a level |
| `trancegate` | a rhythmic volume pattern locked to the bar |
| `ringmod` | metallic, clangy, robotic tone |
| `eq` | the SPEC-MIX.md EQ at any point of a chain (up to 8 bands) |
| `clip` | shave peaks at an absolute level so more loudness fits |
| `reverb` | a reverb inside the chain (wet against dry with `mix`) |
| `delay` | a tempo delay inside the chain |
| `formant` | a vowel filter: a bass or synth that says a, e, i, o, u, and talks when the vowel moves |
| `comb` | a tuned ring: metallic, pitched, robotic; a swept comb for a radio or laser sweep |
| `pitch` | pitch shift with the timing kept: an octave under a bass, a resampled copy |

### `saturate`

Drive into a curve. Characters: `tape` (warm, soft top, slightly darker), `tube` (soft, adds even harmonics), `transistor` (harder knee, more bite), `soft` (smooth tanh), `hard` (flat clip, buzzy), `fold` (folds back over itself: synthetic, ripping). Output level is matched to the input by default, so you hear the character, not a level jump.

| field | values | default | automate |
|---|---|---|---|
| `character` | soft, hard, tape, tube, transistor, fold | soft | |
| `drive_db` | -12 to 36 dB | 6 | yes |
| `asym` | 0 to 1 (more even harmonics, a rougher edge) | 0 | yes |
| `clean_below_hz` | 0 to 500 Hz (0 off): below it stays clean; for a separate sub under a mid layer, not for a single bass part (see below) | 0 | |
| `tone_hz` | 1000 to 20000 Hz: a lowpass after the curve (tames fizz) | 20000 | |
| `output_db` | -24 to 12 dB, after the level match | 0 | yes |
| `auto_gain` | true, false | true | |
| `oversample` | 1, 2, 4 (less aliasing, slower) | 2 | |
| `mix` | 0 to 1 | 1 | yes |

Rough guide: 0 to 6 dB colours, 6 to 15 dB is clearly driven, 15 to 30 dB is distortion. `clean_below_hz` is for a separate sub under a mid layer: on a bus or group holding both, 80 to 120 keeps the sub solid under the shredded layer. On a single bass part it leaves the notes themselves clean: our `synbass` notes have their fundamentals at about 40 to 100 Hz, so a split at 88 or 127 Hz sends only their harmonics into the drive and the bass stays clean and pitched. There use 0, or 40 to 60 Hz at most.

```json
{"type": "saturate", "character": "transistor", "drive_db": 15, "asym": 0.25, "clean_below_hz": 50, "tone_hz": 7500}
```

### `bitcrush`

Fewer bits (grain, hiss on quiet parts) and sample-and-hold downsampling (aliased, metallic edge).

| field | values | default | automate |
|---|---|---|---|
| `bits` | 1 to 24 | 8 | yes |
| `downsample` | 1 to 64 (hold each sample this many times) | 1 | yes |
| `mix` | 0 to 1 | 1 | yes |

Small `mix` values (0.1 to 0.3) add grain without the toy sound.

```json
{"type": "bitcrush", "bits": 10, "downsample": 3, "mix": 0.15}
```

### `filter`

Resonant filter. Automate `hz` for sweeps and wah. `ladder` is a Moog-style ladder: thicker, and it loses bass as resonance rises (lowpass, highpass, bandpass only).

| field | values | default | automate |
|---|---|---|---|
| `mode` | lowpass, highpass, bandpass, notch | lowpass | |
| `hz` | 20 to 20000 Hz | 1000 | yes |
| `resonance` | 0 to 1 (0.7 and up whistles) | 0.2 | yes |
| `slope` | 12, 24 (dB per octave) | 12 | |
| `drive_db` | 0 to 24 dB (drive into the filter) | 0 | yes |
| `character` | clean, ladder | clean | |
| `mix` | 0 to 1 | 1 | yes |

`hz` rides and LFOs move in octaves (evenly in pitch), not in Hz.

```json
{"type": "filter", "character": "ladder", "mode": "lowpass", "resonance": 0.65,
 "hz": {"lfo": {"rate": "1/8", "shape": "triangle", "min": 380, "max": 2500}}}
```

### `chorus`

Modulated copies: thickness and stereo motion. `sync` locks the rate to the tempo (a note value, see section 5).

| field | values | default | automate |
|---|---|---|---|
| `rate_hz` | 0.02 to 10 Hz | 0.8 | |
| `sync` | a note value such as `1/1` (overrides `rate_hz`) | none | |
| `depth_ms` | 0 to 20 ms | 3 | |
| `delay_ms` | 1 to 40 ms | 12 | |
| `voices` | 1, 2, 3, 4 | 2 | |
| `feedback` | -0.9 to 0.9 | 0 | |
| `mix` | 0 to 1 | 0.5 | yes |

```json
{"type": "chorus", "depth_ms": 4, "voices": 3, "mix": 0.35}
```

### `ensemble`

Many slowly drifting copies spread across the stereo field: one thin line becomes a section. Mono-friendly at low `mix`.

| field | values | default | automate |
|---|---|---|---|
| `voices` | 2 to 8 | 4 | |
| `rate_hz` | 0.05 to 3 Hz (the slow drift) | 0.6 | |
| `vibrato_hz` | 0 to 10 Hz (a small fast wobble) | 6 | |
| `depth_ms` | 0 to 15 ms | 4 | |
| `spread` | 0 to 1 (how wide the voices sit) | 1 | |
| `mix` | 0 to 1 | 0.6 | yes |

```json
{"type": "ensemble", "voices": 5, "depth_ms": 5, "rate_hz": 0.5, "mix": 0.45}
```

### `flanger`

Short swept comb: jet sweeps, scratchy and metallic movement. Negative `feedback` sounds hollower.

| field | values | default | automate |
|---|---|---|---|
| `rate_hz` | 0.02 to 10 Hz | 0.25 | |
| `sync` | a note value such as `2/1` (overrides `rate_hz`) | none | |
| `delay_ms` | 0.1 to 10 ms | 1.5 | |
| `depth_ms` | 0 to 8 ms | 1.2 | |
| `feedback` | -0.95 to 0.95 | 0.6 | |
| `mix` | 0 to 1 | 0.5 | yes |

```json
{"type": "flanger", "sync": "1/2", "feedback": 0.8, "mix": 0.4}
```

### `phaser`

Swept notches: swirl.

| field | values | default | automate |
|---|---|---|---|
| `rate_hz` | 0.02 to 10 Hz | 0.5 | |
| `depth` | 0 to 1 | 0.5 | |
| `centre_hz` | 100 to 8000 Hz | 1300 | |
| `feedback` | -0.95 to 0.95 | 0.3 | |
| `mix` | 0 to 1 | 0.5 | yes |

```json
{"type": "phaser", "rate_hz": 0.3, "depth": 0.7, "mix": 0.4}
```

### `transient`

Shapes attack and sustain whatever the level: `attack_db` +4 gives more snap, `sustain_db` -6 shortens ring and room, `sustain_db` +3 lengthens a snare's splash.

| field | values | default | automate |
|---|---|---|---|
| `attack_db` | -24 to 24 dB | 0 | yes |
| `sustain_db` | -24 to 24 dB | 0 | yes |
| `attack_ms` | 1 to 50 ms (how long the attack counts) | 10 | |
| `release_ms` | 20 to 1000 ms (how long the sustain counts) | 150 | |
| `mix` | 0 to 1 | 1 | yes |

```json
{"type": "transient", "attack_db": 4, "sustain_db": -2}
```

### `compress`

A compressor with soft knee, peak or RMS sensing, look-ahead and a sidechain highpass (so the bass doesn't pump it). `mix` below 1 is parallel compression: crush a copy and blend it under.

| field | values | default | automate |
|---|---|---|---|
| `threshold_db` | -60 to 0 dB | -18 | yes |
| `ratio` | 1 to 30 | 4 | |
| `attack_ms` | 0.05 to 300 ms | 10 | |
| `release_ms` | 5 to 3000 ms | 120 | |
| `knee_db` | 0 to 24 dB | 6 | |
| `detect` | peak, rms | peak | |
| `lookahead_ms` | 0 to 10 ms | 0 | |
| `sc_hp_hz` | 0 to 1000 Hz (0 off) | 0 | |
| `makeup_db` | -12 to 24 dB | 0 | yes |
| `mix` | 0 to 1 | 1 | yes |

Glue on a group: ratio 2, attack 20 to 30 ms, release 100 to 200 ms, 2 to 3 dB of reduction. Parallel drums: ratio 8 or more, attack 1 to 5 ms, threshold well under the hits, makeup 6 to 10 dB, `mix` 0.25 to 0.4.

```json
{"type": "compress", "threshold_db": -30, "ratio": 8, "attack_ms": 3, "release_ms": 70, "makeup_db": 9, "mix": 0.3}
```

### `multiband`

A compressor per band. `xover` gives 1 or 2 crossover frequencies (2 or 3 bands); `bands` gives one object per band, low to high. The bands sum back to the input exactly when nothing compresses.

| field | values | default | automate |
|---|---|---|---|
| `xover` | 1 or 2 rising frequencies, 40 to 12000 Hz | [150, 2500] | |
| `bands` | one object per band (below) | required | |
| `mix` | 0 to 1 | 1 | yes |

Each band:

| field | values | default |
|---|---|---|
| `threshold_db` | -60 to 0 dB | -18 |
| `ratio` | 1 to 30 | 2 |
| `attack_ms` | 0.05 to 300 ms | 10 |
| `release_ms` | 5 to 3000 ms | 150 |
| `knee_db` | 0 to 24 dB | 6 |
| `gain_db` | -24 to 24 dB | 0 |
| `up_threshold_db` | -80 to 0 dB: below it, quiet detail is raised (upward compression); leave out for none | none |
| `up_ratio` | 1 to 10 | 1 |
| `max_up_db` | 0 to 30 dB, the most a quiet stretch is raised | 12 |

```json
{"type": "multiband", "xover": [120, 2500], "bands": [
  {"threshold_db": -26, "ratio": 3, "attack_ms": 20, "release_ms": 150},
  {"threshold_db": -24, "ratio": 2},
  {"threshold_db": -30, "ratio": 2, "up_threshold_db": -45, "up_ratio": 2}]}
```

### `ott`

Upward and downward compression in 3 bands, each pushed toward its own typical level: everything quiet comes up, everything loud comes down. Dense, loud, gritty, detailed. The thresholds follow the signal, so there are none to set. `mix` is the depth: 0.2 is a polish, 0.5 is obvious, 1 is extreme.

| field | values | default | automate |
|---|---|---|---|
| `xover` | 1 or 2 frequencies | [88, 2500] | |
| `time` | 0.1 to 10 (scales attack and release; small is grabby) | 1 | |
| `upward` | 0 to 1 | 1 | |
| `downward` | 0 to 1 | 1 | |
| `low_db`, `mid_db`, `high_db` | -12 to 12 dB, per band after | 0 | |
| `output_db` | -24 to 12 dB | 0 | |
| `mix` | 0 to 1 | 0.5 | yes |

```json
{"type": "ott", "mix": 0.45, "time": 0.6, "xover": [100, 1600], "high_db": 1.5}
```

### `exciter`

Takes the part's top above `hz`, drives it, and adds only the new harmonics: brightness and edge without an EQ boost of the hiss.

| field | values | default | automate |
|---|---|---|---|
| `hz` | 800 to 16000 Hz | 3000 | |
| `drive_db` | 0 to 36 dB | 12 | |
| `amount_db` | -40 to 6 dB (the added harmonics against the part's top) | -12 | yes |
| `character` | soft, hard, tape, tube, transistor, fold | tube | |
| `mix` | 0 to 1 | 1 | yes |

```json
{"type": "exciter", "hz": 3500, "drive_db": 14, "amount_db": -9}
```

### `width`

Mid/side width per band. `xover` gives 0 to 2 crossovers; `widths` gives one width per band (0 mono, 1 as it is, 2 twice as wide).

| field | values | default | automate |
|---|---|---|---|
| `xover` | 0 to 2 rising frequencies | [150] | |
| `widths` | one per band, 0 to 3 | [0, 1] | |
| `mix` | 0 to 1 | 1 | yes |

```json
{"type": "width", "xover": [800, 4000], "widths": [1.0, 1.4, 0.7]}
```

### `stereoize`

Makes a mono part wide: a delayed copy is added to one side and taken from the other, so the mono sum doesn't change. Keeps the lows mono below `below_hz`.

| field | values | default | automate |
|---|---|---|---|
| `amount` | 0 to 1 | 0.5 | yes |
| `ms` | 1 to 40 ms | 12 | |
| `below_hz` | 0 to 1000 Hz | 150 | |
| `mix` | 0 to 1 | 1 | yes |

```json
{"type": "stereoize", "amount": 0.6, "ms": 14}
```

### `pan`

Balance pan inside a chain. Automate it for auto-pan.

| field | values | default | automate |
|---|---|---|---|
| `pan` | -1 to 1 | 0 | yes |

```json
{"type": "pan", "pan": {"lfo": {"rate": "1/2", "shape": "sine", "min": -0.6, "max": 0.6}}}
```

### `gain`

Level inside a chain. Before a `saturate`, a ride on `gain` is a drive build; after everything, it is a fader ride you can shape with an LFO.

| field | values | default | automate |
|---|---|---|---|
| `db` | -60 to 24 dB | 0 | yes |

```json
{"type": "gain", "db": {"ride": [[25, 0], [29, 9]]}}
```

### `gate`

Noise gate: closes below `threshold_db`, down by `range_db`. Shortens tails, cuts bleed, makes chopped stabs out of sustained notes.

| field | values | default | automate |
|---|---|---|---|
| `threshold_db` | -90 to 0 dB | -40 | |
| `range_db` | -90 to 0 dB (how far it closes) | -60 | |
| `attack_ms` | 0.05 to 50 ms | 0.5 | |
| `hold_ms` | 0 to 1000 ms | 20 | |
| `release_ms` | 1 to 2000 ms | 80 | |
| `sc_hp_hz` | 0 to 2000 Hz (0 off) | 0 | |
| `mix` | 0 to 1 | 1 | yes |

```json
{"type": "gate", "threshold_db": -38, "range_db": -24, "hold_ms": 40, "release_ms": 60}
```

### `trancegate`

A volume pattern locked to the bar, from bar 1 of the section. `pattern` is one character per step: `x` on, `.` off, `1` to `9` a level (`9` full). The pattern repeats.

| field | values | default | automate |
|---|---|---|---|
| `pattern` | x . 1 to 9, 1 to 64 steps | `x.x.x.x.x.x.x.x.` | |
| `step` | 1/4, 1/8, 1/16, 1/32, 1/8t, 1/16t | 1/16 | |
| `depth_db` | -80 to 0 dB (how low the off steps go) | -30 | yes |
| `length` | 0.05 to 1 (how much of an on step stays open) | 0.6 | |
| `attack_ms` | 0.1 to 50 ms | 2 | |
| `release_ms` | 1 to 500 ms | 25 | |
| `mix` | 0 to 1 | 1 | yes |

Offbeat breathing on a reverb return: `"pattern": "..x...x...x...x."`, depth -9, length 0.9, attack 12, release 90.

```json
{"type": "trancegate", "pattern": "x.xx.x.xx.x.x.xx", "step": "1/16", "depth_db": -40, "length": 0.7}
```

### `ringmod`

Multiplies by a sine: metallic, clangy, robotic. Low `hz` (under 30) is a tremolo-like wobble; higher is bell-like and inharmonic.

| field | values | default | automate |
|---|---|---|---|
| `hz` | 1 to 5000 Hz | 80 | yes |
| `mix` | 0 to 1 | 0.3 | yes |

```json
{"type": "ringmod", "hz": 340, "mix": 0.2}
```

### `eq`

The SPEC-MIX.md EQ (same band objects and limits) at any point in a chain, up to 8 bands. Useful after a `saturate` to shape what it added.

| field | values | default |
|---|---|---|
| `bands` | EQ bands as in SPEC-MIX.md, at most 8 | required |

```json
{"type": "eq", "bands": [{"type": "highpass", "hz": 150}, {"type": "peak", "hz": 2800, "db": -2.5, "q": 0.8}]}
```

### `clip`

A clipper at an absolute level. It shaves the tallest peaks (drum transients) so more level fits before a limiter. `softness` 0 is a hard clip; 1 starts rounding 6 dB under the ceiling. Oversampled to keep it clean.

| field | values | default | automate |
|---|---|---|---|
| `ceiling_db` | -24 to 0 dB | -1 | |
| `softness` | 0 to 1 | 0.3 | |
| `drive_db` | -12 to 24 dB (push into it) | 0 | yes |
| `oversample` | 1, 2, 4 | 4 | |
| `mix` | 0 to 1 | 1 | yes |

On the master, the signal at the clipper already sits near the loudness target (section 12): a ceiling of -2 to -3 dB with softness 0.5 shaves only peaks.

```json
{"type": "clip", "ceiling_db": -2.5, "softness": 0.5}
```

### `reverb` and `delay` as inserts

The same reverbs and delays as the buses (section 8), inside a chain. `mix` is wet against dry (default 0.2). Use an insert reverb when one sound needs its own space (a snare plate), a bus when several share it.

```json
{"type": "reverb", "kind": "plate", "decay_s": 1.0, "predelay_ms": 6, "hp_hz": 350, "mix": 0.24}
```

### `formant`

A vowel filter: three resonances placed on a voice's formants, summed, level matched to the input. `vowel` 0 is a, 1 e, 2 i, 3 o, 4 u; a value between two blends them (0.5 is between a and e). Automate `vowel` with a ride, or put an LFO on it, and the sound talks: "wow" is a ride u to a to u (4 to 0 to 4), "yoi" a sweep i to o and back. `drive_db` saturates before the filter (grit the vowels can shape). `shift_semis` moves all three formants (up: a smaller mouth, down: a bigger one). Works best on bright, buzzy sources: a saw bass, a distorted mid band, a driven riff. A sine or a clean sub has nothing for the vowels to shape, and the vowels pass no sub: on a whole bass part at `mix` 0.7 the sub fell about 10 dB in the demo (fx5/r3demo). Put it on the mid band of a `split` (7a), or keep `mix` at 0.5 or under on a whole bass.

| field | values | default | automate |
|---|---|---|---|
| `vowel` | 0 to 4 (a e i o u, blends between) | 0 | yes |
| `shift_semis` | -12 to 12 semitones | 0 | yes |
| `resonance` | 0 to 1 (how sharp the vowels are) | 0.5 | yes |
| `drive_db` | 0 to 36 dB | 0 | yes |
| `mix` | 0 to 1 | 1 | yes |

```json
{"type": "formant", "vowel": {"lfo": {"rate": "1/2", "shape": "triangle", "min": 0, "max": 4}}, "resonance": 0.7, "drive_db": 10, "mix": 0.8}
```

### `comb`

A tuned feedback comb: the sound rings at `hz` and its harmonics. Feedback near 0.9 rings like a metal tube; negative feedback rings hollower (odd harmonics, an octave lower). A ride on `hz` sweeps it (a radio or laser sweep). `tone_hz` darkens the ring.

| field | values | default | automate |
|---|---|---|---|
| `hz` | 20 to 5000 Hz | 220 | yes |
| `feedback` | -0.98 to 0.98 | 0.7 | |
| `tone_hz` | 1000 to 20000 Hz | 20000 | |
| `mix` | 0 to 1 | 0.5 | yes |

```json
{"type": "comb", "hz": {"ride": [[1, 200], [3, 1600]]}, "feedback": 0.85, "tone_hz": 7000, "mix": 0.35}
```

### `pitch`

Pitch shift with the timing kept (Rubber Band). `mix` 0.5 at `semis` -12 adds an octave under a bass; +12 at a low mix adds a glassy top. Fixed per chain (no automation); for a pitch that moves with the speed, use a `scrub` edit.

| field | values | default | automate |
|---|---|---|---|
| `semis` | -24 to 24 semitones | 0 | |
| `mix` | 0 to 1 | 1 | yes |

```json
{"type": "pitch", "semis": -12, "mix": 0.4}
```

## 5. Automation: rides and LFOs on effect parameters

Any field marked "automate: yes" takes a number, a ride or an LFO.

**A ride** is a list of `[bar, value]` points, as in SPEC-MIX.md rides but in the field's own unit. Bar 1 is the section's start; 17.5 is halfway through bar 17. Straight lines between points, flat before the first and after the last. Every value must be inside the field's limits.

```json
"drive_db": {"ride": [[25, 12], [29, 24]]}
```

**An LFO** repeats a shape at a tempo-locked rate:

```json
"hz": {"lfo": {"rate": "1/8", "shape": "triangle", "min": 380, "max": 2500, "phase": 0}}
```

| field | meaning |
|---|---|
| `rate` | one cycle per note value: `1/4` a beat, `1/8` an eighth, `1/1` a bar, `2/1` two bars, `1/8d` dotted, `1/16t` triplet. Or a number of beats (0.0625 to 64). |
| `shape` | `sine` and `triangle` start at `min` and rise; `saw` rises from `min` to `max`; `ramp` falls from `max` to `min`; `square` holds `max` for the first half, `min` for the second; `random` holds a new value each cycle |
| `min`, `max` | numbers, or rides (`{"ride": [...]}`): an LFO whose range opens up over the bars |
| `phase` | 0 to 1, where in the cycle bar 1 starts (default 0) |

Cycles are locked to bar 1 of the section. For `hz` fields, rides and LFOs move evenly in pitch.

In a looping theme, a ride on an effect parameter should end where it starts, or the loop jumps at its seam (the checker doesn't refuse it for effects, so take care).

Master effects: in a piece played once (`--linear`), master automation counts bars from the piece's first bar; in a looping theme, from each section's start.

## 6. Groups

A group sums its members and runs its own chain: one compressor on the whole drum kit and percussion, one saturation on all the bass layers, the orchestra pushed back as one band.

```json
"groups": {
 "band": {"members": ["vln1", "vln2", "vla", "vc", "cb", "tpt", "tbn", "hn", "tuba", "choir"],
          "fx": [{"type": "compress", "threshold_db": -26, "ratio": 3, "attack_ms": 15, "release_ms": 180, "makeup_db": 2}],
          "gain_db": -1.5, "sends": {"wash": -20}}
}
```

| field | meaning |
|---|---|
| `members` | part names, `"kit"`, other groups as `"group:<name>"`, or `"*"` (every instrument part not in another group). Theme-wide only. |
| `eq`, `comp`, `fx`, `gain_db`, `pan`, `width`, `sends`, `mute` | as for a part; groups have no default reverb send |

- A part, the kit or a group is in at most one group. Hits play through the kit: put `"kit"` in a group, not hits. Groups may nest; they can't loop.
- Members keep their own sends (taken before the group). A group's `sends` add the processed group as well.
- A section changes a group with `sections.<s>.groups.<name>` (any field but `members`), field by field, as with parts.
- Ride a group's level with `"group:<name>"` in a section's `rides`.
- At most 12 groups. Names: letters, digits, - and _.

## 7. Sidechains

One sound ducks others. The classic: the kick pushes the bass and the music down for a moment, and they swell back (pumping). Also: a voice dips the riff, the kick dips the reverb tails so they don't blur the beat.

```json
"sidechains": [
 {"from": "hit:kick", "to": ["group:band", "group:synths"], "depth_db": 3.5, "attack_ms": 2, "hold_ms": 15,
  "release_ms": 190, "curve": "smooth", "band": [150, 16000]},
 {"from": "hit:kick", "to": "bus:wash", "depth_db": 7, "release_ms": 230}
]
```

| field | values | default | meaning |
|---|---|---|---|
| `from` | a part, `hit:<name>`, `kit` or `group:<name>` | required | the key: its sound, after its own chain, triggers the duck |
| `to` | one name or a list: parts, hits, `kit`, groups, `bus:<name>` | required | what ducks |
| `depth_db` | 0 to 40 dB | 6 | how far down |
| `attack_ms` | 0.1 to 100 ms | 1 | how fast it goes down |
| `hold_ms` | 0 to 1000 ms | 30 | how long it stays down after the key drops |
| `release_ms` | 5 to 3000 ms | 150 | how long it takes to come back |
| `curve` | linear, fast, late, smooth | smooth | the shape of the return: `linear` steady; `fast` most of the way back early, then a slow tail; `late` stays down, then snaps back; `smooth` an S-curve |
| `threshold_db` | -80 to 0 dB | 18 dB under the key's loudest | key level that triggers the full duck (6 dB soft knee under it) |
| `band` | `[low Hz, high Hz]` | none | duck only this band of the target (keep the lows, duck the air; or duck only the bass's low end) |
| `key_band` | `[low Hz, high Hz]` | none | listen only to this band of the key (the kick's lows out of the whole kit) |

- A muted part still keys its sidechains: a silent ghost kick can drive the pumping.
- Settings follow a hit's name. After a sound swap (a kick or snare row moved to a new hit name), anything keyed on the old name stops touching it: `hit:kick` chains, rides, and sidechains with `"from": "hit:kick"` (a band's `duck` too). Rename them to the new hit, and read SPEC-DRUMS5.md "The mix file" before carrying an old kick's or snare's EQ over. The checker refuses `hit:<name>` for a hit the theme no longer uses.
- A sound can't duck a bus it feeds (a hit can't duck the kit, a member can't duck its own group).
- Theme-wide `sidechains` apply in every section. A section's `sidechains` add to them; an entry with the same `from` and `to` replaces the theme's for that section (`"depth_db": 0` switches it off there).
- Release about one beat (465 ms at 129 bpm) or a little under gives a pump that breathes back by the next kick; 150 to 250 ms is tight.
- If `piece.json` has a `duck`, the bass is already ducked by the kick at render time; a sidechain on `synbass` adds to that. To duck the low end and the distorted mids separately, relax or switch off that duck with `stem_duck` (7b) and duck the bands of a `split` (7a).

## 7a. Band split (`split`)

Split a part, a hit, the kit or a group into 2 or 3 bands at 1 or 2 crossovers. Each band runs its own effect chain, gain, width and ducks, then the bands sum again. The split is zero-phase and complementary: with nothing set in the bands, the sum is the input. It runs after the node's own `fx` chain and before its gain (section 2).

The pre-duck split: the sub band ducks hard and short under the kick while the distorted mid band keeps rolling, so drive no longer has to rescue audio that was already ducked away.

```json
"synbass": {"split": {"xover": [120], "bands": [
  {"width": 0, "duck": [{"from": "hit:kick", "depth_db": 24, "attack_ms": 1, "hold_ms": 40, "release_ms": 110, "curve": "fast"}]},
  {"fx": [{"type": "saturate", "character": "fold", "drive_db": 16, "mix": 0.6},
          {"type": "formant", "vowel": {"lfo": {"rate": "1/1", "min": 0, "max": 3}}, "mix": 0.5}],
   "gain_db": -2, "width": 1.3,
   "duck": [{"from": "hit:kick", "depth_db": 3, "release_ms": 180}]}
]}}
```

| field | values | default | meaning |
|---|---|---|---|
| `xover` | 1 or 2 rising frequencies, 40 to 12000 Hz | required | where the bands meet (2 crossovers: low, mid, high) |
| `bands` | one object per band, low to high | required | 2 for one crossover, 3 for two |
| `bands[].fx` | an effect chain | none | this band's effects (any type, `id`s and `fx_set` work) |
| `bands[].gain_db` | -60 to 12 dB | 0 | this band's level |
| `bands[].width` | 0 to 3 | unchanged | this band's mid/side width (0 mono) |
| `bands[].mute` | true, false | false | drop this band |
| `bands[].duck` | a list of ducks | none | sidechain ducks on this band alone: the sidechain fields (section 7) without `to` and `band`: `from`, `depth_db`, `attack_ms`, `hold_ms`, `release_ms`, `curve`, `threshold_db`, `key_band` |

- A part's or group's `split` can be set theme-wide and changed in a section like any other field (a section's `split` replaces the whole split).
- A band's ducks follow the sidechain rules: a sound can't duck a node it feeds.
- A distorted band makes new harmonics: put a `filter` lowpass or an `eq` at the end of the mid band's chain if its fuzz reaches into the top band's range.

## 7b. The kick duck in the stems (`stem_duck`)

`piece.json` and the sections can carry a `duck`: the kick ducks the bass (and riff) below 150 Hz while the stems are rendered (SPEC-PATCHES.md "Kick duck"). That duck is in the audio before mix5 sees it, so a mix-level split or sidechain can only add to it. `stem_duck` changes it for the mix: the stems are cut again from a copy of the theme with the new duck (the section files stay as they are; the first render takes the stem time once, about 8 minutes, then it is cached).

```json
"stem_duck": false
```

```json
"stem_duck": {"depth_db": 12, "release_ms": 60},
"sections": {"Chorus": {"stem_duck": false}}
```

| where | value | meaning |
|---|---|---|
| top level | `false` | no duck in the stems anywhere (the theme's and every section's) |
| top level | an object | these fields over the theme's duck (`depth_db` 3 to 60, `upper_db` 0 to 60, `attack_ms` 1 to 100, `hold_ms` 0 to 500, `release_ms` 10 to 1000, `gentle_db` 0 to 60, `parts`) |
| a section | `false` or an object | the same for that section (an object goes over the section's own duck) |

With the stem duck off, the bass's full low end reaches the mix: do the ducking in a `split` (7a) or with `sidechains`, or the kick and sub blur again. `--cache` can't pin stems for a mix with `stem_duck` (the stems differ).

## 8. Buses: reverbs and delays

Up to 8 buses (`reverb` included). Reverb buses now take a `kind`; delay buses a `mode`; any bus takes an `fx` chain on its return.

### Reverb kinds

`freeverb` is the SPEC-MIX.md room (`room`, `damping`, `width`) and the default, so old files sound the same. The others are generated reverbs with real decay times:

| kind | character | default decay, predelay |
|---|---|---|
| `plate` | dense from the first moment, bright, smooth: snares, vocals | 1.8 s, 10 ms |
| `hall` | a soft build after early reflections, long, deep: orchestra, pads, washes | 2.8 s, 30 ms |
| `room` | strong early reflections, short: glue, a real space around drums | 0.6 s, 4 ms |
| `chamber` | between room and hall | 1.3 s, 14 ms |
| `spring` | boingy dispersive repeats, dark: lo-fi, surf, dub | 2.2 s, 0 ms |
| `convolution` | an impulse response file you put in `irs/` (none come with the kit) | |

| field | values | default | for |
|---|---|---|---|
| `kind` | as above | freeverb on a bus, plate as an insert | |
| `decay_s` | 0.1 to 12 s (time to fall 60 dB) | the kind's | generated kinds |
| `predelay_ms` | 0 to 250 ms | the kind's | generated kinds |
| `size` | 0 to 1 (spacing of early reflections, slower build) | 0.5 | generated kinds |
| `damping` | 0 to 1 (the top dies faster) | the kind's | all |
| `width` | 0 to 1 | 1 | all |
| `hp_hz`, `lp_hz` | 20 to 2000 Hz, 1000 to 20000 Hz, filters on the wet | 150, 12000 | generated kinds |
| `early_db` | -40 to 0 dB (early reflections against the tail) | the kind's | hall, room, chamber |
| `room` | 0 to 1 | 0.2 | freeverb only |
| `ir` | a file name in `irs/` | | convolution only |
| `return_db`, `eq`, `fx` | as SPEC-MIX.md, plus an effect chain on the return | | all |

The generated reverbs come back at about the freeverb room's level at the same send, so swapping `kind` doesn't jump the level.

### Delay modes

| mode | what it does |
|---|---|
| `simple` | the SPEC-MIX.md delay (filters on the output); the default |
| `pingpong` | repeats alternate left and right; the repeats are filtered again each time, so they darken and thin as they go |
| `filtered` | repeats in place, filtered again each time (a tape or dub echo) |

| field | values | default |
|---|---|---|
| `beats` | 0.0625 to 4 (0.75 is a dotted eighth) | 0.75 |
| `feedback` | 0 to 0.95 (simple: at most 0.9) | 0.25 |
| `hp_hz`, `lp_hz` | 20 to 20000 Hz | 300, 6000 |
| `spread` | 0 to 1, how far the ping-pong repeats sit to each side (pingpong only) | 1 |

```json
"buses": {
 "plate": {"type": "reverb", "kind": "plate", "decay_s": 1.3, "predelay_ms": 8, "hp_hz": 280, "return_db": -3},
 "wash":  {"type": "reverb", "kind": "hall", "decay_s": 3.2, "predelay_ms": 18, "hp_hz": 450, "lp_hz": 9000, "return_db": -2,
           "fx": [{"type": "trancegate", "pattern": "..x...x...x...x.", "depth_db": -9, "length": 0.9, "attack_ms": 12, "release_ms": 90, "mix": 0.55}]},
 "pingpong": {"type": "delay", "mode": "pingpong", "beats": 0.75, "feedback": 0.38, "hp_hz": 550, "lp_hz": 4800, "return_db": -5}
}
```

## 9. Throws

A throw sends one moment (a last word, a final hit, a riff's end) into a delay or reverb, and the tail rings on after it. In a section:

```json
"throws": {"riff": {"pingpong": [[24.9, -60], [25, -6], [25.9, -6], [26, -60]]}}
```

Points are `[bar, send dB]`, -60 to 0; -60 is off. Same line rules as rides. While a part has a throw for a bus in a section, the throw replaces its static send to that bus there. Throws work on parts, `kit` and groups, not hits.

## 10. `fx_set`: change an effect for one section

Give a theme-wide effect an `id`, then change any of its fields in one section:

```json
"parts": {"riff": {"fx": [{"type": "filter", "id": "riffwah", "character": "ladder", "hz": 900, "resonance": 0.65, "mix": 0}]}},
"sections": {"Pulse": {"fx_set": {
  "riffwah": {"mix": {"ride": [[8.9, 0], [9, 1], [12.9, 1], [13, 0]]},
              "hz": {"lfo": {"rate": "1/8", "shape": "triangle", "min": 380, "max": {"ride": [[9, 1100], [13, 3200]]}}}}}}}
```

The effect sits off (`mix` 0) everywhere, and in Pulse it turns on for bars 9 to 12 with a wah that opens up. `fx_set` can change any field of the effect but `type` and `id`, including `bypass`. Ids are looked up in the theme-wide parts, groups, buses and master.

## 11. Edits

Edits cut and rearrange audio at given bars, after a node's processing: stutters, tape stops, reverse swells, chops and hard cuts. In a section:

```json
"edits": [
 {"type": "stutter", "target": "synbass", "bar": 21.5, "beats": 1, "slice": "1/32"},
 {"type": "chop", "target": "synbass", "bar": 18, "beats": 4, "pattern": "xx.x.xx.x.xxx.x.", "step": "1/16"},
 {"type": "tapestop", "target": "master", "bar": 29.5, "beats": 2},
 {"type": "reverse", "target": "master", "bar": 18, "beats": 2}
]
```

Common fields:

| field | meaning |
|---|---|
| `type` | stutter, tapestop, tapestart, reverse, chop, cut, scrub |
| `target` | a part, `hit:<name>`, `kit`, `group:<name>`, `bus:<name>` or `master` |
| `bar` | where it starts (1 is the section's first bar; 17.5 halfway through bar 17). A reverse swell ends here instead. |
| `beats` | how long, 0.0625 to 64 beats |

An edit must stay inside its section (a reverse swell's beats before its bar too); a master edit at the section's end bar plus one (bar 30 of a 29-bar section) reaches the next section's first beat, which is how you swell into the next drop.

| type | fields | what it does |
|---|---|---|
| `stutter` | `slice` (1/4, 1/8, 1/16, 1/32, 1/64, 1/8t, 1/16t; default 1/16; 1/32 and 1/64 with `gate` 0.5 to 0.7 is a machine gun), `source_bar` (default: `bar`), `decay_db` per repeat (-24 to 0, default 0), `pitch_semis` per repeat (-12 to 12, default 0; 1 makes a rising stutter), `gate` (0.1 to 1, how much of each slice plays, default 1) | repeats one slice over the edit's length |
| `tapestop` | `curve` (linear, exp; default exp) | the sound slows to a stop over the length, pitch falling; normal playback resumes after |
| `tapestart` | `curve` | the reverse: starts from a standstill and spins up, landing on time at the end |
| `reverse` | `gain_db` (-24 to 12, default 0), `reverb` (true, false; default true), `decay_s` (0.3 to 8, default 2.5) | a reversed swell of the sound that starts at `bar` (through a plate when `reverb` is true), played in the `beats` before `bar` so it sucks into the hit; added to the target |
| `chop` | `pattern`, `step` (as trancegate), `depth_db` (-90 to 0, default -90), `smooth_ms` (0.5 to 30, default 3) | gates the target in a pattern over the length (hard edits, stuttering cuts) |
| `cut` | `depth_db` (-90 to 0, default -90), `fade_ms` (0.5 to 200, default 3) | silence (or a dip) over the length |
| `scrub` | below | the target's own audio, read at a moving speed: a record worked by hand |

#### `scrub`

A DJ working the record: over the edit's length the target plays its own audio from `bar` (plus `source_beats`) at a speed that follows a curve: forward, back, to a stop, back and forth. One cycle of the curve repeats `repeats` times over the length, each cycle starting again from the same spot (cuts and snarls on one word or hit).

| field | values | default | meaning |
|---|---|---|---|
| `motion` | baby, chirp, snarl, forward, back, rewind, stop, drag | baby | a ready-made cycle (below) |
| `speed` | `[[0..1, speed], ...]` | none | your own cycle instead: points from 0 (cycle start) to 1 (cycle end), speed -4 to 4 (1 normal, 0 held still, negative backwards); straight lines between |
| `repeats` | 1 to 64 (whole) | 1 | cycles over the length |
| `mode` | follow, hold | follow | `follow`: the pitch follows the speed (vinyl: down when slow, backwards when reversed, silent when held still); `hold`: the position moves but the pitch and formants stay (short grains read at normal speed; a held spot freezes) |
| `grain_ms` | 10 to 120 ms | 40 | `hold` only: grain length (short: buzzier; long: smoother, smeared) |
| `source_beats` | -16 to 16 beats | 0 | where the record starts, from `bar` (negative: an earlier phrase) |
| `fader` | a pattern of x and . | none | a crossfader cut pattern over the length (as `chop`) |
| `step` | 1/4 to 1/64, 1/8t, 1/16t | 1/32 | the fader pattern's step |
| `gain_db` | -24 to 12 dB | 0 | level of the scrubbed audio |

Motions: `baby` forward then back (a baby scratch); `chirp` a fast push then held (silent in follow, frozen in hold); `snarl` fast back and forth twice per cycle (a snarl); `forward` from a standstill up to speed; `back` played backwards; `rewind` backwards at 3 times; `stop` slowing to a stop (a tape stop in one cycle); `drag` half speed (an octave down in follow).

```json
{"type": "scrub", "target": "riff", "bar": 5, "beats": 4, "motion": "snarl", "repeats": 4, "fader": "xx.xx.x.", "step": "1/32"}
```

In a piece played once, `master` edits apply to the whole mix before the limiter, at the section's bars. A cut on `master` silences reverb tails too; a cut on a part lets its reverb ring on.

## 12. The master

```json
"master": {"eq": [...], "comp": {...},
           "fx": [{"type": "width", "xover": [800, 4000], "widths": [1.0, 1.4, 0.7]},
                  {"type": "compress", "threshold_db": -13, "ratio": 1.6, "attack_ms": 30, "release_ms": 160, "sc_hp_hz": 90},
                  {"type": "clip", "ceiling_db": -2.5, "softness": 0.5}],
           "limiter": {"ceiling_db": -1.0, "release_ms": 70, "true_peak": true, "lookahead_ms": 1.5, "oversample": 4},
           "target_lufs": -10, "lufs_after_limiter": true}
```

| field | values | default | meaning |
|---|---|---|---|
| `target_lufs` | -20 to -7 | -14 | the loudness of the loudest loop, or of the piece played once |
| `fx` | an effect chain | none | after the master EQ and compressor, before the limiter |
| `limiter.true_peak` | true, false | false | an oversampled true-peak limiter: peaks between samples are caught too |
| `limiter.ceiling_db` | -6 to -0.3 | -1 | the ceiling, in dBTP when `true_peak` is true |
| `limiter.release_ms` | 10 to 1000 | 80 | |
| `limiter.lookahead_ms` | 0.5 to 10 | 1.5 | how early it starts turning down before a peak |
| `limiter.oversample` | 2, 4, 8 | 4 | how finely it looks between samples |
| `lufs_after_limiter` | true, false | true with `true_peak`, else false | the target is measured after the limiter (the gain into the chain is found so the output hits it) |

Why it matters: without `true_peak`, the SPEC-MIX.md limiter holds sample peaks and clips at its ceiling; pushed 8 dB into it, the peaks between samples can go to +1.8 dBTP. With `true_peak`, the output stays under the ceiling measured at 4 times the rate.

The order: the loudness gain, EQ, compressor, `fx`, master edits, section gain, limiter. The master compressor and `fx` see the signal at about the target loudness, so a master compressor written for -15 LUFS needs its threshold raised by the change (about +5 dB from -15 to -10). With `lufs_after_limiter`, the renderer raises the gain into the chain until the output, after the limiter, sits at `target_lufs` (within 0.05 dB).

How loud: loud dance masters sit at about -7 to -10 LUFS and often peak over 0 dBTP. -10 LUFS under -1 dBTP is loud and clean; going louder costs punch, since the limiter and clipper do more work. A `clip` before the limiter takes the drum peaks so the limiter pumps less.

A section's master: in a looping theme a section may set its own master `fx` (or change them with `fx_set`); in a piece played once only a section's `gain_db` and its master edits apply.

## 13. Recipes: from what you hear to what you write

| you hear | try |
|---|---|
| kick and sub blur into one rumble, no dip between kicks | sidechain from `hit:kick` to the bass and low parts, depth 4 to 8, release about 150 to 250 ms, `curve` fast; `transient` attack +3 on `hit:kick` |
| too much space where there should be pumping air and wash | a hall bus (`kind` hall, decay 3, `hp_hz` 400) on the kit and band, ducked by the kick (`bus:<name>`, depth 6 to 8); a `trancegate` on its return for offbeat breathing |
| a thin snapping snare vs a wide splash with a solid centre | `width` 0.6 on `hit:snare` (centre), an insert `reverb` plate with `mix` 0.2 to 0.3 (splash), `transient` sustain +2 |
| bass too clean and pitched vs a shredding, nearly continuous mass | on the bass: `saturate` transistor or fold, drive 12 to 20, `clean_below_hz` 0 (or 40 to 60, never above the notes' fundamentals); then `ott` mix 0.4; `bitcrush` mix 0.1 to 0.2 |
| stuttering cuts and hard edits | `chop` and `stutter` edits on the bass or a group |
| riff a thin twang vs a tearing ensemble with a grainy edge | `saturate` fold at mix 0.4, then tape drive 10; `exciter` at 3.5 kHz; `ensemble` 5 voices mix 0.45 |
| orchestra and choir too literal and up front | a group with a presence dip (`eq` peak -2.5 dB near 2.8 kHz), `compress` 3:1, `gain_db` -1.5, more hall send; a sidechain from the kick |
| lasers and beeps cartoon-clear | on those hits: `bitcrush` mix 0.3, an insert `reverb` hall mix 0.3, `gain_db` -2 |
| builds and returns into drops lack rush and impact | a `reverse` master edit into the drop's first bar; a `gain` or `saturate.drive_db` ride over the build; a highpass `filter` ride on the band opening up; a `tapestop` into the cut |
| loud but small, or loud and peaking over | master `clip` (ceiling -2.5, softness 0.5) then the true-peak limiter; `target_lufs` -10, `lufs_after_limiter` |
| too wide on top, too narrow in the middle | master `width` with `xover` [800, 4000] and `widths` [1.0, 1.4, 0.7] |
| the bass drops out under the kick, drive can't fill the hole | `stem_duck` relaxed (depth 10 to 15) or `false`; a `split` on the bass at 100 to 150 Hz: the sub band ducked hard and short (depth 20 to 30, release 80 to 120, curve fast), the mid band driven and ducked lightly (2 to 4 dB) or not at all |
| a bass that talks, shifting vowels | `formant` on the bass (or its mid band) with an LFO on `vowel` (rate 1/2 to 1/1, min 0, max 3 or 4), `resonance` 0.6 to 0.8, `drive_db` 6 to 12 before it |
| a resampled, octave-layered bass | `pitch` -12 at mix 0.3 to 0.5, then `saturate`; or a `formant` with `shift_semis` -5 |
| DJ cuts and snarls on a riff or vocal | a `scrub` edit: `snarl` or `baby` with `repeats` 2 to 4 over a beat or two, a `fader` pattern for cuts; `stop` into a drop; mode `hold` keeps the pitch |
| machine-gun repeats | a `stutter` with `slice` 1/32 or 1/64, `gate` 0.5 to 0.7, `decay_db` -1 |
| metallic, radio or laser sweeps | `comb` with a ride on `hz` (200 to 2000), feedback 0.8 to 0.9, mix 0.3 to 0.4 |
| builds: white, static noise where you want pitched pressure to gather | a `comb` on the noise or air (a hit, or the bus it sends to) with `hz` riding up over the build (a fifth to two octaves), feedback 0.85 to 0.95: the noise rings at a rising pitch |

## 14. A worked example

```json
{
 "version": 5,
 "buses": {
  "wash": {"type": "reverb", "kind": "hall", "decay_s": 3.0, "predelay_ms": 18, "hp_hz": 450, "return_db": -2},
  "pingpong": {"type": "delay", "mode": "pingpong", "beats": 0.75, "feedback": 0.35, "return_db": -5}
 },
 "parts": {
  "kit": {"fx": [{"type": "transient", "attack_db": 3},
                 {"type": "compress", "threshold_db": -30, "ratio": 8, "attack_ms": 3, "release_ms": 70, "makeup_db": 9, "mix": 0.3}],
          "sends": {"wash": -20}},
  "synbass": {"fx": [{"type": "saturate", "id": "bassdrive", "character": "transistor", "drive_db": 15, "clean_below_hz": 50},
                     {"type": "ott", "mix": 0.4}]},
  "riff": {"fx": [{"type": "saturate", "character": "tape", "drive_db": 10}, {"type": "ensemble", "voices": 5, "mix": 0.45}]}
 },
 "groups": {"band": {"members": ["vln1", "vln2", "vla", "vc", "choir"], "gain_db": -1.5,
                     "fx": [{"type": "compress", "threshold_db": -26, "ratio": 3, "attack_ms": 15, "release_ms": 180, "makeup_db": 2}]}},
 "sidechains": [{"from": "hit:kick", "to": ["group:band", "riff"], "depth_db": 3, "release_ms": 190, "band": [150, 16000]},
                {"from": "hit:kick", "to": "bus:wash", "depth_db": 7, "release_ms": 230}],
 "master": {"fx": [{"type": "clip", "ceiling_db": -2.5, "softness": 0.5}],
            "limiter": {"ceiling_db": -1, "true_peak": true}, "target_lufs": -10},
 "sections": {
  "Strut": {"fx_set": {"bassdrive": {"drive_db": {"ride": [[26, 15], [29.9, 24]]}}},
            "throws": {"riff": {"pingpong": [[24.9, -60], [25, -6], [25.9, -6], [26, -60]]}},
            "edits": [{"type": "chop", "target": "synbass", "bar": 18, "beats": 4, "pattern": "xx.x.xx.x.xxx.x."},
                      {"type": "tapestop", "target": "master", "bar": 29.5, "beats": 2},
                      {"type": "reverse", "target": "master", "bar": 30, "beats": 1}]}
 }
}
```
