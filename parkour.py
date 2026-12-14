import copy
import pygame
import random
import sys
import time


game_width = 1080
game_height = 720
scale = 0.72

def check_vertical_landing(player, platform, velocity): # hitting roof / touching floor
    horizontal_overlap = (player.right > platform.left and player.left < platform.right)
    if horizontal_overlap and player.bottom == platform.top:
        return player, 0, True

    if player.colliderect(platform) == False:
        return player, velocity, False

    # Hit bottom of platform when jumping
    if player.colliderect(platform) and velocity > 0:
        player.top = platform.bottom
        velocity = 0
        return player, velocity, False

    # Landed on top
    if player.colliderect(platform) and velocity < 0:
        player.bottom = platform.top
        velocity = 0
        return player, velocity, True
    
    if player.colliderect(platform): # Moving Platforms Only
        player.bottom = platform.top
        return player, velocity, True

def check_horizontal_landing(player, platform, direction): # hitting wall to the side.
    if player.colliderect(platform) and direction == "left":
        player.left = platform.right

    if player.colliderect(platform) and direction == "right":
        player.right = platform.left

    return player


def vt_moving_platforms(platform, speed, min, max, direction):
    if platform.top <= min:
        direction = "down"
        platform.top += speed
    elif platform.bottom >= max:
        direction = "up"
        platform.top -= speed
    elif min < platform.top < max and direction == "up":
        platform.top -= speed
    elif min < platform.top < max and direction == "down":
        platform.top += speed
    return platform, direction

def hz_moving_platforms(platform, speed, min, max, direction):
    if platform.right >= max:
        direction = "left"
        platform.right -= speed
    elif platform.left <= min:
        direction = "right"
        platform.right += speed
    elif min < platform.right < max and direction == "left":
        platform.right -= speed
    elif min < platform.right < max and direction == "right":
        platform.right += speed
    return platform, direction

# start, end, speed, seconds of cd before reset, ms left before reset (for middle tuple)
def vt_scrolling_platforms(platform, min, max, speed, expressed_cooldown, constant_cooldown, direction, og_platform):
    # direction matters a lot.
    if direction == "UP":
        if expressed_cooldown > 0:
            expressed_cooldown -= 1
        elif expressed_cooldown == 0 and platform.x == -983: # 983 is the magic number that makes everything work; it's used to set the platform outside the map
            platform.bottom = max
            platform.left = og_platform.left
        elif platform.top <= min:
            expressed_cooldown = constant_cooldown
            platform.x = -983
        elif min < platform.top < max:
            platform.y -= speed

    if direction == "DOWN":
        if expressed_cooldown > 0:
            expressed_cooldown -= 1
        elif expressed_cooldown == 0 and platform.x == -983:
            platform.top = min
            platform.left = og_platform.left
        elif platform.bottom >= max:
            expressed_cooldown = constant_cooldown
            platform.x = -983
        elif min < platform.bottom < max:
            platform.y += speed
    return platform, expressed_cooldown

def hz_scrolling_platforms(platform, min, max, speed, expressed_cooldown, constant_cooldown, direction, og_platform):
    # direction matters a lot.
    if direction == "LEFT":
        if expressed_cooldown > 0:
            expressed_cooldown -= 1
        elif expressed_cooldown == 0 and platform.y == -983:
            platform.right = max
            platform.top = og_platform.top
        elif platform.left <= min:
            expressed_cooldown = constant_cooldown
            platform.y = -983
        elif min < platform.left < max:
            platform.x -= speed

    if direction == "RIGHT":
        if expressed_cooldown > 0:
            expressed_cooldown -= 1
        elif expressed_cooldown == 0 and platform.y == -983:
            platform.left = min
            platform.top = og_platform.top
        elif platform.right >= max:
            expressed_cooldown = constant_cooldown
            platform.y = -983
        elif min < platform.right < max:
            platform.x += speed
    return platform, expressed_cooldown


pygame.init()

screen = pygame.display.set_mode((game_width, game_height))
pygame.display.set_caption("ParkourPro")
clock = pygame.time.Clock()
game_surface = pygame.Surface((game_width, game_height))
colours = {
    "screen_colour": (0, 15, 135),
    "wall_colour": (153, 81, 0),
    "lava_colour": (173, 30, 0),
    "player_colour": (0, 135, 6),
    "death_screen_colour": (255, 243, 208),
    "royal_blue": (42, 116, 255),
    "blue": (0, 0, 255),
    "red": (204, 0, 0),
    "green": (0, 176, 48),
    "gold_yellow": (245, 204, 3),
    "skyblue": (0, 184, 255),
    "grey": (150, 150, 150),
    "black": (0, 0, 0),
    "bouncy_colour": (255, 159, 0),
    "periwinkle": (177, 219, 255),
    "light_green": (117, 255, 126),
    "white": (255, 255, 255),
    "orange": (255, 130, 18),
    "lime_green": (95, 255, 0),
    "magenta": (240, 0, 255),
    "purple": (118, 0, 255),
    "cyan": (0, 255, 242),
    "maroon": (171, 0, 0),
}
p_main_font = pygame.font.SysFont('calibri', int(70 * scale)) # FOR GENERAL USE

# Death Text
d_main_text = p_main_font.render("You Died!", True, colours["black"])
d_button_font = pygame.font.SysFont('calibri', int(55 * scale))
d_playagain_text = d_button_font.render("Play Again", True, colours["black"])
d_quit_text = d_button_font.render("Quit", True, colours["black"])

# Win Text
w_main_text = p_main_font.render("You Win!", True, colours["black"])
w_button_font = pygame.font.SysFont('calibri', int(45 * scale))
w_playagain_text = w_button_font.render("Play Again", True, colours["black"])
w_quit_text = w_button_font.render("Quit", True, colours["black"])
w_nextlevel_text = w_button_font.render("Next Level", True, colours["black"])
w_note_font = pygame.font.SysFont('calibri', int(25 * scale))
w_lvl5_text = w_note_font.render("You beat the game!", True, colours["black"])

# Pause Text
p_main_text = p_main_font.render("Game Paused", True, colours["black"])
# Uses win font
p_restart_text = w_button_font.render("Restart", True, colours["black"])
p_quit_text = w_button_font.render("Quit", True, colours["black"])
p_resume_text = w_button_font.render("Resume", True, colours["black"])

velocities = {
    "player": 0,
    "enemy1": 0,
    "enemy2": 0,
    "enemy3": 0,
    "enemy4": 0,
    "enemy5": 0,
    "enemy6": 0,
    "enemy7": 0,
    "enemy8": 0,
    "enemy9": 0,
    "enemy10": 0,
    "enemy11": 0,
}

gravity = 1 * scale
jump_strength = 12 * scale
bot_jump_strength = 12 * scale
move_speed = 5 * scale
active_speed_boost = 0
active_jump_boost = 0
game_completion = {
    1: "INCOMPLETE",
    2: "LOCKED",
    3: "LOCKED",
    4: "LOCKED",
    5: "LOCKED",
}


# Main Screen
starting_screen_bg = pygame.Rect(0, 0, 1500 * scale, 1000 * scale)
title_font = pygame.font.SysFont('calibri', int(100 * scale))
title_text = title_font.render("ParkourPro", True, colours["black"])
play_button = pygame.Rect(400 * scale, 350 * scale, 700 * scale, 100 * scale)
main_bt_font = pygame.font.SysFont('calibri', int(55 * scale))
play_bt_text = main_bt_font.render("Play", True, colours["black"])
skins_button = pygame.Rect(400 * scale, 500 * scale, 700 * scale, 100 * scale)
skins_bt_text = main_bt_font.render("Skins", True, colours["black"])
cheat_button = pygame.Rect(400 * scale, 650 * scale, 700 * scale, 100 * scale)
cheat_bt_text = main_bt_font.render("Cheat", True, colours["black"])

# Levels Screen
levels_title_text = title_font.render("Levels", True, colours["black"])
lvlbox_font = pygame.font.SysFont('calibri', int(20 * scale))
m_back_button = pygame.Rect(50 * scale, 50 * scale, 125 * scale, 50 * scale)
back_button_font = pygame.font.SysFont('calibri', int(20 * scale))
back_text = back_button_font.render("Back", True, colours["white"])
levels_container = pygame.Rect(150 * scale, 300 * scale, 1200 * scale, 600 * scale)
levels_box = {
    1: pygame.Rect(200 * scale, 350 * scale, 175 * scale, 175 * scale),
    2: pygame.Rect(400 * scale, 600 * scale, 175 * scale, 175 * scale),
    3: pygame.Rect(600 * scale, 350 * scale, 175 * scale, 175 * scale),
    4: pygame.Rect(800 * scale, 600 * scale, 175 * scale, 175 * scale),
    5: pygame.Rect(1000 * scale, 350 * scale, 175 * scale, 175 * scale),
}

# Skins Screen
skins_title_text = title_font.render("Skins", True, colours["black"])
skins_selector = {
    "skin1_button": [pygame.Rect(150 * scale, 300 * scale, 200 * scale, 400 * scale), "blue"],
    "skin2_button": [pygame.Rect(400 * scale, 300 * scale, 200 * scale, 400 * scale), "screen_colour"],
    "skin3_button": [pygame.Rect(650 * scale, 300 * scale, 200 * scale, 400 * scale), "screen_colour"],
    "skin4_button": [pygame.Rect(900 * scale, 300 * scale, 200 * scale, 400 * scale), "screen_colour"],
    "skin5_button": [pygame.Rect(1150 * scale, 300 * scale, 200 * scale, 400 * scale), "screen_colour"],
    "skin1_sprite": [pygame.Rect(200 * scale, 450 * scale, 100 * scale, 100 * scale), "player_colour"],
    "skin2_sprite": [pygame.Rect(450 * scale, 450 * scale, 100 * scale, 100 * scale), "cyan"],
    "skin3_sprite": [pygame.Rect(700 * scale, 450 * scale, 100 * scale, 100 * scale), "purple"],
    "skin4_sprite": [pygame.Rect(950 * scale, 450 * scale, 100 * scale, 100 * scale), "magenta"],
    "skin5_sprite": [pygame.Rect(1200 * scale, 450 * scale, 100 * scale, 100 * scale), "maroon"],
    "skin1_floor": [pygame.Rect(150 * scale, 550 * scale, 200 * scale, 150 * scale), "wall_colour"],
    "skin2_floor": [pygame.Rect(400 * scale, 550 * scale, 200 * scale, 150 * scale), "wall_colour"],
    "skin3_floor": [pygame.Rect(650 * scale, 550 * scale, 200 * scale, 150 * scale), "wall_colour"],
    "skin4_floor": [pygame.Rect(900 * scale, 550 * scale, 200 * scale, 150 * scale), "wall_colour"],
    "skin5_floor": [pygame.Rect(1150 * scale, 550 * scale, 200 * scale, 150 * scale), "wall_colour"],
}

active_skin = {
    "player_colour": True,
    "cyan": False,
    "purple": False,
    "magenta": False,
    "maroon": False,
}

# Cheat Screen
cheat_title_text = title_font.render("Cheating Menu", True, colours["black"])
cheat_game_completion = {
    1: [True, pygame.Rect(200 * scale, 300 * scale, 200 * scale, 80 * scale)],
    2: [False, pygame.Rect(200 * scale, 400 * scale, 200 * scale, 80 * scale)],
    3: [False, pygame.Rect(200 * scale, 500 * scale, 200 * scale, 80 * scale)],
    4: [False, pygame.Rect(200 * scale, 600 * scale, 200 * scale, 80 * scale)],
    5: [False, pygame.Rect(200 * scale, 700 * scale, 200 * scale, 80 * scale)],
}
c_lvl1_completion_text = main_bt_font.render("LEVEL 1", True, colours["black"])
c_lvl2_completion_text = main_bt_font.render("LEVEL 2", True, colours["black"])
c_lvl3_completion_text = main_bt_font.render("LEVEL 3", True, colours["black"])
c_lvl4_completion_text = main_bt_font.render("LEVEL 4", True, colours["black"])
c_lvl5_completion_text = main_bt_font.render("LEVEL 5", True, colours["black"])
c_completion_explain = lvlbox_font.render("Select what levels to gain access to.", True, colours["black"])
c_save_button = pygame.Rect(600 * scale, 775 * scale, 300 * scale, 100 * scale)
c_save_text = main_bt_font.render("Save", True, colours["black"])

# Win Screen
w_playagain_button = pygame.Rect(300 * scale, 650 * scale, 233 * scale, 100 * scale)
w_quit_button = pygame.Rect(633 * scale, 650 * scale, 233 * scale, 100 * scale)
w_nextlevel_button = pygame.Rect(967 * scale, 650 * scale, 233 * scale, 100 * scale)

# Death Screen
death_screen = pygame.Rect(200 * scale, 200 * scale, 1100 * scale, 600 * scale)
d_playagain_button = pygame.Rect(300 * scale, 650 * scale, 400 * scale, 100 * scale)
d_quit_button = pygame.Rect(800 * scale, 650 * scale, 400 * scale, 100 * scale)

# Game Screen (Everything Below)
# Pause Button
pause_button = pygame.Rect(1440 * scale, 10 * scale, 50 * scale, 50 * scale)
pause_button_shape1 = pygame.Rect(1455 * scale, 20 * scale, 5 * scale, 30 * scale)
pause_button_shape2 = pygame.Rect(1470 * scale, 20 * scale, 5 * scale, 30 * scale)

levels_dict = {
    1: {
        "normal": {
            "floor": pygame.Rect(0 * scale, 950 * scale, 1500 * scale, 50 * scale),
            "wallleft": pygame.Rect(0 * scale, 0 * scale, 50 * scale, 1000 * scale),
            "wallright": pygame.Rect(1450 * scale, 0 * scale, 50 * scale, 1000 * scale),
            "ceiling": pygame.Rect(0 * scale, 0 * scale, 1500 * scale, 100 * scale),
            "platform1": pygame.Rect(0 * scale, 850 * scale, 135 * scale, 150 * scale),
            "platform2": pygame.Rect(200 * scale, 820 * scale, 50 * scale, 10 * scale),
            "platform3": pygame.Rect(340 * scale, 800 * scale, 50 * scale, 10 * scale),
            "platform4": pygame.Rect(480 * scale, 780 * scale, 50 * scale, 10 * scale),
            "platform5": pygame.Rect(620 * scale, 760 * scale, 50 * scale, 10 * scale),
            "platform6": pygame.Rect(760 * scale, 740 * scale, 50 * scale, 10 * scale),
            "platform7": pygame.Rect(900 * scale, 720 * scale, 50 * scale, 10 * scale),
            "platform8": pygame.Rect(1040 * scale, 700 * scale, 50 * scale, 10 * scale),
            "platform9": pygame.Rect(1180 * scale, 680 * scale, 50 * scale, 10 * scale),
            "platform10": pygame.Rect(1320 * scale, 660 * scale, 50 * scale, 10 * scale),
            "platform11": pygame.Rect(1400 * scale, 620 * scale, 50 * scale, 10 * scale),
            "platform12": pygame.Rect(1320 * scale, 550 * scale, 50 * scale, 10 * scale),
            "platform13": pygame.Rect(1160 * scale, 530 * scale, 50 * scale, 10 * scale),
            "platform14": pygame.Rect(1000 * scale, 510 * scale, 50 * scale, 10 * scale),
            "platform15": pygame.Rect(840 * scale, 490 * scale, 50 * scale, 10 * scale),
            "platform16": pygame.Rect(730 * scale, 440 * scale, 50 * scale, 10 * scale),
            "platform17": pygame.Rect(830 * scale, 380 * scale, 50 * scale, 10 * scale),
            "platform18": pygame.Rect(990 * scale, 360 * scale, 50 * scale, 10 * scale),
            "platform19": pygame.Rect(1130 * scale, 340 * scale, 50 * scale, 10 * scale),
            "platform20": pygame.Rect(1270 * scale, 320 * scale, 50 * scale, 10 * scale),
            "platform21": pygame.Rect(1400 * scale, 320 * scale, 50 * scale, 10 * scale),
        },
        "bouncy": {},
        "moving": {},
        "moving_lava": {},
        "lava": {
            "lava1": pygame.Rect(0 * scale, 900 * scale, 1450 * scale, 50 * scale),
        },
        "og": {},
        "player": pygame.Rect(1415 * scale, 265 * scale, 20 * scale, 20 * scale),
        "og_player": pygame.Rect(80 * scale, 900 * scale, 25 * scale, 25 * scale),
        "coin_hitbox": pygame.Rect(1415 * scale, 265 * scale, 20 * scale, 20 * scale),
        "coin_graphic": (1425 * scale, 275 * scale),
        "powerups": {},
        "enemies": {},
        "og_enemies": {},
        "scroller_platforms": {},
        "lava_scroller_platforms": {},
        "og_scroller_platforms": {},
    },
    2: {
        "normal": {
            "wallleft": pygame.Rect(0 * scale, 0 * scale, 50 * scale, 1000 * scale),
            "wallright": pygame.Rect(1450 * scale, 0 * scale, 50 * scale, 1000 * scale),
            "ceiling": pygame.Rect(0 * scale, 0 * scale, 1500 * scale, 100 * scale),
            "floorleft": pygame.Rect(0 * scale, 950 * scale, 400 * scale, 50 * scale),
            "platform1": pygame.Rect(400 * scale, 200 * scale, 33 * scale, 800 * scale),
            "platform2": pygame.Rect(833 * scale, 100 * scale, 33 * scale, 750 * scale),
            "platform3": pygame.Rect(200 * scale, 890 * scale, 50 * scale, 10 * scale),
            "platform4": pygame.Rect(300 * scale, 830 * scale, 50 * scale, 10 * scale),
            "platform5": pygame.Rect(200 * scale, 770 * scale, 50 * scale, 10 * scale),
            "platform6": pygame.Rect(100 * scale, 710 * scale, 50 * scale, 10 * scale),
            "platform7": pygame.Rect(50 * scale, 650 * scale, 50 * scale, 10 * scale),
            "platform8": pygame.Rect(50 * scale, 590 * scale, 40 * scale, 10 * scale),
            "platform9": pygame.Rect(50 * scale, 530 * scale, 30 * scale, 10 * scale),
            "platform10": pygame.Rect(125 * scale, 470 * scale, 50 * scale, 10 * scale),
            "platform11": pygame.Rect(250 * scale, 410 * scale, 50 * scale, 10 * scale),
            "platform12": pygame.Rect(150 * scale, 350 * scale, 50 * scale, 10 * scale),
            "platform13": pygame.Rect(250 * scale, 290 * scale, 50 * scale, 10 * scale),
            "platform14": pygame.Rect(150 * scale, 230 * scale, 50 * scale, 10 * scale),
            "platform15": pygame.Rect(50 * scale, 200 * scale, 50 * scale, 10 * scale),
            "platform16": pygame.Rect(100 * scale, 140 * scale, 333 * scale, 10 * scale),
            "platform17": pygame.Rect(433 * scale, 320 * scale, 330 * scale, 10 * scale),
            "platform18": pygame.Rect(753 * scale, 200 * scale, 10 * scale, 120 * scale),
            "platform19": pygame.Rect(507 * scale, 620 * scale, 330 * scale, 10 * scale),
            "platform20": pygame.Rect(507 * scale, 460 * scale, 10 * scale, 160 * scale),
            "platform21": pygame.Rect(520 * scale, 825 * scale, 100 * scale, 10 * scale),
            "platform22": pygame.Rect(657 * scale, 925 * scale, 50 * scale, 10 * scale),
            "platform23": pygame.Rect(813 * scale, 930 * scale, 53 * scale, 10 * scale),
            "platform24": pygame.Rect(1400 * scale, 850 * scale, 50 * scale, 10 * scale),
            "platform25": pygame.Rect(1410 * scale, 790 * scale, 40 * scale, 10 * scale),
            "platform26": pygame.Rect(1420 * scale, 730 * scale, 30 * scale, 10 * scale),
            "platform27": pygame.Rect(866 * scale, 710 * scale, 457 * scale, 10 * scale),
            "platform28": pygame.Rect(933 * scale, 450 * scale, 517 * scale, 10 * scale),
            "platform29": pygame.Rect(1128 * scale, 500 * scale, 10 * scale, 210 * scale),
            "platform30": pygame.Rect(1250 * scale, 565 * scale, 50 * scale, 10 * scale),
            "platform31": pygame.Rect(1128 * scale, 500 * scale, 50 * scale, 10 * scale),
            "platform32": pygame.Rect(1087 * scale, 390 * scale, 50 * scale, 10 * scale),
            "platform33": pygame.Rect(975 * scale, 340 * scale, 50 * scale, 10 * scale),
            "platform34": pygame.Rect(1087 * scale, 295 * scale, 50 * scale, 10 * scale),
            "platform35": pygame.Rect(975 * scale, 250 * scale, 50 * scale, 10 * scale),
            "platform36": pygame.Rect(1087 * scale, 205 * scale, 50 * scale, 10 * scale),
            "platform37": pygame.Rect(1400 * scale, 240 * scale, 50 * scale, 10 * scale),
        },
        "bouncy": {
            "platform1": pygame.Rect(713 * scale, 300 * scale, 40 * scale, 20 * scale),
            "platform2": pygame.Rect(713 * scale, 560 * scale, 40 * scale, 20 * scale),
            "platform3": pygame.Rect(585 * scale, 445 * scale, 40 * scale, 20 * scale),
            "platform4": pygame.Rect(433 * scale, 750 * scale, 74 * scale, 20 * scale),
            "platform5": pygame.Rect(950 * scale, 920 * scale, 50 * scale, 10 * scale),
            "platform6": pygame.Rect(1100 * scale, 900 * scale, 50 * scale, 10 * scale),
            "platform7": pygame.Rect(1275 * scale, 900 * scale, 50 * scale, 10 * scale),
            "platform8": pygame.Rect(1138 * scale, 650 * scale, 50 * scale, 10 * scale),
            "platform9": pygame.Rect(866 * scale, 650 * scale, 50 * scale, 10 * scale),
            "platform10": pygame.Rect(866 * scale, 575 * scale, 50 * scale, 10 * scale),
            "platform11": pygame.Rect(866 * scale, 500 * scale, 50 * scale, 10 * scale),
            "platform12": pygame.Rect(1260 * scale, 230 * scale, 50 * scale, 10 * scale),
        },
        "moving": {},
        "moving_lava": {},
        "lava": {
            "lava1": pygame.Rect(433 * scale, 950 * scale, 1017 * scale, 50 * scale),
        },
        "og": {},
        "player": pygame.Rect(80 * scale, 900 * scale, 25 * scale, 25 * scale),
        "og_player": pygame.Rect(80 * scale, 900 * scale, 25 * scale, 25 * scale),
        "coin_hitbox": pygame.Rect(1415 * scale, 220 * scale, 20 * scale, 20 * scale),
        "coin_graphic": (1425 * scale, 230 * scale),
        "powerups": {},
        "enemies": {},
        "og_enemies": {},
        "scroller_platforms": {},
        "lava_scroller_platforms": {},
        "og_scroller_platforms": {},
    },
    3: {
        "normal": {
            "wallleft": pygame.Rect(0 * scale, 0 * scale, 50 * scale, 1000 * scale),
            "wallright": pygame.Rect(1450 * scale, 0 * scale, 50 * scale, 1000 * scale),
            "ceiling": pygame.Rect(0 * scale, 0 * scale, 1500 * scale, 100 * scale),
            "platform1": pygame.Rect(0 * scale, 250 * scale, 1350 * scale, 20 * scale),
            "platform2": pygame.Rect(0 * scale, 610 * scale, 1350 * scale, 20 * scale),
            "platform3": pygame.Rect(650 * scale, 145 * scale, 10 * scale, 105 * scale),
            "platform4": pygame.Rect(830 * scale, 145 * scale, 10 * scale, 105 * scale),
            "platform5": pygame.Rect(1250 * scale, 400 * scale, 100 * scale, 20 * scale),
            "platform6": pygame.Rect(500 * scale, 400 * scale, 120 * scale, 10 * scale),
            "platform7": pygame.Rect(1110 * scale, 400 * scale, 100 * scale, 20 * scale),
            "platform8": pygame.Rect(150 * scale, 440 * scale, 1300 * scale, 5 * scale),
            "platform9": pygame.Rect(525 * scale, 540 * scale, 10 * scale, 45 * scale),
            "platform10": pygame.Rect(580 * scale, 490 * scale, 10 * scale, 95 * scale),
            "platform11": pygame.Rect(590 * scale, 490 * scale, 410 * scale, 10 * scale),
            "platform12": pygame.Rect(1350 * scale, 925 * scale, 100 * scale, 25 * scale),
            "platform13": pygame.Rect(925 * scale, 720 * scale, 75 * scale, 10 * scale),
            "platform14": pygame.Rect(450 * scale, 720 * scale, 75 * scale, 10 * scale),
            "platform15": pygame.Rect(450 * scale, 720 * scale, 10 * scale, 190 * scale),
            "platform16": pygame.Rect(375 * scale, 900 * scale, 75 * scale, 10 * scale),
            "platform17": pygame.Rect(115 * scale, 765 * scale, 20 * scale, 5 * scale),
            "platform18": pygame.Rect(200 * scale, 725 * scale, 25 * scale, 7 * scale),
        },
        "bouncy": {
            "platform1": pygame.Rect(727.5 * scale, 240 * scale, 45 * scale, 10 * scale),
            "platform2": pygame.Rect(1000 * scale, 400 * scale, 50 * scale, 10 * scale),
            "platform3": pygame.Rect(850 * scale, 400 * scale, 50 * scale, 10 * scale),
            "platform4": pygame.Rect(700 * scale, 400 * scale, 50 * scale, 10 * scale),
            "platform5": pygame.Rect(1225 * scale, 900 * scale, 75 * scale, 10 * scale),
            "platform6": pygame.Rect(1125 * scale, 840 * scale, 75 * scale, 10 * scale),
            "platform7": pygame.Rect(1025 * scale, 780 * scale, 75 * scale, 10 * scale),
            "platform8": pygame.Rect(300 * scale, 875 * scale, 25 * scale, 7 * scale),
            "platform9": pygame.Rect(250 * scale, 800 * scale, 25 * scale, 7 * scale),
        },
        "moving": { # Pygame rectangle location, (speed, min, max, direction, orientation)
            "platform1": [pygame.Rect(500 * scale, 190 * scale, 75 * scale, 10 * scale), [2 * scale, 180 * scale, 520 * scale, "left", "horizontal"]],
            "platform2": [pygame.Rect(600 * scale, 224 * scale, 50 * scale, 10 * scale), [1 * scale, 126 * scale, 224 * scale, "down", "vertical"]],
            "platform3": [pygame.Rect(1350 * scale, 250 * scale, 100 * scale, 20 * scale), [1 * scale, 250 * scale, 420 * scale, "down", "vertical"]],
            "platform4": [pygame.Rect(425 * scale, 400 * scale, 75 * scale, 10 * scale), [2 * scale, 150 * scale, 500 * scale, "left", "horizontal"]],
            "platform19": [pygame.Rect(825 * scale, 720 * scale, 75 * scale, 10 * scale), [2 * scale, 720 * scale, 925 * scale, "down", "vertical"]],
            "platform20": [pygame.Rect(750 * scale, 900 * scale, 75 * scale, 10 * scale), [2 * scale, 720 * scale, 925 * scale, "down", "vertical"]],
            "platform21": [pygame.Rect(675 * scale, 770 * scale, 75 * scale, 10 * scale), [2 * scale, 720 * scale, 925 * scale, "down", "vertical"]],
            "platform22": [pygame.Rect(600 * scale, 850 * scale, 75 * scale, 10 * scale), [2 * scale, 720 * scale, 925 * scale, "down", "vertical"]],
            "platform23": [pygame.Rect(525 * scale, 925 * scale, 75 * scale, 10 * scale), [2 * scale, 720 * scale, 925 * scale, "up", "vertical"]],
        },
        "moving_lava": { # Pygame rectangle location, (speed, min, max, direction, orientation)
            "platform5": [pygame.Rect(50 * scale, 440 * scale, 20 * scale, 5 * scale), [1 * scale, 50 * scale, 150 * scale, "right", "horizontal"]],
            "platform6": [pygame.Rect(200 * scale, 535 * scale, 10 * scale, 40 * scale), [2 * scale, 445 * scale, 610 * scale, "down", "vertical"]],
            "platform7": [pygame.Rect(270 * scale, 505 * scale, 10 * scale, 40 * scale), [2 * scale, 445 * scale, 610 * scale, "down", "vertical"]],
            "platform8": [pygame.Rect(340 * scale, 475 * scale, 10 * scale, 40 * scale), [2 * scale, 445 * scale, 610 * scale, "down", "vertical"]],
            "platform9": [pygame.Rect(410 * scale, 445 * scale, 10 * scale, 40 * scale), [2 * scale, 445 * scale, 610 * scale, "down", "vertical"]],
            "platform10": [pygame.Rect(910 * scale, 510 * scale, 5 * scale, 5 * scale), [2 * scale, 620 * scale, 1000 * scale, "right", "horizontal"]],
            "platform11": [pygame.Rect(670 * scale, 530 * scale, 5 * scale, 5 * scale), [2 * scale, 620 * scale, 1000 * scale, "right", "horizontal"]],
            "platform12": [pygame.Rect(860 * scale, 550 * scale, 5 * scale, 5 * scale), [2 * scale, 620 * scale, 1000 * scale, "right", "horizontal"]],
            "platform13": [pygame.Rect(770 * scale, 570 * scale, 5 * scale, 5 * scale), [2 * scale, 620 * scale, 1000 * scale, "right", "horizontal"]],
            "platform14": [pygame.Rect(970 * scale, 590 * scale, 5 * scale, 5 * scale), [2 * scale, 620 * scale, 1000 * scale, "right", "horizontal"]],
            "platform15": [pygame.Rect(1100 * scale, 445 * scale, 50 * scale, 10 * scale), [2 * scale, 445 * scale, 610 * scale, "down", "vertical"]],
            "platform16": [pygame.Rect(1150 * scale, 610 * scale, 50 * scale, 10 * scale), [2 * scale, 445 * scale, 610 * scale, "up", "vertical"]],
            "platform17": [pygame.Rect(1200 * scale, 445 * scale, 50 * scale, 10 * scale), [2 * scale, 445 * scale, 610 * scale, "down", "vertical"]],
            "platform18": [pygame.Rect(1250 * scale, 610 * scale, 50 * scale, 10 * scale), [2 * scale, 445 * scale, 610 * scale, "up", "vertical"]],
            "platform24": [pygame.Rect(440 * scale, 765 * scale, 10 * scale, 5 * scale), [1 * scale, 375 * scale, 450 * scale, "left", "horizontal"]],
        },
        "lava": {
            "lavafloor": pygame.Rect(50 * scale, 950 * scale, 1400 * scale, 50 * scale),
            "lava1": pygame.Rect(200 * scale, 249 * scale, 300 * scale, 21 * scale),
            "lava2": pygame.Rect(915 * scale, 200 * scale, 10 * scale, 50 * scale),
            "lava3": pygame.Rect(970 * scale, 100 * scale, 10 * scale, 50 * scale),
            "lava4": pygame.Rect(1025 * scale, 200 * scale, 10 * scale, 50 * scale),
            "lava5": pygame.Rect(1080 * scale, 100 * scale, 10 * scale, 50 * scale),
            "lava6": pygame.Rect(1135 * scale, 200 * scale, 10 * scale, 50 * scale),
            "lava7": pygame.Rect(1190 * scale, 100 * scale, 10 * scale, 50 * scale),
            "lava8": pygame.Rect(1245 * scale, 200 * scale, 10 * scale, 50 * scale),
            "lava9": pygame.Rect(150 * scale, 420 * scale, 1300 * scale, 20 * scale),
            "lava10": pygame.Rect(1225 * scale, 365 * scale, 10 * scale, 55 * scale),
            "lava11": pygame.Rect(950 * scale, 365 * scale, 10 * scale, 55 * scale),
            "lava12": pygame.Rect(800 * scale, 365 * scale, 10 * scale, 55 * scale),
            },
        "og": { # This is to keep reference of all platforms that change throughout the game so that they can be reset to their original spot.
            "platform1": [pygame.Rect(500 * scale, 190 * scale, 75 * scale, 10 * scale), [2 * scale, 180 * scale, 520 * scale, "left", "horizontal"]],
            "platform2": [pygame.Rect(600 * scale, 224 * scale, 50 * scale, 10 * scale), [1 * scale, 126 * scale, 224 * scale, "down", "vertical"]],
            "platform3": [pygame.Rect(1350 * scale, 250 * scale, 100 * scale, 20 * scale), [1 * scale, 250 * scale, 420 * scale, "down", "vertical"]],
            "platform4": [pygame.Rect(425 * scale, 400 * scale, 75 * scale, 10 * scale), [2 * scale, 150 * scale, 500 * scale, "left", "horizontal"]],
            "platform5": [pygame.Rect(50 * scale, 440 * scale, 20 * scale, 5 * scale), [1 * scale, 50 * scale, 150 * scale, "right", "horizontal"]],
            "platform6": [pygame.Rect(200 * scale, 535 * scale, 10 * scale, 40 * scale), [2 * scale, 445 * scale, 610 * scale, "down", "vertical"]],
            "platform7": [pygame.Rect(270 * scale, 505 * scale, 10 * scale, 40 * scale), [2 * scale, 445 * scale, 610 * scale, "down", "vertical"]],
            "platform8": [pygame.Rect(340 * scale, 475 * scale, 10 * scale, 40 * scale), [2 * scale, 445 * scale, 610 * scale, "down", "vertical"]],
            "platform9": [pygame.Rect(410 * scale, 445 * scale, 10 * scale, 40 * scale), [2 * scale, 445 * scale, 610 * scale, "down", "vertical"]],
            "platform10": [pygame.Rect(910 * scale, 510 * scale, 5 * scale, 5 * scale), [2 * scale, 620 * scale, 1000 * scale, "right", "horizontal"]],
            "platform11": [pygame.Rect(670 * scale, 530 * scale, 5 * scale, 5 * scale), [2 * scale, 620 * scale, 1000 * scale, "right", "horizontal"]],
            "platform12": [pygame.Rect(860 * scale, 550 * scale, 5 * scale, 5 * scale), [2 * scale, 620 * scale, 1000 * scale, "right", "horizontal"]],
            "platform13": [pygame.Rect(770 * scale, 570 * scale, 5 * scale, 5 * scale), [2 * scale, 620 * scale, 1000 * scale, "right", "horizontal"]],
            "platform14": [pygame.Rect(970 * scale, 590 * scale, 5 * scale, 5 * scale), [2 * scale, 620 * scale, 1000 * scale, "right", "horizontal"]],
            "platform15": [pygame.Rect(1100 * scale, 445 * scale, 50 * scale, 10 * scale), [2 * scale, 445 * scale, 610 * scale, "down", "vertical"]],
            "platform16": [pygame.Rect(1150 * scale, 610 * scale, 50 * scale, 10 * scale), [2 * scale, 445 * scale, 610 * scale, "up", "vertical"]],
            "platform17": [pygame.Rect(1200 * scale, 445 * scale, 50 * scale, 10 * scale), [2 * scale, 445 * scale, 610 * scale, "down", "vertical"]],
            "platform18": [pygame.Rect(1250 * scale, 610 * scale, 50 * scale, 10 * scale), [2 * scale, 445 * scale, 610 * scale, "up", "vertical"]],
            "platform19": [pygame.Rect(825 * scale, 720 * scale, 75 * scale, 10 * scale), [2 * scale, 720 * scale, 925 * scale, "down", "vertical"]],
            "platform20": [pygame.Rect(750 * scale, 900 * scale, 75 * scale, 10 * scale), [2 * scale, 720 * scale, 925 * scale, "down", "vertical"]],
            "platform21": [pygame.Rect(675 * scale, 770 * scale, 75 * scale, 10 * scale), [2 * scale, 720 * scale, 925 * scale, "down", "vertical"]],
            "platform22": [pygame.Rect(600 * scale, 850 * scale, 75 * scale, 10 * scale), [2 * scale, 720 * scale, 925 * scale, "down", "vertical"]],
            "platform23": [pygame.Rect(525 * scale, 925 * scale, 75 * scale, 10 * scale), [2 * scale, 720 * scale, 925 * scale, "up", "vertical"]],
            "platform24": [pygame.Rect(450 * scale, 765 * scale, 10 * scale, 5 * scale), [1 * scale, 375 * scale, 450 * scale, "left", "horizontal"]],
        },
        "player": pygame.Rect(80 * scale, 200 * scale, 25 * scale, 25 * scale),
        "og_player": pygame.Rect(80 * scale, 200 * scale, 25 * scale, 25 * scale),
        "coin_hitbox": pygame.Rect(115 * scale, 740 * scale, 20 * scale, 20 * scale),
        "coin_graphic": (125 * scale, 750 * scale),
        "powerups": {},
        "enemies": {},
        "og_enemies": {},
        "scroller_platforms": {},
        "lava_scroller_platforms": {},
        "og_scroller_platforms": {},
    },
    4: {
        "normal": {
            "wallleft": pygame.Rect(0 * scale, 0 * scale, 50 * scale, 1000 * scale),
            "wallright": pygame.Rect(1450 * scale, 0 * scale, 50 * scale, 1000 * scale),
            "ceiling": pygame.Rect(0 * scale, 0 * scale, 1500 * scale, 50 * scale),
            "platform1": pygame.Rect(50 * scale, 900 * scale, 250 * scale, 100 * scale),
            "platform2": pygame.Rect(500 * scale, 900 * scale, 250 * scale, 100 * scale),
            "platform3": pygame.Rect(950 * scale, 900 * scale, 250 * scale, 100 * scale),
            "platform4": pygame.Rect(1300 * scale, 775 * scale, 75 * scale, 10 * scale),
            "platform5": pygame.Rect(50 * scale, 650 * scale, 1250 * scale, 10 * scale),
            "platform6": pygame.Rect(650 * scale, 600 * scale, 10 * scale, 50 * scale),
            "platform7": pygame.Rect(50 * scale, 575 * scale, 40 * scale, 10 * scale),
            "platform8": pygame.Rect(100 * scale, 520 * scale, 1400 * scale, 10 * scale),
            "platform9": pygame.Rect(100 * scale, 390 * scale, 1250 * scale, 10 * scale),
            "platform10": pygame.Rect(700 * scale, 340 * scale, 10 * scale, 50 * scale),
            "platform11": pygame.Rect(100 * scale, 260 * scale, 1400 * scale, 10 * scale),
            "platform12": pygame.Rect(100 * scale, 170 * scale, 10 * scale, 100 * scale),
            "platform13": pygame.Rect(100 * scale, 170 * scale, 50 * scale, 10 * scale),
            "platform14": pygame.Rect(300 * scale, 130 * scale, 10 * scale, 140 * scale),
            "platform15": pygame.Rect(300 * scale, 130 * scale, 50 * scale, 10 * scale),
            "platform16": pygame.Rect(410 * scale, 170 * scale, 50 * scale, 10 * scale),
            "platform17": pygame.Rect(525 * scale, 155 * scale, 50 * scale, 10 * scale),
            "platform18": pygame.Rect(640 * scale, 140 * scale, 50 * scale, 10 * scale),
            "platform19": pygame.Rect(765 * scale, 140 * scale, 10 * scale, 130 * scale),
        },
        "bouncy": {
            "platform1": pygame.Rect(1400 * scale, 450 * scale, 50 * scale, 10 * scale),
            "platform2": pygame.Rect(200 * scale, 180 * scale, 50 * scale, 10 * scale),
            "platform3": pygame.Rect(1400 * scale, 170 * scale, 50 * scale, 10 * scale),
        },
        "moving": {
            "platform9": [pygame.Rect(50 * scale, 400 * scale, 50 * scale, 10 * scale), [1 * scale, 140 * scale, 400 * scale, "up", "vertical"]],
        },
        "moving_lava": {
            "platform1": [pygame.Rect(540 * scale, 270 * scale, 50 * scale, 10 * scale), [1 * scale, 270 * scale, 390 * scale, "down", "vertical"]],
            "platform2": [pygame.Rect(490 * scale, 380 * scale, 50 * scale, 10 * scale), [1 * scale, 270 * scale, 390 * scale, "up", "vertical"]],
            "platform3": [pygame.Rect(440 * scale, 270 * scale, 50 * scale, 10 * scale), [1 * scale, 270 * scale, 390 * scale, "down", "vertical"]],
            "platform4": [pygame.Rect(390 * scale, 380 * scale, 50 * scale, 10 * scale), [1 * scale, 270 * scale, 390 * scale, "up", "vertical"]],
            "platform5": [pygame.Rect(340 * scale, 270 * scale, 50 * scale, 10 * scale), [1 * scale, 270 * scale, 390 * scale, "down", "vertical"]],
            "platform6": [pygame.Rect(290 * scale, 380 * scale, 50 * scale, 10 * scale), [1 * scale, 270 * scale, 390 * scale, "up", "vertical"]],
            "platform7": [pygame.Rect(240 * scale, 270 * scale, 50 * scale, 10 * scale), [1 * scale, 270 * scale, 390 * scale, "down", "vertical"]],
            "platform8": [pygame.Rect(190 * scale, 380 * scale, 50 * scale, 10 * scale), [1 * scale, 270 * scale, 390 * scale, "up", "vertical"]],
        },
        "lava": {
            "lava1": pygame.Rect(300 * scale, 950 * scale, 200 * scale, 50 * scale),
            "lava2": pygame.Rect(750 * scale, 950 * scale, 200 * scale, 50 * scale),
            "lava3": pygame.Rect(1200 * scale, 950 * scale, 250 * scale, 50 * scale),
            "lava4": pygame.Rect(110 * scale, 250 * scale, 655 * scale, 10 * scale),
        },
        "og": {
            "platform1": [pygame.Rect(540 * scale, 270 * scale, 50 * scale, 10 * scale), [1 * scale, 270 * scale, 390 * scale, "down", "vertical"]],
            "platform2": [pygame.Rect(490 * scale, 380 * scale, 50 * scale, 10 * scale), [1 * scale, 270 * scale, 390 * scale, "up", "vertical"]],
            "platform3": [pygame.Rect(440 * scale, 270 * scale, 50 * scale, 10 * scale), [1 * scale, 270 * scale, 390 * scale, "down", "vertical"]],
            "platform4": [pygame.Rect(390 * scale, 380 * scale, 50 * scale, 10 * scale), [1 * scale, 270 * scale, 390 * scale, "up", "vertical"]],
            "platform5": [pygame.Rect(340 * scale, 270 * scale, 50 * scale, 10 * scale), [1 * scale, 270 * scale, 390 * scale, "down", "vertical"]],
            "platform6": [pygame.Rect(290 * scale, 380 * scale, 50 * scale, 10 * scale), [1 * scale, 270 * scale, 390 * scale, "up", "vertical"]],
            "platform7": [pygame.Rect(240 * scale, 270 * scale, 50 * scale, 10 * scale), [1 * scale, 270 * scale, 390 * scale, "down", "vertical"]],
            "platform8": [pygame.Rect(190 * scale, 380 * scale, 50 * scale, 10 * scale), [1 * scale, 270 * scale, 390 * scale, "up", "vertical"]],
            "platform9": [pygame.Rect(50 * scale, 400 * scale, 50 * scale, 10 * scale), [1 * scale, 140 * scale, 400 * scale, "up", "vertical"]],
        },
        "player": pygame.Rect(80 * scale, 875 * scale, 25 * scale, 25 * scale),
        "og_player": pygame.Rect(80 * scale, 875 * scale, 25 * scale, 25 * scale),
        "coin_hitbox": pygame.Rect(1415 * scale, 100 * scale, 20 * scale, 20 * scale),
        "coin_graphic": (1425 * scale, 110 * scale),
        "powerups": {
            "powerup1": [pygame.Rect(150 * scale, 875 * scale, 20 * scale, 20 * scale), "speedboost"],
            "powerup2": [pygame.Rect(1075 * scale, 875 * scale, 20 * scale, 20 * scale), "jumpboost"],
        },
        "enemies": { # SYNTAX: [rectangle properties, monitoring range (x1 to x2, y1 to y2), type of enemy]
            "enemy1": [pygame.Rect(500 * scale, 625 * scale, 25 * scale, 25 * scale), (100 * scale, 650 * scale, 530 * scale, 650 * scale), "left", "normal"],
            "enemy2": [pygame.Rect(700 * scale, 625 * scale, 25 * scale, 25 * scale), (660 * scale, 1300 * scale, 530 * scale, 650 * scale), "right", "normal"],
            "enemy3": [pygame.Rect(600 * scale, 495 * scale, 25 * scale, 25 * scale), (100 * scale, 1350 * scale, 400 * scale, 520 * scale), "left", "jumping"],
            "enemy4": [pygame.Rect(750 * scale, 365 * scale, 25 * scale, 25 * scale), (710 * scale, 1350 * scale, 270 * scale, 390 * scale), "left", "jumping"],
            "enemy5": [pygame.Rect(1050 * scale, 365 * scale, 25 * scale, 25 * scale), (710 * scale, 1350 * scale, 270 * scale, 390 * scale), "right", "jumping"],
            "enemy6": [pygame.Rect(1084 * scale, 230 * scale, 30 * scale, 30 * scale), (775 * scale, 1400 * scale, 50 * scale, 260 * scale), "right", "bosst1"],
        },
        "og_enemies": {
            "enemy1": [pygame.Rect(500 * scale, 625 * scale, 25 * scale, 25 * scale), (100 * scale, 650 * scale, 530 * scale, 650 * scale), "left", "normal"],
            "enemy2": [pygame.Rect(700 * scale, 625 * scale, 25 * scale, 25 * scale), (660 * scale, 1300 * scale, 530 * scale, 650 * scale), "right", "normal"],
            "enemy3": [pygame.Rect(600 * scale, 495 * scale, 25 * scale, 25 * scale), (100 * scale, 1350 * scale, 400 * scale, 520 * scale), "left", "jumping"],
            "enemy4": [pygame.Rect(750 * scale, 365 * scale, 25 * scale, 25 * scale), (710 * scale, 1350 * scale, 270 * scale, 390 * scale), "left", "jumping"],
            "enemy5": [pygame.Rect(1050 * scale, 365 * scale, 25 * scale, 25 * scale), (710 * scale, 1350 * scale, 270 * scale, 390 * scale), "right", "jumping"],
            "enemy6": [pygame.Rect(1084 * scale, 230 * scale, 30 * scale, 30 * scale), (775 * scale, 1400 * scale, 50 * scale, 260 * scale), "right", "bosst1"],
        },
        "scroller_platforms": {},
        "lava_scroller_platforms": {},
        "og_scroller_platforms": {},
    },
    5: {
        "normal": {
            "roof": pygame.Rect(0 * scale, 0 * scale, 1500 * scale, 50 * scale),
            "wallleft": pygame.Rect(0 * scale, 0 * scale, 50 * scale, 1000 * scale),
            "wallright": pygame.Rect(1450 * scale, 0 * scale, 50 * scale, 1000 * scale),
            "platform1": pygame.Rect(1300 * scale, 950 * scale, 150 * scale, 50 * scale),
            "platform2": pygame.Rect(100 * scale, 650 * scale, 1350 * scale, 10 * scale),
            "platform3": pygame.Rect(870 * scale, 800 * scale, 50 * scale, 10 * scale),
            "platform4": pygame.Rect(500 * scale, 760 * scale, 50 * scale, 10 * scale),
            "platform5": pygame.Rect(100 * scale, 925 * scale, 100 * scale, 10 * scale),
            "platform6": pygame.Rect(50 * scale, 450 * scale, 650 * scale, 10 * scale),
            "platform7": pygame.Rect(250 * scale, 520 * scale, 60 * scale, 132 * scale),
            "platform8": pygame.Rect(580 * scale, 520 * scale, 60 * scale, 132 * scale),
            "platform9": pygame.Rect(370 * scale, 620 * scale, 20 * scale, 5 * scale),
            "platform10": pygame.Rect(490 * scale, 620 * scale, 20 * scale, 5 * scale),
            "platform11": pygame.Rect(560 * scale, 570 * scale, 20 * scale, 5 * scale),
            "platform12": pygame.Rect(100 * scale, 250 * scale, 1350 * scale, 10 * scale),
            "platform13": pygame.Rect(1325 * scale, 440 * scale, 75 * scale, 12 * scale),
            "platform14": pygame.Rect(150 * scale, 100 * scale, 50 * scale, 150 * scale),
            "platform15": pygame.Rect(240 * scale, 170 * scale, 20 * scale, 5 * scale),
            "platform16": pygame.Rect(290 * scale, 150 * scale, 20 * scale, 5 * scale),
            "platform17": pygame.Rect(350 * scale, 140 * scale, 20 * scale, 5 * scale),
            "platform18": pygame.Rect(420 * scale, 170 * scale, 20 * scale, 5 * scale),
            "platform19": pygame.Rect(480 * scale, 160 * scale, 20 * scale, 5 * scale),
            "platform20": pygame.Rect(550 * scale, 100 * scale, 50 * scale, 150 * scale),
            "platform21": pygame.Rect(845 * scale, 100 * scale, 40 * scale, 10 * scale),
            "platform22": pygame.Rect(1135 * scale, 100 * scale, 40 * scale, 10 * scale),

        },
        "bouncy": {
            "platform1": pygame.Rect(200 * scale, 640 * scale, 50 * scale, 12 * scale),
            "platform2": pygame.Rect(145 * scale, 100 * scale, 5 * scale, 150 * scale),
        },
        "moving": {
            "platform1": [pygame.Rect(50 * scale, 925 * scale, 50 * scale, 10 * scale), [2 * scale, 635 * scale, 935 * scale, "up", "vertical"]],
            "platform2": [pygame.Rect(1400 * scale, 660 * scale, 50 * scale, 10 * scale), [2 * scale, 440 * scale, 625 * scale, "up", "vertical"]],
            "platform3": [pygame.Rect(50 * scale, 250 * scale, 50 * scale, 10 * scale), [2 * scale, 240 * scale, 450 * scale, "up", "vertical"]],
        },
        "moving_lava": {
        },
        "lava": {
            "lava1": pygame.Rect(50 * scale, 975 * scale, 1950 * scale, 25 * scale),
            "lava2": pygame.Rect(310 * scale, 640 * scale, 270 * scale, 12 * scale),
            "lava3": pygame.Rect(440 * scale, 460 * scale, 10 * scale, 50 * scale), # 460, 640, 
            "lava4": pygame.Rect(440 * scale, 605 * scale, 10 * scale, 46 * scale),
            "lava5": pygame.Rect(700 * scale, 450 * scale, 700 * scale, 10 * scale),
        },
        "og": {
            "platform1": [pygame.Rect(50 * scale, 925 * scale, 50 * scale, 10 * scale), [2 * scale, 635 * scale, 935 * scale, "up", "vertical"]],
            "platform2": [pygame.Rect(1400 * scale, 660 * scale, 50 * scale, 10 * scale), [2 * scale, 440 * scale, 660 * scale, "up", "vertical"]],
            "platform3": [pygame.Rect(50 * scale, 250 * scale, 50 * scale, 10 * scale), [2 * scale, 240 * scale, 450 * scale, "up", "vertical"]],
        },
        "player": pygame.Rect(1325 * scale, 875 * scale, 25 * scale, 25 * scale),
        "og_player": pygame.Rect(1325 * scale, 875 * scale, 25 * scale, 25 * scale),
        "coin_hitbox": pygame.Rect(1415 * scale, 100 * scale, 20 * scale, 20 * scale),
        "coin_graphic": (1425 * scale, 110 * scale),
        "powerups": {
            "powerup1": [pygame.Rect(565 * scale, 70 * scale, 20 * scale, 20 * scale), "jumpboost"],
            "powerup2": [pygame.Rect(855 * scale, 70 * scale, 20 * scale, 20 * scale), "jumpboost"],
            "powerup3": [pygame.Rect(1145 * scale, 70 * scale, 20 * scale, 20 * scale), "jumpboost"],
        },
        "enemies": {
            "enemy7": [pygame.Rect(640 * scale, 625 * scale, 25 * scale, 25 * scale), (640 * scale, 1400 * scale, 460 * scale, 650 * scale), "right", "ambush", 0],
            "enemy8": [pygame.Rect(200 * scale, 225 * scale, 25 * scale, 25 * scale), (200 * scale, 375 * scale, 171 * scale, 250 * scale), "right", "normal"],
            "enemy9": [pygame.Rect(320 * scale, 225 * scale, 25 * scale, 25 * scale), (287.5 * scale, 462.5 * scale, 171 * scale, 250 * scale), "right", "normal"],
            "enemy10": [pygame.Rect(440 * scale, 225 * scale, 25 * scale, 25 * scale), (375 * scale, 550 * scale, 171 * scale, 250 * scale), "right", "normal"],
            "enemy11": [pygame.Rect(625 * scale, 210 * scale, 40 * scale, 40 * scale), (600 * scale, 1450 * scale, 101 * scale, 250 * scale), "right", "bosst2"],
        },
        "og_enemies": {
            "enemy7": [pygame.Rect(640 * scale, 625 * scale, 25 * scale, 25 * scale), (640 * scale, 1400 * scale, 460 * scale, 650 * scale), "right", "ambush", 0],
            "enemy8": [pygame.Rect(200 * scale, 225 * scale, 25 * scale, 25 * scale), (200 * scale, 375 * scale, 171 * scale, 250 * scale), "right", "normal"],
            "enemy9": [pygame.Rect(320 * scale, 225 * scale, 25 * scale, 25 * scale), (287.5 * scale, 462.5 * scale, 171 * scale, 250 * scale), "right", "normal"],
            "enemy10": [pygame.Rect(440 * scale, 225 * scale, 25 * scale, 25 * scale), (375 * scale, 550 * scale, 171 * scale, 250 * scale), "right", "normal"],
            "enemy11": [pygame.Rect(625 * scale, 210 * scale, 40 * scale, 40 * scale), (600 * scale, 1450 * scale, 101 * scale, 250 * scale), "right", "bosst2"],
        },

        # start, end, velocity, expressed cooldown, constant cooldown in ms, direction (for middle tuple)
        "scroller_platforms": { 
            "scroller1": [pygame.Rect(1210 * scale, 880 * scale, 50 * scale, 10 * scale), [990 * scale, 1320 * scale, 1 * scale, 0, 0, "LEFT"], "horizontal"],
            "scroller2": [pygame.Rect(1270 * scale, 830 * scale, 50 * scale, 10 * scale), [950 * scale, 1280 * scale, 1 * scale, 0, 0, "LEFT"], "horizontal"],
            "scroller3": [pygame.Rect(790 * scale, 720 * scale, 50 * scale, 10 * scale), [720 * scale, 950 * scale, 1 * scale, 0, 0, "UP"], "vertical"],
            "scroller4": [pygame.Rect(720 * scale, 780 * scale, 50 * scale, 10 * scale), [720 * scale, 950 * scale, 1 * scale, 0, 0, "UP"], "vertical"],
            "scroller5": [pygame.Rect(650 * scale, 850 * scale, 50 * scale, 10 * scale), [720 * scale, 950 * scale, 1 * scale, 0, 0, "UP"], "vertical"],
            "scroller6": [pygame.Rect(580 * scale, 940 * scale, 50 * scale, 10 * scale), [720 * scale, 950 * scale, 1 * scale, 0, 0, "UP"], "vertical"],
            "scroller7": [pygame.Rect(220 * scale, 810 * scale, 50 * scale, 10 * scale), [200 * scale, 500 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"], 
            "scroller8": [pygame.Rect(430 * scale, 860 * scale, 50 * scale, 10 * scale), [200 * scale, 500 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"], 
            "scroller9": [pygame.Rect(350 * scale, 770 * scale, 50 * scale, 10 * scale), [200 * scale, 500 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"], 
            "scroller10": [pygame.Rect(290 * scale, 925 * scale, 50 * scale, 10 * scale), [200 * scale, 500 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"], 
            "scroller11": [pygame.Rect(750 * scale, 400 * scale, 50 * scale, 10 * scale), [700 * scale, 1325 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"], 
            "scroller12": [pygame.Rect(1150 * scale, 350 * scale, 50 * scale, 10 * scale), [700 * scale, 1325 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"], 
            "scroller13": [pygame.Rect(860 * scale, 335 * scale, 50 * scale, 10 * scale), [700 * scale, 1325 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"], 
            "scroller14": [pygame.Rect(1240 * scale, 375 * scale, 50 * scale, 10 * scale), [700 * scale, 1325 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"], 
            "scroller15": [pygame.Rect(1010 * scale, 350 * scale, 50 * scale, 10 * scale), [700 * scale, 1325 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"], 
            "scroller16": [pygame.Rect(925 * scale, 400 * scale, 50 * scale, 10 * scale), [700 * scale, 1325 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"],  
        },
        "lava_scroller_platforms": {
            "scroller17": [pygame.Rect(580 * scale, 260 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 30, "DOWN"], "vertical"],
            "scroller18": [pygame.Rect(520 * scale, 300 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 30, "DOWN"], "vertical"],
            "scroller19": [pygame.Rect(460 * scale, 400 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 30, "DOWN"], "vertical"],
            "scroller20": [pygame.Rect(400 * scale, 280 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 30, "DOWN"], "vertical"],
            "scroller21": [pygame.Rect(340 * scale, 360 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 30, "DOWN"], "vertical"],
            "scroller18": [pygame.Rect(520 * scale, 300 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 30, "DOWN"], "vertical"],
            "scroller19": [pygame.Rect(460 * scale, 400 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 30, "DOWN"], "vertical"],
            "scroller20": [pygame.Rect(400 * scale, 280 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 30, "DOWN"], "vertical"],
            "scroller21": [pygame.Rect(340 * scale, 360 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 30, "DOWN"], "vertical"],
            "scroller22": [pygame.Rect(280 * scale, 300 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 30, "DOWN"], "vertical"],
            "scroller23": [pygame.Rect(220 * scale, 450 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 30, "DOWN"], "vertical"],
            "scroller24": [pygame.Rect(160 * scale, 260 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 30, "DOWN"], "vertical"],
        },
        "og_scroller_platforms": {
            "scroller1": [pygame.Rect(1210 * scale, 880 * scale, 50 * scale, 10 * scale), [990 * scale, 1320 * scale, 1 * scale, 0, 0, "LEFT"], "horizontal"],
            "scroller2": [pygame.Rect(1270 * scale, 830 * scale, 50 * scale, 10 * scale), [950 * scale, 1280 * scale, 1 * scale, 0, 0, "LEFT"], "horizontal"],
            "scroller3": [pygame.Rect(790 * scale, 720 * scale, 50 * scale, 10 * scale), [720 * scale, 950 * scale, 1 * scale, 0, 0, "UP"], "vertical"],
            "scroller4": [pygame.Rect(720 * scale, 750 * scale, 50 * scale, 10 * scale), [720 * scale, 950 * scale, 1 * scale, 0, 0, "UP"], "vertical"],
            "scroller5": [pygame.Rect(650 * scale, 850 * scale, 50 * scale, 10 * scale), [720 * scale, 950 * scale, 1 * scale, 0, 0, "UP"], "vertical"],
            "scroller6": [pygame.Rect(580 * scale, 940 * scale, 50 * scale, 10 * scale), [720 * scale, 950 * scale, 1 * scale, 0, 0, "UP"], "vertical"],
            "scroller7": [pygame.Rect(220 * scale, 810 * scale, 50 * scale, 10 * scale), [200 * scale, 500 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"], 
            "scroller8": [pygame.Rect(430 * scale, 860 * scale, 50 * scale, 10 * scale), [200 * scale, 500 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"], 
            "scroller9": [pygame.Rect(350 * scale, 770 * scale, 50 * scale, 10 * scale), [200 * scale, 500 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"], 
            "scroller10": [pygame.Rect(290 * scale, 925 * scale, 50 * scale, 10 * scale), [200 * scale, 500 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"], 
            "scroller11": [pygame.Rect(750 * scale, 400 * scale, 50 * scale, 10 * scale), [700 * scale, 1325 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"], 
            "scroller12": [pygame.Rect(1150 * scale, 350 * scale, 50 * scale, 10 * scale), [700 * scale, 1325 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"], 
            "scroller13": [pygame.Rect(860 * scale, 335 * scale, 50 * scale, 10 * scale), [700 * scale, 1325 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"], 
            "scroller14": [pygame.Rect(1240 * scale, 375 * scale, 50 * scale, 10 * scale), [700 * scale, 1325 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"], 
            "scroller15": [pygame.Rect(1010 * scale, 350 * scale, 50 * scale, 10 * scale), [700 * scale, 1325 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"], 
            "scroller16": [pygame.Rect(925 * scale, 400 * scale, 50 * scale, 10 * scale), [700 * scale, 1325 * scale, 1 * scale, 0, 0, "RIGHT"], "horizontal"],   
            "scroller17": [pygame.Rect(580 * scale, 260 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 0, "DOWN"], "vertical"],
            "scroller18": [pygame.Rect(520 * scale, 300 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 60, "DOWN"], "vertical"],
            "scroller19": [pygame.Rect(460 * scale, 400 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 60, "DOWN"], "vertical"],
            "scroller20": [pygame.Rect(400 * scale, 280 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 60, "DOWN"], "vertical"],
            "scroller21": [pygame.Rect(340 * scale, 360 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 60, "DOWN"], "vertical"],
            "scroller22": [pygame.Rect(280 * scale, 300 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 60, "DOWN"], "vertical"],
            "scroller23": [pygame.Rect(220 * scale, 450 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 60, "DOWN"], "vertical"],
            "scroller24": [pygame.Rect(160 * scale, 260 * scale, 50 * scale, 10 * scale), [260 * scale, 450 * scale, 1 * scale, 0, 60, "DOWN"], "vertical"],
        },
    },
}

# Game Screen Ends Here

running = True
blocked_left = False
blocked_right = False

active_screen = {
    "cheat": False,
    "death": False,
    "levels": False,
    "lose": False,
    "main": True,
    "pause": False,
    "pause": False,
    "play": False,
    "skins": False,
    "win": False,
}

active_level = {
    1: True,
    2: False,
    3: False,
    4: False,
    5: False,
}

def change_screen(current, new, active_screen):
    active_screen[current] = False
    active_screen[new] = True
    return active_screen

def change_level(active_level):
    for level in active_level:
        if active_level[level]:
            new_level = level + 1
            active_level[level] = False
    active_level[new_level] = True
    return active_level

def identify_level(active_level):
    for level in active_level:
        if active_level[level]:
            return level

def reset_level(active_level, levels_dict, og_platforms, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms, og_scroller_platforms):
    blocked_left = False
    blocked_right = False
    for velocity in velocities:
        velocities[velocity] = 0
    for i in range(1, 6):
        if active_level[i]:
            levels_dict[i]["player"] = levels_dict[i]["og_player"].copy()
            levels_dict[i]["enemies"] = copy.deepcopy(levels_dict[i]["og_enemies"])
    for platform in og_platforms:
        if platform in moving_platforms:
            moving_platforms[platform][0] = og_platforms[platform][0].copy()
        elif platform in moving_lava_platforms:
            moving_lava_platforms[platform][0] = og_platforms[platform][0].copy()
    for platform in og_scroller_platforms:
        if platform in scroller_platforms:
            scroller_platforms[platform][0] = og_scroller_platforms[platform][0].copy()
        elif platform in lava_scroller_platforms:
            lava_scroller_platforms[platform][0] = og_scroller_platforms[platform][0].copy()
    return blocked_left, blocked_right, velocities, active_level, levels_dict, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms

def enemy_find_player(enemy, player, platforms, moving_platforms, lava_platforms, moving_lava_platforms, aggro_speed):
    if enemy.x < player.x:
        enemy.x += aggro_speed * scale
        for platform in platforms:
            enemy = check_horizontal_landing(enemy, platforms[platform], "right")
        for platform in moving_platforms:
            enemy = check_horizontal_landing(enemy, moving_platforms[platform][0], "right")
        for lava in lava_platforms:
            enemy = check_horizontal_landing(enemy, lava_platforms[lava], "right")
        for lava in moving_lava_platforms:
            enemy = check_horizontal_landing(enemy, moving_lava_platforms[lava][0], "right")
    elif enemy.x > player.x:
        enemy.x -= aggro_speed * scale
        for platform in platforms:
            enemy = check_horizontal_landing(enemy, platforms[platform], "left")
        for platform in moving_platforms:
            enemy = check_horizontal_landing(enemy, moving_platforms[platform][0], "left")
        for lava in lava_platforms:
            enemy = check_horizontal_landing(enemy, lava_platforms[lava], "left")
        for lava in moving_lava_platforms:
            enemy = check_horizontal_landing(enemy, moving_lava_platforms[lava][0], "left")
    return enemy

def enemy_ambush_player(enemy, player, platforms, moving_platforms, lava_platforms, moving_lava_platforms, ambush_number):
    if ambush_number == 0:
        attack = random.randint(1, 175)
        if attack == 1:
            ambush_number = 1.5 * 60
    elif ambush_number > 0:
        ambush_number -= 1
        if enemy.x < player.x:
            enemy.x += 7 * scale
            for platform in platforms:
                enemy = check_horizontal_landing(enemy, platforms[platform], "right") # NOTE Adding the horizontal landing to the enemy's default monitoring behaviour will be essential later on
            for platform in moving_platforms:
                enemy = check_horizontal_landing(enemy, moving_platforms[platform][0], "right")
            for lava in lava_platforms:
                enemy = check_horizontal_landing(enemy, lava_platforms[lava], "right")
            for lava in moving_lava_platforms:
                enemy = check_horizontal_landing(enemy, moving_lava_platforms[lava][0], "right")
        elif enemy.x > player.x:
            enemy.x -= 7 * scale
            for platform in platforms:
                enemy = check_horizontal_landing(enemy, platforms[platform], "left")
            for platform in moving_platforms:
                enemy = check_horizontal_landing(enemy, moving_platforms[platform][0], "left")
            for lava in lava_platforms:
                enemy = check_horizontal_landing(enemy, lava_platforms[lava], "left")
            for lava in moving_lava_platforms:
                enemy = check_horizontal_landing(enemy, moving_lava_platforms[lava][0], "left")
    return enemy, ambush_number


def change_cheat_completion(button_clicked, completion_dict):
    if button_clicked == 5 or completion_dict[button_clicked + 1][0] == False:
        completion_dict[button_clicked][0] = not completion_dict[button_clicked][0]
        if completion_dict[button_clicked][0]:
            for i in range(1, button_clicked):
                completion_dict[i][0] = True
    return completion_dict

# Game Loop
running = True
while running:

# Skins Screen
    if active_screen["skins"]:
        pygame.draw.rect(screen, colours["skyblue"], starting_screen_bg)
        screen.blit(skins_title_text, (625 * scale, 100 * scale))

        pygame.draw.rect(screen, colours["green"], c_save_button)
        screen.blit(c_save_text, (700 * scale, 800 * scale))

        for objects in skins_selector:
            pygame.draw.rect(screen, colours[skins_selector[objects][1]], skins_selector[objects][0])

        for event in pygame.event.get():
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    if mouse_x in range(c_save_button[0], c_save_button[0] + c_save_button[2]) and mouse_y in range(c_save_button[1], c_save_button[1] + c_save_button[3]):
                        active_screen = change_screen("skins", "main", active_screen)
                    if mouse_x in range(skins_selector["skin1_button"][0][0], skins_selector["skin1_button"][0][0] + skins_selector["skin1_button"][0][2]) and mouse_y in range(skins_selector["skin1_button"][0][1], skins_selector["skin1_button"][0][1] + skins_selector["skin1_button"][0][3]):
                        for skin in active_skin:
                            active_skin[skin] = False
                            active_skin["player_colour"] = True
                            skins_selector["skin1_button"][1] = "blue"
                            skins_selector["skin2_button"][1] = "screen_colour"
                            skins_selector["skin3_button"][1] = "screen_colour"
                            skins_selector["skin4_button"][1] = "screen_colour"
                            skins_selector["skin5_button"][1] = "screen_colour"
                            for objects in skins_selector:
                                pygame.draw.rect(screen, colours[skins_selector[objects][1]], skins_selector[objects][0])
                    if mouse_x in range(skins_selector["skin2_button"][0][0], skins_selector["skin2_button"][0][0] + skins_selector["skin2_button"][0][2]) and mouse_y in range(skins_selector["skin2_button"][0][1], skins_selector["skin2_button"][0][1] + skins_selector["skin2_button"][0][3]):
                        for skin in active_skin:
                            active_skin[skin] = False
                            active_skin["cyan"] = True
                            skins_selector["skin1_button"][1] = "screen_colour"
                            skins_selector["skin2_button"][1] = "blue"
                            skins_selector["skin3_button"][1] = "screen_colour"
                            skins_selector["skin4_button"][1] = "screen_colour"
                            skins_selector["skin5_button"][1] = "screen_colour"
                            for objects in skins_selector:
                                pygame.draw.rect(screen, colours[skins_selector[objects][1]], skins_selector[objects][0])
                    if mouse_x in range(skins_selector["skin3_button"][0][0], skins_selector["skin3_button"][0][0] + skins_selector["skin3_button"][0][2]) and mouse_y in range(skins_selector["skin3_button"][0][1], skins_selector["skin3_button"][0][1] + skins_selector["skin3_button"][0][3]):
                        for skin in active_skin:
                            active_skin[skin] = False
                            active_skin["purple"] = True
                            skins_selector["skin1_button"][1] = "screen_colour"
                            skins_selector["skin2_button"][1] = "screen_colour"
                            skins_selector["skin3_button"][1] = "blue"
                            skins_selector["skin4_button"][1] = "screen_colour"
                            skins_selector["skin5_button"][1] = "screen_colour"
                            for objects in skins_selector:
                                pygame.draw.rect(screen, colours[skins_selector[objects][1]], skins_selector[objects][0])
                    if mouse_x in range(skins_selector["skin4_button"][0][0], skins_selector["skin4_button"][0][0] + skins_selector["skin4_button"][0][2]) and mouse_y in range(skins_selector["skin4_button"][0][1], skins_selector["skin4_button"][0][1] + skins_selector["skin4_button"][0][3]):
                        for skin in active_skin:
                            active_skin[skin] = False
                            active_skin["magenta"] = True
                            skins_selector["skin1_button"][1] = "screen_colour"
                            skins_selector["skin2_button"][1] = "screen_colour"
                            skins_selector["skin3_button"][1] = "screen_colour"
                            skins_selector["skin4_button"][1] = "blue"
                            skins_selector["skin5_button"][1] = "screen_colour"
                            for objects in skins_selector:
                                pygame.draw.rect(screen, colours[skins_selector[objects][1]], skins_selector[objects][0])
                    if mouse_x in range(skins_selector["skin5_button"][0][0], skins_selector["skin5_button"][0][0] + skins_selector["skin5_button"][0][2]) and mouse_y in range(skins_selector["skin5_button"][0][1], skins_selector["skin5_button"][0][1] + skins_selector["skin5_button"][0][3]):
                        for skin in active_skin:
                            active_skin[skin] = False
                            active_skin["maroon"] = True
                            skins_selector["skin1_button"][1] = "screen_colour"
                            skins_selector["skin2_button"][1] = "screen_colour"
                            skins_selector["skin3_button"][1] = "screen_colour"
                            skins_selector["skin4_button"][1] = "screen_colour"
                            skins_selector["skin5_button"][1] = "blue"
                            for objects in skins_selector:
                                pygame.draw.rect(screen, colours[skins_selector[objects][1]], skins_selector[objects][0])


            # Handling exiting the game
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

# Cheat Screen 
    if active_screen["cheat"]:
        pygame.draw.rect(screen, colours["skyblue"], starting_screen_bg)
        screen.blit(cheat_title_text, (400 * scale, 100 * scale))
        pygame.draw.rect(screen, colours["blue"], m_back_button)
        screen.blit(back_text, (92 * scale, 67 * scale))

        for level in cheat_game_completion:
            if cheat_game_completion[level][0]:
                pygame.draw.rect(screen, colours["green"], cheat_game_completion[level][1])
            else:
                pygame.draw.rect(screen, colours["grey"], cheat_game_completion[level][1])

        screen.blit(c_lvl1_completion_text, (220 * scale, 310 * scale))
        screen.blit(c_lvl2_completion_text, (220 * scale, 410 * scale))
        screen.blit(c_lvl3_completion_text, (220 * scale, 510 * scale))
        screen.blit(c_lvl4_completion_text, (220 * scale, 610 * scale))
        screen.blit(c_lvl5_completion_text, (220 * scale, 710 * scale))
        screen.blit(c_completion_explain, (200 * scale, 270 * scale))

        pygame.draw.rect(screen, colours["green"], c_save_button)
        screen.blit(c_save_text, (700 * scale, 800 * scale))

        for event in pygame.event.get():
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    if mouse_x in range(m_back_button[0], m_back_button[0] + m_back_button[2]) and mouse_y in range(m_back_button[1], m_back_button[1] + m_back_button[3]):
                        active_screen = change_screen("cheat", "main", active_screen)
                    if mouse_x in range(c_save_button[0], c_save_button[0] + c_save_button[2]) and mouse_y in range(c_save_button[1], c_save_button[1] + c_save_button[3]):
                        game_completion[1] = "INCOMPLETE"
                        for i in range(2, 6):
                            game_completion[i] = "LOCKED"
                        for i in range(2, 6):
                            if cheat_game_completion[i][0]:
                                game_completion[i - 1] = "COMPLETE"
                                game_completion[i] = "INCOMPLETE"
                        active_screen = change_screen("cheat", "main", active_screen)
                    for i in range(2, 6):
                        if mouse_x in range(cheat_game_completion[i][1][0], cheat_game_completion[i][1][0] + cheat_game_completion[i][1][2]) and mouse_y in range(cheat_game_completion[i][1][1], cheat_game_completion[i][1][1] + cheat_game_completion[i][1][3]):
                            cheat_game_completion = change_cheat_completion(i, cheat_game_completion)

        # Handling exiting the game
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()


# Main Screen
    if active_screen["main"]:
        pygame.draw.rect(screen, colours["skyblue"], starting_screen_bg)
        screen.blit(title_text, (500 * scale, 100 * scale))
        pygame.draw.rect(screen, colours["green"], play_button)
        screen.blit(play_bt_text, (650 * scale, 375 * scale))
        pygame.draw.rect(screen, colours["green"], skins_button)
        screen.blit(skins_bt_text, (650 * scale, 525 * scale))
        pygame.draw.rect(screen, colours["green"], cheat_button)
        screen.blit(cheat_bt_text, (650 * scale, 675 * scale))

        for event in pygame.event.get():
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1: # Left click
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    if mouse_x in range(play_button[0], play_button[0] + play_button[2]) and mouse_y in range(play_button[1], play_button[1] + play_button[3]):
                        active_screen = change_screen("main", "levels", active_screen)
                    if mouse_x in range(skins_button[0], skins_button[0] + skins_button[2]) and mouse_y in range(skins_button[1], skins_button[1] + skins_button[3]):
                        active_screen = change_screen("main", "skins", active_screen)
                    if mouse_x in range(cheat_button[0], cheat_button[0] + cheat_button[2]) and mouse_y in range(cheat_button[1], cheat_button[1] + cheat_button[3]):
                        active_screen = change_screen("main", "cheat", active_screen)

        # Handling exiting the game
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()


# Levels Screen
    if active_screen["levels"]:
        levels_lvl1_text = lvlbox_font.render(f"1 - {game_completion[1]}", True, colours["black"])
        levels_lvl2_text = lvlbox_font.render(f"2 - {game_completion[2]}", True, colours["black"])
        levels_lvl3_text = lvlbox_font.render(f"3 - {game_completion[3]}", True, colours["black"])
        levels_lvl4_text = lvlbox_font.render(f"4 - {game_completion[4]}", True, colours["black"])
        levels_lvl5_text = lvlbox_font.render(f"5 - {game_completion[5]}", True, colours["black"])
        pygame.draw.rect(screen, colours["skyblue"], starting_screen_bg)
        pygame.draw.rect(screen, colours["blue"], m_back_button)
        screen.blit(back_text, (92 * scale, 67 * scale))
        screen.blit(levels_title_text, (625 * scale, 100 * scale))
        pygame.draw.rect(screen, colours["royal_blue"], levels_container)
        for i in range(1, 6):
            pygame.draw.rect(screen, colours["periwinkle"], levels_box[i])
            if game_completion[i] == "COMPLETE":
                pygame.draw.rect(screen, colours["light_green"], levels_box[i])
            if game_completion[i] == "INCOMPLETE":
                pygame.draw.rect(screen, colours["gold_yellow"], levels_box[i])
        screen.blit(levels_lvl1_text, (225 * scale, 400 * scale))
        screen.blit(levels_lvl2_text, (425 * scale, 650 * scale))
        screen.blit(levels_lvl3_text, (625 * scale, 400 * scale))
        screen.blit(levels_lvl4_text, (825 * scale, 650 * scale))
        screen.blit(levels_lvl5_text, (1025 * scale, 400 * scale))
        
        for event in pygame.event.get():
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    if mouse_x in range(m_back_button[0], m_back_button[0] + m_back_button[2]) and mouse_y in range(m_back_button[1], m_back_button[1] + m_back_button[3]):
                        active_screen = change_screen("levels", "main", active_screen)
                    for i in range(1, 6):
                        if mouse_x in range(levels_box[i][0], levels_box[i][0] + levels_box[i][2]) and mouse_y in range(levels_box[i][1], levels_box[i][1] + levels_box[i][3]) and game_completion[i] != "LOCKED":
                            for level in active_level:
                                active_level[level] = False
                            active_level[i] = True
                            active_screen = change_screen("levels", "play", active_screen)
                            blocked_left = False
                            blocked_right = False
                            for velocity in velocities:
                                velocities[velocity] = 0
                            levels_dict[i]["player"] = levels_dict[i]["og_player"].copy()
                            start_time = time.time()
                            elapsed_time = 0
                            active_speed_boost = 0
                            active_jump_boost = 0

            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

# Pause Screen
    if active_screen["pause"]:
        pygame.draw.rect(screen, colours["death_screen_colour"], death_screen)
        screen.blit(p_main_text, (600 * scale, 275 * scale))
        pygame.draw.rect(screen, colours["royal_blue"], w_playagain_button)
        screen.blit(p_restart_text, (325 * scale, 675 * scale))
        pygame.draw.rect(screen, colours["red"], w_quit_button)
        screen.blit(p_quit_text, (693.3 * scale, 675 * scale))
        pygame.draw.rect(screen, colours["green"], w_nextlevel_button)
        screen.blit(p_resume_text, (991.7 * scale, 675 * scale))

        for event in pygame.event.get():
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    if mouse_x in range(w_playagain_button[0], w_playagain_button[0] + w_playagain_button[2]) and mouse_y in range(w_playagain_button[1], w_playagain_button[1] + w_playagain_button[3]):
                        active_screen = change_screen("pause", "play", active_screen)
                        blocked_left, blocked_right, velocities, active_level, levels_dict, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms = reset_level(active_level, levels_dict, og_platforms, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms, og_scroller_platforms)
                        start_time = time.time()
                        elapsed_time = 0
                        active_speed_boost = 0
                        active_jump_boost = 0
                    if mouse_x in range(w_quit_button[0], w_quit_button[0] + w_quit_button[2]) and mouse_y in range(w_quit_button[1], w_quit_button[1] + w_quit_button[3]):
                        active_screen = change_screen("pause", "main", active_screen)
                    if mouse_x in range(w_nextlevel_button[0], w_nextlevel_button[0] + w_nextlevel_button[2]) and mouse_y in range(w_nextlevel_button[1], w_nextlevel_button[1] + w_nextlevel_button[3]):
                        active_screen = change_screen("pause", "play", active_screen)
                        start_time = time.time()
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
# Win Screen
    if active_screen["win"]:
        time_font = pygame.font.SysFont('calibri', int(25 * scale))
        time_text = time_font.render(f"Beaten in {elapsed_time:.2f} seconds", True, colours["black"])
        for i in range(1, 6):
            if active_level[i]:
                game_completion[i] = "COMPLETE"
                if game_completion[i + 1] == "LOCKED":
                    game_completion[i + 1] = "INCOMPLETE"
                pygame.draw.circle(screen, colours["screen_colour"], levels_dict[i]["coin_graphic"], 10 * scale)
        for colour in active_skin:
            if active_skin[colour]:
                pygame.draw.rect(screen, colours[colour], player)
        # Using death screen features just for convenience. May change later.
        pygame.draw.rect(screen, colours["death_screen_colour"], death_screen)
        screen.blit(w_main_text, (600 * scale, 275 * scale))
        screen.blit(time_text, (600 * scale, 375 * scale))
        if game_completion[5] != "COMPLETE":
            pygame.draw.rect(screen, colours["royal_blue"], w_playagain_button)
            screen.blit(w_playagain_text, (325 * scale, 675 * scale))
            pygame.draw.rect(screen, colours["red"], w_quit_button)
            screen.blit(w_quit_text, (693.3 * scale, 675 * scale))
            pygame.draw.rect(screen, colours["green"], w_nextlevel_button)
            screen.blit(w_nextlevel_text, (991.7 * scale, 675 * scale))
        elif game_completion[5] == "COMPLETE":
            pygame.draw.rect(screen, colours["royal_blue"], d_playagain_button)
            screen.blit(d_playagain_text, (375 * scale, 670 * scale))
            pygame.draw.rect(screen, colours["red"], d_quit_button)
            screen.blit(d_quit_text, (950 * scale, 670 * scale))
            screen.blit(w_lvl5_text, (620 * scale, 435 * scale))

        for event in pygame.event.get():
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1: # Left click
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    if mouse_x in range(int(300 * scale), int(533 * scale)) and mouse_y in range(int(650 * scale), int(750 * scale)) and active_level[5] == False:
                        active_screen = change_screen("win", "play", active_screen)
                        blocked_left, blocked_right, velocities, active_level, levels_dict, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms = reset_level(active_level, levels_dict, og_platforms, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms, og_scroller_platforms)
                        start_time = time.time()
                        elapsed_time = 0
                        active_speed_boost = 0
                        active_jump_boost = 0
                    if mouse_x in range(int(633 * scale), int(867 * scale)) and mouse_y in range(int(650 * scale), int(750 * scale)) and active_level[5] == False:
                        active_screen = change_screen("win", "main", active_screen)
                    if mouse_x in range(int(967 * scale), int(1200 * scale)) and mouse_y in range(int(650 * scale), int(750 * scale)) and active_level[5] == False:
                        active_level = change_level(active_level)
                        active_screen = change_screen("win", "play", active_screen)
                        blocked_left, blocked_right, velocities, active_level, levels_dict, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms = reset_level(active_level, levels_dict, og_platforms, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms, og_scroller_platforms)
                        start_time = time.time()
                        elapsed_time = 0
                        active_speed_boost = 0
                        active_jump_boost = 0
                    if mouse_x in range(int(300 * scale), int(700 * scale)) and mouse_y in range(int(650 * scale), int(750 * scale)) and active_level[5]:
                        active_screen = change_screen("win", "play", active_screen)
                        blocked_left, blocked_right, velocities, active_level, levels_dict, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms = reset_level(active_level, levels_dict, og_platforms, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms, og_scroller_platforms)
                        start_time = time.time()
                        elapsed_time = 0
                        active_speed_boost = 0
                        active_jump_boost = 0
                    if mouse_x in range(int(800 * scale), int(1200 * scale)) and mouse_y in range(int(650 * scale), int(750 * scale)) and active_level[5]:
                        active_screen = change_screen("win", "main", active_screen)
                    
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

# Death Screen
    if active_screen["death"]:
        pygame.draw.rect(screen, colours["death_screen_colour"], death_screen)
        screen.blit(d_main_text, (600 * scale, 275 * scale))
        pygame.draw.rect(screen, colours["royal_blue"], d_playagain_button)
        screen.blit(d_playagain_text, (375 * scale, 670 * scale))
        pygame.draw.rect(screen, colours["red"], d_quit_button)
        screen.blit(d_quit_text, (950 * scale, 670 * scale))
        active_speed_boost = 0
        active_jump_boost = 0

        for event in pygame.event.get():
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    if mouse_x in range(int(300 * scale), int(700 * scale)) and mouse_y in range(int(650 * scale), int(750 * scale)):
                        active_screen = change_screen("death", "play", active_screen)
                        blocked_left, blocked_right, velocities, active_level, levels_dict, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms = reset_level(active_level, levels_dict, og_platforms, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms, og_scroller_platforms)
                        start_time = time.time()
                        elapsed_time = 0
                    if mouse_x in range(int(800 * scale), int(1200 * scale)) and mouse_y in range(int(650 * scale), int(750 * scale)):
                        active_screen = change_screen("death", "main", active_screen)
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

# Playing
    if active_screen["play"]:
        screen.fill(colours["screen_colour"]) # background

        for i in range(1, 6):
            if active_level[i]:
                platforms = levels_dict[i]["normal"]
                bouncy_platforms = levels_dict[i]["bouncy"]
                moving_platforms = levels_dict[i]["moving"]
                og_platforms = levels_dict[i]["og"].copy()
                player = levels_dict[i]["player"]
                coin_hitbox = levels_dict[i]["coin_hitbox"]
                coin_graphic = levels_dict[i]["coin_graphic"]
                lava_platforms = levels_dict[i]["lava"].copy()
                moving_lava_platforms = levels_dict[i]["moving_lava"]
                powerups = levels_dict[i]["powerups"]
                enemies = levels_dict[i]["enemies"]
                og_enemies = levels_dict[i]["og_enemies"]
                scroller_platforms = levels_dict[i]["scroller_platforms"]
                lava_scroller_platforms = levels_dict[i]["lava_scroller_platforms"]
                og_scroller_platforms = levels_dict[i]["og_scroller_platforms"]

        player.y -= velocities["player"]
        for enemy in enemies:
            enemies[enemy][0].y -= velocities[enemy]
        grounded = {
            "player": False,
            "enemy1": False,
            "enemy2": False,
            "enemy3": False,
            "enemy4": False,
            "enemy5": False,
            "enemy6": False,
            "enemy7": False,
            "enemy8": False,
            "enemy9": False,
            "enemy10": False,
            "enemy11": False,
        }


        if active_speed_boost > 0:
            active_speed_boost -= 1
            move_speed = 10 * scale
        else:
            move_speed = 5 * scale

        if active_jump_boost > 0:
            active_jump_boost -= 1
            jump_strength = 18 * scale
        else:
            jump_strength = 12 * scale

        for platform in platforms:
            player, velocities["player"], landed = check_vertical_landing(player, platforms[platform], velocities["player"])
            if landed:
                grounded["player"] = True
            for enemy in enemies:
                enemies[enemy][0], velocities[enemy], landed = check_vertical_landing(enemies[enemy][0], platforms[platform], velocities[enemy])
                if landed:
                    grounded[enemy] = True

        for platform in moving_platforms:
            player, velocities["player"], landed = check_vertical_landing(player, moving_platforms[platform][0], velocities["player"])
            if landed:
                grounded["player"] = True
            for enemy in enemies:
                enemies[enemy][0], velocities[enemy], landed = check_vertical_landing(enemies[enemy][0], moving_platforms[platform][0], velocities[enemy])
                if landed:
                    grounded[enemy] = True

        for platform in scroller_platforms:
            player, velocities["player"], landed = check_vertical_landing(player, scroller_platforms[platform][0], velocities["player"])
            if landed:
                grounded["player"] = True
            for enemy in enemies:
                enemies[enemy][0], velocities[enemy], landed = check_vertical_landing(enemies[enemy][0], scroller_platforms[platform][0], velocities[enemy])
                if landed:
                    grounded[enemy] = True 


        for platform in bouncy_platforms:
            if player.colliderect(bouncy_platforms[platform]):
                velocities["player"] = 17 * scale
                grounded["player"] = False
            for enemy in enemies:
                if enemies[enemy][0].colliderect(bouncy_platforms[platform]):
                    velocities[enemy] = 17 * scale
                    grounded[enemy] = False


        for lava in lava_platforms:
            for enemy in enemies:
                if enemies[enemy][0].colliderect(lava_platforms[lava]):
                    enemies[enemy][0], velocities[enemy], landed = check_vertical_landing(enemies[enemy][0], lava_platforms[lava], velocities[enemy])
                    if landed:
                        grounded[enemy] = True

        for lava in moving_lava_platforms:
            for enemy in enemies:
                enemies[enemy][0], velocities[enemy], landed = check_vertical_landing(enemies[enemy][0], moving_lava_platforms[lava][0], velocities[enemy])
                if landed:
                    grounded[enemy] = True

        for lava in lava_scroller_platforms:
            for enemy in enemies:
                enemies[enemy][0], velocities[enemy], landed = check_vertical_landing(enemies[enemy][0], lava_scroller_platforms[lava][0], velocities[enemy])


        for powerup in powerups:
            if player.colliderect(powerups[powerup][0]):
                if powerups[powerup][1] == "speedboost":
                    active_speed_boost = 300
                elif powerups[powerup][1] == "jumpboost":
                    active_jump_boost = 300

        for enemy in enemies:
            if player.x in range(int(enemies[enemy][1][0]), int(enemies[enemy][1][1])) and player.y in range(int(enemies[enemy][1][2]), int(enemies[enemy][1][3])):
                if enemies[enemy][3] == "normal":
                    enemies[enemy][0] = enemy_find_player(enemies[enemy][0], player, platforms, moving_platforms, lava_platforms, moving_lava_platforms, 3 * scale)
                elif enemies[enemy][3] == "jumping":
                    enemies[enemy][0] = enemy_find_player(enemies[enemy][0], player, platforms, moving_platforms, lava_platforms, moving_lava_platforms, 2.8 * scale)
                elif enemies[enemy][3] == "bosst1":
                    enemies[enemy][0] = enemy_find_player(enemies[enemy][0], player, platforms, moving_platforms, lava_platforms, moving_lava_platforms, 5 * scale)
                elif enemies[enemy][3] == "ambush":
                    enemies[enemy][0], enemies[enemy][4] = enemy_ambush_player(enemies[enemy][0], player, platforms, moving_platforms, lava_platforms, moving_lava_platforms, enemies[enemy][4])
                    if enemies[enemy][4] == 0:
                        if enemies[enemy][2] == "left":
                            if enemies[enemy][0].left <= enemies[enemy][1][0]:
                                enemies[enemy][2] = "right"
                            else:
                                enemies[enemy][0].x -= 1 * scale
                        if enemies[enemy][2] == "right":
                            if enemies[enemy][0].right >= enemies[enemy][1][1]:
                                enemies[enemy][2] = "left"
                            else:
                                enemies[enemy][0].x += 1 * scale
                    elif enemies[enemy][4] > 0:
                        if grounded[enemy]:
                            velocities[enemy] += bot_jump_strength
                            grounded[enemy] = False
                elif enemies[enemy][3] == "bosst2":
                    enemies[enemy][0] = enemy_find_player(enemies[enemy][0], player, platforms, moving_platforms, lava_platforms, moving_lava_platforms, 12 * scale)
                    if grounded[enemy]:
                        velocities[enemy] += bot_jump_strength
                        grounded[enemy] = False
            else:
                if enemies[enemy][2] == "left":
                    if enemies[enemy][0].left <= enemies[enemy][1][0]:
                        enemies[enemy][2] = "right"
                    else:
                        enemies[enemy][0].x -= 1 * scale
                if enemies[enemy][2] == "right":
                    if enemies[enemy][0].right >= enemies[enemy][1][1]:
                        enemies[enemy][2] = "left"
                    else:
                        enemies[enemy][0].x += 1 * scale
            if enemies[enemy][3] == "jumping":
                random_number = random.randint(1, 200)
                if random_number == 1:
                    if grounded[enemy]:
                        velocities[enemy] += bot_jump_strength
                        grounded[enemy] = False
            if enemies[enemy][3] == "bosst1":
                random_number = random.randint(1, 75)
                if random_number == 1:
                    if grounded[enemy]:
                        velocities[enemy] += bot_jump_strength
                        grounded[enemy] = False



            if player.colliderect(enemies[enemy][0]):
                active_screen = change_screen("play", "death", active_screen)

        if not grounded["player"]:
            velocities["player"] -= gravity
        for enemy in enemies:
            if not grounded[enemy]:
                velocities[enemy] -= gravity

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                if event.key in (pygame.K_w, pygame.K_UP, pygame.K_SPACE):
                    if grounded["player"]:
                        velocities["player"] += jump_strength
                        grounded["player"] = False
                if event.key == pygame.K_r:
                    blocked_left, blocked_right, velocities, active_level, levels_dict, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms = reset_level(active_level, levels_dict, og_platforms, moving_platforms, moving_lava_platforms, scroller_platforms, lava_scroller_platforms, og_scroller_platforms)
                    start_time = time.time()
                    elapsed_time = 0
                    active_speed_boost = 0
                    active_jump_boost = 0
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    if mouse_x in range(pause_button[0], pause_button[0] + pause_button[2]) and mouse_y in range(pause_button[1], pause_button[1] + pause_button[3]):
                        active_screen = change_screen("play", "pause", active_screen)
                        end_time = time.time()
                        elapsed_time += (end_time - start_time)

        # Get the state of all keys
        keys = pygame.key.get_pressed()
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            player.x -= move_speed
            for platform in platforms:
                player = check_horizontal_landing(player, platforms[platform], "left")
            for platform in moving_platforms:
                player = check_horizontal_landing(player, moving_platforms[platform][0], "left")
            for platform in scroller_platforms:
                player = check_horizontal_landing(player, scroller_platforms[platform][0], "left")
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            player.x += move_speed
            for platform in platforms:
                player = check_horizontal_landing(player, platforms[platform], "right")
            for platform in moving_platforms:
                player = check_horizontal_landing(player, moving_platforms[platform][0], "right")
            for platform in scroller_platforms:
                player = check_horizontal_landing(player, scroller_platforms[platform][0], "right")

        if player.colliderect(coin_hitbox):
            active_screen = change_screen("play", "win", active_screen)
            end_time = time.time()
            elapsed_time += end_time - start_time
        for lava in lava_platforms:
            if player.colliderect(lava_platforms[lava]):
                active_screen = change_screen("play", "death", active_screen)
        for lava in moving_lava_platforms:
            if player.colliderect(moving_lava_platforms[lava][0]):
                active_screen = change_screen("play", "death", active_screen)


        # Different for every level
        for platform in platforms:
            pygame.draw.rect(screen, colours["wall_colour"], platforms[platform])
        for lava in lava_platforms:
            pygame.draw.rect(screen, colours["lava_colour"], lava_platforms[lava])
        for platform in bouncy_platforms:
            pygame.draw.rect(screen, colours["bouncy_colour"], bouncy_platforms[platform])
        for platform in moving_platforms:
            pygame.draw.rect(screen, colours["wall_colour"], moving_platforms[platform][0])
            
            if moving_platforms[platform][1][4] == "horizontal":
                moving_platforms[platform][0], moving_platforms[platform][1][3] = hz_moving_platforms(moving_platforms[platform][0], moving_platforms[platform][1][0], moving_platforms[platform][1][1], moving_platforms[platform][1][2], moving_platforms[platform][1][3])
            
            if moving_platforms[platform][1][4] == "vertical":
                moving_platforms[platform][0], moving_platforms[platform][1][3] = vt_moving_platforms(moving_platforms[platform][0], moving_platforms[platform][1][0], moving_platforms[platform][1][1], moving_platforms[platform][1][2], moving_platforms[platform][1][3])
        
        for platform in moving_lava_platforms:
            pygame.draw.rect(screen, colours["lava_colour"], moving_lava_platforms[platform][0])
            
            if moving_lava_platforms[platform][1][4] == "horizontal":
                moving_lava_platforms[platform][0], moving_lava_platforms[platform][1][3] = hz_moving_platforms(moving_lava_platforms[platform][0], moving_lava_platforms[platform][1][0], moving_lava_platforms[platform][1][1], moving_lava_platforms[platform][1][2], moving_lava_platforms[platform][1][3])
            
            if moving_lava_platforms[platform][1][4] == "vertical":
                moving_lava_platforms[platform][0], moving_lava_platforms[platform][1][3] = vt_moving_platforms(moving_lava_platforms[platform][0], moving_lava_platforms[platform][1][0], moving_lava_platforms[platform][1][1], moving_lava_platforms[platform][1][2], moving_lava_platforms[platform][1][3])

        for platform in scroller_platforms:
            pygame.draw.rect(screen, colours["wall_colour"], scroller_platforms[platform][0])

            if scroller_platforms[platform][2] == "vertical":
                scroller_platforms[platform][0], scroller_platforms[platform][1][3]= vt_scrolling_platforms(scroller_platforms[platform][0], scroller_platforms[platform][1][0], scroller_platforms[platform][1][1], scroller_platforms[platform][1][2], scroller_platforms[platform][1][3], scroller_platforms[platform][1][4], scroller_platforms[platform][1][5], og_scroller_platforms[platform][0])
            elif scroller_platforms[platform][2] == "horizontal":
                scroller_platforms[platform][0], scroller_platforms[platform][1][3]= hz_scrolling_platforms(scroller_platforms[platform][0], scroller_platforms[platform][1][0], scroller_platforms[platform][1][1], scroller_platforms[platform][1][2], scroller_platforms[platform][1][3], scroller_platforms[platform][1][4], scroller_platforms[platform][1][5], og_scroller_platforms[platform][0])
            
        for platform in lava_scroller_platforms:
            pygame.draw.rect(screen, colours["lava_colour"], lava_scroller_platforms[platform][0])

            if lava_scroller_platforms[platform][2] == "vertical":
                lava_scroller_platforms[platform][0], lava_scroller_platforms[platform][1][3]= vt_scrolling_platforms(lava_scroller_platforms[platform][0], lava_scroller_platforms[platform][1][0], lava_scroller_platforms[platform][1][1], lava_scroller_platforms[platform][1][2], lava_scroller_platforms[platform][1][3], lava_scroller_platforms[platform][1][4], lava_scroller_platforms[platform][1][5], og_scroller_platforms[platform][0])
            elif lava_scroller_platforms[platform][2] == "horizontal":
                lava_scroller_platforms[platform][0], lava_scroller_platforms[platform][1][3]= hz_scrolling_platforms(lava_scroller_platforms[platform][0], lava_scroller_platforms[platform][1][0], lava_scroller_platforms[platform][1][1], lava_scroller_platforms[platform][1][2], lava_scroller_platforms[platform][1][3], lava_scroller_platforms[platform][1][4], lava_scroller_platforms[platform][1][5], og_scroller_platforms[platform][0])

        for colour in active_skin:
            if active_skin[colour]:
                pygame.draw.rect(screen, colours[colour], player)
        pygame.draw.circle(screen, colours["gold_yellow"], coin_graphic, 10 * scale)

        for powerup in powerups:
            if powerups[powerup][1] == "speedboost":
                pygame.draw.rect(screen, colours["orange"], powerups[powerup][0])
            elif powerups[powerup][1] == "jumpboost":
                pygame.draw.rect(screen, colours["lime_green"], powerups[powerup][0])

        for enemy in enemies:
            pygame.draw.rect(screen, colours["lava_colour"], enemies[enemy][0])
        
        pygame.draw.rect(screen, colours["grey"], pause_button)
        pygame.draw.rect(screen, colours["white"], pause_button_shape1)
        pygame.draw.rect(screen, colours["white"], pause_button_shape2)
    clock.tick(60)
    pygame.display.flip()