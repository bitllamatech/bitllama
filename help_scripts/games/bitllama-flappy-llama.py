
import os
import sys
import time
import random
import shutil

# Cross-platform keyboard input
if os.name == "nt":
    import msvcrt

    def get_key():
        if msvcrt.kbhit():
            key = msvcrt.getwch()

            if key in ("\x00", "\xe0"):
                return " " if msvcrt.getwch() == "H" else ""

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
terminal = shutil.get_terminal_size()

WIDTH = min(110, terminal.columns - 2)
HEIGHT = min(24, terminal.lines - 6)

FPS = 60
PLAYER_X = 8

GRAVITY = 0.035
FLAP_POWER = -0.55

START_SPEED = 0.50
MAX_SPEED = 1.20

PIPE_WIDTH = 4
PIPE_GAP = 12
PIPE_DISTANCE = 38

GREEN = "\033[92m"
RESET = "\033[0m"

# Small Bitllama mascot with two eyes
LLAMA = [
    "   █   █",
    "   █████",
    "   █ █ █",
    "   █████",
    "██████  ",
    " █  █   ",
]


def draw_sprite(screen, sprite, x, y):
    for row, line in enumerate(sprite):
        for col, char in enumerate(line):
            px = int(x) + col
            py = int(y) + row

            if (
                char != " "
                and 0 <= px < WIDTH
                and 0 <= py < HEIGHT
            ):
                screen[py][px] = char


def create_pipe(x):
    gap = min(PIPE_GAP, HEIGHT - 4)

    return {
        "x": float(x),
        "top": random.randint(
            2,
            HEIGHT - gap - 2
        ),
        "gap": gap,
        "passed": False
    }


def pipe_pixels(pipe):
    pixels = set()

    left = int(pipe["x"])
    top = pipe["top"]
    bottom = top + pipe["gap"]

    # Main pipe body
    for x in range(left, left + PIPE_WIDTH):

        for row in range(top):
            pixels.add((x, row))

        for row in range(bottom, HEIGHT):
            pixels.add((x, row))

    # Wider pipe edges
    for x in range(
        left - 1,
        left + PIPE_WIDTH + 1
    ):
        pixels.add((x, top - 1))
        pixels.add((x, bottom))

    return pixels


def collision(sprite, y, pipes):
    if y < 0 or y + len(sprite) > HEIGHT:
        return True

    player_pixels = {
        (PLAYER_X + col, int(y) + row)
        for row, line in enumerate(sprite)
        for col, char in enumerate(line)
        if char != " "
    }

    for pipe in pipes:
        if player_pixels & pipe_pixels(pipe):
            return True

    return False


def game():
    y = float((HEIGHT - len(LLAMA)) // 2)
    velocity = 0.0

    score = 0
    best = 0
    frame = 0

    pipes = []

    started = False
    dead = False

    sys.stdout.write(
        "\033[2J\033[H\033[?25l"
    )

    while True:
        frame_start = time.monotonic()

        key = get_key()

        # Quit
        if key.lower() == "q":
            break

        # Restart
        if key.lower() == "r" or (
            dead and key == " "
        ):
            y = float(
                (HEIGHT - len(LLAMA)) // 2
            )

            velocity = 0.0
            score = 0
            frame = 0

            pipes = [
                create_pipe(WIDTH - 1)
            ]

            started = True
            dead = False
            key = " "

        # Fly upward
        if key == " " and not dead:

            if not started:
                started = True

                pipes = [
                    create_pipe(WIDTH - 1)
                ]

            velocity = FLAP_POWER

        # Update game
        if started and not dead:
            frame += 1

            speed = min(
                MAX_SPEED,
                START_SPEED + score * 0.025
            )

            # Gravity
            velocity += GRAVITY

            # Limit falling speed
            velocity = min(velocity, 0.9)

            y += velocity

            # Move pipes
            for pipe in pipes:
                pipe["x"] -= speed

            # Remove old pipes
            pipes = [
                pipe for pipe in pipes
                if pipe["x"] > -PIPE_WIDTH - 2
            ]

            # Generate new pipes
            if (
                not pipes
                or pipes[-1]["x"]
                < WIDTH - PIPE_DISTANCE
            ):
                pipes.append(
                    create_pipe(WIDTH)
                )

        # Animate llama legs
        llama = LLAMA.copy()

        if started and not dead:

            if (frame // 8) % 2 == 0:
                llama[-1] = " █  █   "

            else:
                llama[-1] = "  █  █  "

        # Check collisions
        if started and not dead:

            if collision(llama, y, pipes):
                dead = True

            else:
                # Score when passing pipes
                for pipe in pipes:

                    if (
                        int(pipe["x"])
                        + PIPE_WIDTH + 1
                        <= PLAYER_X
                        and not pipe["passed"]
                    ):
                        pipe["passed"] = True
                        score += 1
                        best = max(best, score)

        # Create screen buffer
        screen = [
            [" "] * WIDTH
            for _ in range(HEIGHT)
        ]

        # Draw pipes
        for pipe in pipes:

            for px, py in pipe_pixels(pipe):

                if (
                    0 <= px < WIDTH
                    and 0 <= py < HEIGHT
                ):
                    screen[py][px] = "█"

        # Draw llama
        draw_sprite(
            screen,
            llama,
            PLAYER_X,
            y
        )

        # Header
        title = "FLAPPY LLAMA"

        scores = "SCORE: %04d  BEST: %04d" % (
            score,
            best
        )

        spacing = max(
            2,
            WIDTH - len(title) - len(scores)
        )

        dots = "." * (
            int(time.monotonic() * 2) % 3 + 1
        )

        output = [
            "\033[H" + GREEN,
            title + " " * spacing + scores,
            "> Loading AI model" + dots,
            "━" * WIDTH
        ]

        # Render game area
        output += [
            "".join(row)
            for row in screen
        ]

        output.append("━" * WIDTH)

        # Status message
        if dead:
            message = (
                "GAME OVER | SPACE: Retry | Q: Quit"
            )

        elif not started:
            message = "PRESS SPACE TO START"

        else:
            message = (
                "SPACE: Fly | R: Restart | Q: Quit"
            )

        output.append(
            message.center(WIDTH)
        )

        # Render entire frame
        sys.stdout.write(
            "\n".join(output)
            + RESET
            + "\033[J"
        )

        sys.stdout.flush()

        # Maintain target FPS
        elapsed = (
            time.monotonic() - frame_start
        )

        time.sleep(
            max(0, 1 / FPS - elapsed)
        )


# Terminal initialization
settings = None

if WIDTH < 40 or HEIGHT < 18:
    print("Please enlarge your terminal window.")
    sys.exit(1)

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

    sys.stdout.write(
        "\033[0m\033[?25h\n"
    )

    sys.stdout.flush()
