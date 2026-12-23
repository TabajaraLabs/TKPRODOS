# TK2000 MemTest v1.04 — User manual

Tabajara Labs · https://github.com/TabajaraLabs/TK2000-MemTest

MemTest checks the RAM of the TK2000: the "normal" 64K on the main board and the 64K or 128K memory expansion (the board with 4 or 8 blocks of 16K, schematic TO112 of April 1985). It runs from a TKDOS 3.3 disk that boots straight into the program.

This manual describes the English version (files ending in `_en`). The Portuguese version works in the same way.

## 1. How to use it

1. Write `memtest_v1.04_en.dsk` to a floppy disk (or use it in your drive emulator / CF), put it in drive 1 and turn on the TK2000.
2. TKDOS loads `HELLO`, which runs `BRUN MEMTEST`. The menu appears.
3. Choose:

| Key | Action |
|---|---|
| 1 | full test (base + expansion) |
| 2 | base only (64K) |
| 3 | expansion only |
| D | diagnostics of the expansion modes (section 5) |
| Q | restarts the computer (the TK2000 has no ESC key) |

If no expansion is detected, the menu says so and only the base is tested.

To run it without the disk: load `MEMTEST` at `$4000` (`BLOAD MEMTEST` and `CALL 16384`).

## 2. The test screen

```
TK2000 MEMTEST V1.04  TABAJARA LABS
SPACE=PAUSE  Q=STOP (BACK TO MENU)
PASS    000001 ERRORS 00000006
TESTING $E000-$E3FF EXP B0 HIGH PART
BUSY:  *  PREVIOUS: 00000006
BAD BITS:      BASE 08 EXP 20

BASE 64K (EACH . = 1K)      ERR 000003
0000 ################
4000 ..........#####
8000 ################
C000 ################
EXPANSION (1 LINE = 16K, . = 1K)
B0 ########*.......    000000   00
...
ERR $5123 WANT:00 READ:08 BASE
ERR $D456 WANT:FF READ:DF EXP B2
```

- **Line 3 (counters):** pass number and total errors (since the test started).
- **Line 4 (range):** the 1K piece being tested now, and its region: `BASE RAM` or `EXP Bn` (block n, from 0 to 7) with `BANK A`, `BANK B` or `HIGH PART` (`$E000-$FFFF`, shared by both banks).
- **Line 5 (animation):** the `- + *` symbol turns at every 1K tested, and the `*` cell also moves across the map. If it stops turning, the computer has crashed. `PREVIOUS` is the number of errors in the previous pass.
- **Line 6:** OR of all the bits that have failed so far, in the base and in the expansion (see section 4).
- **Map:** each cell is 1K. `.` not tested yet, `*` being tested, `#` good, `X` with errors, `-` block not present. Next to each expansion block: its errors (6 digits) and its faulty bits (hex).
- **Last two lines:** the first two errors in the list: address, expected value (`WANT`), value read (`READ`) and region.
- **Keys:** SPACE pauses and resumes; Q stops and goes back to the menu, which shows a summary of the last run.

## 3. What each pass does

Each 1K gets, page by page: the fixed patterns `$00`, `$FF`, `$55` and `$AA` (each one written to and checked over the whole page) and two address patterns (byte = index, and its complement), which catch decoding/addressing faults ("mirrored" cells). A full pass takes about 30 s with 128K (1 MHz).

**The program runs from the RAM it tests.** That is why there are two copies of the engine (`$4000` and `$6C00`, 11K each). One copy tests everything except itself, then copies itself to the other region (already tested); that second copy tests the missing 11K and hands control back. System pages (zero page, stack, `$0200-$07FF` and the text screen at `$2000-$3FFF`) are saved, tested and restored. `$C100-$FFFF` is tested with the "block I" RAM on (`$C05B`), and the ROM is switched back on (`$C05A`) after every 1K so the screen keeps working. `$C000-$C0FF` (I/O) is not tested, so the base tested is 63.75K.

**With a disk interface connected, page `$C100-$C1FF` is not tested** (since v1.02). The EXTC signal of connector P2 only decodes the address and does not know whether `$C05B` has turned the RAM on. So the interface PROM answers at `$C100-$C1FF` in both cases and turns the internal memory off (EXTM). Neither ProDOS nor any other program can use that RAM while the interface is connected. v1.01 reported a false error there ("ERRO `$C100`"). The menu tells you when the page will be skipped, and the base tested becomes 63.5K. To test those 256 bytes too, load the program from cassette, without the interface.

## 4. Reading the errors

- **Address and region** tell you where the fault is. In the expansion: blocks 0-3 = row U12-U19, blocks 4-7 = row U20-U27 (128K board).
- **Bit mask (BAD BITS):** each 1 bit is a faulty data column. The RAM chips are 4164, 1 bit wide: bit n of the mask points to the chip for bit n of that row. Example: mask `$20` in the expansion = bit 5 (check where that chip is on your board).
- Errors in **all bits** over a large range: suspect addressing/decoding, the multiplexer (74LS157/153) or the block selection logic, not the chip.
- Errors only in the address pattern (and not in `$00`/`$FF`/`$55`/`$AA`): shorted or open address lines.
- Errors that change from pass to pass: bad contact, a chip that heats up, power supply.

## 5. Expansion diagnostics (D key)

This tests the modes at `$C080-$C08B` and compares them with the behavior the schematic predicts. For each mode it shows where the read came from and where the write went, and `OK` or `DIFFER`. If any mode shows DIFFER on your TK2000, write down the screen and open an issue in the repository: this is the most valuable information for settling the unconfirmed points below.

## 6. How the program talks to the expansion

Worked out from the board schematic (sheet TO112) and the TK2000 II technical manual (Appendix H):

- Accesses (reads or writes) to `$C080-$C083` and `$C088-$C08B` feed a 4-bit register: A0 = "two accesses in a row with A0=1 enable writing", A0 XOR A1 = reads from `$D000-$FFFF` come from the expansion, A3 = bank B.
- `$C080` and `$C088` = main memory (ROM) for reading and writing. `$C081` (2 accesses) = read+write in the expansion; `$C082` = read only; `$C083` (2 accesses) = reads the main memory, writes to the expansion.
- Accesses to `$C084-$C087` and `$C08C-$C08F` choose the 16K block (0-3 and 4-7). The mode does not change.
- The expansion only covers `$D000-$FFFF` and only works with the ROM selected (`$C05A`).
- The program uses only `LDA abs` at these addresses (indexed or RMW accesses would touch more than one address and change the mode).

## 7. Detecting the expansion

Before the menu, the program writes a different signature to each of the 8 blocks and checks them. 4 blocks answering = 64K, 8 = 128K. If blocks 4-7 mirror blocks 0-3, they are treated as absent (64K board). The message "WARNING: BLOCKS THAT ANSWERED" appears if the block mask looks odd (for example, a block missing in the middle).

## 8. Validation status

| Item | Status |
|---|---|
| Base test, detection, map, counters, error log | validated in the emulator (injected faults: a stuck bit in the base and in the expansion, with the correct address/value/bit) |
| Booting the image with TKDOS (HELLO -> BRUN MEMTEST) and a full pass of the base | validated on a real 64K TK2000 with a Disk II emulator (December 21, 2026), with the Portuguese version |
| English version | booted and ran a full pass of the base in a simulator with the real TK2000 ROM; not yet run on a real TK2000 |
| Expansion model (modes `$C080-$C08B`) | worked out from the schematic; **not confirmed on real hardware** |
| Effect of the expansion with the block I RAM on (`$C05B`) | not checked (the program never uses both at the same time) |
| Key to stop | the real TK2000 has no ESC; since v1.02 it is Q (ESC only works in emulators) |
| Bit -> DRAM chip mapping | not confirmed |

## 9. Building the disk

`build_v1.04_en.sh memtest_v1.04.dsk OUTPUT_FOLDER` (needs cc65 and Python 3) puts the texts of `memtest_textos_en.txt` into a temporary copy of the source, assembles both copies of the engine and builds the `.dsk` and the `.po`. The disk is made from an existing one: it replaces `MEMTEST` (binary, `$4000`, 10240 bytes) and `HELLO`, which shows the loading notice and runs `BRUN MEMTEST`.

## 10. Credits and license

Schematic and technical manual: Microdigital. Emulator used in the tests: TabajaraLabs/tk2000, a fork of Fábio Belavenuto's emulator. Commented source: `memtest_v1.04.s`; assembler listing: `memtest_v1.04_listagem.lst` (both in Portuguese). License: CC BY-NC 4.0.

## History

- **v1.04 (December 21, 2026):** loading notice. TKDOS takes about 15 seconds to load the program, and the still screen looked as if it was waiting for a key. English version added on December 23, 2026.
- **v1.03 (December 21, 2026):** 6-digit counters in the menu (they used to run into a template of zeros; above 983,039 errors the menu shows 999999); second menu line shortened, because it was longer than 40 columns; version, build date and time above the GitHub address.
- **v1.02 (December 21, 2026):** skips `$C100-$C1FF` when there is a disk interface (false error seen on the real 64K TK2000); Q instead of ESC, also during a pause.
- **v1.01:** first version.
