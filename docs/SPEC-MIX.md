# mix.json: the mix of a song

You shape the mix of a song by writing `mix.json`. The kit remixes from cached stems, so a mix change is much quicker than a note change. Notes, parts and instruments stay as the theme and the instrument set have them: changing those needs a new render.

Check your file before you hand it in:

```
python3 engine/check_mix.py mix.json theme.json
```

It prints `ok`, or one error per line. It plays and renders nothing.

## What you get each round

One folder per section (`opening`, then each loop by its name, such as `chorus`):

- `mix.mp3`: the full mix. Loops play twice, so you hear the seam.
- `solo-<part>.mp3`: one part alone at its level in the mix, with its own reverb and delay.
- `minus-<part>.mp3`: the mix without that part. The clearest way to hear what a part covers or adds.
- `spectrogram.png`: the mix, log frequency.
- `ab.mp3` (when there was a previous mix): the previous mix on bars 1-4, this one on 5-8, and so on.

And `meters.md` (with `meters.json` and `meters.png`):

- per part: loudness while it plays (LUFS), loudest 3 s, share of the mix's energy, pan, width, its strongest bands, how much of it leads or is masked, and which parts mask it most;
- the worst masking pairs per section, with the bands where it happens;
- the mix's LUFS and true peak;
- the change against the previous mix, if there was one.

Solo and mix-minus clips are mono. Pan and width are in the meters only.

## The file

```json
{
 "version": 1,
 "notes": "optional, free text",
 "master": {...},
 "buses": {...},
 "parts": {"<part>": {...}},
 "sections": {"<section>": {"parts": {...}, "rides": {...}, "master": {...}}}
}
```

Every field is optional. `{}` is the mix as it renders today. Any object may carry a `notes` string; they are for you, the renderer ignores them.

### Names

- Parts: the theme's part ids (`lgtr`, `rgtr`, `synth`, `vc`, `pad`, ...). `meters.md` lists them per section.
- `"*"`: every instrument part (not the kit).
- `"kit"`: the whole drum kit after its bus.
- `"hit:<name>"`: one drum hit before the kit bus (`hit:kick`, `hit:snare`, ...).
- Sections: `opening`, or a loop's name (`chorus`), or `loop 4`.

### How settings combine

For a part in a section, later wins, field by field: `parts["*"]`, `parts["<part>"]`, `sections.<s>.parts["*"]`, `sections.<s>.parts["<part>"]`. A field replaces the one before it whole (an `eq` list replaces the earlier list). `sends` merge bus by bus.

### A part

| field | meaning | limits |
|---|---|---|
| `gain_db` | added to the part's level | -30 to +12 |
| `pan` | -1 left, 0 centre, 1 right; replaces the theme's pan | -1 to 1 |
| `width` | side scaled against mid: 0 mono, 1 as rendered, 2 twice as wide | 0 to 2 |
| `eq` | list of bands, applied in order | at most 6 |
| `comp` | compressor (below) | |
| `sends` | `{"<bus>": dB}`, post-fader send level; unset buses keep their default | -60 to 0 |
| `mute` | `true` takes the part out | |

`rgtr` is double-tracked hard left and right: `pan` shifts the pair, `width` spreads it. Hits take no `sends`: the kit's sends carry them.

Default reverb sends are today's: orchestral parts, pad and celesta -22 dB; synth -25.6; clean guitar and organ -26.8; kit -28.1; lead guitar -29.7; rhythm guitar -31.7; bass and synth bass -37.7. Other buses get nothing unless a part sends to them.

### EQ bands

```json
{"type": "peak", "hz": 2500, "db": -4, "q": 1.2}
```

| type | fields |
|---|---|
| `highpass`, `lowpass` | `hz`, optional `q` (0.707), `slope` 12 or 24 dB per octave |
| `peak` | `hz`, `db`, optional `q` (1.0) |
| `lowshelf`, `highshelf` | `hz`, `db`, optional `q` (0.707) |

Limits: `hz` 20 to 20000, `db` -12 to +12, `q` 0.3 to 8.

### Compressor

```json
{"threshold_db": -24, "ratio": 2.5, "attack_ms": 8, "release_ms": 120}
```

Threshold -60 to 0 dB, ratio 1 to 10, attack 0.1 to 200 ms, release 5 to 2000 ms. Stereo-linked, peak-sensing. Levels read in the final mix's dBFS (before the master's own change): a part's louder notes sit about 0 to 5 dB above its LUFS in `meters.md`. Make up the level with `gain_db`.

### Rides

Gain changes over a section, per part, in `sections.<s>.rides`:

```json
"rides": {"synth": [[1, 0], [16, 0], [17, -4], [24, -4], [25, 0], [33, 0]]}
```

Points are `[bar, dB]`. Bar 1 is the section's start; 17.5 is halfway through bar 17; a 32-bar loop ends at 33. Straight lines in dB between points, flat before the first and after the last. Added to `gain_db`.

A loop's ride must end where it starts (same dB at the first and last point), or the loop jumps at its seam: the checker refuses it. The opening may end anywhere.

### Buses

A `reverb` bus always exists (today's room). Add up to 3 more, 4 in all:

```json
"buses": {
 "reverb": {"room": 0.2, "damping": 0.0, "width": 0.5, "return_db": 0},
 "delay":  {"beats": 0.75, "feedback": 0.25, "hp_hz": 300, "lp_hz": 6000, "return_db": -6},
 "hall":   {"type": "reverb", "room": 0.7, "damping": 0.3, "width": 1.0, "return_db": -4}
}
```

| type | fields |
|---|---|
| `reverb` | `room`, `damping`, `width` (0 to 1), `return_db` (-30 to +6), optional `eq` |
| `delay` | `beats` (0.0625 to 4), `feedback` (0 to 0.9), `hp_hz`, `lp_hz` (filters on the repeats), `return_db`, optional `eq` |

`type` comes from the name if left out (`delay...` is a delay, anything else a reverb). Buses are theme-wide.

### Master

```json
"master": {"eq": [{"type": "highpass", "hz": 30}], "comp": {"threshold_db": -12, "ratio": 1.5, "attack_ms": 30, "release_ms": 200},
           "limiter": {"ceiling_db": -1, "release_ms": 80}, "target_lufs": -14}
```

- `target_lufs` (-20 to -10, theme-wide only): the loudest loop's loudness. Every section gets the same gain, so quiet sections stay as much quieter as you make them.
- `limiter.ceiling_db` -6 to -0.3; `release_ms` 10 to 1000. Without a limiter, peaks are held at 0.95 as today.
- `gain_db` (-12 to +12): per section, in `sections.<s>.master`, to move one section against the others. A section may also set its own `eq`, `comp` and `limiter`.

The loud loop sits near -14 LUFS with peaks near -1 dBFS, so a master compressor threshold around -12 to -16 dB touches only the loud sections.

## Order

Per part: EQ, compressor, gain and ride, pan, width, sends. Hits the same, then the kit bus (its punch treatment), then the `kit` chain. Buses on the summed sends. Master: EQ, compressor, section gain, the loudness rule, limiter.

Loops are seamless: every compressor, filter and bus runs over the loop twice and keeps the second pass.

## Example

```json
{
 "version": 1,
 "parts": {
  "lgtr": {"gain_db": -2, "eq": [{"type": "highpass", "hz": 150}, {"type": "peak", "hz": 2500, "db": -4, "q": 1.2}],
           "comp": {"threshold_db": -24, "ratio": 2.5, "attack_ms": 8, "release_ms": 120}},
  "rgtr": {"width": 1.4, "eq": [{"type": "peak", "hz": 2000, "db": 2.5, "q": 0.9}]}
 },
 "sections": {
  "chorus": {"parts": {"vc": {"eq": [{"type": "peak", "hz": 200, "db": -3, "q": 0.9}]}},
              "rides": {"synth": [[1, 0], [16, 0], [17, -3], [32, -3], [33, 0]]}}
 }
}
```

## Reading the meters

- A part that is "masked" over half its energy is mostly heard through its edges. `minus-<part>.mp3` tells you if the mix misses it.
- "masked most by" names the parts to cut where the masked part lives (its bands in "lives in"), rather than boosting it.
- "leads" near 100% with a high LUFS: the part owns its bands. If it sounds harsh, cut its strongest upper band a few dB before turning it down.
- Pan and width come from the stems: trust the numbers over what you hear in a mono clip.
