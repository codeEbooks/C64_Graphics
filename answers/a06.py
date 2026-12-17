"""The Workshop of chapter 6: the questions as printed, and the answers,
computed from ch06/meas06.json, gen06.py and tools/vicmem.py. Appendix H
prints the answers."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ch06"))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import gen06 as G               # noqa: E402

QUESTIONS = [
    "Which value of $D018 puts the screen at $0C00 and the characters at $3000, in bank 0?",
    "A program in bank 2 sets $D018 to $25. Where are the screen and the characters, and "
    "what do the characters look like?",
    "$DD00 reads $97 and a program wants bank 3. Which value does it store, written the "
    "right way?",
    "After the wrong store, bank.prg read $C3 back from $DD00, not the $03 it wrote. Where "
    "do bits 6 and 7 come from?",
    "How many of the eight places for a character set in bank 2 can hold a font of a "
    "program's own, and which are they?",
    "In fonts.prg the bitmap at $0000 showed the character ROM in part of the window. "
    "From which cell on, and why there?",
    "A sprite pointer holds 13. Where is the shape in bank 0, and in bank 3?",
    "In map_demo the screen is at $CC00. Where are the sprite pointers, and where is "
    "block 64?",
    "Which value of $01 gives the processor RAM at $A000, the character ROM at $D000 and "
    "the KERNAL at $E000?",
    "A program stores 3 at $D800 and later tests it with LDA $D800, CMP #3. Why does the "
    "test fail, and what is missing?",
    "How many sprites does map_bitmap's bank have room for, and where, beside its bitmap "
    "and its screen?",
    "Which sprite pointers show the character ROM in place of the shape, and in which banks?",
]


def answers(m):
    first = G.MAPS["map_bitmap"]
    free = 0x4000 - 0x400 - 0x2000                   # the screen's kilobyte, the bitmap's 8 KB
    port = {r["bits"]: r for r in m["port"]["rows"]}
    # Q9: the PLA's row with RAM, CHAR, KERNAL, as measured
    q9 = [r["value"] for r in m["port"]["rows"]
          if r["sees"] == {"$a000": "RAM", "$d000": "CHAR", "$e000": "KERNAL"}]
    assert q9 == ["$32"] and port["010"]["agree"]
    # Q6: bitmap at $0000, cell n is bytes 8n to 8n + 7: the ROM from $1000
    cell = 0x1000 // 8
    assert [s for s in m["fonts"]["steps"] if s["at"] == "$0000" and s["mode"] == "bitmap"][0]["wrong"] == 0
    assert G.d018(first) == 0x78
    return [
        f"1. ${(0x0C00 // 0x400) << 4 | (0x3000 // 0x800) << 1:02X}: 3 in bits 4-7 (3 KB) "
        "and 6 in bits 1-3 (6 × 2 KB). Bit 0 does not matter.",
        "2. The screen at $8000 + 2 × $400 = $8800, the characters at $8000 + 2 × $800 = "
        "$9000, where the VIC-II of bank 2 sees the character ROM: the upper-case set, "
        "whatever the RAM there holds.",
        f"3. ${0x97 & 0xFC:02X}: AND #%11111100 clears bits 0-1, and bank 3 is %00, so "
        "ORA adds nothing.",
        "4. $DD02 is $3F: bits 6 and 7 are inputs, the serial bus's clock and data lines. "
        "A store does not reach them; a read gives the lines. Both were high after the "
        "store, and the clock line only because the store released it: before, bit 4 was "
        "1 and the line was held low, and bit 6 read 0.",
        "5. Six: $8000, $8800, $A000, $A800, $B000 and $B800. At $9000 and $9800 the "
        "VIC-II sees the ROM. Under the BASIC ROM, $A000-$BFFF, it sees the RAM.",
        f"6. From cell {cell}, row {cell // 40}, column {cell % 40}: cell n is bytes 8n to "
        "8n + 7 of the bitmap, so cell 512 starts at $1000, where the ROM is.",
        "7. 13 × 64 = 832 = $0340 in bank 0, and $C340 in bank 3.",
        "8. The last eight bytes of the screen's kilobyte, $CFF8-$CFFF. Block 64 is "
        "$C000 + 64 × 64 = $D000: the RAM under the I/O, which the VIC-II sees.",
        f"9. {q9[0]}: bits 0-2 = %010, as measured in port.prg.",
        "10. Color RAM has four bits; the other four, on a read, are whatever was on the "
        "bus. The test needs AND #$0F between the two.",
        f"11. {free // 64} sprites: the 16 KB less the screen's kilobyte ($5C00) and the "
        f"bitmap's 8 KB ($6000) leave $4000-$5BFF, {free:,} bytes, blocks 0 to "
        f"{free // 64 - 1}.",
        "12. 64 to 127, in banks 0 and 2: blocks 64-127 are $1000-$1FFF of the bank.",
    ]
