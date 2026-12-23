# music-kit

Write a song as text files and hear it played by an orchestra, a rock band and synths. There's no program to click around in: notes, drums and the mix are JSON files, and one command turns them into an mp3.

It suits people who like writing scripts, and people who want an AI assistant to write notes they can listen to and correct.

## What you need
- Linux on a 64-bit Intel or AMD computer, or Windows with WSL. Tested on Ubuntu 22.04, 24.04 and 26.04.
- 16 GB of memory.
- About 20 GB of free disk: 9 for the sounds, the rest for the cache.
- A GitHub account that can see this repository.

## Install
```
sudo apt install fluidsynth ffmpeg gcc libc6-dev lv2file guitarix-lv2 musescore-general-soundfont zstd python3-venv gh
gh auth login
gh repo clone severian-dev/music-kit
cd music-kit
./kit setup
```
`./kit setup` checks those packages, makes a Python environment inside the folder, and downloads the sounds from this repository's releases. If a download stops, run it again and it goes on from there.

## Your first song
```
./kit render example
./kit new mysong
./kit render mysong
```
The song lands in `songs/<name>/out/piece.mp3`. Then read `docs/GUIDE.md` (how to work) and `docs/SPEC.md` (the format). `packs/audition/` has a short clip of every sound.

## Using it in music you publish
The songs you make are yours. Three sound libraries ask for a credit line when you use them, and the default orchestra and rock kit are two of them: copy the lines from `CREDITS.md`.

The kit's own code has no open licence yet. Use it to make music, and ask before you pass it on.
