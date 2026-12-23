# Synth palette for electro-house and complextro

Surge XT factory patches picked for growl and reese basses, acid lines, screaming leads, supersaw chords, brass stabs and risers.
Name one in your piece's `patches` (SPEC-PATCHES.md). Each has an 8 s clip in `packs/audition/<id>.mp3`: dry, mono, the same loudness within a part, so compare by sound, not level. In the render each patch plays at its part's usual level.

`synbass` ids go on synbass. `synth` ids go on synth or synth2 (synth2 also takes pad ids from CATALOGUE.md).

**What the words mean** (all measured, one note held at velocity 100: C2 for basses, C4 otherwise): bright, mid or dark is the energy above 2 kHz; dense or noisy is a flat, noise-like spectrum (a thick unison stack, distortion or noise); inharmonic is little energy on the note's harmonics (FM, ring modulation, heavy distortion); some grit is between clean and noisy; wide is stereo side energy; detuned is energy smeared around each harmonic (a unison stack); pulses is a regular swell in level or brightness at that rate (an LFO); attack is onset to near full level; holds, fades or short is the level at the end of a 3 s hold.

**What the factory set lacks, and what fills it:** the factory set has no modern growl bass (a formant or vowel sweep on a heavy distorted bass) and no true wobble bass (a strong regular filter sweep in the bass register); its growl entries below are only its grittiest basses (harsh FM, ring modulation, noise), and `synbass-edm-filter-mod-mw` moves its filter a little. Our own patches (next section) fill both: two wobbles and two growls whose LFO follows the piece's tempo (`@rate` on the id), a reese and a chop lead. For a bass that changes its sound note by note, see "Bass family (switch per note)": eight bass articulations and three clean blips, no LFO. Supersaws, saw stacks, brass stabs, screaming leads and sweeps are well covered by the factory set. The renderer sends the synth no tempo: a factory patch's own tempo-synced movement may not follow the piece's tempo (only our timed patches do).

## Our own patches

Built for this palette from Surge parameters (engine/wfpatch4.py), for the sounds the factory set lacks. Same rules as the rest: name the id in `patches`.

**Rates.** A timed patch's LFO follows the piece's tempo. Add the rate to the id: `synbass-wf-wobble-a@1/8` (eighth notes). Rates: `1/4`, `1/8`, `1/8T` (eighth-note triplets), `1/16`. Without one, the patch's own rate (in the table). The LFO restarts on every note, so each note's wobble starts in the same place: short notes get the start of the sweep, held notes the whole pattern. A rate can differ per section.

| id | rate | sounds |
|---|---|---|
| `synbass-wf-wobble-a` | default 1/8, takes @rate | mid, dense or noisy and inharmonic (FM, ring or heavy distortion), mono, detuned (unison smear), pulses in level, in time, at 134 bpm: 1/4 2.2 Hz (8 dB); 1/8 4.5 Hz (8 dB); 1/8T 6.7 Hz (7 dB); 1/16 8.9 Hz (7 dB), the filter sweep moves the tone 69 to 532 Hz, fast attack, fades |
| `synbass-wf-wobble-b` | default 1/8, takes @rate | bright, dense or noisy, mono, detuned (unison smear), pulses in level, in time, at 134 bpm: 1/4 2.2 Hz (7 dB); 1/8 4.5 Hz (8 dB); 1/8T 6.7 Hz (8 dB); 1/16 8.9 Hz (8 dB), the filter sweep moves the tone 546 to 1639 Hz, fast attack, fades |
| `synbass-wf-growl-a` | default 1/4, takes @rate | mid, dense or noisy, mono, the vowel moves in time, at 134 bpm: 1/4 2.2 Hz; 1/8 4.5 Hz; 1/8T 6.7 Hz; 1/16 8.9 Hz, tone above the sub moves 434 to 872 Hz (1.0 octaves), clean sine sub underneath, fast attack, holds |
| `synbass-wf-growl-b` | none by default (each note's own sweep only); a rate adds an LFO, takes @rate | mid, clean, mono, the vowel moves in time, at 134 bpm: 1/4 2.2 Hz; 1/8 4.5 Hz; 1/8T 6.7 Hz; 1/16 8.9 Hz, tone above the sub moves 350 to 763 Hz (1.1 octaves), clean sine sub underneath, attack 30 ms, holds |
| `synbass-wf-reese` | none | dark, clean, mono, tone moves 104 to 327 Hz (1.6 octaves), fast attack, holds |
| `synth-wf-chop` | none | mid, clean, mono, detuned (unison smear), tone moves 369 to 957 Hz (1.4 octaves), a pitch and filter zap at each note's start, fast attack, holds |

## Bass family (switch per note)

Our own patches for a bass that talks: each note can pick its own sound. Name it as the note's ninth item, after `art`: `["synbass", "E1", 1, 1.25, 0.5, 0.95, "accent", "short", "grunt"]`. The short name (the articulation) or the full id both work. Notes without one play the section's patch (SPEC-PATCHES.md, "Per-note patches").

The basses are one instrument: the same body underneath every one (a sine at pitch, a saw an octave up and a square, low-passed at 360 Hz, gently driven, mono and steady), and a mouth on top (detuned saws, noise and grit through a vowel filter, with some stereo width from the part's chain). Switching changes the mouth's shape, not the instrument's size: every bass plays at the gain grunt gets on the same notes, so the weight stays put and an open mouth adds brightness on top. Where a bass bends its pitch, the body bends with it.

Every move starts with its note: envelopes that run once, and random steps restarted by each note (so long notes keep changing and no two notes are quite alike). Nothing sweeps at a fixed rate. Use grunt as the plain note, snarl and honk for open and nasal vowels, scoop, bend and the drops for pitch gestures, tear for scratchy fills, buzz for long notes, rubber for a softer groove at the same weight. wah-fx is the loud laser wah: an effect, not an everyday switch. With the kick duck on, rubber, bend and buzz get its gentle envelope.

The high answers are for `synth` (or `synth2`): tiny clean answers to a big low sound, kept clean (no drive). The plain beep, blip and squeak, plus variants with a little more edge.

| name | id | sounds |
|---|---|---|
| `grunt` | `synbass-wf-grunt` | the engine, mouth nearly closed: a compact, grinding pulse that is rough from its first cycle and keeps its weight through the note, tone above 150 Hz 493 Hz at the start, 533 Hz at 170 ms, 394 Hz by 0.5 s, holds, the shared body underneath, no regular pulse |
| `grunt-ghost` | `synbass-wf-grunt-ghost` | the light short grunt (wup) for ghost notes and very short pulses, tone above 150 Hz 347 Hz at the start, 547 Hz at 515 ms, 502 Hz by 0.5 s, holds, the shared body underneath, no regular pulse |
| `snarl` | `synbass-wf-snarl` | mouth wide open: an immediate nasal, rough opening that is a snarl even on short notes; held notes keep catching and grinding, tone above 150 Hz 686 Hz at the start, 1167 Hz at 405 ms, 454 Hz by 0.5 s, holds, the shared body underneath, no regular pulse |
| `scoop` | `synbass-wf-scoop` | the whole instrument glides up a fourth into the note, the vowel opening after it lands, a driven catch, tone above 150 Hz 403 Hz at the start, 561 Hz at 235 ms, 415 Hz by 0.5 s, lands in 65 ms, holds, the shared body underneath, bending with it, no regular pulse |
| `buzz` | `synbass-wf-buzz` | long grinding sustain: beating saws and ring modulation, grit stepping irregularly, gated finish, tone above 150 Hz 504 Hz at the start, 629 Hz at 0 ms, 455 Hz by 0.5 s, holds, the shared body underneath, no regular pulse |
| `honk` | `synbass-wf-honk` | nasal nyak: closed and dirty to open and brassy and back, a different start on every note, tone above 150 Hz 376 Hz at the start, 716 Hz at 75 ms, 380 Hz by 0.5 s, holds, the shared body underneath, no regular pulse |
| `rubber` | `synbass-wf-rubber` | round and hollow with the same weight: a soft saturated upper-bass layer, a slight lean into each note, tone above 150 Hz 246 Hz at the start, 307 Hz at 5 ms, 235 Hz by 0.5 s, holds, the shared body underneath, bending with it, no regular pulse |
| `bend` | `synbass-wf-bend` | explosive rubber bend: a quick jump up and a hesitating, rough fall back into the rubber note, tone above 150 Hz 280 Hz at the start, 653 Hz at 55 ms, 238 Hz by 0.5 s, holds, the shared body underneath, bending with it, no regular pulse |
| `drop` | `synbass-wf-drop` | falls an octave in 280 ms after the note ends, tone above 150 Hz 408 Hz at the start, 457 Hz at 0 ms, 335 Hz by 0.5 s, holds, the shared body underneath, bending with it, no regular pulse |
| `drop-short` | `synbass-wf-drop-short` | falls a fourth in 150 ms after the note ends, tone above 150 Hz 418 Hz at the start, 459 Hz at 0 ms, 345 Hz by 0.5 s, holds, the shared body underneath, bending with it, no regular pulse |
| `drop-deep` | `synbass-wf-drop-deep` | falls two octaves in 450 ms after the note ends, tone above 150 Hz 417 Hz at the start, 458 Hz at 0 ms, 332 Hz by 0.5 s, holds, the shared body underneath, bending with it, no regular pulse |
| `drop-hold` | `synbass-wf-drop-hold` | holds 120 ms, then falls an octave while it sounds, tone above 150 Hz 415 Hz at the start, 460 Hz at 0 ms, 347 Hz by 0.5 s, holds, the shared body underneath, bending with it, no regular pulse |
| `wah` | `synbass-wf-wah` | ka-wah: a soft consonant, a broad vowel sweep and close, the low mids kept, tone above 150 Hz 380 Hz at the start, 607 Hz at 80 ms, 279 Hz by 0.5 s, holds, the shared body underneath, no regular pulse |
| `wah-short` | `synbass-wf-wah-short` | a short, shallow wah, tone above 150 Hz 375 Hz at the start, 421 Hz at 0 ms, 275 Hz by 0.5 s, holds, the shared body underneath, no regular pulse |
| `wah-fx` | `synbass-wf-wah-fx` | the loud laser wah, for effect, tone above 150 Hz 460 Hz at the start, 1481 Hz at 65 ms, 329 Hz by 0.5 s, holds, the shared body underneath, no regular pulse |
| `tear` | `synbass-wf-tear` | scratchy, tearing: the rough bass runs on while its noisy top catches and scratches, tone above 150 Hz 346 Hz at the start, 634 Hz at 340 ms, 472 Hz by 0.5 s, holds, the shared body underneath, no regular pulse |
| `beep` | `synth-wf-beep` | pure sine beep, clean on and off, fast attack, holds, no regular pulse |
| `beep-ring` | `synth-wf-beep-ring` | pure sine beep with a short ringing release, fast attack, holds, no regular pulse |
| `beep-ring-short` | `synth-wf-beep-ring-short` | beep-ring for dense mixes: softer attack, 100 ms ring, fast attack, holds, no regular pulse |
| `beep-pulse` | `synth-wf-beep-pulse` | beep with a quiet pulse edge, fast attack, holds, no regular pulse |
| `blip` | `synth-wf-blip` | tiny digital blip, drops an octave into the note in 25 ms, fast attack, short, no regular pulse |
| `blip-hard` | `synth-wf-blip-hard` | hard, brittle blip: a hollow click, little pitch travel, very short, fast attack, short, no regular pulse |
| `squeak` | `synth-wf-squeak` | squeak: rises 5 semitones into the note in 60 ms, fast attack, fades, no regular pulse |
| `squeak-reed` | `synth-wf-squeak-reed` | pinched squeak: quick bend, slight overshoot, abrupt cut, faint reedy edge, fast attack, holds, no regular pulse |
| `arcade` | `synth-wf-arcade` | bright arcade answer: sine, narrow pulse and a tiny whistle, a small flick up, fast attack, fades, no regular pulse |

## growl bass

| id | part | sounds |
|---|---|---|
| `synbass-edm-fm-bass-2-mw` | synbass | bright, inharmonic (FM, ring or heavy distortion), mono, fast attack, holds |
| `synbass-edm-ring-mayhem` | synbass | mid, dense or noisy, mono, detuned (unison smear), pulses in level at 1.3 Hz (3 dB), fast attack, fades (clip 3.7 dB quieter than the rest: its peaks) |
| `synbass-edm-static-1` | synbass | mid, inharmonic (FM, ring or heavy distortion), mono, fast attack, fades |

## reese bass

| id | part | sounds |
|---|---|---|
| `synbass-edm-crush-bass-mw` | synbass | mid, inharmonic (FM, ring or heavy distortion), mono, detuned (unison smear), fast attack, fades |
| `synbass-edm-width-mw` | synbass | mid, some grit, a little width, attack 45 ms, fades |

## distorted bass

| id | part | sounds |
|---|---|---|
| `synbass-edm-saw-lo-fi` | synbass | mid, clean, mono, fast attack, holds (clip 0.2 dB quieter than the rest: its peaks) |

## wobble bass

| id | part | sounds |
|---|---|---|
| `synbass-edm-filter-mod-mw` | synbass | dark, clean, mono, fast attack, fades |

## acid bass

| id | part | sounds |
|---|---|---|
| `synbass-edm-squelch` | synbass | dark, clean, wide, attack 110 ms, fades |
| `synbass-edm-tight-bassline` | synbass | dark, inharmonic (FM, ring or heavy distortion), wide, fast attack, fades (clip 6.0 dB quieter than the rest: its peaks) |

## scream lead

| id | part | sounds |
|---|---|---|
| `synth-edm-scream-lead-mw` | synth | bright, clean, mono, detuned (unison smear), fast attack, holds |
| `synth-edm-screamer` | synth | bright, dense or noisy, mono, fast attack, holds |
| `synth-edm-harsher` | synth | bright, dense or noisy, a little width, detuned (unison smear), fast attack, holds |
| `synth-edm-distortionworks` | synth | bright, dense or noisy and inharmonic (FM, ring or heavy distortion), wide, detuned (unison smear), attack 180 ms, fades |

## glitch lead

| id | part | sounds |
|---|---|---|
| `synth-edm-bitten` | synth | bright, dense or noisy and inharmonic (FM, ring or heavy distortion), wide, detuned (unison smear), pulses in level at 4.0 Hz (5 dB), fast attack, fades |
| `synth-edm-mosquito` | synth | bright, dense or noisy, mono, detuned (unison smear), fast attack, holds |

## wobble synth

| id | part | sounds |
|---|---|---|
| `synth-edm-unsettler` | synth | dark, clean, mono, pulses in level at 2.8 Hz (16 dB), attack 165 ms, fades |

## supersaw

| id | part | sounds |
|---|---|---|
| `synth-edm-anthemish-1-mw` | synth | mid, some grit, wide, detuned (unison smear), pulses in level at 4.2 Hz (6 dB), fast attack, fades (clip 2.6 dB quieter than the rest: its peaks) |
| `synth-edm-anthemish-1` | synth | dark, clean, a little width, detuned (unison smear), pulses in level at 4.3 Hz (14 dB), attack 245 ms, fades |
| `synth-edm-mega-mega` | synth | bright, dense or noisy, wide, detuned (unison smear), pulses in level at 2.0 Hz (7 dB), attack 465 ms, holds |
| `synth-edm-hugeness` | synth | mid, some grit, wide, fast attack, holds |

## saw stack

| id | part | sounds |
|---|---|---|
| `synth-edm-zizzly-saw` | synth | bright, dense or noisy, mono, detuned (unison smear), pulses in level at 6.7 Hz (8 dB), fast attack, holds |
| `synth-edm-super-jupiter-mw` | synth | bright, dense or noisy, wide, detuned (unison smear), attack 95 ms, holds |

## brass stab

| id | part | sounds |
|---|---|---|
| `synth-edm-jx-10-double-brass` | synth | bright, dense or noisy, wide, detuned (unison smear), fast attack, fades |
| `synth-edm-toto-brass-mw` | synth | bright, dense or noisy, wide, detuned (unison smear), fast attack, holds |

## chord stab

| id | part | sounds |
|---|---|---|
| `synth-edm-tek-stab` | synth | bright, dense or noisy and inharmonic (FM, ring or heavy distortion), mono, fast attack, short |

## riser

| id | part | sounds |
|---|---|---|
| `synth-edm-filter-sweep` | synth | bright, dense or noisy, wide, tone moves 420 to 1045 Hz over a 6 s hold, fast attack, fades |
| `synth-edm-space-adventure-1` | synth | mid, inharmonic (FM, ring or heavy distortion), wide, detuned (unison smear), tone moves 351 to 602 Hz over a 6 s hold, attack 280 ms, fades |

## sweep

| id | part | sounds |
|---|---|---|
| `synth-edm-sizzling-sweep` | synth | bright, dense or noisy, mono, detuned (unison smear), tone moves 4714 to 655 Hz over a 6 s hold, attack 1915 ms, fades |
