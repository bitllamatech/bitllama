
import tkinter as tk
from tkinter import messagebox
import math
import time
import json
import os

# Configuration
BG = "#080d0a"
PANEL = "#101d15"
GREEN = "#55ff88"
DIM = "#619675"
BORDER = "#285337"
WHITE = "#e5f5e9"
RED = "#ff6666"

FONT = "Consolas"

SAVE_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "mesh-tycoon-save.json"
)

GPUS = [
    ("RTX 3060", 12, 150, 2),
    ("RTX 3090", 24, 500, 7),
    ("RTX 4090", 24, 1200, 18),
    ("RTX 5090", 32, 2200, 35),
    ("H100", 80, 6000, 100),
    ("H200", 141, 12000, 220)
]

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
        "playtime": 0.0
    }


class MeshTycoon:

    def __init__(self, root):
        self.root = root

        root.title("Bitllama Mesh Tycoon")
        root.geometry("1000x780")
        root.minsize(760, 600)
        root.configure(bg=BG)

        self.state = self.load_game()

        self.last_time = time.monotonic()
        self.last_save = self.last_time
        self.frame = 0

        self.stats_labels = {}
        self.gpu_buttons = []
        self.gpu_counts = []

        self.build_ui()

        self.log("Bitllama Mesh is online.")

        root.protocol(
            "WM_DELETE_WINDOW",
            self.close
        )

        root.bind("<space>", self.space_pressed)
        root.bind("<Escape>", lambda e: self.close())

        for i in range(6):
            root.bind(
                str(i + 1),
                lambda e, index=i: self.buy_gpu(index)
            )

        root.bind("n", lambda e: self.upgrade_network())
        root.bind("p", lambda e: self.upgrade_power())

        self.update()


    def label(self, parent, text="", size=11,
              color=GREEN, bold=False, bg=BG):

        return tk.Label(
            parent,
            text=text,
            font=(
                FONT,
                size,
                "bold" if bold else "normal"
            ),
            fg=color,
            bg=bg
        )


    def button(self, parent, text, command):

        return tk.Button(
            parent,
            text=text,
            command=command,
            font=(FONT, 10, "bold"),
            bg="#193523",
            fg=GREEN,
            activebackground=GREEN,
            activeforeground=BG,
            disabledforeground="#42634d",
            relief="flat",
            bd=0,
            padx=12,
            pady=8,
            cursor="hand2",
            takefocus=False
        )


    def build_ui(self):

        # Header
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=18, pady=12)

        logo = tk.Canvas(
            header,
            width=64,
            height=54,
            bg=BG,
            highlightthickness=0
        )

        logo.pack(side="left", padx=(0, 12))

        sprite = [
            "   #   #",
            "   #####",
            "   # # #",
            "   #####",
            "######  ",
            " #  #   "
        ]

        for y, row in enumerate(sprite):
            for x, pixel in enumerate(row):
                if pixel == "#":
                    logo.create_rectangle(
                        x * 7,
                        y * 7,
                        x * 7 + 7,
                        y * 7 + 7,
                        fill=GREEN,
                        outline=""
                    )

        titles = tk.Frame(header, bg=BG)
        titles.pack(side="left")

        self.label(
            titles,
            "BITLLAMA MESH TYCOON",
            20,
            bold=True
        ).pack(anchor="w")

        self.label(
            titles,
            "DECENTRALIZED AI NETWORK",
            10,
            DIM
        ).pack(anchor="w")

        self.label(
            header,
            "● ONLINE",
            11,
            bold=True
        ).pack(side="right")

        # Footer
        footer = tk.Frame(self.root, bg=BG)
        footer.pack(
            side="bottom",
            fill="x",
            padx=18,
            pady=12
        )

        self.button(
            footer,
            "SAVE",
            self.save_game
        ).pack(side="left")

        self.button(
            footer,
            "NEW GAME",
            self.reset_game
        ).pack(side="left", padx=6)

        self.button(
            footer,
            "EXIT",
            self.close
        ).pack(side="right")

        self.save_status = self.label(
            footer,
            "Autosave enabled",
            9,
            DIM
        )

        self.save_status.pack(side="right", padx=12)

        # Main area
        main = tk.Frame(self.root, bg=BG)
        main.pack(
            fill="both",
            expand=True,
            padx=18
        )

        main.grid_columnconfigure(0, weight=3)
        main.grid_columnconfigure(1, weight=2)
        main.grid_rowconfigure(0, weight=1)

        left = tk.Frame(main, bg=BG)
        left.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 10)
        )

        right = tk.Frame(main, bg=PANEL)
        right.grid(
            row=0,
            column=1,
            sticky="nsew"
        )

        # Statistics
        stats = tk.Frame(left, bg=BG)
        stats.pack(fill="x")

        items = [
            "BALANCE",
            "INCOME / SEC",
            "MESH VRAM",
            "GPU NODES",
            "REQUESTS",
            "TOKENS",
            "EFFICIENCY",
            "POWER COST",
            "UPTIME"
        ]

        for i, name in enumerate(items):

            card = tk.Frame(
                stats,
                bg=PANEL,
                padx=10,
                pady=8
            )

            card.grid(
                row=i // 3,
                column=i % 3,
                sticky="nsew",
                padx=3,
                pady=3
            )

            stats.grid_columnconfigure(
                i % 3,
                weight=1
            )

            self.label(
                card,
                name,
                9,
                DIM,
                bg=PANEL
            ).pack(anchor="w")

            value = self.label(
                card,
                "0",
                16,
                bold=True,
                bg=PANEL
            )

            value.pack(anchor="w")

            self.stats_labels[name] = value

        # Animated network
        self.label(
            left,
            "LIVE MESH NETWORK",
            12,
            bold=True
        ).pack(anchor="w", pady=(12, 5))

        self.canvas = tk.Canvas(
            left,
            bg=PANEL,
            height=180,
            highlightthickness=1,
            highlightbackground=BORDER
        )

        self.canvas.pack(
            fill="both",
            expand=True
        )

        # Active model
        model_panel = tk.Frame(
            left,
            bg=PANEL,
            padx=12,
            pady=10
        )

        model_panel.pack(
            fill="x",
            pady=10
        )

        self.model_label = self.label(
            model_panel,
            "",
            12,
            bold=True,
            bg=PANEL
        )

        self.model_label.pack(anchor="w")

        self.next_model_label = self.label(
            model_panel,
            "",
            10,
            DIM,
            bg=PANEL
        )

        self.next_model_label.pack(
            anchor="w",
            pady=5
        )

        self.progress = tk.Canvas(
            model_panel,
            height=12,
            bg="#193021",
            highlightthickness=0
        )

        self.progress.pack(fill="x")

        # Manual request
        self.button(
            left,
            "PROCESS AI REQUEST [SPACE]",
            self.manual_request
        ).pack(fill="x", pady=(0, 8))

        # Activity log
        self.label(
            left,
            "ACTIVITY LOG",
            10,
            DIM,
            bold=True
        ).pack(anchor="w")

        self.log_box = tk.Text(
            left,
            height=4,
            bg=PANEL,
            fg=DIM,
            font=(FONT, 9),
            relief="flat",
            bd=0,
            padx=8,
            pady=6,
            state="disabled",
            wrap="word"
        )

        self.log_box.pack(fill="x")

        # GPU shop
        self.label(
            right,
            "GPU MARKETPLACE",
            14,
            bold=True,
            bg=PANEL
        ).pack(anchor="w", padx=12, pady=12)

        for i, gpu in enumerate(GPUS):

            name, vram, price, income = gpu

            card = tk.Frame(
                right,
                bg=BG,
                padx=10,
                pady=7
            )

            card.pack(
                fill="x",
                padx=8,
                pady=3
            )

            info = tk.Frame(card, bg=BG)
            info.pack(side="left", fill="x", expand=True)

            self.label(
                info,
                name,
                12,
                bold=True
            ).pack(anchor="w")

            self.label(
                info,
                "%d GB | $%s/s" % (vram, income),
                9,
                DIM
            ).pack(anchor="w")

            owned = self.label(
                info,
                "Owned: 0",
                9,
                DIM
            )

            owned.pack(anchor="w")

            self.gpu_counts.append(owned)

            button = self.button(
                card,
                "BUY $%s" % format(price, ","),
                lambda index=i: self.buy_gpu(index)
            )

            button.pack(side="right")

            self.gpu_buttons.append(button)

        # Upgrades
        self.label(
            right,
            "INFRASTRUCTURE",
            12,
            bold=True,
            bg=PANEL
        ).pack(anchor="w", padx=12, pady=(12, 5))

        self.network_button = self.button(
            right,
            "",
            self.upgrade_network
        )

        self.network_button.pack(
            fill="x",
            padx=8,
            pady=4
        )

        self.power_button = self.button(
            right,
            "",
            self.upgrade_power
        )

        self.power_button.pack(
            fill="x",
            padx=8,
            pady=4
        )


    def get_stats(self):

        owned = self.state["owned"]

        vram = sum(
            gpu[1] * owned[i]
            for i, gpu in enumerate(GPUS)
        )

        nodes = sum(owned)

        base_income = sum(
            gpu[3] * owned[i]
            for i, gpu in enumerate(GPUS)
        )

        model = MODELS[0]

        for candidate in MODELS:
            if vram >= candidate[1]:
                model = candidate

        efficiency = min(
            1.0,
            0.65 + self.state["network_level"] * 0.07
        )

        electricity = (
            nodes * 0.10
            / self.state["power_level"]
        )

        income = max(
            0,
            base_income * model[2] * efficiency
            - electricity
        )

        return {
            "vram": vram,
            "nodes": nodes,
            "model": model,
            "efficiency": efficiency,
            "electricity": electricity,
            "income": income
        }


    def buy_gpu(self, index):

        name, vram, price, income = GPUS[index]

        if self.state["money"] < price:
            self.log("Not enough money.")
            return

        old_model = self.get_stats()["model"][0]

        self.state["money"] -= price
        self.state["owned"][index] += 1

        self.log(
            "%s connected. +%d GB VRAM" % (
                name, vram
            )
        )

        new_model = self.get_stats()["model"][0]

        if old_model != new_model:
            self.log(
                "MODEL UNLOCKED: " + new_model
            )


    def upgrade_network(self):

        level = self.state["network_level"]

        if level >= 5:
            return

        cost = 200 * level

        if self.state["money"] < cost:
            self.log("Not enough money.")
            return

        self.state["money"] -= cost
        self.state["network_level"] += 1

        self.log("Network bandwidth upgraded.")


    def upgrade_power(self):

        level = self.state["power_level"]
        cost = 300 * level

        if self.state["money"] < cost:
            self.log("Not enough money.")
            return

        self.state["money"] -= cost
        self.state["power_level"] += 1

        self.log("Power efficiency upgraded.")


    def manual_request(self):

        model = self.get_stats()["model"]

        reward = model[2] * 2

        self.state["money"] += reward
        self.state["earned"] += reward
        self.state["requests"] += 1
        self.state["tokens"] += 100

        self.log(
            "Request completed. +$%.2f" % reward
        )


    def space_pressed(self, event):

        self.manual_request()
        return "break"


    def draw_mesh(self, stats):

        canvas = self.canvas

        canvas.delete("all")

        width = canvas.winfo_width()
        height = canvas.winfo_height()

        if width < 50 or height < 50:
            return

        cx = width / 2
        cy = height / 2

        count = min(stats["nodes"], 36)

        points = []

        for i in range(count):

            angle = i * 2.399963

            radius = math.sqrt(
                (i + 1) / max(1, count)
            )

            x = cx + (
                math.cos(angle)
                * (width / 2 - 35)
                * radius
            )

            y = cy + (
                math.sin(angle)
                * (height / 2 - 25)
                * radius
            )

            points.append((x, y))

        # Network connections
        for i, (x, y) in enumerate(points):

            canvas.create_line(
                cx, cy, x, y,
                fill=BORDER,
                width=1
            )

            progress = (
                self.frame * 0.025 + i * 0.17
            ) % 1

            px = x + (cx - x) * progress
            py = y + (cy - y) * progress

            canvas.create_oval(
                px - 2,
                py - 2,
                px + 2,
                py + 2,
                fill=GREEN,
                outline=""
            )

        # GPU nodes
        for i, (x, y) in enumerate(points):

            canvas.create_rectangle(
                x - 17,
                y - 10,
                x + 17,
                y + 10,
                fill=BG,
                outline=GREEN
            )

            canvas.create_oval(
                x - 12,
                y - 6,
                x,
                y + 6,
                outline=GREEN
            )

            canvas.create_line(
                x + 5, y - 5,
                x + 12, y - 5,
                fill=GREEN
            )

            canvas.create_line(
                x + 5, y,
                x + 12, y,
                fill=GREEN
            )

        # Central mesh manager
        canvas.create_rectangle(
            cx - 36,
            cy - 18,
            cx + 36,
            cy + 18,
            fill=GREEN,
            outline=""
        )

        canvas.create_text(
            cx,
            cy,
            text="MESH",
            font=(FONT, 12, "bold"),
            fill=BG
        )

        if stats["nodes"] > 36:

            canvas.create_text(
                width - 8,
                height - 8,
                text="+%d nodes" % (
                    stats["nodes"] - 36
                ),
                anchor="se",
                font=(FONT, 9),
                fill=DIM
            )


    def update_ui(self, stats):

        elapsed = int(self.state["playtime"])

        values = {
            "BALANCE": "$%s" % format(
                self.state["money"], ",.2f"
            ),
            "INCOME / SEC": "$%.2f" % stats["income"],
            "MESH VRAM": "%s GB" % format(
                stats["vram"], ","
            ),
            "GPU NODES": format(stats["nodes"], ","),
            "REQUESTS": format(
                int(self.state["requests"]), ","
            ),
            "TOKENS": format(
                int(self.state["tokens"]), ","
            ),
            "EFFICIENCY": "%.0f%%" % (
                stats["efficiency"] * 100
            ),
            "POWER COST": "$%.2f/s" % (
                stats["electricity"]
            ),
            "UPTIME": "%02d:%02d" % (
                elapsed // 60,
                elapsed % 60
            )
        }

        for name, value in values.items():
            self.stats_labels[name].config(text=value)

        model = stats["model"]

        self.model_label.config(
            text="%s | %.1fx income" % (
                model[0],
                model[2]
            )
        )

        next_model = next(
            (
                model for model in MODELS
                if model[1] > stats["vram"]
            ),
            None
        )

        if next_model:

            ratio = stats["vram"] / next_model[1]

            self.next_model_label.config(
                text="Next: %s (%s/%s GB)" % (
                    next_model[0],
                    format(stats["vram"], ","),
                    format(next_model[1], ",")
                )
            )

        else:

            ratio = 1

            self.next_model_label.config(
                text="ALL MODELS UNLOCKED!"
            )

        self.progress.delete("all")

        self.progress.create_rectangle(
            0,
            0,
            self.progress.winfo_width() * ratio,
            12,
            fill=GREEN,
            outline=""
        )

        for i, gpu in enumerate(GPUS):

            self.gpu_counts[i].config(
                text="Owned: %d" % (
                    self.state["owned"][i]
                )
            )

            self.gpu_buttons[i].config(
                state=(
                    "normal"
                    if self.state["money"] >= gpu[2]
                    else "disabled"
                )
            )

        network_level = self.state["network_level"]
        power_level = self.state["power_level"]

        network_cost = network_level * 200
        power_cost = power_level * 300

        self.network_button.config(
            text=(
                "NETWORK MAX"
                if network_level >= 5
                else "NETWORK LV%d | $%s" % (
                    network_level,
                    format(network_cost, ",")
                )
            ),
            state=(
                "normal"
                if network_level < 5
                and self.state["money"] >= network_cost
                else "disabled"
            )
        )

        self.power_button.config(
            text="POWER LV%d | $%s" % (
                power_level,
                format(power_cost, ",")
            ),
            state=(
                "normal"
                if self.state["money"] >= power_cost
                else "disabled"
            )
        )


    def update(self):

        now = time.monotonic()

        dt = max(0, now - self.last_time)

        self.last_time = now

        stats = self.get_stats()

        income = stats["income"] * dt

        self.state["money"] += income
        self.state["earned"] += income
        self.state["requests"] += income / 2
        self.state["tokens"] += income * 50
        self.state["playtime"] += dt

        self.frame += 1

        self.update_ui(stats)
        self.draw_mesh(stats)

        # Autosave every 10 seconds
        if now - self.last_save >= 10:

            self.save_game(silent=True)
            self.last_save = now

        # Approximately 30 FPS
        self.root.after(33, self.update)


    def log(self, message):

        self.log_box.config(state="normal")

        self.log_box.insert(
            "end",
            "[%s] %s\n" % (
                time.strftime("%H:%M:%S"),
                message
            )
        )

        if int(self.log_box.index("end-1c").split(".")[0]) > 100:
            self.log_box.delete("1.0", "2.0")

        self.log_box.see("end")
        self.log_box.config(state="disabled")


    def save_game(self, silent=False):

        try:

            temporary = SAVE_FILE + ".tmp"

            with open(temporary, "w") as file:
                json.dump(
                    self.state,
                    file,
                    indent=2
                )

            os.replace(temporary, SAVE_FILE)

            self.save_status.config(
                text="Saved " + time.strftime("%H:%M:%S")
            )

            if not silent:
                self.log("Game saved.")

            return True

        except Exception as error:

            self.log("Save error: " + str(error))
            return False


    def load_game(self):

        state = new_game()

        try:

            if os.path.exists(SAVE_FILE):

                with open(SAVE_FILE, "r") as file:
                    saved = json.load(file)

                if (
                    isinstance(saved, dict)
                    and isinstance(saved.get("owned"), list)
                    and len(saved["owned"]) == len(GPUS)
                ):
                    state.update(saved)

        except Exception as error:
            print("Save load error:", error)

        return state


    def reset_game(self):

        confirmed = messagebox.askyesno(
            "New Game",
            "Reset all progress?"
        )

        if not confirmed:
            return

        self.state = new_game()
        self.last_time = time.monotonic()

        self.log_box.config(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.config(state="disabled")

        self.log("New mesh created.")
        self.save_game(silent=True)


    def close(self):

        if not self.save_game(silent=True):
            if not messagebox.askyesno(
                "Save failed",
                "Exit without saving?"
            ):
                return

        self.root.destroy()


if __name__ == "__main__":

    root = tk.Tk()

    game = MeshTycoon(root)

    root.mainloop()
