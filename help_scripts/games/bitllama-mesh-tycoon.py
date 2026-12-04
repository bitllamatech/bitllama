
import os
import sys
import time
import shutil
import math
import random

if os.name == "nt":
    import msvcrt

    def get_key():
        return msvcrt.getwch() if msvcrt.kbhit() else ""

else:
    import select
    import termios
    import tty

    def get_key():
        if select.select([sys.stdin], [], [], 0)[0]:
            return sys.stdin.read(1)
        return ""


GREEN = "\033[92m"
DIM = "\033[32m"
WHITE = "\033[97m"
YELLOW = "\033[93m"
RED = "\033[91m"
RESET = "\033[0m"

FPS = 15

WIDTH = min(
    100,
    shutil.get_terminal_size().columns - 2
)

# GPU shop
GPUS = [
    {
        "name": "RTX 3060",
        "vram": 12,
        "price": 150,
        "income": 2
    },
    {
        "name": "RTX 3090",
        "vram": 24,
        "price": 500,
        "income": 7
    },
    {
        "name": "RTX 4090",
        "vram": 24,
        "price": 1200,
        "income": 18
    },
    {
        "name": "RTX 5090",
        "vram": 32,
        "price": 2200,
        "income": 35
    },
    {
        "name": "H100",
        "vram": 80,
        "price": 6000,
        "income": 100
    },
    {
        "name": "H200",
        "vram": 141,
        "price": 12000,
        "income": 220
    }
]

# Model unlocks
MODELS = [
    ("SmolLM 360M", 1, 1.0),
    ("Gemma 4B", 4, 1.2),
    ("Llama 8B", 8, 1.5),
    ("Gemma 27B", 20, 2.0),
    ("Llama 70B", 48, 3.0),
    ("DeepSeek V3", 400, 5.0),
    ("Kimi", 700, 8.0),
    ("GLM", 1000, 10.0),
    ("Bitllama AGI", 10000, 25.0)
]


def new_game():
    return {
        "money": 100.0,
        "earned": 0.0,
        "requests": 0.0,
        "tokens": 0.0,
        "owned": [1, 0, 0, 0, 0, 0],
        "network_level": 1,
        "power_level": 1,
        "started": time.monotonic(),
        "log": [
            "RTX 3060 connected.",
            "Bitllama Mesh is online."
        ]
    }


def add_log(state, message):
    state["log"].append(message)
    state["log"] = state["log"][-3:]


def get_stats(state):
    vram = sum(
        gpu["vram"] * state["owned"][i]
        for i, gpu in enumerate(GPUS)
    )

    nodes = sum(state["owned"])

    base_income = sum(
        gpu["income"] * state["owned"][i]
        for i, gpu in enumerate(GPUS)
    )

    model = MODELS[0]

    for candidate in MODELS:
        if vram >= candidate[1]:
            model = candidate

    efficiency = min(
        1.0,
        0.65 + state["network_level"] * 0.07
    )

    gross = (
        base_income
        * model[2]
        * efficiency
    )

    electricity = (
        nodes * 0.10
        / state["power_level"]
    )

    income = max(
        0,
        gross - electricity
    )

    return {
        "vram": vram,
        "nodes": nodes,
        "model": model,
        "income": income,
        "electricity": electricity,
        "efficiency": efficiency
    }


def buy_gpu(state, index):
    gpu = GPUS[index]

    if state["money"] < gpu["price"]:
        add_log(
            state,
            "Not enough money for " + gpu["name"]
        )
        return

    old_model = get_stats(state)["model"][0]

    state["money"] -= gpu["price"]
    state["owned"][index] += 1

    add_log(
        state,
        "%s connected. +%d GB VRAM" % (
            gpu["name"],
            gpu["vram"]
        )
    )

    new_model = get_stats(state)["model"][0]

    if new_model != old_model:
        add_log(
            state,
            "MODEL UNLOCKED: " + new_model
        )


def upgrade_network(state):
    cost = 200 * state["network_level"]

    if state["network_level"] >= 5:
        add_log(state, "Network fully upgraded.")
        return

    if state["money"] < cost:
        add_log(state, "Not enough money.")
        return

    state["money"] -= cost
    state["network_level"] += 1

    add_log(
        state,
        "Network bandwidth upgraded."
    )


def upgrade_power(state):
    cost = 300 * state["power_level"]

    if state["money"] < cost:
        add_log(state, "Not enough money.")
        return

    state["money"] -= cost
    state["power_level"] += 1

    add_log(
        state,
        "Power efficiency upgraded."
    )


def draw_mesh(nodes, frame):
    w = WIDTH
    h = 9

    screen = [
        [" "] * w
        for _ in range(h)
    ]

    cx = w // 2
    cy = h // 2

    count = min(nodes, 16)

    def put(x, y, char):
        if 0 <= x < w and 0 <= y < h:
            screen[y][x] = char

    for i in range(count):
        angle = (
            2 * math.pi * i
            / max(1, count)
        )

        x = int(
            cx + math.cos(angle) * (w * 0.36)
        )

        y = int(
            cy + math.sin(angle) * 3.4
        )

        steps = max(
            abs(cx - x),
            abs(cy - y),
            1
        )

        for step in range(steps + 1):
            t = step / steps

            px = round(x + (cx - x) * t)
            py = round(y + (cy - y) * t)

            put(px, py, "·")

        progress = (
            (frame + i * 7) % 30
        ) / 30

        px = round(
            x + (cx - x) * progress
        )

        py = round(
            y + (cy - y) * progress
        )

        put(px, py, "●")

        for j, char in enumerate("[GPU]"):
            put(x - 2 + j, y, char)

    for i, char in enumerate("[ MESH ]"):
        put(cx - 4 + i, cy, char)

    return [
        "".join(row)
        for row in screen
    ]


def progress_bar(value, maximum, width=20):
    ratio = min(
        1,
        value / max(1, maximum)
    )

    filled = int(ratio * width)

    return (
        "█" * filled
        + "░" * (width - filled)
    )


def render(state, frame):
    stats = get_stats(state)

    elapsed = int(
        time.monotonic() - state["started"]
    )

    lines = [
        "\033[H" + GREEN,
        "BITLLAMA MESH TYCOON".center(WIDTH),
        "DECENTRALIZED AI NETWORK".center(WIDTH),
        "━" * WIDTH,

        "Balance: $%-12.2f Income: $%.2f/sec" % (
            state["money"],
            stats["income"]
        ),

        "GPU nodes: %-10d VRAM: %d GB" % (
            stats["nodes"],
            stats["vram"]
        ),

        "Requests: %-11d Tokens: %d" % (
            state["requests"],
            state["tokens"]
        ),

        "Electricity: $%.2f/sec  Efficiency: %.0f%%" % (
            stats["electricity"],
            stats["efficiency"] * 100
        ),

        "Uptime: %02d:%02d" % (
            elapsed // 60,
            elapsed % 60
        ),

        "━" * WIDTH
    ]

    # Animated mesh
    lines += draw_mesh(
        stats["nodes"],
        frame
    )

    lines.append("━" * WIDTH)

    # Active AI model
    lines.append(
        "ACTIVE MODEL: %s | %.1fx income" % (
            stats["model"][0],
            stats["model"][2]
        )
    )

    next_model = None

    for model in MODELS:
        if model[1] > stats["vram"]:
            next_model = model
            break

    if next_model:
        lines.append(
            "NEXT: %s (%d GB)" % (
                next_model[0],
                next_model[1]
            )
        )

        lines.append(
            progress_bar(
                stats["vram"],
                next_model[1]
            )
            + " %d/%d GB" % (
                stats["vram"],
                next_model[1]
            )
        )

    else:
        lines.append(
            "ALL MODELS UNLOCKED!"
        )

    lines.append("━" * WIDTH)

    # GPU shop
    lines.append(
        "%-4s %-12s %7s %10s %7s" % (
            "KEY",
            "GPU",
            "VRAM",
            "PRICE",
            "OWNED"
        )
    )

    for i, gpu in enumerate(GPUS):
        affordable = (
            state["money"] >= gpu["price"]
        )

        color = GREEN if affordable else DIM

        lines.append(
            color
            + "[%d]  %-12s %4d GB $%9d %7d" % (
                i + 1,
                gpu["name"],
                gpu["vram"],
                gpu["price"],
                state["owned"][i]
            )
            + GREEN
        )

    lines.append("━" * WIDTH)

    network_cost = (
        200 * state["network_level"]
    )

    power_cost = (
        300 * state["power_level"]
    )

    if state["network_level"] < 5:
        lines.append(
            "[N] Network upgrade LV%d | $%d" % (
                state["network_level"],
                network_cost
            )
        )
    else:
        lines.append(
            "[N] Network upgrade MAX"
        )

    lines.append(
        "[P] Power upgrade LV%d | $%d" % (
            state["power_level"],
            power_cost
        )
    )

    lines.append(
        "[SPACE] Process request manually"
    )

    lines.append(
        "[R] Restart   [Q] Quit"
    )

    lines.append("━" * WIDTH)

    # Activity log
    for message in state["log"]:
        lines.append(
            DIM + "> " + message + GREEN
        )

    # Keep the display stable
    while len(state["log"]) < 3:
        state["log"].insert(0, "")

    sys.stdout.write(
        "\n".join(lines)
        + RESET
        + "\033[J"
    )

    sys.stdout.flush()


def game():
    state = new_game()

    frame = 0
    last_time = time.monotonic()

    sys.stdout.write(
        "\033[2J\033[H\033[?25l"
    )

    while True:
        now = time.monotonic()

        dt = min(
            now - last_time,
            1.0
        )

        last_time = now

        key = get_key().lower()

        if key == "q":
            break

        if key == "r":
            state = new_game()

        elif key in ("1", "2", "3", "4", "5", "6"):
            buy_gpu(
                state,
                int(key) - 1
            )

        elif key == "n":
            upgrade_network(state)

        elif key == "p":
            upgrade_power(state)

        elif key == " ":
            reward = (
                get_stats(state)["model"][2]
                * 2
            )

            state["money"] += reward
            state["earned"] += reward
            state["requests"] += 1
            state["tokens"] += 100

            add_log(
                state,
                "Request completed. +$%.2f" % reward
            )

        stats = get_stats(state)

        # Passive income
        income = stats["income"] * dt

        state["money"] += income
        state["earned"] += income

        state["requests"] += (
            stats["income"] * dt / 2
        )

        state["tokens"] += (
            stats["income"] * dt * 50
        )

        frame += 1

        render(state, frame)

        time.sleep(1 / FPS)


# Terminal initialization
settings = None

terminal = shutil.get_terminal_size()

if WIDTH < 50 or terminal.lines < 38:
    print("Please enlarge your terminal.")
    print("Recommended: 100 columns x 45 rows.")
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
