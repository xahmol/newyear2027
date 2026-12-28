# Happy new year 2027

A new year's greeting card for the Ultimate 64 and the Commodore 64 Ultimate,
by Xander Mol ([IDreamtIn8Bits.com](https://www.idreamtin8bits.com)).

![A city by night with fireworks](screenshots/card.png)

A Dutch city by night, loosely inspired by Utrecht and not a true picture of it,
with fireworks that glow and fade, a greeting that scrolls by, and "Auld Lang
Syne" with a voice, an orchestra and bagpipes. The picture fills the whole screen,
borders included: 384 x 256 dots with any of 16 colours on every dot.

## What you need

- An Ultimate 64, Ultimate 64 Elite, Elite II or Commodore 64 Ultimate, PAL or
  NTSC, with firmware that can change the palette (Ultimate 64: 3.15 or later).
- These settings, which `newyear2027.cfg` makes: the REU at 16 MB, the Command
  Interface, "Map Ultimate Audio $DF20-DFFF" and the turbo registers on.

An Ultimate II+ in a real C64 cannot show it: the picture needs the
Ultimate 64's turbo.

## Start it

1. Copy `newyear2027.prg`, `newyear.pcm` and `newyear2027.cfg` to one folder:
   `/SD/idi8b/newyear2027`, `/USB0/idi8b/newyear2027` or
   `/USB1/idi8b/newyear2027`.
2. Run `newyear2027.prg` from the Ultimate's file browser. The Ultimate loads
   `newyear2027.cfg` with it by itself: it makes the settings above and puts the
   sampler left and right in the audio mixer, until the next power-on unless you
   save them. Loading takes a few seconds. Any key ends the card.

At the start the card checks what it needs, a line each: PAL or NTSC, the
Command Interface, the palette, the REU, the sound and the turbo. What is missing is shown
with the setting to change. A bar shows how far the loading is.

## 64 and 48 MHz

The card measures the machine's top speed. At 64 MHz (Elite II, C64 Ultimate)
every dot is shown. At 48 MHz (Ultimate 64, Ultimate 64 Elite) 3 of every 4 are,
so there it uses a second picture, with lines and letters two dots wide:

![The version for 48 MHz](screenshots/card-48mhz.png)

Tested on an Ultimate 64 Elite II with firmware 3.16, at 64 MHz and with its
speed set to 48 MHz; not on an Ultimate 64 or Elite that has 48 MHz as its
maximum. The settings
file was tried on the same machine.

## PAL and NTSC

NTSC has fewer lines, so there the card has a picture of its own: 220 rows high in
place of 256, with the logo and the church tower lower. The fireworks go as fast as on
PAL and stay with the music; the text runs a little faster.

![The version for NTSC](screenshots/card-ntsc.png)

Tested on the same Elite II set to NTSC, at 64 MHz and with its speed set to 48 MHz;
not on a machine sold as NTSC.

## How it works

- **Picture:** Upic, Aleksi Eeben's picture mode: the CPU at turbo speed changes
  the border colour for every dot. That takes 256 raster lines; what moves is
  done in the 55 lines that are left.
- **Scroller:** 2 pixels in every frame; the letters are drawn beforehand and
  come from the REU column by column.
- **Fireworks:** four at most, a colour each. The glow and the fading, the light
  in the sky and the reflections in the water are changes of the palette, sent
  without waiting for the Ultimate's answer.
- **Standing still:** a CIA timer runs in step with the screen, so that a line
  that was caught a cycle late is put right (48 MHz).
- **Sound:** 8 bit stereo from the REU through Ultimate Audio, about 32 kHz.

## Building from source

Needs [Oscar64](https://github.com/drmortalwombat/oscar64) (in `~/oscar64`),
Python 3 with numpy and Pillow, and ffmpeg.

```
git clone --recursive https://github.com/xahmol/newyear2027.git
make            # the program and newyear.pcm, in build/
make deploy     # to the Ultimate's SD card by FTP (address in .env, see .env.example)
make run        # start it there
make zip
```

`tools/picture.py` draws the skyline and the letters, `assets/greeting.txt` is the
text. `make look` runs the frames in a VICE that emulates the Command Interface
and shows pictures and cycle counts; `tools/u64frames.py` and `tools/u64lines.py`
check on the hardware that no frame is missed and no line moves.
`tools/mkmusic.py` made the music, from the recordings below (the orchestra's are
fetched by `tools/getorchestra.py`).

## Credits

- **Upic:** Aleksi Eeben ([CSDb](https://csdb.dk/release/?id=263889)); the 48 MHz
  way of showing it: Christian Gleissner. Through
  [ultimate-uci-oscar64](https://github.com/xahmol/ultimate-uci-oscar64), whose
  first version was by Scott Hutter and Francesco Sblendorio.
- **Oscar64:** drmortalwombat. **Ultimate 64:** Gideon Zweijtzer.
- **Song:** "Auld Lang Syne", words by Robert Burns, sung by Ruth Golding for
  [LibriVox](https://archive.org/details/auld_lang_syne_0902_librivox) (public domain).
- **Orchestra:** [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE),
  Versilian Studios (CC0). **Bagpipe:** IowaSpaceWizard,
  [Freesound](https://freesound.org/s/527278) (CC0).
- **Closing words:** the voice "Alba", from a University of Edinburgh speech
  dataset ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), spoken by Piper.
- **Fireworks' sound:** [rubberduck](https://opengameart.org/node/92774) (CC0).
- **Letters:** Lobster by Impallari Type and Jersey 20 by Sarah Cadigan-Fried
  (SIL Open Font License, in `assets/font/`).

## Use of AI

This card was made with AI. The idea, the choices and the judgement of picture and
sound are mine, and I tested it on the hardware; the program, the drawing of the
skyline, the arrangement of the music and this text were made by Claude (Anthropic)
through Claude Code. Commits made with AI carry a `Co-Authored-By` line.

## Licence

The program and tools: GNU General Public License v3 (`LICENSE`). The recordings
and fonts keep their own licences, above. The idi8b logo is mine and is not part of
the GPL licence.
