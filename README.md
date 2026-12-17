# C64 VIC-II Graphics

*Programming Sprites, Bitmaps, Raster Effects, and Smooth Scrolling on the MOS 6567 and 6569 VIC-II Chips*

by Rohan A. Banerjee and Jorah Sallow · CODE & BOOKS, 2026 · ISBN 9798153574073

The book's publisher: www.codeandbooksweb.com

This is the repository of the book: every program it prints, the scripts that photographed, measured and drew what the book shows, the photographs, and the answers to the Workshops. A listing in the book is a file here, and `verify.py` checks that the file is the program; a number in the book was computed by a script here, from a photograph of VICE's screen or from what VICE's monitor printed.

Chapter 3 of the book, "The graphics lab", shows how to install the tools and use every script, and shows the repository as it stands at the end of that chapter.

To get it:

```
git clone https://github.com/codeEbooks/C64_Graphics.git
```

## What is where

| folder | what it holds |
| --- | --- |
| `ch01` … `ch37` | one folder for each chapter (the list is below) |
| `appA` … `appG` | one folder for each appendix with programs, laid out like a chapter's (appendix H's answers are in `answers`; appendix I, the index, has none) |
| `answers` | the answers to every chapter's Workshop, worked out from its measurements, one module a chapter; `solutions.py` runs them all and writes `answers.txt`, the text of appendix H |
| `day0` | the programs of the first day of work on the book, which `tools/checkup.py` runs again |
| `instr` | the cycle instrument: how many cycles the VIC-II takes from the processor, and where |
| `gallery` | every figure of the book in colour, under its number |
| `tools` | the Python modules every chapter uses; `vicmem.py` draws, from the RAM, the picture the VIC-II must show (chapter 6), in any of the eight combinations of ECM, BMM and MCM and with sprites in front of the picture or behind it (chapter 10), under the border (chapter 14) and multicolour (chapter 15), `sim6502.py` runs a program cycle by cycle, with the VIC-II's bad lines (chapter 23) and what sprites take, expanded ones too (chapter 15), `glyphs.py` turns glyphs drawn as text into bytes and back (chapter 9), multicolour ones too (chapter 10), `mcconv.py` turns a PNG into a multicolour picture in the Koala format and says which cells had too many colours, `rle.py` packs a file and unpacks it (chapter 13), `pack.py` packs a program into pieces, bytes as they are and copies of earlier bytes, and checks that unpacking gives it back (chapter 30), `sprites.py` turns sprites drawn as text into bytes and back (chapter 14), multicolour ones too (chapter 15), `holdjoy.py` photographs a program with a joystick held from power-on (day 0), and with the monitor's commands besides (chapter 16), and `formats.py` reads and writes the picture formats of appendix G and turns one into another |
| `setup` | `setup_build.sh`, which installs the lab on Ubuntu or WSL, and its patch to VICE; it also builds RECOIL's `recoil2png`, which appendix G uses to read the pictures with a program the book did not write |
| `vic.inc`, `stub.inc` | the VIC-II's register names and the start of every program; each chapter folder has its own copy |
| `verify.py` | assembles every program again, and tokenizes every BASIC one with petcat, and compares it, byte for byte |
| `LICENCE` | MIT |

### A chapter's folder

Every chapter folder is laid out the same way, and its scripts run in a chain:

1. `genNN.py` writes the sources, `.asm`, and from chapter 4 the BASIC programs, `.bas`; from chapter 9 also the glyphs the sources include, `.bin`, which `tools/glyphs.py` makes from the glyphs drawn as text in the `.txt` files; from chapter 14 the sprites' shapes too, made by `tools/sprites.py`. From chapter 13 the pictures, `.koa`, packed ones, `.rle`, and a disk image, `.d64`. From chapter 30 a song, `.sid`, which comes as it is from the twin book with its licence beside it, and packed programs, `.pak`, made by `tools/pack.py`. From chapter 31 the game itself is a Python module, `world31.py`, which the generator reads for the map and the demonstration and the measuring script plays pass by pass. ACME and petcat turn the sources into program files, `.prg` and `_bas.prg`.
2. `capNN.py` runs the programs in VICE, with no window, and photographs the screen (`shots/*.png`), each at an exact cycle; VICE's log is kept beside each photograph, what the monitor printed in `shots/*.mon`, from chapter 6 the 64 KB of RAM the monitor saved, in `shots/*.bin`, and from chapter 8 Color RAM as well, in `shots/*_col.bin`. From chapter 31 also traces of whole runs, `shots/trace_*.log`, with every start of a piece of the program and its clock.
3. `measNN.py` reads the photographs and the transcripts and writes every number into `measNN.json`.
4. `figNN.py` prints the figures in grey (`figures/`) and copies the originals to `gallery/chNN`.

The book takes its numbers from the JSON file. The first lines of every script say how to run it.

What is not here: the ROMs of the C64, which come with VICE and belong to their owners; the scripts read them from VICE's installation when they need them.

### The chapters

| folder | chapter |
| --- | --- |
| | **Part I: Before the first pixel** |
| `ch01` | 1. What a picture is: the beam, the frame, the pixel, and the bit |
| `ch02` | 2. Meet the VIC-II: forty-seven registers, five modes, eight sprites |
| `ch03` | 3. The graphics lab: ACME, VICE, screenshots, and the tools that read them |
| `ch04` | 4. Hello, VIC: the first screen, in BASIC and in machine code |
| | **Part II: The screen** |
| `ch05` | 5. The frame, measured: lines, cycles, border, and window |
| `ch06` | 6. Where the VIC-II looks: banks, $D018, Color RAM, and the $01 port |
| `ch07` | 7. Sixteen colours: luminance, mixing, and two generations of chips |
| `ch08` | 8. Standard character mode: screen codes, text, and fast screen routines |
| `ch09` | 9. Custom characters: redefined sets, tiles, and animation |
| `ch10` | 10. Multicolour and extended background: two more character modes, and three that show nothing |
| `ch11` | 11. Hires bitmap: 320 × 200, plotting, lines, and colour cells |
| `ch12` | 12. Multicolour bitmap: 160 × 200 and four colours per cell |
| `ch13` | 13. Pictures: conversion, formats, compression, and loading |
| | **Part III: Sprites** |
| `ch14` | 14. Sprite fundamentals: shape, pointer, position, colour |
| `ch15` | 15. Multicolour, expansion, and priority |
| `ch16` | 16. Movement and animation: frames, fixed point, and tables |
| `ch17` | 17. Collisions: two registers, and what games do instead |
| `ch18` | 18. How far BASIC can go: POKEs per frame, TI, and where it stops |
| | **Part IV: The raster** |
| `ch19` | 19. The raster interrupt: one line, one handler |
| `ch20` | 20. Split screens: two modes, two character sets, one frame |
| `ch21` | 21. Counting cycles: sixty-three per line, bad lines, and sprite DMA |
| `ch22` | 22. A stable raster: jitter, the double interrupt, and the timer |
| `ch23` | 23. Raster bars and colour effects |
| `ch24` | 24. Opening the borders: top, bottom, and sides |
| `ch25` | 25. One program, three chips: PAL, NTSC, and how to tell |
| | **Part V: Graphics for games** |
| `ch26` | 26. Smooth scrolling: eight pixels, then a copy |
| `ch27` | 27. Scrolling a map: tiles, two screens, and the Color RAM problem |
| `ch28` | 28. Eight directions, a fixed panel, and parallax |
| `ch29` | 29. More than eight sprites: multiplexing |
| | **Part VI: Three complete projects** |
| `ch30` | 30. A demo intro: logo, bars, scroller, and sprites in the border |
| `ch31` | 31. A game screen: a scrolling map, sixteen sprites, and a panel |
| `ch32` | 32. A sprite editor on the C64 |
| | **Part VII: Beyond the limit** |
| `ch33` | 33. FLD, tech-tech, and DYCP: moving what should not move |
| `ch34` | 34. FLI: new colours on every line |
| `ch35` | 35. More colours: sprite overlays, interlace, and mixed modes |
| `ch36` | 36. Dangerous tricks: VSP, line crunch, and sprite stretching |
| `ch37` | 37. Inside the VIC-II: one raster line, rebuilt |

**Before you run `ch36` on a real C64.** VSP, the first of chapter 36's tricks, can change bytes of memory on some real machines, and `ch36/vspbug.prg` is written to show that damage. The book runs these programs in VICE; read the chapter, and its rule for keeping a program safe (`ch36/vspsafe.asm`), before you try them on hardware.
