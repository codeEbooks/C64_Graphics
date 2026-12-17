"""listed.py -- what appendix G's written sources say, as they say it.

Copied, not computed: measG.py sets tools/formats.py beside them.

CODEBASE64: the Codebase64 wiki, "C64 grafix files specs list v0.03",
https://codebase64.net/doku.php?id=base:c64_grafix_files_specs_list_v0.03
(read on 16 December 2026): for each program, the load address and the
first and last address of each part, under the page's own names. Art
Studio's entry adds: "Some files are 9002 bytes, some are 9009 bytes -
$4328 might be border color?".

C64WIKI: the C64-Wiki's page on Doodle, https://www.c64-wiki.com/wiki/Doodle
(the same day): the two parts, and the file's size in bytes and in blocks.

VICE 3.10's two writers, src/gfxoutputdrv/koaladrv.c and artstudiodrv.c,
are read from VICE's source itself (measG.py, vice_writers()).
"""

CODEBASE64 = {
    "koala": ("Koala Painter 2", {"load": (0x6000, 0x8710), "Bitmap": (0x6000, 0x7F3F),
                                  "Screen RAM": (0x7F40, 0x8327),
                                  "Color RAM": (0x8328, 0x870F),
                                  "Background": (0x8710, 0x8710)}),
    "ocp": ("Advanced Art Studio 2.0", {"load": (0x2000, 0x471F), "Bitmap": (0x2000, 0x3F3F),
                                        "Screen RAM": (0x3F40, 0x4327),
                                        "Border": (0x4328, 0x4328),
                                        "Background": (0x4329, 0x4329),
                                        "Color RAM": (0x4338, 0x471F)}),
    "art": ("Art Studio 1.0-1.1", {"load": (0x2000, 0x432E), "Bitmap": (0x2000, 0x3F3F),
                                   "Screen RAM": (0x3F40, 0x4327),
                                   "Border": (0x4328, 0x4328)}),
    "dd": ("Doodle", {"load": (0x5C00, 0x7FFF), "Screen RAM": (0x5C00, 0x5FE7),
                      "Bitmap": (0x7000, 0x7F3F)}),
    "fd2": ("FLI Designer 1.1 & 2.0", {"load": (0x3C00, 0x7FFE), "Color RAM": (0x3C00, 0x3FE7),
                                       "Screen RAMs": (0x4000, 0x5FE7),
                                       "Bitmap": (0x6000, 0x7F3F)}),
    "afl": ("AFLI-editor v2.0", {"load": (0x4000, 0x7FFF), "Screen RAMs": (0x4000, 0x5FE7),
                                 "Bitmap": (0x6000, 0x7F3F)}),
}
# the page's names -> formats.py's parts
PART = {"Bitmap": "bitmap", "Screen RAM": "screen", "Screen RAMs": "screens",
        "Color RAM": "colour", "Background": "background", "Border": "border"}

C64WIKI = {"dd": {"Screen-RAM": (0x5C00, 0x5FE7), "Bitmap": (0x6000, 0x7F3F),
                  "bytes": 9216, "blocks": 37}}
