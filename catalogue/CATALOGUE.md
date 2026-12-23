# Instrument catalogue

Data: `catalogue.json` (one entry per playable choice: range, velocity layers, engine, licence, credit, measurements). Clips: `packs/audition/<id>.mp3`, 8 s, dry, level-matched within each part, so compare by sound, not loudness.

- **Melodic clip:** beats 0-5: a scale over the part's written range in eighths (A natural minor, vel 0.7); beats 5.5-13: one note (or root, fifth, octave on chord parts) held three times for 2.25 beats at vel 0.3, 0.6, 0.95; beats 13.5-19: sixteenths up and down an octave (vel 0.85).
- **Kit hit:** a velocity ladder: 8 hits a second apart at vel 0.25 to 1.0 (cymbals and other ringing hits: 5 hits 1.6 s apart, 0.3 to 1.0), played as the renderer maps velocity for that kit.
- **Whole kit:** 4 bars of groove (rock: crash, hats, ride in bar 2, an open hat, ghost snare, a tom fill in sixteenths, a crash on bar 5; orchestra: concert bass drum and low toms, snare rolls, triangle).
- **Cabinet:** beats 0-9.5: lead phrase on lgtr's chain; beats 10-19.5: rhythm riff (palm-muted E chugs, power chords) on rgtr's chain, double-tracked; both halves set to the same RMS.
- **Words** come from measurement: bright, mid or dark is the clip's share of energy above 3 kHz, in thirds within its kind; attack is onset to -3 dB of the peak on the first held note (fast under 30 ms, slow from 120 ms); holds, fades or short is the held note's level at its end against its peak (over -6 dB, -6 to -20, under -20).
- **Defaults** are marked **(default)**. The main set: MuldjordKit with punch, Guitarix 2x12 cabinet on lgtr and 4x12 on rgtr, Surge 'Banter' on synth, VSCO trumpet over SSO, VSCO spiccato with SSO on the first violins' runs.

## Orchestra

### vln1: first violins (written G3 to E7)

| id | what | sounds |
|---|---|---|
| `vln1-legato` **(default)** | SSO 1st Violins (+ Violin Solo 1 on long notes, -8 dB), legato | bright, slow attack (385 ms), holds; fast notes: attack 40 ms, 295 ms to -20 dB (SSO legato) |
| `vln1-pizz` **(default)** | SSO 1st Violins (+ Violin Solo 1 on long notes, -8 dB), pizz | bright, fast attack, short |
| `vln1-short` **(default)** | SSO 1st Violins (+ Violin Solo 1 on long notes, -8 dB), short | bright, medium attack (70 ms), short |
| `vln1-trem` **(default)** | SSO 1st Violins (+ Violin Solo 1 on long notes, -8 dB), trem | bright, slow attack (295 ms), holds |
| `vln1-runs-layer` **(default)** | First violins' fast legato notes: VSCO 2 CE violin section spiccato layered with SSO 1st Violins | fast notes: attack 50 ms, 325 ms to -20 dB; held notes are SSO 1st Violins (slow attack (385 ms), holds) |
| `vln1-runs-vsco` | First violins' fast legato notes: VSCO 2 CE violin section spiccato alone | fast notes: attack 115 ms, 340 ms to -20 dB; held notes are SSO 1st Violins (slow attack (385 ms), holds) |

### vln2: second violins (written G3 to C7)

| id | what | sounds |
|---|---|---|
| `vln2-legato` **(default)** | SSO 2nd Violins, legato | bright, slow attack (280 ms), holds |
| `vln2-pizz` **(default)** | SSO 2nd Violins, pizz | mid, fast attack, short |
| `vln2-short` **(default)** | SSO 2nd Violins, short | bright, medium attack (65 ms), short |
| `vln2-trem` **(default)** | SSO 2nd Violins, trem | mid, medium attack (95 ms), holds |

### vla: violas (written C3 to E6)

| id | what | sounds |
|---|---|---|
| `vla-legato` **(default)** | SSO Violas, legato | bright, slow attack (400 ms), holds |
| `vla-pizz` **(default)** | SSO Violas, pizz | mid, fast attack, short |
| `vla-short` **(default)** | SSO Violas, short | bright, medium attack (55 ms), short |
| `vla-trem` **(default)** | SSO Violas, trem | bright, slow attack (275 ms), holds |

### vc: cellos (written C2 to A5)

| id | what | sounds |
|---|---|---|
| `vc-legato` **(default)** | SSO Celli (+ Cello Solo on long notes, -5 dB), legato | mid, slow attack (210 ms), holds |
| `vc-pizz` **(default)** | SSO Celli (+ Cello Solo on long notes, -5 dB), pizz | dark, medium attack (50 ms), short |
| `vc-short` **(default)** | SSO Celli (+ Cello Solo on long notes, -5 dB), short | mid, medium attack (60 ms), short |
| `vc-trem` **(default)** | SSO Celli (+ Cello Solo on long notes, -5 dB), trem | mid, slow attack (140 ms), holds |

### cb: double basses (written E1 to G3)

| id | what | sounds |
|---|---|---|
| `cb-legato` **(default)** | SSO Basses, legato | dark, slow attack (250 ms), holds |
| `cb-pizz` **(default)** | SSO Basses, pizz | dark, fast attack, short |
| `cb-short` **(default)** | SSO Basses, short | dark, fast attack, short |
| `cb-trem` **(default)** | SSO Basses, trem | dark, slow attack (230 ms), holds |

### fl: flute (written C4 to C7)

| id | what | sounds |
|---|---|---|
| `fl-legato` **(default)** | SSO Flute Solo 1, legato | mid, slow attack (225 ms), fades |
| `fl-short` **(default)** | SSO Flute Solo 1, short | mid, fast attack, short |

### ob: oboe (written Bb3 to A6)

| id | what | sounds |
|---|---|---|
| `ob-legato` **(default)** | SSO Oboe Solo, legato | mid, slow attack (145 ms), holds |
| `ob-short` **(default)** | SSO Oboe Solo, short | mid, medium attack (35 ms), short |

### cl: clarinet (written D3 to Bb6)

| id | what | sounds |
|---|---|---|
| `cl-legato` **(default)** | SSO Clarinet Solo, legato | mid, medium attack (65 ms), holds |
| `cl-short` **(default)** | SSO Clarinet Solo, short | mid, fast attack, short |

### bsn: bassoon (written Bb1 to E5)

| id | what | sounds |
|---|---|---|
| `bsn-legato` **(default)** | SSO Bassoon Solo, legato | dark, slow attack (205 ms), holds |
| `bsn-short` **(default)** | SSO Bassoon Solo, short | dark, medium attack (40 ms), short |

### hn: horns (written B1 to F5)

| id | what | sounds |
|---|---|---|
| `hn-legato` **(default)** | SSO Horns, legato | dark, slow attack (310 ms), holds |
| `hn-short` **(default)** | SSO Horns, short | dark, slow attack (135 ms), short |

### tpt: trumpets (written F#3 to C6)

| id | what | sounds |
|---|---|---|
| `tpt-legato` | SSO Trumpets, legato | mid, slow attack (355 ms), holds |
| `tpt-short` | SSO Trumpets, short | bright, fast attack, short |
| `tpt-vsco-over-legato` **(default)** | VSCO 2 trumpet over SSO Trumpets, legato | mid, slow attack (350 ms), holds |
| `tpt-vsco-over-short` **(default)** | VSCO 2 trumpet over SSO Trumpets, short | bright, fast attack, short |
| `tpt-vsco-under-legato` | VSCO 2 trumpet under SSO Trumpets, legato | mid, slow attack (355 ms), holds |
| `tpt-vsco-under-short` | VSCO 2 trumpet under SSO Trumpets, short | bright, fast attack, short |

### tbn: trombones (written E2 to F5)

| id | what | sounds |
|---|---|---|
| `tbn-legato` **(default)** | SSO Trombones, legato | mid, slow attack (300 ms), holds |
| `tbn-short` **(default)** | SSO Trombones, short | mid, slow attack (140 ms), short |

### tuba: tuba (written D1 to F4)

| id | what | sounds |
|---|---|---|
| `tuba-legato` **(default)** | SSO Tuba, legato | dark, slow attack (295 ms), holds |
| `tuba-short` **(default)** | SSO Tuba, short | dark, medium attack (45 ms), short |

### timp: timpani (written D2 to A3)

| id | what | sounds |
|---|---|---|
| `timp-legato` **(default)** | SSO Timpani, legato | mid, medium attack (30 ms), short |

### glock: glockenspiel (written G5 to C8)

| id | what | sounds |
|---|---|---|
| `glock-legato` **(default)** | SSO Glockenspiel, legato | bright, fast attack, short |

### celesta: celesta (written C4 to C8)

| id | what | sounds |
|---|---|---|
| `celesta-legato` **(default)** | SSO Celeste, legato | mid, fast attack, fades |

### harp: harp (written C1 to C7)

| id | what | sounds |
|---|---|---|
| `harp-legato` **(default)** | SSO Concert Harp, legato | dark, medium attack (45 ms), fades |

### piano: piano (written A0 to C8)

| id | what | sounds |
|---|---|---|
| `piano-legato` **(default)** | SSO Grand Piano, legato | mid, fast attack, short |

### organ: organ (written C2 to C7)

| id | what | sounds |
|---|---|---|
| `organ-legato` **(default)** | FluidSynth GM 18 (fallback), legato | bright, fast attack, holds |

## Band

### agtr: acoustic guitar (written E2 to C6)

| id | what | sounds |
|---|---|---|
| `agtr-legato` **(default)** | FreePats steel-string, legato | bright, fast attack, fades |

### bass: bass guitar (written E1 to G3)

| id | what | sounds |
|---|---|---|
| `bass-legato` **(default)** | Black and Blue (dark black: pluck, staccato), legato | dark, slow attack (435 ms), holds |
| `bass-palm` **(default)** | Black and Blue (dark black: pluck, staccato), palm | dark, fast attack, short |
| `bass-short` **(default)** | Black and Blue (dark black: pluck, staccato), short | dark, fast attack, short |

### lgtr: lead guitar (written E2 to E6)

| id | what | sounds |
|---|---|---|
| `lgtr-legato` **(default)** | FSBS DI > TS9 > JCM800 pre > cab, legato | mid, fast attack, holds |
| `lgtr-palm` **(default)** | FSBS DI > TS9 > JCM800 pre > cab, palm | mid, fast attack, short |

### rgtr: rhythm guitar (written E2 to E5)

| id | what | sounds |
|---|---|---|
| `rgtr-legato` **(default)** | FSBS DI x2 > TS9 > Metal Amp > cab, legato | mid, medium attack (45 ms), holds |
| `rgtr-palm` **(default)** | FSBS DI x2 > TS9 > Metal Amp > cab, palm | mid, medium attack (40 ms), short |

### cgtr: clean guitar (written E2 to E6)

| id | what | sounds |
|---|---|---|
| `cgtr-legato` **(default)** | FSBS DI > Studio Pre > cab, legato | mid, fast attack, fades |
| `cgtr-palm` **(default)** | FSBS DI > Studio Pre > cab, palm | dark, fast attack, short |

### cab: guitar cabinets (lgtr and rgtr)

| id | what | sounds |
|---|---|---|
| `cab-gx-4x12` **(default: rgtr)** | Guitarix cabinet impulse '4x12' (4x12 closed back) | bright |
| `cab-gx-2x12` **(default: lgtr)** | Guitarix cabinet impulse '2x12' (2x12) | dark |
| `cab-gx-1x12` | Guitarix cabinet impulse '1x12' (1x12 combo) | bright |
| `cab-gx-4x10` | Guitarix cabinet impulse '4x10' (4x10) | dark |
| `cab-gx-2x10` | Guitarix cabinet impulse '2x10' (2x10) | mid |
| `cab-gx-highgain` | Guitarix cabinet impulse 'HighGain' (high-gain 4x12) | mid |
| `cab-gx-twin` | Guitarix cabinet impulse 'Twin' (Fender Twin 2x12) | dark |
| `cab-gx-bassman` | Guitarix cabinet impulse 'Bassman' (Fender Bassman 4x10) | mid |
| `cab-gx-marshall` | Guitarix cabinet impulse 'Marshall' (Marshall 4x12) | mid |
| `cab-gx-ac30` | Guitarix cabinet impulse 'AC30' (Vox AC30 2x12) | dark |
| `cab-gx-princeton` | Guitarix cabinet impulse 'Princeton' (Fender Princeton 1x10) | bright |
| `cab-gx-a2` | Guitarix cabinet impulse 'A2' (Guitarix 'A2') | dark |
| `cab-gx-1x15` | Guitarix cabinet impulse '1x15' (1x15) | dark |
| `cab-gx-mesa` | Guitarix cabinet impulse 'mesa' (Mesa Boogie 4x12) | mid |
| `cab-gx-briliant` | Guitarix cabinet impulse 'briliant' (Guitarix 'briliant') | bright |
| `cab-gx-vitalize` | Guitarix cabinet impulse 'vitalize' (Guitarix 'vitalize') | bright |
| `cab-gx-charisma` | Guitarix cabinet impulse 'charisma' (Guitarix 'charisma') | mid |
| `cab-gx-1x8` | Guitarix cabinet impulse '1x8' (1x8 small speaker) | bright |
| `cab-eq` | EQ cabinet (packs4.CABS: 2x12 curve on the lead, 4x12 on the rhythm) | mid |

## Synths (Surge XT)

### pad: synth pad (written C2 to C7)

| id | what | sounds |
|---|---|---|
| `pad-legato` **(default)** | Surge XT Sunday (saw pad, chorus), legato; shortlist rank 36 as pad | bright, slow attack (725 ms), holds |
| `pad-surge-still` | Surge XT 'Still' (pad); shortlist rank 1 as pad | dark, fast attack, holds |
| `pad-surge-chowning` | Surge XT 'Chowning' (pad); shortlist rank 2 as pad | mid, fast attack, holds |
| `pad-surge-yeti-funeral` | Surge XT 'Yeti Funeral' (pad); shortlist rank 3 as pad | mid, slow attack (675 ms), holds |
| `pad-surge-retro-choir` | Surge XT 'Retro Choir' (pad); shortlist rank 4 as pad | mid, slow attack (600 ms), holds |
| `pad-surge-ooh` | Surge XT 'Ooh' (pad); shortlist rank 5 as pad | dark, slow attack (645 ms), holds |
| `pad-surge-harmonic-sweep` | Surge XT 'Harmonic Sweep' (pad); shortlist rank 6 as pad | dark, fast attack, fades |
| `pad-surge-pad-2-mw` | Surge XT 'Pad 2 MW' (pad); shortlist rank 7 as pad | bright, slow attack (660 ms), holds |
| `pad-surge-sparkly` | Surge XT 'Sparkly' (pad); shortlist rank 8 as pad | dark, slow attack (675 ms), holds |
| `pad-surge-smooth-dist` | Surge XT 'Smooth Dist' (pad); shortlist rank 9 as pad | dark, slow attack (675 ms), holds |
| `pad-surge-semihaunt` | Surge XT 'Semihaunt' (pad); shortlist rank 10 as pad | dark, slow attack (545 ms), holds |
| `pad-surge-subtle-comb-strings` | Surge XT 'Subtle Comb Strings' (pad); shortlist rank 11 as pad | mid, slow attack (655 ms), holds |
| `pad-surge-sawteeth` | Surge XT 'Sawteeth' (pad); shortlist rank 12 as pad | mid, fast attack, fades |
| `pad-surge-bell-pad` | Surge XT 'Bell Pad' (pad); shortlist rank 13 as pad | dark, slow attack (735 ms), holds |
| `pad-surge-mw-pulsating` | Surge XT 'MW Pulsating' (pad); shortlist rank 14 as pad | mid, slow attack (715 ms), holds |
| `pad-surge-worried` | Surge XT 'Worried' (pad); shortlist rank 15 as pad | mid, slow attack (670 ms), holds |
| `pad-surge-pad-7` | Surge XT 'Pad 7' (pad); shortlist rank 16 as pad | mid, slow attack (750 ms), holds |
| `pad-surge-hmm` | Surge XT 'Hmm...' (pad); shortlist rank 17 as pad | bright, slow attack (340 ms), holds |
| `pad-surge-stretch` | Surge XT 'Stretch' (pad); shortlist rank 18 as pad | dark, slow attack (565 ms), fades |
| `pad-surge-communication` | Surge XT 'Communication' (pad); shortlist rank 19 as pad | mid, slow attack (455 ms), holds |
| `pad-surge-pad-5` | Surge XT 'Pad 5' (pad); shortlist rank 20 as pad | dark, fast attack, holds |

### synth: synth lead (written C2 to C7)

| id | what | sounds |
|---|---|---|
| `synth-legato` | Surge XT Fast Poly (unison saw), legato | bright, fast attack, fades |
| `synth-surge-sine-sequencer-1` | Surge XT 'Sine Sequencer 1' (arp); shortlist rank 1 as arp | mid, fast attack, fades |
| `synth-surge-gate-chord` | Surge XT 'Gate Chord' (arp); shortlist rank 2 as arp | dark, fast attack, fades |
| `synth-surge-gliss-lead` | Surge XT 'Gliss Lead' (lead); shortlist rank 1 as lead | bright, fast attack, holds |
| `synth-surge-eight` | Surge XT 'Eight' (lead); shortlist rank 2 as lead | mid, fast attack, holds |
| `synth-surge-banter` **(default)** | Surge XT 'Banter' (lead); current default; shortlist rank 3 as lead | bright, fast attack, holds |
| `synth-surge-resofest-2` | Surge XT 'Resofest 2' (lead); shortlist rank 4 as lead | bright, fast attack, holds |
| `synth-surge-bad-childhood` | Surge XT 'Bad Childhood' (lead); shortlist rank 5 as lead | bright, fast attack, holds |
| `synth-surge-resofest-3` | Surge XT 'Resofest 3' (lead); shortlist rank 6 as lead | bright, fast attack, holds |
| `synth-surge-photon` | Surge XT 'Photon' (lead); judged in p5; shortlist rank 7 as lead | bright, medium attack (70 ms), holds |
| `synth-surge-wombat` | Surge XT 'Wombat' (lead); shortlist rank 8 as lead | bright, fast attack, holds |
| `synth-surge-fundament` | Surge XT 'Fundament' (lead); shortlist rank 9 as lead | bright, fast attack, holds |
| `synth-surge-computer` | Surge XT 'µcomputer' (lead); shortlist rank 10 as lead | mid, fast attack, holds |
| `synth-surge-scream-lead` | Surge XT 'Scream Lead' (lead); shortlist rank 11 as lead | mid, fast attack, holds |
| `synth-surge-kurasu` | Surge XT 'Kurasu' (lead); shortlist rank 12 as lead | bright, fast attack, holds |
| `synth-surge-saw-octaves` | Surge XT 'Saw Octaves' (lead); shortlist rank 13 as lead | bright, slow attack (155 ms), holds |
| `synth-surge-serial` | Surge XT 'Serial' (lead); shortlist rank 14 as lead | dark, fast attack, fades |
| `synth-surge-turbo-solo` | Surge XT 'Turbo Solo' (lead); shortlist rank 15 as lead | bright, fast attack, holds |
| `synth-surge-hippo` | Surge XT 'Hippo' (lead); shortlist rank 16 as lead | mid, fast attack, holds |
| `synth-surge-shanai` | Surge XT 'Shanai' (lead); shortlist rank 17 as lead | bright, fast attack, holds |
| `synth-surge-oldest-trick-in-the-book-mw` | Surge XT 'Oldest Trick In The Book MW' (lead); shortlist rank 18 as lead | dark, fast attack, fades |
| `synth-surge-synth-guitar-1` | Surge XT 'Synth Guitar 1' (lead); shortlist rank 19 as lead | bright, fast attack, holds |
| `synth-surge-organ-donor` | Surge XT 'Organ Donor' (lead); shortlist rank 20 as lead | bright, fast attack, holds |
| `synth-surge-classic-lead-2` | Surge XT 'Classic Lead 2' (lead); judged in p5; shortlist rank 40 as lead | bright, medium attack (95 ms), holds |
| `synth-surge-qealchee` | Surge XT 'Qealchee' (lead); judged in p5; shortlist rank 88 as lead | bright, fast attack, holds |
| `synth-surge-delay-pops-5` | Surge XT 'Delay Pops 5' (pluck); shortlist rank 1 as pluck | bright, fast attack, fades |
| `synth-surge-wire-mw` | Surge XT 'Wire MW' (pluck); shortlist rank 2 as pluck | bright, fast attack, holds |
| `synth-surge-gliss-pluck-distorted` | Surge XT 'Gliss Pluck Distorted' (pluck); shortlist rank 3 as pluck | mid, fast attack, fades |
| `synth-surge-square-pop` | Surge XT 'Square Pop' (pluck); shortlist rank 4 as pluck | bright, fast attack, short |
| `synth-wf-chop` | Surge XT, our patch: chop lead (square, zaps) | mid, clean, mono, detuned (unison smear), tone moves 369 to 957 Hz (1.4 octaves), a pitch and filter zap at each note's start, fast attack, holds |
| `synth-edm-scream-lead-mw` | Surge XT 'Scream Lead' (scream lead), mod wheel up | bright, clean, mono, detuned (unison smear), fast attack, holds |
| `synth-edm-screamer` | Surge XT 'Screamer' (scream lead) | bright, dense or noisy, mono, fast attack, holds |
| `synth-edm-harsher` | Surge XT 'Harsher' (scream lead) | bright, dense or noisy, a little width, detuned (unison smear), fast attack, holds |
| `synth-edm-distortionworks` | Surge XT 'Distortionworks' (scream lead) | bright, dense or noisy and inharmonic (FM, ring or heavy distortion), wide, detuned (unison smear), attack 180 ms, fades |
| `synth-edm-bitten` | Surge XT 'Bitten' (glitch lead) | bright, dense or noisy and inharmonic (FM, ring or heavy distortion), wide, detuned (unison smear), pulses in level at 4.0 Hz (5 dB), fast attack, fades |
| `synth-edm-mosquito` | Surge XT 'Mosquito' (glitch lead) | bright, dense or noisy, mono, detuned (unison smear), fast attack, holds |
| `synth-edm-unsettler` | Surge XT 'Unsettler' (wobble synth) | dark, clean, mono, pulses in level at 2.8 Hz (16 dB), attack 165 ms, fades |
| `synth-edm-anthemish-1-mw` | Surge XT 'Anthemish 1' (supersaw), mod wheel up | mid, some grit, wide, detuned (unison smear), pulses in level at 4.2 Hz (6 dB), fast attack, fades (clip 2.6 dB quieter than the rest: its peaks) |
| `synth-edm-anthemish-1` | Surge XT 'Anthemish 1' (supersaw) | dark, clean, a little width, detuned (unison smear), pulses in level at 4.3 Hz (14 dB), attack 245 ms, fades |
| `synth-edm-mega-mega` | Surge XT 'Mega Mega' (supersaw) | bright, dense or noisy, wide, detuned (unison smear), pulses in level at 2.0 Hz (7 dB), attack 465 ms, holds |
| `synth-edm-hugeness` | Surge XT 'Hugeness' (supersaw) | mid, some grit, wide, fast attack, holds |
| `synth-edm-zizzly-saw` | Surge XT 'Zizzly Saw' (saw stack) | bright, dense or noisy, mono, detuned (unison smear), pulses in level at 6.7 Hz (8 dB), fast attack, holds |
| `synth-edm-super-jupiter-mw` | Surge XT 'Super Jupiter' (saw stack), mod wheel up | bright, dense or noisy, wide, detuned (unison smear), attack 95 ms, holds |
| `synth-edm-jx-10-double-brass` | Surge XT 'JX-10 Double Brass' (brass stab) | bright, dense or noisy, wide, detuned (unison smear), fast attack, fades |
| `synth-edm-toto-brass-mw` | Surge XT 'Toto Brass' (brass stab), mod wheel up | bright, dense or noisy, wide, detuned (unison smear), fast attack, holds |
| `synth-edm-tek-stab` | Surge XT 'Tek Stab' (chord stab) | bright, dense or noisy and inharmonic (FM, ring or heavy distortion), mono, fast attack, short |
| `synth-edm-filter-sweep` | Surge XT 'Filter Sweep' (riser) | bright, dense or noisy, wide, tone moves 420 to 1045 Hz over a 6 s hold, fast attack, fades |
| `synth-edm-sizzling-sweep` | Surge XT 'Sizzling Sweep' (sweep) | bright, dense or noisy, mono, detuned (unison smear), tone moves 4714 to 655 Hz over a 6 s hold, attack 1915 ms, fades |
| `synth-edm-space-adventure-1` | Surge XT 'Space Adventure 1' (riser) | mid, inharmonic (FM, ring or heavy distortion), wide, detuned (unison smear), tone moves 351 to 602 Hz over a 6 s hold, attack 280 ms, fades |
| `synth-wf-beep` | Surge XT, our patch: beep (pure sine) | pure sine beep, clean on and off, fast attack, holds, no regular pulse |
| `synth-wf-beep-ring` | Surge XT, our patch: beep, ringing | pure sine beep with a short ringing release, fast attack, holds, no regular pulse |
| `synth-wf-beep-pulse` | Surge XT, our patch: beep with a pulse edge | beep with a quiet pulse edge, fast attack, holds, no regular pulse |
| `synth-wf-blip` | Surge XT, our patch: blip (falling digital blip) | tiny digital blip, drops an octave into the note in 25 ms, fast attack, short, no regular pulse |
| `synth-wf-blip-hard` | Surge XT, our patch: blip, hard | hard, brittle blip: a hollow click, little pitch travel, very short, fast attack, short, no regular pulse |
| `synth-wf-squeak` | Surge XT, our patch: squeak (rising chirp) | squeak: rises 5 semitones into the note in 60 ms, fast attack, fades, no regular pulse |
| `synth-wf-squeak-reed` | Surge XT, our patch: squeak, pinched and reedy | pinched squeak: quick bend, slight overshoot, abrupt cut, faint reedy edge, fast attack, holds, no regular pulse |
| `synth-wf-arcade` | Surge XT, our patch: arcade answer (bright, edged) | bright arcade answer: sine, narrow pulse and a tiny whistle, a small flick up, fast attack, holds, no regular pulse |

### synbass: synth bass (written E1 to G3)

| id | what | sounds |
|---|---|---|
| `synbass-legato` **(default)** | Surge XT Rumble, legato; shortlist rank 14 as bass | dark, fast attack, holds |
| `synbass-surge-sub-3` | Surge XT 'Sub 3' (bass); shortlist rank 1 as bass | dark, slow attack (490 ms), holds |
| `synbass-surge-square-bass` | Surge XT 'Square Bass' (bass); shortlist rank 2 as bass | dark, fast attack, fades |
| `synbass-surge-attacky` | Surge XT 'Attacky' (bass); shortlist rank 3 as bass | mid, slow attack (475 ms), fades |
| `synbass-surge-bass-3` | Surge XT 'Bass 3' (bass); shortlist rank 4 as bass | dark, fast attack, fades |
| `synbass-surge-sub-2` | Surge XT 'Sub 2' (bass); shortlist rank 5 as bass | dark, slow attack (465 ms), holds |
| `synbass-surge-distorted-fm` | Surge XT 'Distorted FM' (bass); shortlist rank 6 as bass | dark, slow attack (500 ms), holds |
| `synbass-surge-fm-bass-5` | Surge XT 'FM Bass 5' (bass); shortlist rank 7 as bass | dark, fast attack, holds |
| `synbass-surge-fm-slap` | Surge XT 'FM Slap' (bass); shortlist rank 8 as bass | mid, slow attack (455 ms), holds |
| `synbass-surge-sub-4` | Surge XT 'Sub 4' (bass); shortlist rank 9 as bass | mid, slow attack (485 ms), holds |
| `synbass-surge-fm-bass-4` | Surge XT 'FM Bass 4' (bass); shortlist rank 10 as bass | dark, slow attack (455 ms), holds |
| `synbass-surge-sub-1` | Surge XT 'Sub 1' (bass); shortlist rank 11 as bass | dark, slow attack (475 ms), holds |
| `synbass-surge-fm-bass-6` | Surge XT 'FM Bass 6' (bass); shortlist rank 12 as bass | dark, slow attack (400 ms), holds |
| `synbass-surge-theme` | Surge XT 'Theme' (bass); shortlist rank 13 as bass | dark, fast attack, holds |
| `synbass-surge-e-bass` | Surge XT 'E-Bass' (bass); shortlist rank 15 as bass | dark, slow attack (390 ms), holds |
| `synbass-surge-squared` | Surge XT 'Squared' (bass); shortlist rank 16 as bass | bright, slow attack (500 ms), holds |
| `synbass-surge-crush-bass` | Surge XT 'Crush Bass' (bass); shortlist rank 17 as bass | dark, fast attack, fades |
| `synbass-surge-bass-1` | Surge XT 'Bass 1' (bass); shortlist rank 18 as bass | mid, slow attack (465 ms), holds |
| `synbass-surge-wt-bass` | Surge XT 'WT Bass' (bass); shortlist rank 19 as bass | dark, slow attack (475 ms), holds |
| `synbass-surge-stone` | Surge XT 'Stone' (bass); shortlist rank 20 as bass | bright, fast attack, fades |
| `synbass-wf-wobble-a` | Surge XT, our patch: wobble A (saw stack, low-pass) | mid, dense or noisy and inharmonic (FM, ring or heavy distortion), mono, detuned (unison smear), pulses in level, in time, at 134 bpm: 1/4 2.2 Hz (8 dB); 1/8 4.5 Hz (8 dB); 1/8T 6.7 Hz (7 dB); 1/16 8.9 Hz (7 dB), the filter sweep moves the tone 69 to 532 Hz, fast attack, fades |
| `synbass-wf-wobble-b` | Surge XT, our patch: wobble B (square, warp filter, fuzz) | bright, dense or noisy, mono, detuned (unison smear), pulses in level, in time, at 134 bpm: 1/4 2.2 Hz (7 dB); 1/8 4.5 Hz (8 dB); 1/8T 6.7 Hz (8 dB); 1/16 8.9 Hz (8 dB), the filter sweep moves the tone 546 to 1639 Hz, fast attack, fades |
| `synbass-wf-growl-a` | Surge XT, our patch: growl A (FM saw, vowel) | mid, dense or noisy, mono, the vowel moves in time, at 134 bpm: 1/4 2.2 Hz; 1/8 4.5 Hz; 1/8T 6.7 Hz; 1/16 8.9 Hz, tone above the sub moves 434 to 872 Hz (1.0 octaves), clean sine sub underneath, fast attack, holds |
| `synbass-wf-growl-b` | Surge XT, our patch: growl B (comb yow) | mid, clean, mono, the vowel moves in time, at 134 bpm: 1/4 2.2 Hz; 1/8 4.5 Hz; 1/8T 6.7 Hz; 1/16 8.9 Hz, tone above the sub moves 350 to 763 Hz (1.1 octaves), clean sine sub underneath, attack 30 ms, holds |
| `synbass-wf-reese` | Surge XT, our patch: reese (two detuned saw stacks) | dark, clean, mono, tone moves 104 to 327 Hz (1.6 octaves), fast attack, holds |
| `synbass-edm-fm-bass-2-mw` | Surge XT 'FM Bass 2' (growl bass), mod wheel up | bright, inharmonic (FM, ring or heavy distortion), mono, fast attack, holds |
| `synbass-edm-ring-mayhem` | Surge XT 'Ring Mayhem' (growl bass) | mid, dense or noisy, mono, detuned (unison smear), pulses in level at 1.3 Hz (3 dB), fast attack, fades (clip 3.7 dB quieter than the rest: its peaks) |
| `synbass-edm-static-1` | Surge XT 'Static 1' (growl bass) | mid, inharmonic (FM, ring or heavy distortion), mono, fast attack, fades |
| `synbass-edm-crush-bass-mw` | Surge XT 'Crush Bass' (reese bass), mod wheel up | mid, inharmonic (FM, ring or heavy distortion), mono, detuned (unison smear), fast attack, fades |
| `synbass-edm-width-mw` | Surge XT 'Width' (reese bass), mod wheel up | mid, some grit, a little width, attack 45 ms, fades |
| `synbass-edm-saw-lo-fi` | Surge XT 'Saw Lo-Fi' (distorted bass) | mid, clean, mono, fast attack, holds (clip 0.2 dB quieter than the rest: its peaks) |
| `synbass-edm-filter-mod-mw` | Surge XT 'Filter Mod' (wobble bass), mod wheel up | dark, clean, mono, fast attack, fades |
| `synbass-edm-squelch` | Surge XT 'Squelch' (acid bass) | dark, clean, wide, attack 110 ms, fades |
| `synbass-edm-tight-bassline` | Surge XT 'Tight Bassline' (acid bass) | dark, inharmonic (FM, ring or heavy distortion), wide, fast attack, fades (clip 6.0 dB quieter than the rest: its peaks) |
| `synbass-wf-grunt` | Surge XT, our patch: grunt (the engine, mouth nearly closed) | the engine, mouth nearly closed: a rough, churning pitched body that swells in and keeps its weight through the note, tone above 150 Hz 375 Hz at the start, 607 Hz at 640 ms, 455 Hz by 0.5 s, holds, the shared body underneath, no regular pulse |
| `synbass-wf-snarl` | Surge XT, our patch: snarl (mouth wide open, rasping) | mouth wide open: a rasp that grows as the vowel opens, harmonics grinding against each other, a second opening and a scrape on held notes, tone above 150 Hz 458 Hz at the start, 1149 Hz at 470 ms, 1024 Hz by 0.5 s, holds, the shared body underneath, no regular pulse |
| `synbass-wf-scoop` | Surge XT, our patch: scoop (the whole instrument glides in) | the whole instrument glides up a fourth into the note, the vowel opening after it lands, a driven catch, tone above 150 Hz 407 Hz at the start, 543 Hz at 230 ms, 365 Hz by 0.5 s, lands in 65 ms, holds, the shared body underneath, bending with it, no regular pulse |
| `synbass-wf-buzz` | Surge XT, our patch: buzz (long grinding sustain) | long grinding sustain: beating saws and ring modulation, grit stepping irregularly, gated finish, tone above 150 Hz 541 Hz at the start, 661 Hz at 0 ms, 481 Hz by 0.5 s, holds, the shared body underneath, no regular pulse |
| `synbass-wf-honk` | Surge XT, our patch: honk (nasal nyak, closed to open) | nasal nyak: closed and dirty to open and brassy and back, a different start on every note, tone above 150 Hz 324 Hz at the start, 546 Hz at 90 ms, 325 Hz by 0.5 s, holds, the shared body underneath, no regular pulse |
| `synbass-wf-rubber` | Surge XT, our patch: rubber (round, hollow, the same weight) | round and hollow with the same weight: a soft saturated upper-bass layer, a slight lean into each note, tone above 150 Hz 266 Hz at the start, 337 Hz at 5 ms, 267 Hz by 0.5 s, holds, the shared body underneath, bending with it, no regular pulse |
| `synbass-wf-bend` | Surge XT, our patch: bend (explosive rubber bend) | explosive rubber bend: the rubber note yanked up an octave and back, a rough burst at the top, tone above 150 Hz 204 Hz at the start, 645 Hz at 145 ms, 197 Hz by 0.5 s, holds, the shared body underneath, bending with it, no regular pulse |
| `synbass-wf-drop` | Surge XT, our patch: drop (falls an octave after the note) | falls an octave in 280 ms after the note ends, tone above 150 Hz 413 Hz at the start, 460 Hz at 0 ms, 359 Hz by 0.5 s, holds, the shared body underneath, bending with it, no regular pulse |
| `synbass-wf-drop-short` | Surge XT, our patch: drop, short (a fourth) | falls a fourth in 150 ms after the note ends, tone above 150 Hz 409 Hz at the start, 461 Hz at 0 ms, 353 Hz by 0.5 s, holds, the shared body underneath, bending with it, no regular pulse |
| `synbass-wf-drop-deep` | Surge XT, our patch: drop, deep (two octaves) | falls two octaves in 450 ms after the note ends, tone above 150 Hz 415 Hz at the start, 461 Hz at 0 ms, 353 Hz by 0.5 s, holds, the shared body underneath, bending with it, no regular pulse |
| `synbass-wf-drop-hold` | Surge XT, our patch: drop, hold then fall | holds 120 ms, then falls an octave while it sounds, tone above 150 Hz 410 Hz at the start, 455 Hz at 0 ms, 361 Hz by 0.5 s, holds, the shared body underneath, bending with it, no regular pulse |
| `synbass-wf-wah` | Surge XT, our patch: wah (ka-wah over the body) | ka-wah: a soft consonant, a broad vowel sweep and close, the low mids kept, tone above 150 Hz 362 Hz at the start, 530 Hz at 80 ms, 277 Hz by 0.5 s, holds, the shared body underneath, no regular pulse |
| `synbass-wf-wah-short` | Surge XT, our patch: wah, short and shallow | a short, shallow wah, tone above 150 Hz 366 Hz at the start, 425 Hz at 0 ms, 260 Hz by 0.5 s, holds, the shared body underneath, no regular pulse |
| `synbass-wf-wah-fx` | Surge XT, our patch: wah effect (the loud laser one) | the loud laser wah, for effect, tone above 150 Hz 461 Hz at the start, 1437 Hz at 75 ms, 356 Hz by 0.5 s, holds, the shared body underneath, no regular pulse |
| `synbass-wf-tear` | Surge XT, our patch: tear (scratchy, tearing upper bass) | scratchy, tearing: the rough bass runs on while its noisy top catches and scratches, tone above 150 Hz 380 Hz at the start, 678 Hz at 555 ms, 480 Hz by 0.5 s, holds, the shared body underneath, no regular pulse |

## Drums

### drums: whole kits

| id | what | sounds |
|---|---|---|
| `kit-big-rusty` | Big Rusty Drums (p4b power kit; aux percussion Virtuosity) | mid, peak 24 dB over RMS, heavy low end (under 150 Hz: -3 dB) |
| `kit-big-rusty-punch` | Big Rusty Drums with the punch treatment | mid, peak 22 dB over RMS, heavy low end (under 150 Hz: -3 dB) |
| `kit-big-rusty-avl` | Big Rusty Drums with AVL Red Zeppelin kick and toms | mid, peak 23 dB over RMS, heavy low end (under 150 Hz: -4 dB) |
| `kit-big-rusty-avl-punch` | Big Rusty with AVL kick and toms, punch treatment | mid, peak 21 dB over RMS, light low end (under 150 Hz: -4 dB) |
| `kit-muldjord` | DrumGizmo MuldjordKit (pedal hat and splash Big Rusty's) | bright, peak 22 dB over RMS, light low end (under 150 Hz: -4 dB) |
| `kit-muldjord-punch` **(default: standard or power kit)** | DrumGizmo MuldjordKit with the punch treatment | bright, peak 20 dB over RMS, light low end (under 150 Hz: -4 dB) |
| `kit-drskit` | DrumGizmo DRSKit (china, splash, pedal hat Big Rusty's) | bright, peak 21 dB over RMS, heavy low end (under 150 Hz: -4 dB) |
| `kit-drskit-punch` | DrumGizmo DRSKit with the punch treatment | bright, peak 19 dB over RMS, light low end (under 150 Hz: -4 dB) |
| `kit-virtuosity` | Virtuosity Drums (the room kit; china Big Rusty's) | dark, peak 25 dB over RMS, light low end (under 150 Hz: -4 dB) |
| `kit-virtuosity-punch` **(default: room kit)** | Virtuosity Drums room kit with the punch treatment | dark, peak 23 dB over RMS, light low end (under 150 Hz: -5 dB) |
| `kit-orchestra` | orchestra kit: VSCO 2 concert bass drum, snare, cymbals, triangle; Big Rusty toms pitched down under the concert bass drum | dark, peak 23 dB over RMS, heavy low end (under 150 Hz: -2 dB) |
| `kit-orchestra-punch` **(default: orchestra kit)** | orchestra kit with the punch treatment | dark, peak 21 dB over RMS, heavy low end (under 150 Hz: -2 dB) |
| `kit-electro` | electro: synthesized electronic dance kit (electro4.py) | programmed electronic dance kit: tight, dry, punchy |

## Other

### choir: choir (written E2 to C6)

| id | what | sounds |
|---|---|---|
| `choir-legato` **(default)** | choir, legato: held "ah": sections and neighbouring singers arriving, scooping and letting go apart, a breath before it; follows the note's shape | mid (-24 dB above 3 kHz, centroid 682 Hz) |
| `choir-short` | choir, short: consonant-led exclamation, "hah!": breath into the vowel, the ensemble arriving over 30 ms, a crowd shout under it, a fall and close (also an accent's attack) | mid (-18 dB above 3 kHz, centroid 844 Hz) |
| `choir-oo` | choir, oo: held vowel darkened toward "oo", GM Voice Oohs under it | dark (-40 dB above 3 kHz, centroid 442 Hz) |
| `choir-hiss` | choir, hiss: held "ah" with staggered releases and soft consonants arriving one after another | bright (-12 dB above 3 kHz, centroid 1106 Hz) |

## Drums

### hit:china: kit hit: china

| id | what | sounds |
|---|---|---|
| `hit-big-rusty-china` | china: Big Rusty Drums 1.100 (in p4b:power, a:power, drs:power, p4b:room) | mid, long ring, +22 dB soft to hard |
| `hit-muldjord-china` **(default: standard/power kit)** | china: DrumGizmo MuldjordKit v1.0, SFZ port | mid, medium ring, +20 dB soft to hard |
| `hit-vsco-china` **(default: orchestra kit)** | china: VSCO 2 Community Edition | dark, long ring, +21 dB soft to hard |

### hit:clank: kit hit: clank

| id | what | sounds |
|---|---|---|
| `hit-electro-clank` | clank: electro effect | mechanical clank: a brake drum hit with a hammer, smaller impacts settling, a low thunk |

### hit:clap: kit hit: clap

| id | what | sounds |
|---|---|---|
| `hit-fluid-clap` **(default: standard/power kit)** | clap: MuseScore General soundfont (FluidSynth) (in p4b:power, a:power, mjk:power, drs:power, p4b:room, p4b:orchestra) | mid, tight, +18 dB soft to hard |
| `hit-electro-clap` | clap: electro kit | four quick clap bursts and a short tail |

### hit:claves: kit hit: claves

| id | what | sounds |
|---|---|---|
| `hit-virtuosity-claves` **(default: standard/power kit)** | claves: Virtuosity Drums 0.925 (in p4b:power, a:power, mjk:power, drs:power, p4b:room, p4b:orchestra) | mid, tight, +21 dB soft to hard |

### hit:clunk: kit hit: clunk

| id | what | sounds |
|---|---|---|
| `hit-electro-clunk` | clunk: electro effect | short metal clunk |

### hit:cowbell: kit hit: cowbell

| id | what | sounds |
|---|---|---|
| `hit-virtuosity-cowbell` **(default: standard/power kit)** | cowbell: Virtuosity Drums 0.925 (in p4b:power, a:power, mjk:power, drs:power, p4b:room, p4b:orchestra) | dark, tight, +29 dB soft to hard |

### hit:crackle: kit hit: crackle

| id | what | sounds |
|---|---|---|
| `hit-electro-crackle` | crackle: electro effect | static: crackles over a flickering hiss, 1.5 s |

### hit:crash: kit hit: crash

| id | what | sounds |
|---|---|---|
| `hit-big-rusty-crash` | crash: Big Rusty Drums 1.100 (in p4b:power, a:power) | mid, long ring, +20 dB soft to hard |
| `hit-muldjord-crash` **(default: standard/power kit)** | crash: DrumGizmo MuldjordKit v1.0, SFZ port | bright, long ring, +23 dB soft to hard |
| `hit-drskit-crash` | crash: DrumGizmo DRSKit v1.0, SFZ port | bright, long ring, +22 dB soft to hard |
| `hit-virtuosity-crash` **(default: room kit)** | crash: Virtuosity Drums 0.925 | bright, long ring, +12 dB soft to hard |
| `hit-vsco-crash` **(default: orchestra kit)** | crash: VSCO 2 Community Edition | mid, medium ring, +21 dB soft to hard |
| `hit-electro-crash` | crash: electro kit | metallic, shattering splash and wash, about 2.5 s |

### hit:crash2: kit hit: crash2

| id | what | sounds |
|---|---|---|
| `hit-big-rusty-crash2` | crash2: Big Rusty Drums 1.100 (in p4b:power, a:power) | mid, long ring, +18 dB soft to hard |
| `hit-muldjord-crash2` **(default: standard/power kit)** | crash2: DrumGizmo MuldjordKit v1.0, SFZ port | bright, long ring, +25 dB soft to hard |
| `hit-drskit-crash2` | crash2: DrumGizmo DRSKit v1.0, SFZ port | bright, long ring, +21 dB soft to hard |
| `hit-virtuosity-crash2` **(default: room kit)** | crash2: Virtuosity Drums 0.925 | bright, long ring, +13 dB soft to hard |
| `hit-vsco-crash2` **(default: orchestra kit)** | crash2: VSCO 2 Community Edition | mid, long ring, +20 dB soft to hard |
| `hit-electro-crash2` | crash2: electro kit | darker, longer wash, soft attack |

### hit:downlaser: kit hit: downlaser

| id | what | sounds |
|---|---|---|
| `hit-electro-downlaser` | downlaser: electro effect | resonant laser falling high to low, 1 beat |

### hit:floortom: kit hit: floortom

| id | what | sounds |
|---|---|---|
| `hit-big-rusty-floortom` | floortom: Big Rusty Drums 1.100 (in p4b:power, p4b:power) | dark, medium ring, +21 dB soft to hard |
| `hit-avl-floortom` | floortom: AVL Drumkits (Red Zeppelin) (in a:power, a:power) | dark, long ring, +21 dB soft to hard |
| `hit-muldjord-floortom` **(default: standard/power kit)** | floortom: DrumGizmo MuldjordKit v1.0, SFZ port (in mjk:power, mjk:power) | dark, medium ring, +24 dB soft to hard |
| `hit-drskit-floortom` | floortom: DrumGizmo DRSKit v1.0, SFZ port (in drs:power, drs:power) | dark, medium ring, +23 dB soft to hard |
| `hit-virtuosity-floortom` **(default: room kit)** | floortom: Virtuosity Drums 0.925 (in p4b:room, p4b:room) | dark, medium ring, +21 dB soft to hard |
| `hit-orchestra-floortom` **(default: orchestra kit)** | floortom: orchestra layers | dark, tight, +23 dB soft to hard |
| `hit-electro-floortom` | floortom: electro kit | short pitched electronic tom (low) |

### hit:halfhat: kit hit: halfhat

| id | what | sounds |
|---|---|---|
| `hit-electro-halfhat` | halfhat: electro kit | half-open hat: a 0.15 s sizzle closing with a chick |

### hit:hat: kit hit: hat

| id | what | sounds |
|---|---|---|
| `hit-big-rusty-hat` | hat: Big Rusty Drums 1.100 (in p4b:power, a:power, p4b:orchestra) | bright, tight, +18 dB soft to hard |
| `hit-muldjord-hat` **(default: standard/power kit)** | hat: DrumGizmo MuldjordKit v1.0, SFZ port | bright, tight, +29 dB soft to hard |
| `hit-drskit-hat` | hat: DrumGizmo DRSKit v1.0, SFZ port | bright, tight, +20 dB soft to hard |
| `hit-virtuosity-hat` **(default: room kit)** | hat: Virtuosity Drums 0.925 | bright, tight, +22 dB soft to hard |
| `hit-electro-hat` | hat: electro kit | bright, tight closed tick with a fine metallic edge |

### hit:impact: kit hit: impact

| id | what | sounds |
|---|---|---|
| `hit-electro-impact` | impact: electro effect | the landing: short hard low impact, mechanical metal clank, shattering cymbal layer and metal debris, noise tail |

### hit:kick: kit hit: kick

| id | what | sounds |
|---|---|---|
| `hit-big-rusty-kick` | kick: Big Rusty Drums 1.100 | dark, tight, +23 dB soft to hard |
| `hit-avl-kick` | kick: AVL Drumkits (Red Zeppelin) | dark, tight, +23 dB soft to hard |
| `hit-muldjord-kick` **(default: standard/power kit)** | kick: DrumGizmo MuldjordKit v1.0, SFZ port | mid, tight, +22 dB soft to hard |
| `hit-drskit-kick` | kick: DrumGizmo DRSKit v1.0, SFZ port | dark, tight, +29 dB soft to hard |
| `hit-virtuosity-kick` **(default: room kit)** | kick: Virtuosity Drums 0.925 | dark, tight, +18 dB soft to hard |
| `hit-vsco-kick` **(default: orchestra kit)** | kick: VSCO 2 Community Edition | dark, tight, +23 dB soft to hard |
| `hit-electro-kick` | kick: electro kit | compact low punch: a hard, short thock, then a dense low body that settles at once; about 250 ms |

### hit:lowfloortom: kit hit: lowfloortom

| id | what | sounds |
|---|---|---|
| `hit-orchestra-lowfloortom` **(default: orchestra kit)** | lowfloortom: orchestra layers | dark, tight, +24 dB soft to hard |
| `hit-electro-lowfloortom` | lowfloortom: electro kit | short pitched electronic tom (lowest) |

### hit:lowtok: kit hit: lowtok

| id | what | sounds |
|---|---|---|
| `hit-electro-lowtok` | lowtok: electro kit | the tok a fourth lower (lowtok then tok: ka-tok) |

### hit:lowwoodblock: kit hit: lowwoodblock

| id | what | sounds |
|---|---|---|
| `hit-virtuosity-lowwoodblock` **(default: standard/power kit)** | lowwoodblock: Virtuosity Drums 0.925 (in p4b:power, a:power, mjk:power, drs:power, p4b:room, p4b:orchestra) | mid, tight, +15 dB soft to hard |

### hit:noisetail: kit hit: noisetail

| id | what | sounds |
|---|---|---|
| `hit-electro-noisetail` | noisetail: electro effect | rising noise on its own, fading at the end, 2 bars |

### hit:openhat: kit hit: openhat

| id | what | sounds |
|---|---|---|
| `hit-big-rusty-openhat` | openhat: Big Rusty Drums 1.100 (in p4b:power, a:power, p4b:orchestra) | mid, long ring, +18 dB soft to hard |
| `hit-muldjord-openhat` **(default: standard/power kit)** | openhat: DrumGizmo MuldjordKit v1.0, SFZ port | bright, medium ring, +17 dB soft to hard |
| `hit-drskit-openhat` | openhat: DrumGizmo DRSKit v1.0, SFZ port | bright, long ring, +27 dB soft to hard |
| `hit-virtuosity-openhat` **(default: room kit)** | openhat: Virtuosity Drums 0.925 | bright, long ring, +18 dB soft to hard |
| `hit-electro-openhat` | openhat: electro kit | short open hat with a shivering sizzle, about 0.3 s; rings out or closes, hit to hit; hat and pedalhat cut it |

### hit:pedalhat: kit hit: pedalhat

| id | what | sounds |
|---|---|---|
| `hit-big-rusty-pedalhat` **(default: standard/power kit)** | pedalhat: Big Rusty Drums 1.100 (in p4b:power, a:power, mjk:power, drs:power, p4b:orchestra) | bright, tight, +10 dB soft to hard |
| `hit-virtuosity-pedalhat` **(default: room kit)** | pedalhat: Virtuosity Drums 0.925 | mid, tight, +15 dB soft to hard |
| `hit-electro-pedalhat` | pedalhat: electro kit | softer, darker closed tick |

### hit:plink: kit hit: plink

| id | what | sounds |
|---|---|---|
| `hit-electro-plink` | plink: electro effect | a pitched electronic metal tchk |

### hit:pull: kit hit: pull

| id | what | sounds |
|---|---|---|
| `hit-electro-pull` | pull: electro effect | reverse pull: a metal hit backwards, swelling into the next beat (clip: a kick lands there) |

### hit:rasp: kit hit: rasp

| id | what | sounds |
|---|---|---|
| `hit-electro-rasp` | rasp: electro effect | metal friction: a cymbal scraped under uneven pressure, 0.4 s |

### hit:rattle: kit hit: rattle

| id | what | sounds |
|---|---|---|
| `hit-electro-rattle` | rattle: electro effect | rattling cluster: six to ten small metal collisions, uneven |

### hit:ride: kit hit: ride

| id | what | sounds |
|---|---|---|
| `hit-big-rusty-ride` | ride: Big Rusty Drums 1.100 (in p4b:power, a:power) | bright, long ring, +20 dB soft to hard |
| `hit-muldjord-ride` **(default: standard/power kit)** | ride: DrumGizmo MuldjordKit v1.0, SFZ port | bright, long ring, +19 dB soft to hard |
| `hit-drskit-ride` | ride: DrumGizmo DRSKit v1.0, SFZ port | bright, long ring, +18 dB soft to hard |
| `hit-virtuosity-ride` **(default: room kit)** | ride: Virtuosity Drums 0.925 | bright, long ring, +23 dB soft to hard |
| `hit-vsco-ride` **(default: orchestra kit)** | ride: VSCO 2 Community Edition (in p4b:orchestra, p4b:orchestra, p4b:orchestra) | mid, long ring, +25 dB soft to hard |

### hit:ridebell: kit hit: ridebell

| id | what | sounds |
|---|---|---|
| `hit-big-rusty-ridebell` | ridebell: Big Rusty Drums 1.100 (in p4b:power, a:power) | bright, medium ring, +16 dB soft to hard |
| `hit-muldjord-ridebell` **(default: standard/power kit)** | ridebell: DrumGizmo MuldjordKit v1.0, SFZ port | mid, long ring, +19 dB soft to hard |
| `hit-drskit-ridebell` | ridebell: DrumGizmo DRSKit v1.0, SFZ port | bright, long ring, +18 dB soft to hard |
| `hit-virtuosity-ridebell` **(default: room kit)** | ridebell: Virtuosity Drums 0.925 | bright, long ring, +14 dB soft to hard |

### hit:rim: kit hit: rim

| id | what | sounds |
|---|---|---|
| `hit-big-rusty-rim` | rim: Big Rusty Drums 1.100 (in p4b:power, a:power) | mid, tight, +13 dB soft to hard |
| `hit-muldjord-rim` **(default: standard/power kit)** | rim: DrumGizmo MuldjordKit v1.0, SFZ port | mid, tight, +13 dB soft to hard |
| `hit-drskit-rim` | rim: DrumGizmo DRSKit v1.0, SFZ port | mid, tight, +13 dB soft to hard |
| `hit-virtuosity-rim` **(default: room kit)** | rim: Virtuosity Drums 0.925 | mid, tight, +23 dB soft to hard |
| `hit-vsco-rim` **(default: orchestra kit)** | rim: VSCO 2 Community Edition | bright, tight, +21 dB soft to hard |
| `hit-electro-rim` | rim: electro kit | short drum-machine rimshot |

### hit:riser1: kit hit: riser1

| id | what | sounds |
|---|---|---|
| `hit-electro-riser1` | riser1: electro effect | pitched riser speeding up over a noise sweep, air sucked in over its last beat, 1 bar, ends dead on the downbeat (clip: a kick lands there) |

### hit:riser2: kit hit: riser2

| id | what | sounds |
|---|---|---|
| `hit-electro-riser2` | riser2: electro effect | the riser over 2 bars |

### hit:riser4: kit hit: riser4

| id | what | sounds |
|---|---|---|
| `hit-electro-riser4` | riser4: electro effect | the riser over 4 bars |

### hit:scrape: kit hit: scrape

| id | what | sounds |
|---|---|---|
| `hit-electro-scrape` | scrape: electro effect | metal scraped, sliding up, 0.8 s |

### hit:shaker: kit hit: shaker

| id | what | sounds |
|---|---|---|
| `hit-virtuosity-shaker` **(default: standard/power kit)** | shaker: Virtuosity Drums 0.925 (in p4b:power, a:power, mjk:power, drs:power, p4b:room, p4b:orchestra) | bright, tight, +5 dB soft to hard |
| `hit-electro-shaker` | shaker: electro kit | tiny uneven particles spread wide, for a sixteenth-note bustle under the hats |

### hit:slam: kit hit: slam

| id | what | sounds |
|---|---|---|
| `hit-electro-slam` | slam: electro effect | small metal impact: a short trashy crash, a thump, debris scattering wide |

### hit:snare: kit hit: snare

| id | what | sounds |
|---|---|---|
| `hit-big-rusty-snare` | snare: Big Rusty Drums 1.100 (in p4b:power, a:power) | mid, tight, +19 dB soft to hard |
| `hit-muldjord-snare` **(default: standard/power kit)** | snare: DrumGizmo MuldjordKit v1.0, SFZ port | mid, tight, +22 dB soft to hard |
| `hit-drskit-snare` | snare: DrumGizmo DRSKit v1.0, SFZ port | mid, tight, +23 dB soft to hard |
| `hit-virtuosity-snare` **(default: room kit)** | snare: Virtuosity Drums 0.925 | mid, tight, +18 dB soft to hard |
| `hit-vsco-snare` **(default: orchestra kit)** | snare: VSCO 2 Community Edition | dark, tight, +35 dB soft to hard |
| `hit-electro-snare` | snare: electro kit | explosive KSHACK: centre hit, three staggered clap attacks, bright wide splash |

### hit:snare2: kit hit: snare2

| id | what | sounds |
|---|---|---|
| `hit-electro-snare2` | snare2: electro kit | one violent, papery PTSSHH: a rough, broad snare crack with the noise exploding with it |

### hit:spindown: kit hit: spindown

| id | what | sounds |
|---|---|---|
| `hit-electro-spindown` | spindown: electro effect | resonant spin-down: buzzing pitch falling and pulsing slower, 1 bar |

### hit:splash: kit hit: splash

| id | what | sounds |
|---|---|---|
| `hit-big-rusty-splash` **(default: standard/power kit)** | splash: Big Rusty Drums 1.100 (in p4b:power, a:power, mjk:power, drs:power) | mid, medium ring, +10 dB soft to hard |
| `hit-virtuosity-splash` **(default: room kit)** | splash: Virtuosity Drums 0.925 | mid, long ring, +2 dB soft to hard |
| `hit-electro-splash` | splash: electro kit | short bright splash, about 1 s |

### hit:stutter: kit hit: stutter

| id | what | sounds |
|---|---|---|
| `hit-electro-stutter` | stutter: electro effect | digital stutter: 32nd-note gated bursts on jumping pitches, 1 beat |

### hit:tambourine: kit hit: tambourine

| id | what | sounds |
|---|---|---|
| `hit-virtuosity-tambourine` **(default: standard/power kit)** | tambourine: Virtuosity Drums 0.925 (in p4b:power, a:power, mjk:power, drs:power, p4b:room, p4b:orchestra) | bright, tight, +8 dB soft to hard |

### hit:tok: kit hit: tok

| id | what | sounds |
|---|---|---|
| `hit-electro-tok` | tok: electro kit | an object struck: a side-stick and rim attack, a little metal chatter, a short hollow knock under it |

### hit:tokdbl: kit hit: tokdbl

| id | what | sounds |
|---|---|---|
| `hit-electro-tokdbl` | tokdbl: electro kit | a tok struck twice, about 20 ms apart (a flam) |

### hit:toklight: kit hit: toklight

| id | what | sounds |
|---|---|---|
| `hit-electro-toklight` | toklight: electro kit | a lighter tok strike |

### hit:tom1: kit hit: tom1

| id | what | sounds |
|---|---|---|
| `hit-big-rusty-tom1` | tom1: Big Rusty Drums 1.100 | dark, medium ring, +23 dB soft to hard |
| `hit-avl-tom1` | tom1: AVL Drumkits (Red Zeppelin) | mid, medium ring, +20 dB soft to hard |
| `hit-muldjord-tom1` **(default: standard/power kit)** | tom1: DrumGizmo MuldjordKit v1.0, SFZ port | dark, medium ring, +22 dB soft to hard |
| `hit-drskit-tom1` | tom1: DrumGizmo DRSKit v1.0, SFZ port | dark, medium ring, +22 dB soft to hard |
| `hit-virtuosity-tom1` **(default: room kit)** | tom1: Virtuosity Drums 0.925 (in p4b:room, p4b:room) | dark, tight, +12 dB soft to hard |
| `hit-electro-tom1` | tom1: electro kit | short pitched electronic tom (high) |

### hit:tom2: kit hit: tom2

| id | what | sounds |
|---|---|---|
| `hit-big-rusty-tom2` | tom2: Big Rusty Drums 1.100 (in p4b:power, p4b:orchestra) | dark, medium ring, +21 dB soft to hard |
| `hit-avl-tom2` | tom2: AVL Drumkits (Red Zeppelin) | dark, medium ring, +21 dB soft to hard |
| `hit-muldjord-tom2` **(default: standard/power kit)** | tom2: DrumGizmo MuldjordKit v1.0, SFZ port | dark, medium ring, +21 dB soft to hard |
| `hit-drskit-tom2` | tom2: DrumGizmo DRSKit v1.0, SFZ port (in drs:power, drs:power) | dark, long ring, +24 dB soft to hard |
| `hit-electro-tom2` | tom2: electro kit | short pitched electronic tom |

### hit:tom3: kit hit: tom3

| id | what | sounds |
|---|---|---|
| `hit-big-rusty-tom3` | tom3: Big Rusty Drums 1.100 (in p4b:power, p4b:orchestra, p4b:orchestra) | dark, tight, +20 dB soft to hard |
| `hit-avl-tom3` | tom3: AVL Drumkits (Red Zeppelin) | mid, medium ring, +22 dB soft to hard |
| `hit-muldjord-tom3` **(default: standard/power kit)** | tom3: DrumGizmo MuldjordKit v1.0, SFZ port | dark, long ring, +21 dB soft to hard |
| `hit-virtuosity-tom3` **(default: room kit)** | tom3: Virtuosity Drums 0.925 | dark, medium ring, +17 dB soft to hard |
| `hit-electro-tom3` | tom3: electro kit | short pitched electronic tom |

### hit:triangle: kit hit: triangle

| id | what | sounds |
|---|---|---|
| `hit-virtuosity-triangle` **(default: standard/power kit)** | triangle: Virtuosity Drums 0.925 (in p4b:power, a:power, mjk:power, drs:power, p4b:room) | bright, medium ring, +22 dB soft to hard |
| `hit-vsco-triangle` **(default: orchestra kit)** | triangle: VSCO 2 Community Edition | bright, tight, +20 dB soft to hard |

### hit:woodblock: kit hit: woodblock

| id | what | sounds |
|---|---|---|
| `hit-virtuosity-woodblock` **(default: standard/power kit)** | woodblock: Virtuosity Drums 0.925 (in p4b:power, a:power, mjk:power, drs:power, p4b:room, p4b:orchestra) | mid, tight, +21 dB soft to hard |

## Other

### talk: talking instrument (written A2 to A5)

| id | what | sounds |
|---|---|---|
| `talk-ho` **(default)** | talk, ho: held "ho" | mid (-19 dB above 3 kHz, centroid 930 Hz) |
| `talk-hu` | talk, hu: held "hu" | mid (-22 dB above 3 kHz, centroid 981 Hz) |
| `talk-ha` | talk, ha: held "ha" | mid (-20 dB above 3 kHz, centroid 1053 Hz) |
| `talk-huh` | talk, huh: held closed "huh" | mid (-20 dB above 3 kHz, centroid 878 Hz) |
| `talk-hoha` | talk, hoha: "ho" opening to "ha" at mid-note | mid (-19 dB above 3 kHz, centroid 919 Hz) |
| `talk-hohu` | talk, hohu: "ho" closing to "hu" at mid-note | mid (-21 dB above 3 kHz, centroid 963 Hz) |
| `talk-breath` | talk, breath: a whispered vowel, breath only | dark (-47 dB above 3 kHz, centroid 614 Hz) |
| `talk-chuckle` | talk, chuckle: low mechanical chuckle, pulses speeding up (synthesized) | dark (-38 dB above 3 kHz, centroid 755 Hz) |
| `talk-tear` | talk, tear: rising tear: pitch climbs an octave, the voice roughens into noise (synthesized) | mid (-24 dB above 3 kHz, centroid 971 Hz) |

### vox: vocal chops (written C2 to C7)

| id | what | sounds |
|---|---|---|
| `vox-ho` **(default)** | vox 'ho': rounded "ho" syllable, about 0.2 s, formants lowered, processed | dark (-25 dB above 3 kHz, centroid 983 Hz) |
| `vox-ha` | vox 'ha': open "ha" syllable, about 0.18 s, processed | mid (-22 dB above 3 kHz, centroid 1066 Hz) |
| `vox-hu` | vox 'hu': closed rounded "hu", about 0.17 s, formants lowered further, processed | dark (-27 dB above 3 kHz, centroid 924 Hz) |
| `vox-huh` | vox 'huh': closed "huh", about 0.11 s, processed | mid (-21 dB above 3 kHz, centroid 1190 Hz) |
| `vox-ho-dry` | vox 'ho-dry': rounded "ho" syllable, about 0.2 s, formants lowered, dry | dark (-27 dB above 3 kHz, centroid 807 Hz) |
| `vox-ha-dry` | vox 'ha-dry': open "ha" syllable, about 0.18 s, dry | mid (-24 dB above 3 kHz, centroid 785 Hz) |
| `vox-hu-dry` | vox 'hu-dry': closed rounded "hu", about 0.17 s, formants lowered further, dry | dark (-26 dB above 3 kHz, centroid 795 Hz) |
| `vox-huh-dry` | vox 'huh-dry': closed "huh", about 0.11 s, dry | mid (-21 dB above 3 kHz, centroid 900 Hz) |
| `vox-breath` | vox 'breath': sharp breath in (unpitched) | bright (-6 dB above 3 kHz, centroid 2480 Hz) |
| `vox-pant` | vox 'pant': short pant, in and out by turns, about 0.1 s (unpitched) | bright (-7 dB above 3 kHz, centroid 1957 Hz) |
| `vox-out` | vox 'out': breath out, a breathy "hh" (unpitched) | bright (-5 dB above 3 kHz, centroid 2581 Hz) |
| `vox-grunt` | vox 'grunt': short effort grunt, its mouth roughened (unpitched; write it low for a heavy grunt) | mid (-18 dB above 3 kHz, centroid 729 Hz) |
| `vox-chuckle` | vox 'chuckle': low, rounded creature chuckle, its mouth roughened and fast-changing, about 0.4 s | dark (-36 dB above 3 kHz, centroid 322 Hz) |
| `vox-hiss` | vox 'hiss': hiss, "sh" or "ss" (unpitched) | bright (-0 dB above 3 kHz, centroid 6395 Hz) |
| `vox-yell` | vox 'yell': big forceful male shout on an open vowel ("ha!"), an effect | mid (-18 dB above 3 kHz, centroid 992 Hz) |
| `vox-yell-ho` | vox 'yell-ho': big male shout on a rounder vowel ("ho!"), an effect | mid (-22 dB above 3 kHz, centroid 567 Hz) |
| `vox-shout` | vox 'shout': longer high male battle shout, an effect | mid (-22 dB above 3 kHz, centroid 850 Hz) |
| `vox-squeal` | vox 'squeal': high cartoon squeal bent upward (a scream resampled up to D6 and bent about 5 semitones up over its 0.6 s), an effect | bright (-9 dB above 3 kHz, centroid 1976 Hz) |
| `vox-laugh` | vox 'laugh': "ha-ha-ha" laugh, about 2 s, an effect (write it lower for a slower, deeper laugh) | mid (-16 dB above 3 kHz, centroid 528 Hz) |
| `vox-hey` | vox 'hey': growled, distorted "hey!" call (female death-metal voice, unpitched) | bright (-12 dB above 3 kHz, centroid 1243 Hz) |
| `vox-argh` | vox 'argh': growled, distorted "argh" or "ugh" (unpitched) | bright (-13 dB above 3 kHz, centroid 998 Hz) |
| `vox-growl` | vox 'growl': creature growl, low and rough (unpitched) | dark (-30 dB above 3 kHz, centroid 317 Hz) |

<!-- voices4: start -->
## Voices (SPEC-VOICES.md)

Clips: 8 s at 129 bpm, dry (the reverb send is the mix's), level-matched within each part. Choir: a rising line then a held chord (short: exclamations on the beat, then two chord stabs). Vox: the sound at its home note at vel 0.5, 0.8 and 1.0, then 5 down, 5 up, an octave down and 7 up. Talk: an 8th-note figure twice, then held notes falling (chuckle and tear: two long notes).

### choir (written E2 to C6)

| id | what | sounds |
|---|---|---|
| `choir-legato` **(default)** | choir, legato: held "ah": sections and neighbouring singers arriving, scooping and letting go apart, a breath before it; follows the note's shape; Sonatina Symphonic Orchestra 4.0: CC Sampling Plus 1.0; 272 Merry Orks consonants: CC0 1.0 | mid (-24 dB above 3 kHz, centroid 682 Hz) |
| `choir-short` | choir, short: exclamation, "hah!", breath first: open-throated shouters give the note its body and the choir comes in through them, staggered (also an accent's attack); Sonatina Symphonic Orchestra 4.0: CC Sampling Plus 1.0; 272 Merry Orks consonants: CC0 1.0; OpenGameArt yells (HaelDB): CC0 1.0 | mid (-24 dB above 3 kHz, centroid 756 Hz) |
| `choir-short-hard` | choir, short-hard: the same exclamation led by a dark consonant ("g", "d" or "b"); Sonatina Symphonic Orchestra 4.0: CC Sampling Plus 1.0; 272 Merry Orks consonants: CC0 1.0; OpenGameArt yells (HaelDB): CC0 1.0 | mid (-20 dB above 3 kHz, centroid 753 Hz) |
| `choir-short-open` | choir, short-open: the same exclamation, straight onto the vowel; Sonatina Symphonic Orchestra 4.0: CC Sampling Plus 1.0; 272 Merry Orks consonants: CC0 1.0; OpenGameArt yells (HaelDB): CC0 1.0 | dark (-26 dB above 3 kHz, centroid 740 Hz) |
| `choir-short-bright` | choir, short-bright: a brighter exclamation: a bright breath and crowd shout in front of the choir ("CHOW!"); Sonatina Symphonic Orchestra 4.0: CC Sampling Plus 1.0; 272 Merry Orks consonants: CC0 1.0; OpenGameArt yells (HaelDB): CC0 1.0 | mid (-18 dB above 3 kHz, centroid 844 Hz) |
| `choir-oo` | choir, oo: held vowel darkened toward "oo", GM Voice Oohs under it; Sonatina Symphonic Orchestra 4.0: CC Sampling Plus 1.0; MuseScore General: MIT | dark (-40 dB above 3 kHz, centroid 442 Hz) |
| `choir-hiss` | choir, hiss: held "ah" let go section by section, breath and soft "s"/"sh" starting inside the vowel's decay (men breathier); Sonatina Symphonic Orchestra 4.0: CC Sampling Plus 1.0; 272 Merry Orks consonants: CC0 1.0 | mid (-23 dB above 3 kHz, centroid 689 Hz) |

### vox: vocal sounds (art names the sound; written within an octave of its home note)

| id | what | sounds |
|---|---|---|
| `vox-ho` **(default)** | vox 'ho': rounded "ho" syllable, about 0.23 s, a growl under it, straight onto the voice; home A4; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | mid (-23 dB above 3 kHz, centroid 872 Hz) |
| `vox-ha` | vox 'ha': open "ha" syllable, about 0.21 s, a growl under it, straight onto the voice; home A4; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | mid (-22 dB above 3 kHz, centroid 1025 Hz) |
| `vox-hu` | vox 'hu': closed rounded "hu", about 0.19 s, formants a little lower, straight onto the voice; home A4; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | dark (-26 dB above 3 kHz, centroid 868 Hz) |
| `vox-huh` | vox 'huh': closed "huh", about 0.15 s, straight onto the voice; home A4; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | mid (-20 dB above 3 kHz, centroid 1107 Hz) |
| `vox-ho-dry` | vox 'ho-dry': rounded "ho" syllable, about 0.23 s, a growl under it, dry; home A4; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | mid (-22 dB above 3 kHz, centroid 844 Hz) |
| `vox-ha-dry` | vox 'ha-dry': open "ha" syllable, about 0.21 s, a growl under it, dry; home A4; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | mid (-20 dB above 3 kHz, centroid 904 Hz) |
| `vox-hu-dry` | vox 'hu-dry': closed rounded "hu", about 0.19 s, formants a little lower, dry; home A4; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | mid (-22 dB above 3 kHz, centroid 784 Hz) |
| `vox-huh-dry` | vox 'huh-dry': closed "huh", about 0.15 s, dry; home A4; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | mid (-19 dB above 3 kHz, centroid 944 Hz) |
| `vox-ho-air` | vox 'ho-air': rounded "ho" syllable, about 0.23 s, a growl under it, breath-led; home A4; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | mid (-18 dB above 3 kHz, centroid 898 Hz) |
| `vox-ha-air` | vox 'ha-air': open "ha" syllable, about 0.21 s, a growl under it, breath-led; home A4; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | mid (-18 dB above 3 kHz, centroid 990 Hz) |
| `vox-hu-air` | vox 'hu-air': closed rounded "hu", about 0.19 s, formants a little lower, breath-led; home A4; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | mid (-18 dB above 3 kHz, centroid 948 Hz) |
| `vox-huh-air` | vox 'huh-air': closed "huh", about 0.15 s, breath-led; home A4; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | mid (-15 dB above 3 kHz, centroid 1192 Hz) |
| `vox-breath` | vox 'breath': sharp breath in (unpitched); home C4; 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | bright (-6 dB above 3 kHz, centroid 2480 Hz) |
| `vox-pant` | vox 'pant': short pant, in and out by turns, about 0.1 s (unpitched); home C4; 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | bright (-7 dB above 3 kHz, centroid 1957 Hz) |
| `vox-out` | vox 'out': breath out, a breathy "hh" (unpitched); home C4; 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | bright (-5 dB above 3 kHz, centroid 2581 Hz) |
| `vox-grunt` | vox 'grunt': short effort grunt, its mouth roughened (unpitched; write it low for a heavy grunt); home C4; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken) | mid (-18 dB above 3 kHz, centroid 729 Hz) |
| `vox-chuckle` | vox 'chuckle': low, rounded creature chuckle, its mouth roughened and fast-changing, about 0.4 s; home A3; OpenGameArt: Monster Sound Effects Pack (Ogrebane): CC0 1.0 | dark (-36 dB above 3 kHz, centroid 322 Hz) |
| `vox-hiss` | vox 'hiss': hiss, "sh" or "ss" (unpitched); home C4; 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | bright (-0 dB above 3 kHz, centroid 6395 Hz) |
| `vox-yell` | vox 'yell': big forceful male shout on an open vowel ("ha!"), an effect; home F#4; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken) | mid (-18 dB above 3 kHz, centroid 992 Hz) |
| `vox-yell-ho` | vox 'yell-ho': big male shout on a rounder vowel ("ho!"), an effect; home F#4; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken) | mid (-22 dB above 3 kHz, centroid 567 Hz) |
| `vox-shout` | vox 'shout': longer high male battle shout, an effect; home F#5; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken) | mid (-22 dB above 3 kHz, centroid 850 Hz) |
| `vox-squeal` | vox 'squeal': high cartoon squeal bent upward (a scream resampled up to D6 and bent about 5 semitones up over its 0.6 s), an effect; home D6; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken) | bright (-9 dB above 3 kHz, centroid 1976 Hz) |
| `vox-laugh` | vox 'laugh': "ha-ha-ha" laugh, about 2 s, an effect (write it lower for a slower, deeper laugh); home E4; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken) | mid (-16 dB above 3 kHz, centroid 528 Hz) |
| `vox-hey` | vox 'hey': growled, distorted "hey!" call (female death-metal voice, unpitched); home C4; 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | bright (-12 dB above 3 kHz, centroid 1243 Hz) |
| `vox-argh` | vox 'argh': growled, distorted "argh" or "ugh" (unpitched); home C4; 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | bright (-13 dB above 3 kHz, centroid 998 Hz) |
| `vox-growl` | vox 'growl': creature growl, low and rough (unpitched); home C4; OpenGameArt: Monster Sound Effects Pack (Ogrebane): CC0 1.0 | dark (-30 dB above 3 kHz, centroid 317 Hz) |

### talk: the talking instrument (written A2 to A5, best A3 to A5)

| id | what | sounds |
|---|---|---|
| `talk-ho` **(default)** | talk, ho: held "ho"; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | bright (-14 dB above 3 kHz, centroid 968 Hz) |
| `talk-hu` | talk, hu: held "hu"; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | mid (-15 dB above 3 kHz, centroid 892 Hz) |
| `talk-ha` | talk, ha: held "ha"; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | bright (-13 dB above 3 kHz, centroid 1225 Hz) |
| `talk-huh` | talk, huh: held closed "huh"; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | bright (-13 dB above 3 kHz, centroid 1221 Hz) |
| `talk-hoha` | talk, hoha: "ho" opening to "ha" at mid-note; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | bright (-14 dB above 3 kHz, centroid 1113 Hz) |
| `talk-hohu` | talk, hohu: "ho" closing to "hu" at mid-note; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | bright (-14 dB above 3 kHz, centroid 957 Hz) |
| `talk-breath` | talk, breath: a whispered vowel, breath only (synthesized); our own code | dark (-47 dB above 3 kHz, centroid 614 Hz) |
| `talk-chuckle` | talk, chuckle: low laugh made by a machine: uneven growled pulses and half-voiced breaths, speeding up; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | bright (-10 dB above 3 kHz, centroid 1569 Hz) |
| `talk-tear` | talk, tear: rising tear: the voice climbs an octave and strains, a second rough pitch and air rise, loudest where least stable; OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | bright (-6 dB above 3 kHz, centroid 2482 Hz) |
| `talk-ho-bright` | talk, ho-bright: held "ho", bright and clean (a high answer); OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | mid (-19 dB above 3 kHz, centroid 941 Hz) |
| `talk-hu-bright` | talk, hu-bright: held "hu", bright and clean (a high answer); OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | mid (-22 dB above 3 kHz, centroid 976 Hz) |
| `talk-ha-bright` | talk, ha-bright: held "ha", bright and clean (a high answer); OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | mid (-20 dB above 3 kHz, centroid 1127 Hz) |
| `talk-huh-bright` | talk, huh-bright: held closed "huh", bright and clean (a high answer); OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | mid (-19 dB above 3 kHz, centroid 859 Hz) |
| `talk-hoha-bright` | talk, hoha-bright: "ho" opening to "ha" at mid-note, bright and clean (a high answer); OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | mid (-19 dB above 3 kHz, centroid 901 Hz) |
| `talk-hohu-bright` | talk, hohu-bright: "ho" closing to "hu" at mid-note, bright and clean (a high answer); OpenGameArt: male gruntyelling sounds (HaelDB): CC0 1.0 (dual OGA-BY 3.0 / CC0; CC0 taken); 272 Merry Orks v1.001 (Karoryfer Samples): CC0 1.0 | mid (-21 dB above 3 kHz, centroid 986 Hz) |

<!-- voices4: end -->
<!-- gaps5: start -->
## Kit gaps: nylon guitar, solo strings with slides, the drop voice, new arts, Spanish and ensemble percussion, band hits and effects (SPEC-GAPS.md)

Clips as above: 8 s at 154 bpm, dry, level-matched within each part (melodic: scale, held note at three velocities, a run of sixteenths, on each art; hits: a velocity ladder). The hits play in any kit.

### ngtr: nylon guitar (written E2 to B5)

| id | what | sounds |
|---|---|---|
| `ngtr-legato` **(default)** | nylon guitar, legato: rings for the written length (Iowa, three dynamics, strings taken in turn); University of Iowa MIS: Guitar (Lawrence Fritts, Electronic Music Studios): free for any use, "without restrictions" (MIS page) | mid (-24 dB above 3 kHz, centroid 369 Hz), fast attack, short |
| `ngtr-short` | nylon guitar, short: damped (Iowa); University of Iowa MIS: Guitar (Lawrence Fritts, Electronic Music Studios): free for any use, "without restrictions" (MIS page) | dark (-25 dB above 3 kHz, centroid 343 Hz), fast attack, short |
| `ngtr-palm` | nylon guitar, palm: choked after about 0.2 s (Iowa); University of Iowa MIS: Guitar (Lawrence Fritts, Electronic Music Studios): free for any use, "without restrictions" (MIS page) | dark (-56 dB above 3 kHz, centroid 318 Hz), fast attack, short |
| `ngtr-strum` | nylon guitar, strum: chord notes spread 14 ms apart low to high (Iowa); University of Iowa MIS: Guitar (Lawrence Fritts, Electronic Music Studios): free for any use, "without restrictions" (MIS page) | mid (-24 dB above 3 kHz, centroid 369 Hz), fast attack, short |
| `ngtr-fp` | nylon guitar, fp: FreePats Spanish classical guitar, one dynamic; FreePats Spanish Classical Guitar 2019-06-18: CC0 1.0 | dark (-27 dB above 3 kHz, centroid 375 Hz), fast attack, fades |

### vlnsolo: solo violin (slides) (written G3 to C7)

| id | what | sounds |
|---|---|---|
| `vlnsolo-legato` **(default)** | solo violin (slides), legato: one bowed line: a note touching the last crossfades into it, no new bow; Sonatina Symphonic Orchestra 4.0: CC Sampling Plus 1.0 | bright (-9 dB above 3 kHz, centroid 1528 Hz), slow attack (365 ms), holds |
| `vlnsolo-slide` | solo violin (slides), slide: glides from the previous note over 0.3 s (or 40% of the note), then arrives; Sonatina Symphonic Orchestra 4.0: CC Sampling Plus 1.0 | bright (-9 dB above 3 kHz, centroid 1488 Hz), slow attack (370 ms), holds |
| `vlnsolo-short` | solo violin (slides), short: SSO staccato; Sonatina Symphonic Orchestra 4.0: CC Sampling Plus 1.0 | bright (-10 dB above 3 kHz, centroid 1528 Hz), medium attack (75 ms), short |

### vcsolo: solo cello (slides) (written C2 to A5)

| id | what | sounds |
|---|---|---|
| `vcsolo-legato` **(default)** | solo cello (slides), legato: one bowed line: a note touching the last crossfades into it, no new bow; Sonatina Symphonic Orchestra 4.0: CC Sampling Plus 1.0 | mid (-22 dB above 3 kHz, centroid 772 Hz), slow attack (190 ms), holds |
| `vcsolo-slide` | solo cello (slides), slide: glides from the previous note over 0.3 s (or 40% of the note), then arrives; Sonatina Symphonic Orchestra 4.0: CC Sampling Plus 1.0 | mid (-22 dB above 3 kHz, centroid 828 Hz), slow attack (185 ms), holds |
| `vcsolo-slide-long` | solo cello (slides), slide-long: a slower glide: 0.7 s (or 70% of the note); Sonatina Symphonic Orchestra 4.0: CC Sampling Plus 1.0 | mid (-22 dB above 3 kHz, centroid 811 Hz), slow attack (185 ms), holds |
| `vcsolo-short` | solo cello (slides), short: SSO staccato; Sonatina Symphonic Orchestra 4.0: CC Sampling Plus 1.0 | mid (-22 dB above 3 kHz, centroid 611 Hz), medium attack (45 ms), short |

### growl: the drop voice (synthesized) (written E1 to C4)

| id | what | sounds |
|---|---|---|
| `growl-grind` **(default)** | the drop voice (synthesized), grind: low beating buzz driven harder through the note into a tear, dead stop; our own synthesis and processing: ours | mid (-23 dB above 3 kHz, centroid 405 Hz), fast attack, holds |
| `growl-hold` | the drop voice (synthesized), hold: the grind frayed out over 0.12 s after the note; our own synthesis and processing: ours | mid (-21 dB above 3 kHz, centroid 432 Hz), fast attack, holds |
| `growl-knock` | the drop voice (synthesized), knock: one hollow object struck: hard front, pitch drop, short noisy tail, silence before the next (max 0.11 s); our own synthesis and processing: ours | mid (-17 dB above 3 kHz, centroid 962 Hz), fast attack, short |
| `growl-bark` | the drop voice (synthesized), bark: short low bark, choked before it opens (about 0.3 s); our own synthesis and processing: ours | mid (-23 dB above 3 kHz, centroid 519 Hz), fast attack, short |
| `growl-yell` | the drop voice (synthesized), yell: scrape first, buzz through it, "a" into a narrower "i", the top breaking, cut on a tear; our own synthesis and processing: ours | bright (-9 dB above 3 kHz, centroid 1407 Hz), slow attack (175 ms), short |
| `growl-shout` | the drop voice (synthesized), shout: two-stage call: low "wo", then the resonances sweep up to "ai"; our own synthesis and processing: ours | mid (-17 dB above 3 kHz, centroid 740 Hz), fast attack, holds |
| `growl-sub` | the drop voice (synthesized), sub: plain sine bass gated with the note; our own synthesis and processing: ours | dark (-75 dB above 3 kHz, centroid 142 Hz), fast attack, holds |

### new arts on existing parts (write the part with this art; level-matched within each part only)

| id | what | sounds |
|---|---|---|
| `rgtr-heavy-gaps5` | distorted rhythm guitar, heavy: the take plus a harder, darker second take, the nasal ring notched out; as rgtr's own entries | dark (-25 dB above 3 kHz, centroid 301 Hz), medium attack (45 ms), fades |
| `rgtr-heavy-palm-gaps5` | distorted rhythm guitar, heavy-palm: heavy, palm-muted, the crunch ringing 30% past the pick; as rgtr's own entries | dark (-29 dB above 3 kHz, centroid 282 Hz), medium attack (40 ms), short |
| `rgtr-chug-gaps5` | distorted rhythm guitar, chug: low mute held half-muted to the next pick: a coarse buzz between picks, choked after the drive; as rgtr's own entries | bright (-11 dB above 3 kHz, centroid 1354 Hz), medium attack (35 ms), fades |
| `tpt-marc-ease-gaps5` | trumpet, marc-ease: marc-long with each onset eased: 7 dB down, back over about 60 ms; as tpt's own entries | bright (-6 dB above 3 kHz, centroid 2442 Hz), medium attack (40 ms), holds |
| `vc-harm-gaps5` | cellos, harm: SSO section harmonics: thin, glassy; Sonatina Symphonic Orchestra 4.0: CC Sampling Plus 1.0 | mid (-16 dB above 3 kHz, centroid 1385 Hz), slow attack (495 ms), holds |
| `vla-harm-gaps5` | violas, harm: SSO section harmonics: thin, glassy; Sonatina Symphonic Orchestra 4.0: CC Sampling Plus 1.0 | bright (-4 dB above 3 kHz, centroid 2771 Hz), slow attack (330 ms), holds |
| `vln1-harm-gaps5` | violins 1, harm: SSO section harmonics: thin, glassy; Sonatina Symphonic Orchestra 4.0: CC Sampling Plus 1.0 | bright (-0 dB above 3 kHz, centroid 4239 Hz), slow attack (405 ms), fades |

### gaps5 hits (play in any kit)

| id | what | sounds |
|---|---|---|
| `hit-gaps5-taiko` | taiko: big low ensemble drum: stick attack, hand-drum body and concert bass drum boom, three players about 15 ms apart; Big Rusty Drums 1.100 (Karoryfer Samples): CC0 1.0; Gogodze Phu Vol I v1.001 (Karoryfer Samples): CC0 1.0; Versilian Community Sample Library (VCSL): CC0 1.0 | dark (-42 dB above 3 kHz, centroid 130 Hz), long ring, +16 dB soft to hard |
| `hit-gaps5-taikomid` | taikomid: higher ensemble drum (toms and bobobo tenor), three players; Big Rusty Drums 1.100 (Karoryfer Samples): CC0 1.0; Gogodze Phu Vol I v1.001 (Karoryfer Samples): CC0 1.0; Versilian Community Sample Library (VCSL): CC0 1.0 | dark (-35 dB above 3 kHz, centroid 199 Hz), medium ring, +11 dB soft to hard |
| `hit-gaps5-taikoens` | taikoens: the low and mid drums together, six players spread over about 26 ms: the biggest hit; Big Rusty Drums 1.100 (Karoryfer Samples): CC0 1.0; Gogodze Phu Vol I v1.001 (Karoryfer Samples): CC0 1.0; Versilian Community Sample Library (VCSL): CC0 1.0 | dark (-39 dB above 3 kHz, centroid 136 Hz), long ring, +11 dB soft to hard |
| `hit-gaps5-taikoflam` | taikoflam: the low ensemble with a grace stroke 45 to 60 ms before the hit (the main stroke is on time); Big Rusty Drums 1.100 (Karoryfer Samples): CC0 1.0; Gogodze Phu Vol I v1.001 (Karoryfer Samples): CC0 1.0; Versilian Community Sample Library (VCSL): CC0 1.0 | dark (-41 dB above 3 kHz, centroid 124 Hz), medium ring, +8 dB soft to hard |
| `hit-gaps5-cajon` | cajon: cajon, centre (bass); Gogodze Phu Vol I v1.001 (Karoryfer Samples): CC0 1.0 | dark (-31 dB above 3 kHz, centroid 133 Hz), tight, +13 dB soft to hard |
| `hit-gaps5-cajonslap` | cajonslap: cajon, edge (slap); Gogodze Phu Vol I v1.001 (Karoryfer Samples): CC0 1.0 | bright (-11 dB above 3 kHz, centroid 1061 Hz), tight, +13 dB soft to hard |
| `hit-gaps5-framedrum` | framedrum: large frame drum, open; Versilian Community Sample Library (VCSL): CC0 1.0 | dark (-25 dB above 3 kHz, centroid 193 Hz), medium ring, +23 dB soft to hard |
| `hit-gaps5-framedrumhi` | framedrumhi: small frame drum, open; Versilian Community Sample Library (VCSL): CC0 1.0 | mid (-23 dB above 3 kHz, centroid 458 Hz), medium ring, +15 dB soft to hard |
| `hit-gaps5-framemute` | framemute: large frame drum, muted; Versilian Community Sample Library (VCSL): CC0 1.0 | mid (-20 dB above 3 kHz, centroid 427 Hz), tight, +14 dB soft to hard |
| `hit-gaps5-darbuka` | darbuka: darbuka doum (low); FreePats World Percussion 2020-09-05: CC0 1.0 | mid (-19 dB above 3 kHz, centroid 384 Hz), medium ring, +10 dB soft to hard |
| `hit-gaps5-darbukatak` | darbukatak: darbuka tek (high, dry); FreePats World Percussion 2020-09-05: CC0 1.0 | mid (-19 dB above 3 kHz, centroid 776 Hz), tight, +15 dB soft to hard |
| `hit-gaps5-castanet` | castanet: castanets, one stroke (16 takes); FreePats World Percussion 2020-09-05: CC0 1.0 | bright (-7 dB above 3 kHz, centroid 2880 Hz), tight, +11 dB soft to hard |
| `hit-gaps5-castroll` | castroll: castanet roll: four light strokes then an accent about 0.13 s after the hit's time; FreePats World Percussion 2020-09-05: CC0 1.0 | bright (-7 dB above 3 kHz, centroid 3021 Hz), tight, +15 dB soft to hard |
| `hit-gaps5-jingle` | jingle: sleigh bells, one shake; VSCO 2 Community Edition: CC0 1.0 | bright (-0 dB above 3 kHz, centroid 8980 Hz), medium ring, +11 dB soft to hard |
| `hit-gaps5-fingercym` | fingercym: finger cymbal, a ringing tink; Versilian Community Sample Library (VCSL): CC0 1.0 | bright (-1 dB above 3 kHz, centroid 5583 Hz), long ring, +10 dB soft to hard |
| `hit-gaps5-ratchet` | ratchet: ratchet, one crank (about 1.5 s of clicks); VSCO 2 Community Edition: CC0 1.0 | bright (-0 dB above 3 kHz, centroid 6917 Hz), tight, +5 dB soft to hard |
| `hit-gaps5-ratchetroll` | ratchetroll: fast ratchet roll, about 1 s; VSCO 2 Community Edition: CC0 1.0 | bright (-0 dB above 3 kHz, centroid 7147 Hz), medium ring, +13 dB soft to hard |
| `hit-gaps5-bkick` | bkick: electronic kick with a hard short thud and chest on its front, tail gone by about 150 ms (three in 125 ms stay separate); our own synthesis and processing: ours; Big Rusty Drums 1.100 (Karoryfer Samples): CC0 1.0 | mid (-23 dB above 3 kHz, centroid 195 Hz), tight, +14 dB soft to hard |
| `hit-gaps5-bkickland` | bkickland: the landing kick: bkick over a longer low boom and the low half of an impact, about 0.6 s; our own synthesis and processing: ours; Big Rusty Drums 1.100 (Karoryfer Samples): CC0 1.0; Gogodze Phu Vol I v1.001 (Karoryfer Samples): CC0 1.0 | dark (-29 dB above 3 kHz, centroid 124 Hz), medium ring, +15 dB soft to hard |
| `hit-gaps5-bsnare` | bsnare: electronic clap over a dry lower snare, a wide tearing noise burst opening just after contact, gone by about 0.25 s; our own synthesis and processing: ours; VSCO 2 Community Edition: CC0 1.0 | bright (-8 dB above 3 kHz, centroid 1594 Hz), tight, +16 dB soft to hard |
| `hit-gaps5-taikohard` | taikohard: the taiko with a short kick front, its room trimmed to 0.7 s (for fast volleys); Big Rusty Drums 1.100 (Karoryfer Samples): CC0 1.0; Gogodze Phu Vol I v1.001 (Karoryfer Samples): CC0 1.0; Versilian Community Sample Library (VCSL): CC0 1.0; our own synthesis and processing: ours | dark (-30 dB above 3 kHz, centroid 159 Hz), medium ring, +12 dB soft to hard |
| `hit-gaps5-sdroll` | sdroll: side-drum roll crescendo over one bar at 160 bpm (1.5 s), soft to loud; VSCO 2 Community Edition: CC0 1.0 | mid (-16 dB above 3 kHz, centroid 454 Hz), medium ring, +25 dB soft to hard |
| `hit-gaps5-sdroll2` | sdroll2: side-drum roll crescendo over two bars at 160 bpm (3 s); VSCO 2 Community Edition: CC0 1.0 | mid (-16 dB above 3 kHz, centroid 439 Hz), medium ring, +26 dB soft to hard |
| `hit-gaps5-tamb` | tamb: tambourine hit; VSCO 2 Community Edition: CC0 1.0 | bright (-0 dB above 3 kHz, centroid 7754 Hz), medium ring, +15 dB soft to hard |
| `hit-gaps5-shimmer` | shimmer: fine metal shimmer: soft sleigh-bell and tambourine strokes overlapped into a thin swish, about 0.5 s; VSCO 2 Community Edition: CC0 1.0 | bright (-0 dB above 3 kHz, centroid 9050 Hz), medium ring, +13 dB soft to hard |
| `hit-gaps5-crankwide` | crankwide: ratchet crank with a lower mechanical click under it and a wide air wash after; VSCO 2 Community Edition: CC0 1.0 | bright (-0 dB above 3 kHz, centroid 6814 Hz), medium ring, +7 dB soft to hard |
| `hit-gaps5-ratchetrun` | ratchetrun: one ratchet run pitched down (catches heard lower), 0.45 s, closed by a hard latch; VSCO 2 Community Edition: CC0 1.0 | bright (-1 dB above 3 kHz, centroid 4584 Hz), tight, +11 dB soft to hard |
| `hit-gaps5-intake` | intake: rough suction for 160 bpm: rises over 0.75 s (two beats) and stops dead; place it two beats before the impact; our own synthesis and processing: ours | bright (-8 dB above 3 kHz, centroid 1867 Hz), tight, +11 dB soft to hard |
| `hit-gaps5-airwide` | airwide: wide reverse air for 160 bpm: rises over 3 s (two bars), dark at first, stops dead; place it two bars before the impact; our own synthesis and processing: ours | bright (-0 dB above 3 kHz, centroid 7744 Hz), tight, +36 dB soft to hard |
| `hit-gaps5-intakelong` | intakelong: rough suction for 160 bpm over a whole bar (1.5 s), the breath audible from early on; stops dead; place it a bar before the impact; our own synthesis and processing: ours | bright (-6 dB above 3 kHz, centroid 2152 Hz), medium ring, +46 dB soft to hard |
| `hit-gaps5-crashwash` | crashwash: the crash as a spreading wash: faded in over 0.25 s, darker and wider than the crash; play it just after a big arrival; VSCO 2 Community Edition: CC0 1.0 | bright (-2 dB above 3 kHz, centroid 3092 Hz), medium ring, +14 dB soft to hard |

<!-- gaps5: end -->
## Credits

Entries carry their own credit line. Packs that require one:

- Sonatina Symphonic Orchestra 4.0 (CC Sampling Plus 1.0): Sonatina Symphonic Orchestra, created by Mattias Westlund, continued at github.com/peastman/sso; CC Sampling Plus 1.0, https://creativecommons.org/licenses/sampling+/1.0/
- DrumGizmo DRSKit v1.0, SFZ port (CC BY 4.0): DRSKit by the DrumGizmo team (Lars Muldjord, Bent Bisballe Nyeng) and Jes Eiler of DRSDrums, SFZ port by kinwie; CC BY 4.0, https://creativecommons.org/licenses/by/4.0/
- DrumGizmo MuldjordKit v1.0, SFZ port (CC BY 4.0): MuldjordKit by Lars Muldjord (DrumGizmo), SFZ port by kinwie; CC BY 4.0, https://creativecommons.org/licenses/by/4.0/

Everything else is CC0, MIT or GPL with the output ours: no credit required (courtesy lines in catalogue.json).
