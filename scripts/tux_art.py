"""Colorized classic ASCII art frames for animated Tux (modeled on Larry Ewing's Tux).

Grid size: 36 columns x 22 rows.
Every layer is validated for exact dimensions, char/color parity, and zero
character collisions across all valid animation state combinations.

Color codes:
  '.' : space / transparent
  'k' : deep dark feather (outline / contour)
  'f' : mid feather body
  'h' : glossy feather highlight (forehead / wing sheen)
  'w' : bright white (belly center)
  's' : soft belly contour / shadow
  'e' : eye rim / sclera bright white
  'p' : eye pupil
  'y' : bright golden yellow (upper beak / webbed feet fill)
  'o' : warm golden orange (beak smile & underside / webbed feet contour)
"""

from __future__ import annotations

GRID_COLS = 36
GRID_ROWS = 22


def _validate_rows(name: str, rows: list[tuple[str, str]]) -> list[tuple[str, str]]:
    assert len(rows) == GRID_ROWS, f"{name}: expected {GRID_ROWS} rows, got {len(rows)}"
    for idx, (ch, co) in enumerate(rows):
        assert len(ch) == GRID_COLS, f"{name} row {idx}: chars len {len(ch)} != {GRID_COLS}"
        assert len(co) == GRID_COLS, f"{name} row {idx}: colors len {len(co)} != {GRID_COLS}"
        for c, (a, b) in enumerate(zip(ch, co)):
            assert (a == " ") == (b == "."), (
                f"{name} r={idx} c={c}: char {a!r} vs color {b!r}"
            )
    return rows


def _empty_grid() -> list[tuple[str, str]]:
    return [(" " * GRID_COLS, "." * GRID_COLS) for _ in range(GRID_ROWS)]


def _overlay_layer(
    name: str, patches: dict[int, tuple[int, str, str]]
) -> list[tuple[str, str]]:
    rows = _empty_grid()
    for r, (col, ch, co) in patches.items():
        assert len(ch) == len(co), f"{name} row {r}: len(ch)={len(ch)} != len(co)={len(co)}"
        assert 0 <= col and col + len(ch) <= GRID_COLS, (
            f"{name} row {r}: col {col}..{col+len(ch)} out of bounds {GRID_COLS}"
        )
        base_ch, base_co = rows[r]
        rows[r] = (
            base_ch[:col] + ch + base_ch[col + len(ch) :],
            base_co[:col] + co + base_co[col + len(co) :],
        )
    return _validate_rows(name, rows)


# ---------------------------------------------------------------------------
# LAYER 1: UPPER BODY (gently breathes up & down)
# ---------------------------------------------------------------------------
UPPER_BODY_ROWS: list[tuple[str, str]] = _validate_rows(
    "UPPER_BODY_ROWS",
    [
        #012345678901234567890123456789012345
        ("            .@@@@@@@@@@.            ", "............kffffffffffk............"),  # 00
        ("          .@@@@@@@++@@@@@.          ", "..........kffffffhhhfffffk.........."),  # 01
        ("         @@@@@@%@@@++@@@@@@         ", ".........kfffffhffffhfffffk........."),  # 02
        ("         @@           @@@@@         ", ".........kf...........ffffk........."),  # 03 eyes cols 11..21
        ("         @@           @@@@@         ", ".........kf...........ffffk........."),  # 04 eyes cols 11..21
        ("         @@ ,-==..==-, @@@@         ", ".........kf.yyyyooyyyy.fffk........."),  # 05 beak top w/ nostrils
        ("         @@ <========> @@@@         ", ".........kf.oyyyyyyyyo.fffk........."),  # 06 beak wide curve
        ("          @@ '\\====/' @@@@@         ", "..........kf.ooyyyyoo.ffffk........."),  # 07 beak smile underside
        ("         @@%:@@@@@@@@:%@@@@         ", ".........kfswwwwwwwwwwsfffk........."),  # 08 neck -> chest
        ("       @@@%:@@@@@@@@@@:%@@@@        ", ".......kkfswwwwwwwwwwwwsfffk........"),  # 09 shoulders
        ("      @@%@:@@@@@@@@@@@@:%@@@        ", "......kfhfswwwwwwwwwwwwsfffk........"),  # 10 (right flipper @ col 28+)
        ("     @@%@@:@@@@@@@@@@@@@:%@@        ", ".....kfhffswwwwwwwwwwwwwsffk........"),  # 11
        ("    @@%@@:@@@@@@@@@@@@@@@:%@        ", "....kfhffswwwwwwwwwwwwwwwsfk........"),  # 12
        ("    @@%@@:@@@@@@@@@@@@@@@:%@        ", "....kfhffswwwwwwwwwwwwwwwsfk........"),  # 13
        ("     @@%@:@@@@@@@@@@@@@@@:%         ", ".....fhffswwwwwwwwwwwwwwwss........."),  # 14 left flipper hugs side cleanly
        ("         :@@@@@@@@@@@@@@:%          ", ".........swwwwwwwwwwwwwwss.........."),  # 15 left foot cols 0..8
        ("          :@@@@@@@@@@@@@:%          ", "..........swwwwwwwwwwwwwss.........."),  # 16
        ("           :@@@@@@@@@@@:%           ", "...........swwwwwwwwwwwss..........."),  # 17
        ("            :@@@@@@@@@:%            ", "............swwwwwwwwwss............"),  # 18
        ("             %:.....:%              ", ".............sssssssss.............."),  # 19
        ("                                    ", "...................................."),  # 20
        ("                                    ", "...................................."),  # 21
    ],
)

# ---------------------------------------------------------------------------
# LAYER 2: LOWER BODY GROUNDED (seated bottom + right webbed foot)
# ---------------------------------------------------------------------------
LOWER_BODY_GROUNDED: list[tuple[str, str]] = _validate_rows(
    "LOWER_BODY_GROUNDED",
    [
        #012345678901234567890123456789012345
        ("                                    ", "...................................."),  # 00
        ("                                    ", "...................................."),  # 01
        ("                                    ", "...................................."),  # 02
        ("                                    ", "...................................."),  # 03
        ("                                    ", "...................................."),  # 04
        ("                                    ", "...................................."),  # 05
        ("                                    ", "...................................."),  # 06
        ("                                    ", "...................................."),  # 07
        ("                                    ", "...................................."),  # 08
        ("                                    ", "...................................."),  # 09
        ("                                    ", "...................................."),  # 10
        ("                                    ", "...................................."),  # 11
        ("                                    ", "...................................."),  # 12
        ("                                    ", "...................................."),  # 13
        ("                                    ", "...................................."),  # 14
        ("                                    ", "...................................."),  # 15
        ("                                    ", "...................................."),  # 16
        ("                         ,####.     ", ".........................oyyyyo....."),  # 17 right foot
        ("                        .#######.   ", "........................oyyyyyyyo..."),  # 18 right foot
        ("                       .##########. ", ".......................oyyyyyyyyyyo."),  # 19 right foot
        ("             .%@@@@@%. .##########' ", ".............kfffffffk.oyyyyyyyyyoo."),  # 20 seated dark base + right foot
        ("                        '#######'   ", "........................ooooooooo..."),  # 21 right foot sole
    ],
)

# ---------------------------------------------------------------------------
# LAYER 3: EYES (inside breathing group, cols 11..21 on rows 3..4)
# ---------------------------------------------------------------------------
EYES_OPEN = _overlay_layer(
    "EYES_OPEN",
    {
        3: (11, " ,--. ,--. ", ".eeee.eeee."),
        4: (11, " | O| |O | ", ".e.pe.ep.e."),
    },
)

EYES_BLINK = _overlay_layer(
    "EYES_BLINK",
    {
        3: (11, " @@@@ @@@@ ", ".ffff.ffff."),
        4: (11, " `--' `--' ", ".eeee.eeee."),
    },
)

# ---------------------------------------------------------------------------
# LAYER 4: RIGHT FLIPPER WAVE (inside breathing group, cols 26..35)
# ---------------------------------------------------------------------------
FLIPPER_REST = _overlay_layer(
    "FLIPPER_REST",
    {
        10: (28, "@", "k"),
        11: (28, "@@", "fk"),
        12: (28, "@%@", "fhk"),
        13: (28, "@%@@", "fhfk"),
        14: (27, "@@%@@", "ffhfk"),
        15: (26, "@@@%@@", "fffhfk"),
        16: (26, "@@@@@'", "ffffkk"),
    },
)

FLIPPER_MID = _overlay_layer(
    "FLIPPER_MID",
    {
        9: (29, "  .@", "..kk"),
        10: (28, ".@@@", "kffk"),
        11: (28, "@@%@@", "ffhfk"),
        12: (28, "@@@%@@", "fffhfk"),
        13: (28, "@@@@'", "fffkk"),
        14: (27, "@@@'", "ffkk"),
    },
)

FLIPPER_WAVE_A = _overlay_layer(
    "FLIPPER_WAVE_A",
    {
        5: (32, ".@@.", "kffk"),
        6: (31, ".@@%@", "kffhk"),
        7: (30, ".@@%@@", "kffhfk"),
        8: (29, "@@@%@@", "fffhfk"),
        9: (28, "@@@@@'", "ffffkk"),
        10: (28, "@@@@'", "fffkk"),
        11: (28, "@@'", "fkk"),
    },
)

FLIPPER_WAVE_B = _overlay_layer(
    "FLIPPER_WAVE_B",
    {
        4: (29, ".@@.", "kffk"),
        5: (29, "@@%@", "ffhk"),
        6: (29, "@@%@@", "ffhfk"),
        7: (29, "@@@%@", "fffhk"),
        8: (28, "@@@@@'", "ffffkk"),
        9: (28, "@@@@'", "fffkk"),
        10: (28, "@@'", "fkk"),
    },
)

# ---------------------------------------------------------------------------
# LAYER 5: LEFT WEBBED FOOT TAP (grounded, viewer's left cols 0..12)
# ---------------------------------------------------------------------------
LEFT_FOOT_REST = _overlay_layer(
    "LEFT_FOOT_REST",
    {
        15: (3, ".###.", "oyyyo"),
        16: (2, ".######.", "oyyyyyyo"),
        17: (1, ".########.", "oyyyyyyyyo"),
        18: (1, "##########.", "oyyyyyyyyyo"),
        19: (1, "###########.", "oyyyyyyyyyyo"),
        20: (2, "'##########", "ooyyyyyyyyo"),
        21: (4, "'#######'", "ooooooooo"),
    },
)

LEFT_FOOT_TAP = _overlay_layer(
    "LEFT_FOOT_TAP",
    {
        14: (1, ".##.", "oyyo"),
        15: (0, ".#######.", "oyyyyyyyo"),
        16: (0, ".########.", "oyyyyyyyyo"),
        17: (0, "##########.", "oyyyyyyyyyo"),
        18: (1, "'##########", "ooyyyyyyyyo"),
        19: (3, "'########.", "ooyyyyyyyo"),
        20: (5, "'######'", "oooooooo"),
    },
)


def _verify_no_collisions() -> None:
    for fl in (FLIPPER_REST, FLIPPER_MID, FLIPPER_WAVE_A, FLIPPER_WAVE_B):
        for ft in (LEFT_FOOT_REST, LEFT_FOOT_TAP):
            for ey in (EYES_OPEN, EYES_BLINK):
                seen: set[tuple[int, int]] = set()
                for layer in (UPPER_BODY_ROWS, LOWER_BODY_GROUNDED, ey, fl, ft):
                    for r, (ch, _) in enumerate(layer):
                        for c, a in enumerate(ch):
                            if a != " ":
                                assert (r, c) not in seen, f"Collision at r={r} c={c}"
                                seen.add((r, c))


_verify_no_collisions()
