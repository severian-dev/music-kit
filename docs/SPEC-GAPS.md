# More parts: nylon guitar, solo violin and cello with slides, the drop voice, Spanish and ensemble percussion, band hits and effects

Four parts, thirty-one drum and effect hits, a harmonics art for the string sections and more arts on the rhythm guitar and the trumpet. Write them like any other part or hit, in the same
`[part, pitch, bar, beat, beats, vel, shape, art]` and `[hit, bar, beat, vel]` forms. They work in every instrument set, and the hits play in any kit.

## ngtr: nylon guitar

A classical guitar, recorded at three dynamics, each note on up to three strings; the renderer takes the strings in turn, so a repeated
note never sounds twice the same. Range E2 to B5. Velocity picks the dynamic (under 0.4 soft, 0.4 to 0.75 medium, over 0.75 hard) and
sets level inside it. A note sounds for its written length and lets go over 0.3 s: write the length you want it to ring.

| art | what you hear | use it for |
|---|---|---|
| `legato` (default) | a plucked note ringing for its written length | arpeggios, melody, held bass |
| `short` | damped: about half the written length | quick picked figures, staccato chords |
| `palm` | choked after about 0.2 s, dark | muted pulses under a line |
| `strum` | notes that start together are spread 14 ms apart, low string first | brushed chords (write every chord note with `strum`) |
| `strumup` | the same, high string first | the up-stroke after a `strum` |
| `fp`, `fp-short` | a second guitar (FreePats Spanish classical): one dynamic, a little noisier and wider | doubling a line, or an answer phrase in a different colour |

A fast arpeggio at 160 bpm works in sixteenths at vel 0.55 to 0.75 with an accent (0.85 to 0.95) on the first note of each cell, as in
`ngtr-arp.mp3`. Keep bass notes under the melody at least a fifth apart below G3; under E2 nothing sounds.

## vlnsolo, vcsolo: solo violin and solo cello, with slides

One player each (SSO's solo violin and solo cello), played as one bowed line. Ranges: violin G3 to C7 (nothing sampled above C7),
cello C2 to A5. Velocity and the note's shape set the bow (dynamics move through the note: `swell`, `cresc`, `dim` work as for the
section strings).

A note that starts within a tenth of a beat of the previous note's end is joined to it: no new bow attack, the old note fades as the new
one comes in. Leave a gap (an eighth or more) for a fresh bow. Notes that start together sound together (double stops), but these are
soloists: keep to one line.

| art | what you hear | use it for |
|---|---|---|
| `legato` (default) | the joined line above; a first note gets a bowed attack | melody, long lines |
| `slide` | the pitch glides from the previous note to this one over 0.3 s (or 40% of the note, if shorter): it waits about a third of that time, then travels faster and eases onto the pitch; the bow lightens through the shift and the new note blooms in over 0.18 s with no second attack | expressive slides between melody notes, the 2:26 break |
| `slide-long` | a slower glide: 0.7 s (or 70% of the note) | a wailing slide up to a held note, or a fall |
| `short` | a detached staccato stroke | punctuations, quick repeated notes |

`slide` needs a note before it, joined (see above): the slide starts from that note's pitch; without one it plays as `legato`. Slides
work best over a fourth or less and reach an octave at most (a wider one glides an octave and jumps the rest). A slide down from a long
note to a short one reads as a fall.

## growl: the drop voice

A synthesized low voice for the drops (1:58, 2:55): a beating, driven buzz shaped by vowel resonances, a clean centred bass under it, and
real silence between notes. Range E1 to C4; write the lead gestures from G1 to C3. Velocity drives it harder as well as louder. It sits
centred and close (little reverb); only its top above 1.2 kHz is widened. Each art is its own gesture, so pick the art for the gesture,
not the note length:

| art | what you hear | use it for |
|---|---|---|
| `grind` (default, also `legato`) | a low beating buzz driven harder through the note: the vowel opens from "o" to "a", a rasp and torn noise come in over the second half; dead stop at the note's end | the tearing held note at the top of a drop phrase |
| `hold` | the same, but frayed out over 0.12 s after the note's end | a held note that should hang a moment before the hole |
| `knock` | one hollow object struck: a hard front, a sharp pitch drop into a short noisy hollow tail (a different hollow each time), silence before the next; at most 0.11 s whatever the written length | fast flurries: write 32nds or 16ths of 0.1 beats, eight or ten in a row |
| `bark` | a short low bark whose vowel starts to open and is choked shut, about 0.3 s whatever the written length | the first, short call ("ow") |
| `yell` | a scrape with no pitch first, the buzz coming up through it, an open "a" turning into a narrower "i" with a step up, the top breaking in and out, cut on a tear; plays the written length (cut a little before its end) | the reply after a bark ("grr-YAI"), about 1.75 beats |
| `shout` | the older two-stage call: a low "wo" for 40% of the note, then the resonances sweep up to "ai" as the pitch leaps a minor third | a longer call where the yell's scrape is too much |
| `sub` | a plain sine bass with a little second harmonic, gated with the note | the clean low bass under the voice: write it on the same downbeats, a step lower in velocity |

Write the clean low bass as `sub` notes under the gestures rather than another bass part: it stops with the voice, so the holes stay
silent. Default mix -6 dB, centred.

## rgtr: heavy arts on the rhythm guitar

Three arts on the existing distorted rhythm guitar (`rgtr`), for the metal guitar at 1:58 and 2:55:

| art | what you hear | use it for |
|---|---|---|
| `heavy` | the guitar's own take plus a second one picked harder and darker, the amp's nasal ring near 2.3 kHz notched out, a little low-mid lift | open accents and power chords |
| `heavy-palm` | the same, palm-muted, the crunch ringing 30% past the pick | the older muted stroke |
| `chug` | a different low mute: each pick held and half-muted to the next pick, driven harder, choked after the drive, so a coarse string buzz sustains between close picks; a little of the plain palm pick on top | fast muted 16ths between open accents |

## tpt: art `marc-ease`

The trumpet's accented long note (`marc-long`) with its first instant eased: the level starts 7 dB down and recovers over about 60 ms,
so the ringing tone carries the accent instead of a hard bark. Use it for the brass tune's peaks (1:15, 2:37), with horns and
trombones a third, sixth or octave below on their usual arts.

## Using the existing flute for the break's answer

No new sound: the 2:25 break's soft answer to the cello is the section flute (`fl`), `legato`, at about 0.42 velocity, with `swell` on
notes of two beats or more, placed in the cello's gaps.

## String harmonics: art `harm` on vln1, vln2, vla, vc

The sections' natural harmonics (SSO): a thin, glassy, airy tone at the written pitch, for the tense high string sound before a drop.
Velocity and shape move it like the section's legato (`cresc` builds it). It sits about 3 dB under the section's legato on the same
note. Sampled ranges: violins G3 to C7, violas C3 to C6, cellos C2 to C#5; nothing sounds outside them.

## Hits

All thirty-one play in any kit (power, orchestra, MuldjordKit and the rest). Each has four velocity layers and one to eight takes per
layer, chosen at random.

| hit | what you hear |
|---|---|
| `taiko` | big low ensemble drum: stick attack, deep body and a concert bass drum boom, three players about 15 ms apart |
| `taikomid` | higher ensemble drum, three players |
| `taikoens` | the low and mid drums together, six players: the biggest hit, for downbeats and the end of a volley |
| `taikoflam` | the low ensemble with a grace stroke 45 to 60 ms before the hit (the main stroke is on time) |
| `cajon` | cajon, centre: a dry bass thump |
| `cajonslap` | cajon, edge: a bright slap; a new cajon stroke cuts the last one |
| `framedrum` | large frame drum, open: a deep, ringing hand drum |
| `framedrumhi` | small frame drum, open |
| `framemute` | large frame drum, muted |
| `darbuka` | darbuka doum: low, round |
| `darbukatak` | darbuka tek: high, dry, sharp |
| `castanet` | castanets, one stroke |
| `castroll` | castanet roll: four light strokes from the hit's time, then an accent about 0.13 s later (write it a sixteenth before the beat you want accented at 120 bpm, a triplet eighth before at 160) |
| `jingle` | sleigh bells, one shake |
| `fingercym` | finger cymbal, a ringing tink |
| `ratchet` | a ratchet, one crank: about 1.5 s of clicks |
| `ratchetroll` | a fast ratchet roll, about 1 s |
| `bkick` | the drop and groove kick: electronic kick with a short grainy skin front, a hard short thud and chest; its tail gone by about 150 ms, so three in 125 ms stay separate |
| `bkickland` | the landing: bkick over a long low boom, the taiko ensemble's body and a wide dark room, about 0.6 s plus room; for the downbeat after a run of kicks |
| `bsnare` | a dry lower snare with the electronic clap 7 dB back and 3 ms late, a wide tearing noise burst opening just after contact, gone by about 0.25 s |
| `taikohard` | the taiko with a short kick front, its room trimmed to 0.7 s: the pickups of fast volleys (keep `taiko` or `taikoens` on the accents) |
| `sdroll` | a side-drum roll crescendo over one bar at 160 bpm (1.5 s), soft to loud, about 18 dB: write it on beat 1 of the bar before the arrival |
| `sdroll2` | the same over two bars (3 s) |
| `tamb` | tambourine, one hit |
| `shimmer` | a fine metal shimmer: soft sleigh-bell and tambourine strokes overlapped into a thin swish, about 0.5 s |
| `crankwide` | a ratchet crank with a lower mechanical click under it and a wide air wash after: the snap into a rise |
| `ratchetrun` | one ratchet run pitched down (the catches heard lower), thinning out into two low dark catches and a hard latch, 0.45 s |
| `intake` | rough suction rising over two beats at 160 (0.75 s), stopping dead: write it two beats before the impact |
| `intakelong` | the same over a whole bar (1.5 s), the breath audible from early on: write it on beat 1 of the bar before the impact |
| `airwide` | wide reverse air rising over two bars at 160 (3 s), dark at first, stopping dead: write it two bars before the impact |
| `crashwash` | the crash as a spreading wash: faded in over 0.25 s, darker and wider than `crash`; write it a sixteenth or so after a big arrival, with `crash` itself low or left out |

Taiko volleys: write triplet eighths at 0.7 to 0.9 with `taikoens` on the last note, and a `taikoflam` to start a phrase, as in
`taiko.mp3`. They sit at the level of the standard kick: on top of the kit's kick and toms, lower the toms or the taiko by 0.1 to 0.2
velocity. Castanets carry well at 0.6 to 0.8; a run of sixteenths with an accent every beat (0.85) and the rest at 0.55 is the Spanish
pattern. Jingle and finger cymbal are quiet by design: use them as colour on the off-beats.

The band hits (`bkick`, `bsnare`, `bkickland`) are a drop and groove kit; they go well with the `electro` kit's hat. The effect hits ending in a dead stop (`intake`, `intakelong`, `airwide`) are timed for 160 bpm: their lengths are seconds, not beats.

## Mix

Defaults (change them in the theme's `levels` and `pans` as for any part): nylon guitar -9 dB, slightly right (0.15), close (little
reverb); solo violin -6 dB, slightly left (-0.2), solo cello -6 dB, slightly right (0.2), both further back with the section strings'
reverb. Hits follow the kit's bus.

## Sources

Nylon guitar: University of Iowa Electronic Music Studios, Musical Instrument Samples (free for any use); art `fp`: FreePats Spanish
Classical Guitar (CC0). Solo strings: Sonatina Symphonic Orchestra (CC Sampling Plus 1.0, credit owed, as for the section strings).
Hits: Karoryfer Big Rusty Drums and Gogodze Phu (CC0), Versilian Community Sample Library (CC0), FreePats World Percussion (CC0), VSCO 2
CE (CC0); the band and effect hits are built from these and from the kit's own synthetic hits and effects. `growl` is the kit's own synthesis. Full list in `../CREDITS.md`.
