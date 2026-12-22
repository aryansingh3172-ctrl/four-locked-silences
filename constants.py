"""Core constants and atmospheric palette definitions for FOUR LOCKED SILENCES."""

VIRTUAL_W = 1280
VIRTUAL_H = 720
FPS = 60

# Physics tuning (pixels, seconds)
GRAVITY = 1580.0
PLAYER_W = 26
PLAYER_H = 66
PLAYER_SPEED = 245.0
PLAYER_PUSH_SPEED = 122.0
PLAYER_CLIMB_SPEED = 165.0
JUMP_VELOCITY = -575.0
COYOTE_TIME = 0.11
JUMP_BUFFER = 0.11
MAX_FALL_SPEED = 920.0

# Cohesive monochrome palettes with subtle chapter mood tints
CHAPTER_PALETTES = {
    0: {  # Chapter I: Misty Ruins (monochrome silver-ash)
        "name": "I · MISTY RUINS",
        "subtitle": "Where fog keeps old oaths",
        "bg_top": (196, 200, 202),
        "bg_mid": (132, 137, 140),
        "bg_bot": (54, 58, 61),
        "fog": (210, 214, 216),
        "far_sil": (96, 100, 103),
        "mid_sil": (50, 53, 56),
        "fg": (14, 15, 17),
        "fg_edge": (74, 78, 82),
        "light": (244, 246, 242),
        "accent": (235, 240, 232),
        "footstep": "stone",
        "ambient": "wind",
    },
    1: {  # Chapter II: Forgotten Foundry (soot-charcoal + dim warm lantern ash)
        "name": "II · FORGOTTEN FOUNDRY",
        "subtitle": "Iron remembers its own rhythm",
        "bg_top": (76, 72, 68),
        "bg_mid": (122, 114, 105),
        "bg_bot": (36, 33, 30),
        "fog": (182, 170, 154),
        "far_sil": (58, 53, 49),
        "mid_sil": (36, 32, 29),
        "fg": (13, 12, 11),
        "fg_edge": (96, 86, 74),
        "light": (250, 224, 180),
        "accent": (242, 204, 146),
        "footstep": "iron",
        "ambient": "foundry",
    },
    2: {  # Chapter III: Sealed Midnight Study (cold moonlit slate + faint hearth)
        "name": "III · MIDNIGHT STUDY",
        "subtitle": "Every clock keeps a secret",
        "bg_top": (48, 54, 64),
        "bg_mid": (92, 98, 108),
        "bg_bot": (28, 30, 35),
        "fog": (162, 172, 186),
        "far_sil": (44, 49, 57),
        "mid_sil": (28, 31, 37),
        "fg": (12, 12, 15),
        "fg_edge": (90, 96, 108),
        "light": (226, 234, 246),
        "accent": (240, 214, 174),
        "footstep": "wood",
        "ambient": "study",
    },
    3: {  # Chapter IV: Flooded Bunker (stark fluorescent blue-grey)
        "name": "IV · FLOODED BUNKER",
        "subtitle": "Hold your breath beneath the hum",
        "bg_top": (62, 74, 82),
        "bg_mid": (118, 134, 142),
        "bg_bot": (22, 30, 36),
        "fog": (176, 194, 204),
        "far_sil": (52, 62, 69),
        "mid_sil": (32, 40, 46),
        "fg": (11, 14, 17),
        "fg_edge": (94, 114, 124),
        "light": (220, 244, 252),
        "accent": (196, 236, 248),
        "footstep": "concrete",
        "ambient": "bunker",
    },
}

# Rune symbols used in Chapter I
RUNE_SYMBOLS = ["CRESCENT", "EYE", "TREE", "KEY", "SPIRAL", "DIAMOND"]
