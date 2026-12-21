import json
import math
import random
import secrets
import threading
import time
import socket
import sys
from collections import deque
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8000
ROOT = Path(__file__).resolve().parent
LOCK = threading.RLock()

MAP = [
    "###################",
    "#.................#",
    "#..###...#...###..#",
    "#........#........#",
    "#..##.........##..#",
    "#......###........#",
    "#.###.......###...#",
    "#.....##.##.......#",
    "#...#........#....#",
    "#...###....###....#",
    "#.................#",
    "#.###...###...###.#",
    "#.................#",
    "#.................#",
    "###################",
]

CELL = 4
W = len(MAP[0])
H = len(MAP)

NAMES = ["Биба", "Боба", "Шлёпа", "Геннадий"]
COLORS = [0xff4058, 0x329dff, 0x5be184, 0xffcf35]

BASE = (36, 52)

players = {}
items = []
monsters = []
events = []

state = "lobby"
quota = 0
money = 0
deadline = 0
round_start = 0
event_id = 0


def distance(a, b):
    return math.hypot(a["x"] - b["x"], a["z"] - b["z"])


def say(message):
    global event_id

    event_id += 1
    events.append({"id": event_id, "text": message})

    if len(events) > 12:
        events.pop(0)


def cell(x, z):
    return (
        math.floor(x / CELL + 0.5),
        math.floor(z / CELL + 0.5)
    )


def free_cell(x, z):
    return (
        0 <= x < W
        and 0 <= z < H
        and MAP[z][x] != "#"
    )


def free(x, z, radius=0.4):
    for dx in (-radius, radius):
        for dz in (-radius, radius):
            if not free_cell(*cell(x + dx, z + dz)):
                return False

    return True


def move(obj, dx, dz, radius=0.4):
    if free(obj["x"] + dx, obj["z"], radius):
        obj["x"] += dx

    if free(obj["x"], obj["z"] + dz, radius):
        obj["z"] += dz


def visible(a, b):
    d = distance(a, b)
    steps = max(1, int(d / 0.3))

    for i in range(1, steps):
        t = i / steps

        x = a["x"] + (b["x"] - a["x"]) * t
        z = a["z"] + (b["z"] - a["z"]) * t

        if not free(x, z, 0.06):
            return False

    return True


def waypoint(a, b):
    start = cell(a["x"], a["z"])
    target = cell(b["x"], b["z"])

    if start == target:
        return b["x"], b["z"]

    queue = deque([start])
    previous = {start: None}

    while queue:
        current = queue.popleft()

        if current == target:
            break

        x, z = current

        for direction in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nxt = (x + direction[0], z + direction[1])

            if nxt in previous or not free_cell(*nxt):
                continue

            previous[nxt] = current
            queue.append(nxt)

    if target not in previous:
        return a["x"], a["z"]

    node = target

    while previous[node] != start:
        node = previous[node]

    return node[0] * CELL, node[1] * CELL


def spawn_player(slot):
    return {
        "id": slot,
        "name": NAMES[slot],
        "color": COLORS[slot],
        "x": 33 + slot * 2,
        "z": 52,
        "y": 0,
        "vy": 0,
        "yaw": 0,
        "pitch": 0,
        "down": False,
        "carry": -1,
        "moveX": 0,
        "moveZ": 0,
        "run": False,
        "light": False,
        "horn": 0,
        "inv": 3,
        "last": time.monotonic(),
        "lastAction": 0,
    }


def active_players():
    return [p for p in players.values() if not p["down"]]


def start_round():
    global state, quota, money, deadline, round_start

    state = "game"
    money = 0

    quota = 450 + 150 * len(players)

    round_start = time.monotonic()
    deadline = round_start + 420

    items.clear()
    monsters.clear()

    for token, old in list(players.items()):
        players[token] = spawn_player(old["id"])

    cells = [
        (x * CELL, z * CELL)
        for z in range(1, H - 1)
        for x in range(1, W - 1)
        if free_cell(x, z)
        and math.hypot(x * CELL - BASE[0],
                       z * CELL - BASE[1]) > 13
    ]

    random.shuffle(cells)

    types = [
        ("Батарея", 100, 0xffcf32),
        ("Секретный груз", 150, 0xca66ff),
        ("Генератор", 200, 0x42e9ff),
        ("Золотой тостер", 125, 0xff963e),
        ("Запасной нос", 75, 0xff4163)
    ]

    for i in range(18):
        x, z = cells[i]
        name, value, color = types[i % len(types)]

        items.append({
            "id": i,
            "name": name,
            "value": value,
            "color": color,
            "x": x,
            "z": z,
            "y": 0.5,
            "vx": 0,
            "vy": 0,
            "vz": 0,
            "owner": -1,
            "sold": False,
        })

    monsters.extend([
        {
            "type": "eye",
            "x": 8,
            "z": 4,
            "yaw": 0,
            "frozen": False,
            "awake": False,
            "noise": None,
            "noiseUntil": 0
        },
        {
            "type": "teeth",
            "x": 64,
            "z": 12,
            "yaw": 0,
            "frozen": False,
            "awake": False,
            "noise": None,
            "noiseUntil": 0
        }
    ])

    say("Смена началась! Соберите груз и вернитесь на зелёную площадку.")


def drop(p, throw=False):
    if p["carry"] < 0:
        return

    item = items[p["carry"]]

    item["owner"] = -1
    item["x"] = p["x"]
    item["z"] = p["z"]
    item["y"] = 1.2 + p["y"]

    speed = 13 if throw else 2

    item["vx"] = -math.sin(p["yaw"]) * speed
    item["vz"] = -math.cos(p["yaw"]) * speed
    item["vy"] = 4 if throw else 0

    p["carry"] = -1


def action(p, name):
    now = time.monotonic()

    if state != "game" or p["down"]:
        return

    if name == "jump":
        if p["y"] <= 0.01:
            p["vy"] = 6
        return

    if name == "light":
        p["light"] = not p["light"]
        return

    if name == "horn":
        if p["horn"] > 0:
            return

        p["horn"] = 1.5

        say(p["name"] + " посигналил носом. Очень профессионально.")

        for m in monsters:
            if m["type"] == "teeth":
                m["noise"] = {"x": p["x"], "z": p["z"]}
                m["noiseUntil"] = now + 5
        return

    if name == "throw":
        drop(p, True)
        return

    if name not in ("use", "grab"):
        return

    if name == "use":
        for other in players.values():
            if (
                other["down"]
                and distance(p, other) < 3
                and visible(p, other)
            ):
                other["down"] = False
                other["inv"] = 5

                say(p["name"] + " воскресил " + other["name"] + "!")
                return

    if p["carry"] >= 0:
        drop(p)
        return

    available = []

    for item in items:
        if item["sold"] or item["owner"] != -1:
            continue

        d = distance(p, item)

        if d > 3.5 or not visible(p, item):
            continue

        dx = item["x"] - p["x"]
        dz = item["z"] - p["z"]

        dot = (
            -math.sin(p["yaw"]) * dx
            - math.cos(p["yaw"]) * dz
        ) / max(d, 0.01)

        if dot > 0.25 or d < 1.5:
            available.append((d, item["id"]))

    if available:
        _, index = min(available)
        p["carry"] = index
        items[index]["owner"] = p["id"]


def update_players(dt):
    now = time.monotonic()

    for p in players.values():
        p["inv"] = max(0, p["inv"] - dt)
        p["horn"] = max(0, p["horn"] - dt)

        if p["down"]:
            continue

        if now - p["last"] > 0.5:
            p["moveX"] = 0
            p["moveZ"] = 0

        x = p["moveX"]
        z = p["moveZ"]

        length = max(1, math.hypot(x, z))

        x /= length
        z /= length

        speed = 7.4 if p["run"] else 4.6

        if p["carry"] >= 0:
            speed *= 0.78

        yaw = p["yaw"]

        dx = x * math.cos(yaw) + z * math.sin(yaw)
        dz = -x * math.sin(yaw) + z * math.cos(yaw)

        move(p, dx * speed * dt, dz * speed * dt)

        p["vy"] -= 16 * dt
        p["y"] += p["vy"] * dt

        if p["y"] < 0:
            p["y"] = 0
            p["vy"] = 0


def update_items(dt):
    global money

    for item in items:
        if item["sold"]:
            continue

        if item["owner"] >= 0:
            owner = next(
                (p for p in players.values()
                 if p["id"] == item["owner"]),
                None
            )

            if owner is None:
                item["owner"] = -1
                continue

            item["x"] = owner["x"]
            item["z"] = owner["z"]
            item["y"] = owner["y"] + 1.15

        else:
            item["vy"] -= 15 * dt
            item["y"] += item["vy"] * dt

            if item["y"] < 0.5:
                item["y"] = 0.5
                item["vy"] = 0
                item["vx"] *= 0.88
                item["vz"] *= 0.88

            move(
                item,
                item["vx"] * dt,
                item["vz"] * dt,
                0.45
            )

        d = math.hypot(
            item["x"] - BASE[0],
            item["z"] - BASE[1]
        )

        if d < 4.3:
            item["sold"] = True
            money += item["value"]

            for p in players.values():
                if p["carry"] == item["id"]:
                    p["carry"] = -1

            say(item["name"] + " доставлен! +$" + str(item["value"]))


def watching(p, m):
    dx = m["x"] - p["x"]
    dz = m["z"] - p["z"]

    d = max(0.01, math.hypot(dx, dz))

    horizontal = (
        -math.sin(p["yaw"]) * dx
        - math.cos(p["yaw"]) * dz
    ) / d

    vertical = math.atan2(2.5 - (1.65 + p["y"]), d)

    return (
        horizontal > 0.73
        and abs(vertical - p["pitch"]) < 0.75
        and d < 42
        and visible(p, m)
    )


def update_monsters(dt):
    living = active_players()

    if not living:
        return

    now = time.monotonic()
    elapsed = now - round_start

    for m in monsters:
        delay = 15 if m["type"] == "eye" else 32

        m["awake"] = elapsed >= delay or money >= 300

        if not m["awake"]:
            continue

        target = min(living, key=lambda p: distance(p, m))

        if (
            m["type"] == "teeth"
            and m["noise"]
            and now < m["noiseUntil"]
        ):
            target = m["noise"]

        m["frozen"] = (
            m["type"] == "eye"
            and any(watching(p, m) for p in living)
        )

        if m["frozen"]:
            continue

        tx, tz = waypoint(m, target)

        dx = tx - m["x"]
        dz = tz - m["z"]

        d = max(0.01, math.hypot(dx, dz))

        m["yaw"] = math.atan2(-dx, -dz)

        speed = 3.35 if m["type"] == "eye" else 2.55

        if money >= quota * 0.7:
            speed *= 1.2

        move(
            m,
            dx / d * speed * dt,
            dz / d * speed * dt,
            0.37
        )

        for p in living:
            if (
                not p["down"]
                and p["inv"] <= 0
                and distance(p, m) < 1.35
                and visible(p, m)
            ):
                drop(p)
                p["down"] = True
                p["y"] = 0

                say(p["name"] + " выбыл! Подойдите и нажмите E.")


def simulation():
    global state

    last = time.monotonic()

    while True:
        now = time.monotonic()
        dt = min(0.05, now - last)
        last = now

        with LOCK:
            for token, p in list(players.items()):
                if now - p["last"] > 25:
                    drop(p)
                    del players[token]

                    if players:
                        say(p["name"] + " отключился.")

            if not players:
                state = "lobby"

            if state == "game":
                update_players(dt)
                update_items(dt)
                update_monsters(dt)

                if money >= quota:
                    state = "win"
                    say("КВОТА ВЫПОЛНЕНА! Смена окончена!")

                elif not active_players() or now >= deadline:
                    state = "lose"
                    say("Смена провалена. Вы уволены!")

        time.sleep(0.025)


def snapshot(p):
    return {
        "you": p["id"],
        "players": [
            {
                k: v for k, v in other.items()
                if k not in ("last", "lastAction")
            }
            for other in players.values()
        ],
        "items": items,
        "monsters": monsters,
        "events": events[-5:],
        "state": state,
        "money": money,
        "quota": quota,
        "time": max(0, math.ceil(deadline - time.monotonic())),
        "host": min(
            (x["id"] for x in players.values()),
            default=0
        ),
    }


class Handler(BaseHTTPRequestHandler):

    def log_message(self, *args):
        pass

    def reply(self, obj, status=200):
        data = json.dumps(
            obj,
            ensure_ascii=False,
            allow_nan=False
        ).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        files = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/index.html": ("index.html", "text/html; charset=utf-8"),
            "/three.min.js": ("three.min.js", "text/javascript")
        }

        path = self.path.split("?")[0]

        if path not in files:
            self.send_error(404)
            return

        name, kind = files[path]
        file = ROOT / name

        if not file.exists():
            self.send_error(404)
            return

        data = file.read_bytes()

        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))

            if length > 8192:
                self.reply({"error": "Слишком большой запрос"}, 400)
                return

            if self.headers.get_content_type() != "application/json":
                self.reply({"error": "Требуется JSON"}, 415)
                return

            data = json.loads(self.rfile.read(length))

            with LOCK:
                if self.path == "/join":
                    if len(players) >= 4:
                        self.reply({"error": "В комнате уже 4 игрока"})
                        return

                    if state != "lobby":
                        self.reply({"error": "Смена уже началась"})
                        return

                    slot = next(
                        i for i in range(4)
                        if all(p["id"] != i for p in players.values())
                    )

                    token = secrets.token_urlsafe(24)

                    players[token] = spawn_player(slot)

                    say(NAMES[slot] + " пришёл на работу.")

                    self.reply({
                        "token": token,
                        "map": MAP,
                        "cell": CELL
                    })

                    return

                if self.path != "/sync":
                    self.reply({"error": "Неизвестный запрос"}, 404)
                    return

                token = data.get("token", "")
                p = players.get(token)

                if not p:
                    self.reply({"error": "Подключение потеряно. Обновите страницу."})
                    return

                p["last"] = time.monotonic()

                def number(key, lower, upper):
                    value = float(data.get(key, 0))

                    if not math.isfinite(value):
                        return 0

                    return min(upper, max(lower, value))

                p["moveX"] = number("x", -1, 1)
                p["moveZ"] = number("z", -1, 1)
                p["yaw"] = number("yaw", -100000, 100000)
                p["pitch"] = number("pitch", -1.5, 1.5)
                p["run"] = bool(data.get("run"))

                host = min(x["id"] for x in players.values())

                for name in data.get("actions", [])[:8]:
                    if name == "start" and p["id"] == host:
                        if state in ("lobby", "win", "lose"):
                            start_round()
                            p = players[token]
                    else:
                        action(p, name)

                self.reply(snapshot(p))

        except (ValueError, TypeError, KeyError, AttributeError):
            self.reply({"error": "Некорректный запрос"}, 400)


if __name__ == "__main__":
    if not (ROOT / "index.html").exists():
        print("Рядом с server.py отсутствует index.html")
        input("Нажмите Enter...")
        sys.exit(1)

    threading.Thread(target=simulation, daemon=True).start()

    print("=" * 48)
    print("SPACE CLOWNS 3D")
    print("Сервер запущен!")
    print("На этом компьютере: http://localhost:8000")
    print("Друзьям нужен ваш локальный IPv4-адрес.")
    print("Посмотреть адрес можно командой ipconfig.")
    print("Для остановки нажмите Ctrl+C.")
    print("=" * 48)

    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    server.serve_forever()