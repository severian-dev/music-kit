# Making a song

## The loop of work
1. **Start:** `./kit new mysong` copies the example to `songs/mysong/`.
2. **Write:** change the files (`SPEC.md`). For more than a few dozen notes, a small script that writes the JSON is easier to revise than the JSON itself. Use `repeat` for bars that come back.
3. **Check:** `./kit check mysong`. It takes seconds and names each wrong note by file and place.
4. **Render:** `./kit render mysong`.
5. **Listen** to `songs/mysong/out/piece.mp3`, change something, render again.

An AI assistant that can run commands works well here. Give it this folder, ask it to read `docs/SPEC.md` and `docs/GUIDE.md`, and describe the song you want. Then tell it what you hear.

## How long a render takes
- A few seconds to a minute for each new bar, depending on the computer and on how much plays at once. A 60-bar song takes a few minutes on a fast desktop and up to an hour on an old one.
- Every section is cached on its own. After a change to one section's notes, only that section is played and mixed again. After a change under one section of `mix.json`, only its mix is.
- A change to `mix.json`'s top-level fields mixes every section again, but doesn't play the notes again.
- A render can use up to 9 GB of memory. The cache grows; `./kit clean` empties it.

So write in short sections, and try an idea in a one-section song before you build on it.

## What a render writes (`out/`)
- `piece.mp3` and `piece.wav` (24-bit): the song.
- `sections/`: each section on its own.
- `solos-<section>/` (with `--solos <section>`): each instrument of that section alone, at its level in the mix.
- `render.json`: loudness, true peak, where each section starts, each instrument's level against its section's mix, and the step in level at each join.

The render before stays in `out-prev/`, so you can compare.

## Mixing
Leave `mix.json` out at first: the default balance is usable. Then:
- `SPEC-MIX.md` for levels, EQ, one compressor, reverb, delay and rides.
- `SPEC-FX.md` for everything else. It's long; read its contents list, then the sections you need. Section 13 goes from what you hear to what to write.

A loud, clean master to start from:
```
"master": {"fx": [{"type": "clip", "ceiling_db": -2.5, "softness": 0.5}],
           "limiter": {"ceiling_db": -1, "true_peak": true}, "target_lufs": -10}
```
Get size from the arrangement, not from pushing the limiter.

## What makes it sound good on this kit
- **Hold a groove.** Drums that change pattern every bar sound synthetic. Keep a pattern for a phrase, change it at the phrase's end, and make the fill lead somewhere.
- **Move the inner voices.** Chords held as blocks sound flat on this orchestra. Stagger the entries, move a voice, give long notes a `swell`.
- **Give layers lines of their own:** the tune, a counter-melody, a bass line that moves, a rhythmic figure. Mute one: if nobody misses it, cut it.
- **Take turns.** Change who leads every 4 or 8 bars. Silence and a dropped-out bar are dynamics too.
- **Answer.** Give a low statement a high answer. Put figures in the holes the others leave.
- **Vary the velocity.** Notes all at 0.8 sound typed.
- **Mind the lead.** Too loud is tiring, too quiet is lost. Use `--solos` to hear what each part really does.
- **Make room for the kick.** If the low end blurs, let the kick duck the bass (`"duck": {}` in `piece.json`, or a sidechain in `mix.json`).
- **Transitions are events.** A riser, a reverse swell or a pickup into the next section, and a hit on its first beat.

## When something goes wrong
- Songs sound the same on Ubuntu 22.04, 24.04 and 26.04, with one exception: on the newer two, the rhythm guitar (`rgtr`) can sit up to 2.5 dB quieter when it's palm-muted. If you miss it, raise it in `levels`.
- `./kit doctor` says what's missing.
- A failed render prints the end of its log; the whole log is `render.log` in the song's folder.
- If a render dies without an error message, the computer ran out of memory. On Windows, WSL gets half the PC's memory unless you raise it in `.wslconfig`.
