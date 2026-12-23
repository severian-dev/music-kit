# Credits and licences

## Lines to copy when you publish music made with the kit
Use the line for each library your song plays. The default orchestra is Sonatina and the default rock kit is MuldjordKit, so most songs need the first two.

- **Orchestra (strings, winds, brass, choir, mallets, harp):** Sonatina Symphonic Orchestra, created by Mattias Westlund, continued at github.com/peastman/sso; CC Sampling Plus 1.0, https://creativecommons.org/licenses/sampling+/1.0/
- **Drums, kits `standard`, `room` and `power`:** MuldjordKit by Lars Muldjord (DrumGizmo), SFZ port by kinwie; CC BY 4.0, https://creativecommons.org/licenses/by/4.0/
- **Drums, only if you switch to DRSKit:** DRSKit by the DrumGizmo team (Lars Muldjord, Bent Bisballe Nyeng) and Jes Eiler of DRSDrums, SFZ port by kinwie; CC BY 4.0, https://creativecommons.org/licenses/by/4.0/

CC Sampling Plus lets you use the sounds in music, commercial music included. It doesn't let you use them in advertising for anything other than the music itself.

Nothing else asks for a credit.

## The sound libraries
Each one is passed on with its own licence file, in its folder under `packs/`.

| library | source | licence |
|---|---|---|
| Sonatina Symphonic Orchestra 4.0 | https://github.com/peastman/sso | CC Sampling Plus 1.0 |
| VSCO 2 Community Edition (Versilian Studios) | https://github.com/sgossner/VSCO-2-CE | CC0 1.0 |
| Big Rusty Drums 1.100 (Karoryfer Samples) | https://github.com/sfzinstruments/karoryfer.big-rusty-drums | CC0 1.0 |
| Virtuosity Drums 0.925 (Versilian Studios, Karoryfer Samples) | https://github.com/sfzinstruments/virtuosity_drums | CC0 1.0 |
| Black and Blue Basses 1.002 (Karoryfer Samples) | https://github.com/sfzinstruments/karoryfer.black-and-blue-basses | CC0 1.0 |
| MuldjordKit 1.0 (DrumGizmo), SFZ port by kinwie | https://github.com/sfzinstruments/DrumGizmo.MuldjordKit | CC BY 4.0 |
| DRSKit 1.0 (DrumGizmo), SFZ port by kinwie | https://github.com/sfzinstruments/DrumGizmo.DRSKit | CC BY 4.0 |
| AVL Drumkits, Red Zeppelin (Glen MacArthur) | http://www.bandshed.net/avldrumkits/ | CC BY-SA; music made with it is exempt |
| FreePats Electric Guitar FSBS, direct (2022-09-11) | https://github.com/freepats/electric-guitar-FSBS-direct | CC0 1.0 |
| FreePats Spanish Classical Guitar (2019-06-18) | https://freepats.zenvoid.org | CC0 1.0 |
| FreePats FSS Steel-String Guitar (Gary Campion, 2020-05-21) | https://freepats.zenvoid.org | GPL 3 or later, with an exception for music made with it |
| Guitarix cabinet impulse responses | https://github.com/brummer10/guitarix | GPL 2 or later; the source files are in the folder |

`packs/core/voices/` is built from:
- 272 Merry Orks 1.001 (Karoryfer Samples), https://github.com/sfzinstruments/karoryfer.272-merry-orks: CC0 1.0
- Male grunt and yelling sounds (HaelDB), https://opengameart.org/content/male-gruntyelling-sounds: CC0 1.0
- Monster Sound Effects Pack (Ogrebane), https://opengameart.org/content/monster-sound-effects-pack: CC0 1.0

`packs/core/gaps5/` is built from:
- University of Iowa Electronic Music Studios, Musical Instrument Samples: Guitar, https://theremin.music.uiowa.edu/MISguitar.html. The page says the recordings "may be downloaded and used for any projects, without restrictions".
- FreePats World Percussion (2020-09-05), https://freepats.zenvoid.org: CC0 1.0
- Gogodze Phu Vol I 1.001 (Karoryfer Samples), https://github.com/sfzinstruments/karoryfer.gogodze-phu-vol-i: CC0 1.0
- Versilian Community Sample Library, https://github.com/sgossner/VCSL: CC0 1.0
- Big Rusty Drums and VSCO 2 Community Edition, as above
- `solo/` plays Sonatina's solo violin and cello, so Sonatina's credit line covers it

## Programs
| program | source | licence |
|---|---|---|
| Surge XT 1.3.4, with its factory patches | https://github.com/surge-synthesizer/releases-xt/releases/tag/1.3.4 (the source is there too) | GPL 3; its output is yours |
| sfizz 1.2.3 (`packs/tools/bin/sfizz_render`) | https://github.com/sfztools/sfizz, built with `setup/sfizz-1.2.3.patch` | BSD 2-Clause (`licences/sfizz.txt`) |
| Guitarix, FluidSynth, lv2file, FFmpeg | your Linux packages | their own |
| MuseScore General soundfont | your Linux packages | MIT |

`packs/tools/bin/gxhost` is the kit's own, built from `engine/gxhost.c`.
