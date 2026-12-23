# Electronic kicks, snares and claps (an addition to SPEC-DRUMS.md)

Drum hits made to swap in for the kit's `kick`, `snare`, `snare2` and `clap`: kicks whose pitch falls all the way through the hit, snares with a solid pitched centre and a noise crack, and claps. Keep the row, change the name: `["kick", 3, 1, 0.95]` becomes `["kfall", 3, 1, 0.95]`. They play in any kit.

## Where to start
- **Drops with a kick on every beat:** `kfall` for `kick`.
- **Broken beats:** `snap` for `snare2` and `snare`. Lower its velocity when it replaces `snare2` (see Level).
- **A lower hit between the main ones:** `snaplow`.
- **Fast kick bursts and 16th rolls:** `kfallshort`. **Snare rolls:** `snapshort`.
- **Half-time drops and the first hit of a section:** `kfalllong`, `snaplong`, `snapclaplong`.
- **Landings:** `kboom` (with or instead of `impact`).

## Kicks
Pitch is in Hz at 0, 20, 40, 60, 100, 150 and 200 ms after the hit. "Gone by" is where it is 20 dB down.

| hit | what it is for | pitch at 0 / 20 / 40 / 60 / 100 / 150 / 200 ms | gone by | replaces |
|---|---|---|---|---|
| `kfall` | A dance drop kick. A clean low sine, falling all the way through its body, full level to 135 ms, then fading faster and faster. A short click (0.4 to 2.2 kHz) on top. | 255 / 167 / 121 / 95 / 69 / 56 / 51 | 240 ms | `kick` |
| `kfallknock` | `kfall` with a harder thock on the attack (a 165 Hz knock for 10 ms) and more click. More knock in a dense mix. | same as `kfall` | 240 ms | `kick` |
| `kfallshort` | `kfall` cut short: full to 90 ms. For 16th-note kick rolls and fast bursts. | same, to 100 ms | 140 ms | `kick` |
| `kfalllong` | `kfall` with a longer body (full to 180 ms) and a sub tail near 46 Hz. A longer boom for half-time and sparse drops. | same as `kfall` | 420 ms | `kick` |
| `kfalldrive` | `kfall` driven 9 dB into a soft clipper, low-passed at 900 Hz. The same fall with buzzing overtones that cut through distorted bass. | same as `kfall` | 240 ms | `kick` |
| `kfallhi` | A quicker, higher `kfall`. More punch, less sub. | 300 / 179 / 125 / 97 / 72 / 61 / 58 | 200 ms | `kick` |
| `kfalldeep` | A deeper, slower `kfall`. | 220 / 157 / 119 / 96 / 70 / 55 / 48 | 270 ms | `kick` |
| `khouse` | A tight house kick: a fast drop, then a steady 52 Hz body. A bright tick on top. | 170 / 99 / 65 / 52 / 52 / 52 / 52 | 200 ms | `kick` |
| `ktight` | The shortest. A dry, tight thump for busy patterns. | 150 / 73 / 55 / 55 / 55 / 55 / (gone) | 120 ms | `kick` |
| `kpunch` | A punchy techno kick: a very fast fall, a hard 190 Hz knock and click, lightly driven. | 320 / 101 / 61 / 60 / 60 / 60 / 60 | 170 ms | `kick` |
| `k808` | An 808-style kick: a short drop into a long 48 Hz sub tail. | 120 / 73 / 52 / 48 / 48 / 48 / 48 | 810 ms | `kick` |
| `kboom` | A long falling boom, lightly driven. For big landings and half-time hits. | 180 / 164 / 150 / 137 / 116 / 95 / 79, down to 36 Hz by 550 ms | 770 ms | `kick`, `impact` |
| `kboomdrive` | `kboom` driven hard: the long fall with a distorted growl in its overtones. | 200 / 178 / 159 / 142 / 115 / 91 / 73 | 630 ms | `kick`, `impact` |

The kit's `kick` (SPEC-DRUMS.md) drops to about 55 Hz within 60 ms and stays there: 88 Hz at 20 ms, 59 at 60, 56 at 100.

## Snares and claps
"Centre" is the pitched body. Times are where each part is 20 dB down.

| hit | what it is for | centre | body gone by | tail gone by | replaces |
|---|---|---|---|---|---|
| `snap` | A broken-beat snare. A solid centre, a noise crack and a low-mid thwack that drop 8 dB in 20 ms, then a bright noise tail held about 9 dB down to 110 ms and fading, and a small room close to the middle. | 300 Hz falling to 205 Hz over 45 ms | 100 ms | 330 ms | `snare2`, `snare` |
| `snapshort` | `snap` with the tail cut short. For rolls and busy broken beats. | as `snap` | 100 ms | 100 ms | `snare2`, `snare` |
| `snaplong` | `snap` with a long tail and room. The big, spacious crack for half-time drops and the first hit of a section. | as `snap` | 100 ms | 560 ms | `snare2`, `snare` |
| `snapdry` | `snap` with no room: centre, crack and a short noise tail. Dry and close. | as `snap` | 100 ms | 120 ms | `snare2`, `snare` |
| `snaphard` | `snap` hit harder: more crack, the centre and crack pushed 6 dB into a clipper. Cuts through a distorted wall. | as `snap` | 110 ms | 260 ms | `snare2`, `snare` |
| `snaplow` | A second broken-beat hit: a lower, shorter centre and a shorter tail. For the in-between hits. | 290 Hz falling to 155 Hz over 25 ms | 70 ms | 140 ms | `snare2`, `lowtok` |
| `snapnoise` | Mostly noise: a drum-machine noise snare with only a little centre. Bright and hissy. | a little 205 Hz | 100 ms | 320 ms | `snare` |
| `snaptight` | A very short, high electronic snap. | 320 Hz falling to 230 Hz over 20 ms | 55 ms | 55 ms | `snare`, `rim` |
| `snapclap` | `snap` with a three-burst clap over its first 20 ms: the clap and snare in one hit. | as `snap` | 100 ms | 290 ms | `snare` (or `snare` + `clap` on one beat) |
| `snapclaplong` | `snapclap` with the long tail and room. | as `snap` | 100 ms | 500 ms | `snare` |
| `eclap` | An electronic hand clap: four bursts about 9 ms apart, a 90 ms ring and a little room. No centre. | none | | 180 ms | `clap` |
| `eclapshort` | A short, dry clap: three bursts and a 35 ms ring. | none | | 80 ms | `clap` |

**Tail length is the variant axis:** `snapshort` (about 0.1 s), `snapdry` (0.12 s), `snap` (0.33 s), `snaplong` (0.56 s). The clap-snares go the same way: `snapclap`, `snapclaplong`.

## Level and velocity
- **Kicks** sit level with the kit's `kick` at the same velocity, **snares** with the kit's `snare`, **claps** with the kit's `clap` (equal loudness over the first half second at velocity 0.8). Long ones (`kfalllong`, `k808`, `kboom`, `snaplong`) put more of that loudness into their tails, so their attack is a little softer.
- **Swapping `snare2` for a snap:** `snare2` sits 5 dB under `snare`. Multiply the velocity by 0.85 (about 2.8 dB less), or use `"levels": {"snap": -3}`.
- Velocity changes the sound as well as the level: harder is brighter, with more click, crack and noise, and a touch higher in pitch. Level follows the kit's rule (0.5 is about 8 dB under 0.8).
- Each name cuts its own last tail when it plays again, as the kit's kick does, so fast repeats stay tight. Different names ring over each other: a `kick` and a `kfall` on the same beat both sound.
- Repeats vary: four takes per name, used in turn (other noise, pitch within 0.4 %).

## The mix file
A mix's settings follow the hit's name. After a swap, `hit:kick` settings (its EQ, saturation, transient, rides and sidechains) no longer touch `kfall`.
- **Sidechains:** change `"from": "hit:kick"` to the new name (`"from": "hit:kfall"`) to keep the pumping.
- **The theme's stem duck** (`duck` in the theme, `stem_duck` in the mix) counts only rows named `kick` for now. After a kick swap it ducks nothing, so duck with a mix sidechain from `hit:<new kick>` instead.
- **EQ:** don't carry the old kick's EQ over as it is. `kfall` has the fall built in; an EQ that fakes one would hollow it out. Start flat and add a little if needed.
- `snap`'s centre sits at 205 Hz: go easy on boosts near it.
