
import tkinter as tk
import math
import random
import time
import json
import os

# Configuration
WIDTH = 960
HEIGHT = 540
WORLD_WIDTH = 3400

FPS = 60
GRAVITY = 0.55
MOVE_SPEED = 5.5
JUMP_POWER = -13.5

BG = "#080d0a"
GREEN = "#55ff88"
DARK_GREEN = "#193523"
GRID = "#142b1c"
GOLD = "#e8c65a"
RED = "#ff5555"
WHITE = "#ffffff"

SAVE_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "llama-adventure-score.json"
)

LLAMA = [
    "   #   #",
    "   #####",
    "   # # #",
    "   #####",
    "######  ",
    " #  #   "
]


class LlamaAdventure:

    def __init__(self, root):

        self.root = root

        root.title("Bitllama - Llama Adventure")
        root.geometry("960x600")
        root.minsize(640, 400)
        root.configure(bg=BG)

        self.canvas = tk.Canvas(
            root,
            bg=BG,
            highlightthickness=0
        )

        self.canvas.pack(
            fill="both",
            expand=True
        )

        self.keys = set()
        self.level = 1
        self.score = 0
        self.best = self.load_score()
        self.frame = 0
        self.paused = False
        self.dead = False

        self.particles = []

        root.bind("<KeyPress>", self.key_down)
        root.bind("<KeyRelease>", self.key_up)
        root.bind("<FocusOut>", self.focus_out)

        root.protocol(
            "WM_DELETE_WINDOW",
            self.close
        )

        self.reset_level()
        self.loop()


    def reset_level(self):

        self.player = {
            "x": 50.0,
            "y": 400.0,
            "vx": 0.0,
            "vy": 0.0,
            "w": 40,
            "h": 30,
            "ground": False,
            "direction": 1
        }

        self.camera = 0
        self.dead = False
        self.paused = False
        self.particles = []

        self.platforms = [
            (0, 460, 450, 80),
            (540, 460, 440, 80),
            (1080, 460, 420, 80),
            (1600, 460, 420, 80),
            (2120, 460, 440, 80),
            (2660, 460, 740, 80),

            (180, 360, 140, 18),
            (400, 290, 150, 18),
            (660, 350, 140, 18),
            (900, 260, 140, 18),
            (1150, 350, 160, 18),
            (1400, 280, 150, 18),
            (1650, 340, 140, 18),
            (1900, 250, 150, 18),
            (2180, 350, 140, 18),
            (2420, 280, 150, 18),
            (2700, 350, 140, 18),
            (2940, 260, 150, 18),
            (3140, 360, 120, 18)
        ]

        self.coins = []

        for x, y, w, h in self.platforms[6:]:

            for offset in (35, w - 35):

                self.coins.append({
                    "x": x + offset,
                    "y": y - 25,
                    "taken": False
                })

        self.enemies = []

        for x, y, w, h in self.platforms[1:6]:

            self.enemies.append({
                "x": x + w / 2,
                "y": y - 28,
                "left": x + 20,
                "right": x + w - 50,
                "vx": 1.5 + self.level * 0.25,
                "alive": True
            })

        self.portal = {
            "x": 3290,
            "y": 380,
            "w": 55,
            "h": 80
        }

        self.stars = [
            (
                random.randint(0, WORLD_WIDTH),
                random.randint(0, HEIGHT),
                random.randint(1, 3)
            )
            for _ in range(150)
        ]


    def key_down(self, event):

        key = event.keysym.lower()

        if key not in self.keys:

            if key in ("space", "up", "w"):
                self.jump()

            elif key == "r":
                self.level = 1
                self.score = 0
                self.reset_level()

            elif key == "p":
                self.paused = not self.paused

            elif key == "escape":
                self.close()

        self.keys.add(key)


    def key_up(self, event):

        self.keys.discard(
            event.keysym.lower()
        )


    def focus_out(self, event):

        self.keys.clear()


    def jump(self):

        if (
            self.player["ground"]
            and not self.dead
            and not self.paused
        ):

            self.player["vy"] = JUMP_POWER
            self.player["ground"] = False

            self.burst(
                self.player["x"] + 20,
                self.player["y"] + 30,
                GREEN,
                8
            )


    def burst(self, x, y, color, count=12):

        for _ in range(count):

            angle = random.uniform(
                0,
                math.pi * 2
            )

            speed = random.uniform(1, 4)

            self.particles.append({
                "x": x,
                "y": y,
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed,
                "life": random.randint(15, 35),
                "color": color
            })


    def add_score(self, points):

        self.score += points

        if self.score > self.best:
            self.best = self.score


    def update(self):

        p = self.player

        # Horizontal movement
        direction = 0

        if "left" in self.keys or "a" in self.keys:
            direction -= 1

        if "right" in self.keys or "d" in self.keys:
            direction += 1

        p["vx"] = direction * MOVE_SPEED

        if direction:
            p["direction"] = direction

        p["x"] += p["vx"]

        p["x"] = max(
            0,
            min(
                WORLD_WIDTH - p["w"],
                p["x"]
            )
        )

        # Vertical physics
        old_bottom = p["y"] + p["h"]

        p["vy"] += GRAVITY
        p["vy"] = min(p["vy"], 18)

        p["y"] += p["vy"]
        p["ground"] = False

        # Platform collision
        for x, y, w, h in self.platforms:

            if (
                p["x"] + p["w"] > x
                and p["x"] < x + w
                and old_bottom <= y
                and p["y"] + p["h"] >= y
                and p["vy"] >= 0
            ):

                p["y"] = y - p["h"]
                p["vy"] = 0
                p["ground"] = True

        # Collect GPUs
        for coin in self.coins:

            if coin["taken"]:
                continue

            if (
                abs(p["x"] + 20 - coin["x"]) < 30
                and abs(p["y"] + 15 - coin["y"]) < 26
            ):

                coin["taken"] = True

                self.add_score(100)

                self.burst(
                    coin["x"],
                    coin["y"],
                    GOLD,
                    16
                )

        # Rogue AI bots
        for enemy in self.enemies:

            if not enemy["alive"]:
                continue

            enemy["x"] += enemy["vx"]

            if enemy["x"] < enemy["left"]:

                enemy["x"] = enemy["left"]
                enemy["vx"] = abs(enemy["vx"])

            elif enemy["x"] > enemy["right"]:

                enemy["x"] = enemy["right"]
                enemy["vx"] = -abs(enemy["vx"])

            if (
                p["x"] + p["w"] > enemy["x"]
                and p["x"] < enemy["x"] + 28
                and p["y"] + p["h"] > enemy["y"]
                and p["y"] < enemy["y"] + 28
            ):

                # Jump on enemy to destroy it
                if (
                    p["vy"] >= 0
                    and old_bottom <= enemy["y"] + 10
                ):

                    enemy["alive"] = False

                    p["vy"] = -9

                    self.add_score(250)

                    self.burst(
                        enemy["x"] + 14,
                        enemy["y"] + 14,
                        RED,
                        20
                    )

                else:
                    self.game_over()

        # Falling into void
        if p["y"] > HEIGHT + 80:
            self.game_over()

        # Next level
        if (
            p["x"] + p["w"] > self.portal["x"]
            and p["x"] < self.portal["x"] + 55
            and p["y"] + p["h"] > self.portal["y"]
            and p["y"] < self.portal["y"] + 80
        ):

            self.add_score(1000)
            self.level += 1
            self.reset_level()

        # Smooth scrolling camera
        target = max(
            0,
            min(
                WORLD_WIDTH - WIDTH,
                p["x"] - WIDTH * 0.3
            )
        )

        self.camera += (
            target - self.camera
        ) * 0.12

        # Particle physics
        for particle in self.particles:

            particle["x"] += particle["vx"]
            particle["y"] += particle["vy"]
            particle["vy"] += 0.12
            particle["life"] -= 1

        self.particles = [
            particle
            for particle in self.particles
            if particle["life"] > 0
        ]


    def game_over(self):

        self.dead = True
        self.save_score()


    def draw(self):

        c = self.canvas

        c.delete("all")

        cw = c.winfo_width()
        ch = c.winfo_height()

        sx = cw / WIDTH
        sy = ch / HEIGHT

        camera = self.camera

        def rect(x, y, w, h, color):

            c.create_rectangle(
                x * sx,
                y * sy,
                (x + w) * sx,
                (y + h) * sy,
                fill=color,
                outline=""
            )

        def text(x, y, value, size=12,
                 color=GREEN, anchor="center"):

            c.create_text(
                x * sx,
                y * sy,
                text=value,
                fill=color,
                font=(
                    "Consolas",
                    max(8, int(size * min(sx, sy))),
                    "bold"
                ),
                anchor=anchor
            )

        # Background grid
        for x in range(-60, WIDTH + 60, 60):

            gx = x - (camera * 0.25) % 60

            c.create_line(
                gx * sx,
                0,
                gx * sx,
                ch,
                fill=GRID
            )

        for y in range(0, HEIGHT, 60):

            c.create_line(
                0,
                y * sy,
                cw,
                y * sy,
                fill=GRID
            )

        # Parallax background particles
        for x, y, size in self.stars:

            px = x - camera * 0.3

            if 0 <= px <= WIDTH:
                rect(px, y, size, size, "#285337")

        # Platforms
        for x, y, w, h in self.platforms:

            px = x - camera

            if px + w < 0 or px > WIDTH:
                continue

            rect(px, y, w, h, DARK_GREEN)
            rect(px, y, w, 3, GREEN)

            for offset in range(10, w - 10, 25):

                rect(
                    px + offset,
                    y + 9,
                    12,
                    3,
                    "#285337"
                )

        # Collectible GPUs
        for coin in self.coins:

            if coin["taken"]:
                continue

            x = coin["x"] - camera

            y = coin["y"] + math.sin(
                self.frame * 0.08 + coin["x"]
            ) * 4

            if x < -30 or x > WIDTH + 30:
                continue

            rect(x - 15, y - 10, 30, 20, GOLD)
            rect(x - 12, y - 7, 24, 14, BG)

            c.create_oval(
                (x - 10) * sx,
                (y - 6) * sy,
                (x + 2) * sx,
                (y + 6) * sy,
                outline=GOLD,
                width=2
            )

            rect(x + 5, y - 5, 5, 10, GREEN)
            rect(x - 8, y + 10, 16, 3, GOLD)

        # Enemies
        for enemy in self.enemies:

            if not enemy["alive"]:
                continue

            x = enemy["x"] - camera
            y = enemy["y"]

            rect(x, y, 28, 28, RED)
            rect(x + 5, y + 5, 6, 7, BG)
            rect(x + 17, y + 5, 6, 7, BG)
            rect(x + 8, y + 19, 12, 3, BG)

            rect(x + 2, y + 28, 8, 3, RED)
            rect(x + 18, y + 28, 8, 3, RED)

        # Network portal
        portal_x = self.portal["x"] - camera
        portal_y = self.portal["y"]

        rect(portal_x, portal_y, 55, 80, GREEN)

        rect(
            portal_x + 4,
            portal_y + 4,
            47,
            76,
            DARK_GREEN
        )

        for i in range(6):

            offset = (
                self.frame * 2 + i * 13
            ) % 70

            rect(
                portal_x + 6,
                portal_y + offset + 5,
                43,
                2,
                "#327a48"
            )

        text(
            portal_x + 27,
            portal_y - 15,
            "NEXT LEVEL",
            10
        )

        # Bitllama player
        p = self.player

        sprite = LLAMA.copy()

        if p["ground"] and abs(p["vx"]) > 0:

            if (self.frame // 5) % 2:
                sprite[-1] = "  #  #  "

        for row, line in enumerate(sprite):

            if p["direction"] < 0:
                line = line[::-1]

            for col, pixel in enumerate(line):

                if pixel == "#":

                    rect(
                        p["x"] - camera + col * 5,
                        p["y"] + row * 5,
                        5,
                        5,
                        GREEN
                    )

        # Particle effects
        for particle in self.particles:

            rect(
                particle["x"] - camera,
                particle["y"],
                3,
                3,
                particle["color"]
            )

        # HUD
        rect(0, 0, WIDTH, 58, BG)
        rect(0, 57, WIDTH, 1, GREEN)

        text(
            20, 17,
            "LLAMA ADVENTURE",
            16,
            anchor="w"
        )

        text(
            20, 40,
            "BITLLAMA ARCADE",
            9,
            "#619675",
            "w"
        )

        text(
            WIDTH / 2,
            18,
            "LEVEL %02d" % self.level,
            14
        )

        collected = sum(
            coin["taken"]
            for coin in self.coins
        )

        text(
            WIDTH / 2,
            40,
            "GPUs: %d/%d" % (
                collected,
                len(self.coins)
            ),
            10,
            GOLD
        )

        text(
            WIDTH - 20,
            18,
            "SCORE: %06d" % self.score,
            14,
            anchor="e"
        )

        text(
            WIDTH - 20,
            40,
            "BEST: %06d" % self.best,
            10,
            "#619675",
            "e"
        )

        # Level progress
        progress = p["x"] / WORLD_WIDTH

        rect(0, 58, WIDTH, 3, DARK_GREEN)
        rect(0, 58, WIDTH * progress, 3, GREEN)

        # Controls
        rect(0, HEIGHT - 25, WIDTH, 25, BG)

        text(
            WIDTH / 2,
            HEIGHT - 12,
            "A/D: Move   SPACE: Jump   P: Pause   R: Restart",
            10,
            "#619675"
        )

        if self.dead:

            rect(
                WIDTH / 2 - 200,
                HEIGHT / 2 - 85,
                400,
                170,
                BG
            )

            text(
                WIDTH / 2,
                HEIGHT / 2 - 40,
                "GAME OVER",
                30,
                RED
            )

            text(
                WIDTH / 2,
                HEIGHT / 2 + 5,
                "Score: %d" % self.score,
                16
            )

            text(
                WIDTH / 2,
                HEIGHT / 2 + 45,
                "Press R to restart",
                12
            )

        elif self.paused:

            text(
                WIDTH / 2,
                HEIGHT / 2,
                "PAUSED",
                32
            )


    def loop(self):

        started = time.monotonic()

        if not self.dead and not self.paused:

            self.frame += 1
            self.update()

        self.draw()

        elapsed = time.monotonic() - started

        delay = max(
            1,
            int((1 / FPS - elapsed) * 1000)
        )

        self.root.after(delay, self.loop)


    def load_score(self):

        try:

            with open(SAVE_FILE, "r") as file:

                return max(
                    0,
                    int(json.load(file)["best"])
                )

        except Exception:
            return 0


    def save_score(self):

        try:

            with open(SAVE_FILE, "w") as file:

                json.dump(
                    {"best": self.best},
                    file
                )

        except OSError:
            pass


    def close(self):

        self.save_score()
        self.root.destroy()


if __name__ == "__main__":

    root = tk.Tk()

    game = LlamaAdventure(root)

    root.mainloop()
