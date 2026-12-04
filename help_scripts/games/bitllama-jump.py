
import os
import sys
import time
import random
import shutil

# Keyboard input
if os.name == "nt":
    import msvcrt

    def get_key():
        if msvcrt.kbhit():
            key = msvcrt.getwch()

            if key in ("\x00", "\xe0"):
                key = msvcrt.getwch()
                return " " if key == "H" else ""

            return key

        return ""

else:
    import select
    import termios
    import tty

    def get_key():
        if select.select([sys.stdin], [], [], 0)[0]:
            return sys.stdin.read(1)
        return ""


# Configuration
WIDTH = min(110, shutil.get_terminal_size().columns - 2)
HEIGHT = 20
GROUND = 18
PLAYER_X = 5

FPS = 60

GRAVITY = 0.075
JUMP_POWER = 1.15

START_SPEED = 1.0
MAX_SPEED = 2.5

GREEN = "\033[92m"
RESET = "\033[0m"

# Small Bitllama logo
LLAMA = [
    "      █ █  ",
    "     ████  ",
    "     █ ████",
    "     █████ ",
    "     ██    ",
    "███████    ",
    " ██████    ",
    " ██  ██    ",
]

CACTUS = [
    "  ██  ",
    "█ ██ █",
    "██████",
    "  ██  ",
]

SMALL_CACTUS = [
    " ██ ",
    "████",
    " ██ ",
]


def draw_sprite(screen, sprite, x, y):
    for row, line in enumerate(sprite):
        for col, char in enumerate(line):
            px = int(x) + col
            py = int(y) + row

            if (
                char != " "
                and 0 <= px < WIDTH
                and 0 <= py < GROUND
            ):
                screen[py][px] = char


def sprite_pixels(sprite, x, y):
    return {
        (int(x) + col, int(y) + row)
        for row, line in enumerate(sprite)
        for col, char in enumerate(line)
        if char != " "
    }


def game():
    y = 0.0
    velocity = 0.0

    obstacles = []

    score = 0
    best = 0
    frame = 0

    spawn = 40

    dead = False
    started = False

    sys.stdout.write("\033[2J\033[H\033[?25l")

    while True:
        frame_start = time.monotonic()

        key = get_key()

        if key.lower() == "q":
            break

        if key.lower() == "r" or (dead and key == " "):
            y = 0.0
            velocity = 0.0

            obstacles = []

            score = 0
            frame = 0
            spawn = 40

            dead = False
            started = True
            key = ""

        # Jump
        if key == " " and not dead:
            started = True

            if y == 0:
                velocity = JUMP_POWER

        if started and not dead:
            frame += 1
            score = frame // 6

            speed = min(
                MAX_SPEED,
                START_SPEED + score * 0.002
            )

            # Jump physics
            y += velocity
            velocity -= GRAVITY

            if y <= 0:
                y = 0.0
                velocity = 0.0

            # Generate obstacles
            spawn -= 1

            if spawn <= 0:
                obstacles.append({
                    "x": float(WIDTH),
                    "sprite": random.choice([
                        CACTUS,
                        SMALL_CACTUS
                    ])
                })

                spawn = random.randint(55, 100)

            # Move obstacles
            for obstacle in obstacles:
                obstacle["x"] -= speed

            obstacles = [
                obstacle
                for obstacle in obstacles
                if obstacle["x"] > -10
            ]

        # Animate llama
        llama = LLAMA.copy()

        if started and not dead and y == 0:
            if (frame // 5) % 2 == 0:
                llama[-1] = " ██   █    "
            else:
                llama[-1] = " █   ██    "

        if y > 0:
            llama[-1] = "  █  █     "

        player_y = GROUND - len(llama) - int(y)

        # Pixel-perfect collision
        if started and not dead:
            player_pixels = sprite_pixels(
                llama,
                PLAYER_X,
                player_y
            )

            for obstacle in obstacles:
                sprite = obstacle["sprite"]

                obstacle_pixels = sprite_pixels(
                    sprite,
                    obstacle["x"],
                    GROUND - len(sprite)
                )

                if player_pixels & obstacle_pixels:
                    dead = True
                    break

            best = max(best, score)

        # Screen buffer
        screen = [
            [" "] * WIDTH
            for _ in range(HEIGHT)
        ]

        # Animated ground
        for x in range(WIDTH):
            screen[GROUND][x] = "━"

            if (x + frame) % 13 == 0:
                screen[GROUND + 1][x] = "·"

        # Draw llama
        draw_sprite(
            screen,
            llama,
            PLAYER_X,
            player_y
        )

        # Draw obstacles
        for obstacle in obstacles:
            sprite = obstacle["sprite"]

            draw_sprite(
                screen,
                sprite,
                obstacle["x"],
                GROUND - len(sprite)
            )

        # Header
        title = "BITLLAMA JUMP"

        scores = "SCORE: %05d  BEST: %05d" % (
            score,
            best
        )

        spacing = max(
            2,
            WIDTH - len(title) - len(scores)
        )

        dots = "." * (
            (int(time.monotonic() * 2) % 3) + 1
        )

        output = [
            "\033[H" + GREEN,
            title + " " * spacing + scores,
            "> Loading AI model" + dots,
            ""
        ]

        output += [
            "".join(row)
            for row in screen
        ]

        if dead:
            message = "GAME OVER | SPACE to retry"

        elif not started:
            message = "PRESS SPACE TO START"

        else:
            message = "SPACE: Jump | R: Restart | Q: Quit"

        output.append(message.center(WIDTH))

        sys.stdout.write(
            "\n".join(output) + RESET + "\033[J"
        )

        sys.stdout.flush()

        elapsed = time.monotonic() - frame_start

        time.sleep(max(0, 1 / FPS - elapsed))


# Terminal initialization
settings = None

try:
    if os.name == "nt":
        os.system("")
    else:
        settings = termios.tcgetattr(sys.stdin)
        tty.setcbreak(sys.stdin.fileno())

    game()

except KeyboardInterrupt:
    pass

finally:
    if settings is not None:
        termios.tcsetattr(
            sys.stdin,
            termios.TCSADRAIN,
            settings
        )

    sys.stdout.write("\033[0m\033[?25h\n")
    sys.stdout.flush()
