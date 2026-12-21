# ============================================================
# SPACE CLOWNS 3D 0.2
# СВЕРХУРОЧНЫЕ
# Требуется исходная версия server.py и index.html
# ============================================================

import server as b
import math
import json
import time
import random
import secrets
import threading
import sys

from pathlib import Path
from http.server import ThreadingHTTPServer

ROOT = Path(__file__).resolve().parent
PORT = 8000

LEVELS = [
    "Станция Аврора",
    "Завод Ржавчина",
    "Больница Надежда",
    "Супермаркет Дёшево",
    "Цирк Последний смех",
    "Станция Мороз",
    "База Пекло",
    "Лаборатория Нуль",
    "Офис ЦиркПром",
    "Кабинет директора"
]

PRICES = {
    "armor": 150,
    "boots": 250,
    "light": 100,
    "med": 175,
    "stun": 300,
    "boost": 275,
    "plunger": 225,
    "hook": 350,
    "life": 400
}

level = 1
bank = 0
lives = 2
started_at = 0
round_id = 0

equipment = {}
hazards = []
effects = []
shots = []

b.state = "lobby"

def new_equipment():
    return {
        "armor": 0,
        "boots": 0,
        "light": 0,
        "med": 0,
        "stun": 0,
        "boost": 0,
        "plunger": 0,
        "hook": 0
    }


def new_player(slot):
    p = b.spawn_player(slot)

    p.update({
        "tool": "stun",
        "cool": 0,
        "drag": -1,
        "damageCD": 0,
        "iceX": 0,
        "iceZ": 0,
        "pingCD": 0,
        "walking": False
    })

    return p


def fx(x, z, color, size=1):
    effects.append({
        "x": x,
        "z": z,
        "color": color,
        "size": size,
        "t": 0.65
    })

    if len(effects) > 35:
        effects.pop(0)


def floors():
    return [
        (x, z)
        for z in range(1, b.H - 1)
        for x in range(1, b.W - 1)
        if b.free_cell(x, z)
    ]


def reachable():
    start = (9, 13)

    visited = {start}
    queue = [start]

    while queue:
        x, z = queue.pop()

        for dx, dz in ((1,0),(-1,0),(0,1),(0,-1)):
            nxt = (x+dx, z+dz)

            if nxt in visited:
                continue

            if b.free_cell(*nxt):
                visited.add(nxt)
                queue.append(nxt)

    return visited


def build_map(n):
    rng = random.Random(4020 + n * 911)

    grid = [
        [
            "#" if x in (0,18) or z in (0,14)
            else "."
            for x in range(19)
        ]
        for z in range(15)
    ]

    def wall(x1,z1,x2,z2):
        for z in range(z1,z2+1):
            for x in range(x1,x2+1):
                if 0 < x < 18 and 0 < z < 12:
                    grid[z][x] = "#"

    if n == 1:
        wall(3,2,5,2)
        wall(8,2,8,5)
        wall(12,2,15,2)
        wall(2,5,4,5)
        wall(12,5,14,5)
        wall(6,7,8,7)
        wall(10,7,12,7)
        wall(3,9,5,9)
        wall(13,9,15,9)
        wall(8,10,10,10)

    elif n == 2:
        for x in (3,7,11,15):
            wall(x,2,x,5)
            wall(x,8,x,10)

        wall(5,6,6,6)
        wall(12,6,13,6)

    elif n == 3:
        for z in (2,5,8,11):
            for x in (2,7,12):
                wall(x,z,x+3,z)

        wall(5,3,5,4)
        wall(13,6,13,7)
        wall(7,9,7,10)

    elif n == 4:
        for x in (3,5,7,11,13,15):
            wall(x,2,x,9)

    elif n == 5:
        for x,z in (
            (3,3),(8,2),(13,3),
            (5,6),(11,6),(3,9),
            (8,9),(13,9)
        ):
            wall(x,z,x+1,z+1)

    elif n == 6:
        for i in range(18):
            x = rng.randint(2,15)
            z = rng.randint(2,10)

            wall(x,z,x+rng.randint(0,1),z)

    elif n == 7:
        for z in (3,6,9):
            wall(2,z,5,z)
            wall(8,z,10,z)
            wall(13,z,16,z)

    elif n == 8:
        for x in (3,7,11,15):
            for z in (3,7,10):
                wall(x,z,x+1,z)

        wall(8,5,10,5)

    elif n == 9:
        for x in (3,6,9,12,15):
            wall(x,2,x,4)
            wall(x,7,x,10)

        wall(4,4,5,4)
        wall(10,4,11,4)
        wall(7,7,8,7)
        wall(13,10,14,10)

    else:
        for x,z in (
            (3,3),(14,3),
            (3,9),(14,9),
            (6,6),(11,6)
        ):
            wall(x,z,x+1,z+1)

    b.MAP = ["".join(row) for row in grid]

    valid = reachable()

    for z in range(1,14):
        for x in range(1,18):
            if (x,z) not in valid:
                grid[z][x] = "#"

    b.MAP = ["".join(row) for row in grid]


def create_monster(kind, pos):
    x,z = pos

    return {
        "type": kind,
        "x": x * 4,
        "z": z * 4,
        "yaw": 0,
        "awake": False,
        "frozen": False,
        "stun": 0,
        "noise": None,
        "noiseUntil": 0,
        "special": random.uniform(3,7),
        "hp": 45 if kind == "boss" else 1,
        "attack": 3,
        "dead": False
    }


def load_level(n):
    global level, started_at, round_id

    level = n
    round_id += 1

    build_map(level)

    b.items.clear()
    b.monsters.clear()

    hazards.clear()
    shots.clear()
    effects.clear()

    b.money = 0
    b.state = "game"

    b.quota = (
        300
        + 125 * len(b.players)
        + (level-1) * 55
    )

    if level == 10:
        b.quota = 0

    started_at = time.monotonic()

    b.round_start = started_at
    b.deadline = started_at + 420 + level * 12

    for token, old in list(b.players.items()):
        p = new_player(old["id"])
        b.players[token] = p

        equipment.setdefault(p["id"],new_equipment())

        if level == 10:
            equipment[p["id"]]["stun"] = 1

    available = [
        pos for pos in floors()
        if math.hypot(
            pos[0]*4-36,
            pos[1]*4-52
        ) > 14
    ]

    random.shuffle(available)

    cargo = [
        ("Батарея",100,0xffd549),
        ("Секретный груз",150,0xd16eff),
        ("Генератор",200,0x48deff),
        ("Золотой тостер",125,0xff953e),
        ("Запасной нос",75,0xff4163),
        ("Космическая память",175,0x52e6a5),
        ("Телевизор директора",225,0xf6ab60)
    ]

    for i in range(24):
        x,z = available[i]

        name,value,color = cargo[i % len(cargo)]

        b.items.append({
            "id": i,
            "name": name,
            "value": value,
            "color": color,
            "x": x*4,
            "z": z*4,
            "y": .5,
            "vx": 0,
            "vy": 0,
            "vz": 0,
            "owner": -1,
            "sold": False,
            "fragile": i % 4 == 0,
            "thrown": 0
        })

    kinds = [
        ["eye","teeth"],
        ["eye","teeth","frog"],
        ["eye","teeth","spider"],
        ["eye","frog","cleaner"],
        ["eye","double","teeth","balloon"],
        ["spider","eye","frog","statue"],
        ["teeth","cleaner","balloon","eye"],
        ["double","spider","statue","eye"],
        ["eye","teeth","double","cleaner","spider"],
        ["boss"]
    ][level-1]

    remote_cells = [
        p for p in available
        if p[1] <= 5
    ]

    random.shuffle(remote_cells)

    for i, kind in enumerate(kinds):
        m = create_monster(kind,remote_cells[i])

        if kind == "boss":
            m["x"] = 36
            m["z"] = 12

        b.monsters.append(m)

    if level in (2,7):
        candidates = [
            p for p in available
            if p[1] < 11 and p not in available[:24]
        ]

        for x,z in candidates[:10]:
            hazards.append({
                "x": x*4,
                "z": z*4,
                "type": "belt" if level == 2 else "lava",
                "direction": random.choice([-1,1])
            })

    b.say(
        "СМЕНА "+str(level)+": "+LEVELS[level-1]
    )

    if level == 10:
        b.say(
            "ДИРЕКТОР ЗДЕСЬ! Электрошокер выдан всем. Нажмите Q!"
        )


def reset_campaign():
    global bank,lives

    bank = 250
    lives = 2

    equipment.clear()

    for p in b.players.values():
        equipment[p["id"]] = new_equipment()

    load_level(1)


def purchase(p, name):
    global bank,lives

    if b.state != "shop":
        return

    if name not in PRICES:
        return

    cost = PRICES[name]

    if bank < cost:
        return

    eq = equipment[p["id"]]

    if name == "life":
        if lives >= 8:
            return

        lives += 1

    elif name in ("boots","med","armor"):
        if eq[name] >= 3:
            return

        eq[name] += 1

    else:
        if eq[name]:
            return

        eq[name] = 1

    bank -= cost


def nearby_target(p, candidates, maximum=15):
    best = None
    bestdot = 0.80

    for obj in candidates:
        d = b.distance(p,obj)

        if d > maximum or d < .01:
            continue

        if not b.visible(p,obj):
            continue

        dot = (
            -math.sin(p["yaw"])*(obj["x"]-p["x"])
            -math.cos(p["yaw"])*(obj["z"]-p["z"])
        ) / d

        if dot > bestdot:
            bestdot = dot
            best = obj

    return best


def hit_monster(m, damage=2):
    if m["dead"]:
        return

    if m["type"] == "boss":
        m["hp"] = max(0,m["hp"]-damage)

        if m["hp"] <= 0:
            m["dead"] = True
            b.state = "win"
            b.say("Директор повержен! Корпорация теперь ваша!")

    else:
        m["stun"] = 4

    fx(m["x"],m["z"],0x5aeaff,1.5)


def hurt(p):
    if p["down"] or p["inv"] > 0:
        return

    eq = equipment[p["id"]]

    if eq["armor"] > 0:
        eq["armor"] -= 1

        p["inv"] = 4

        fx(p["x"],p["z"],0x57eaff)
        b.say(p["name"]+": броня спасла мне жизнь!")

        return

    b.drop(p)

    p["down"] = True
    p["y"] = 0
    p["drag"] = -1

    fx(p["x"],p["z"],0xff3658,1.5)

    b.say(
        p["name"]+" упал! E — оживить, R — тащить."
    )


def use_tool(p):
    if p["cool"] > 0:
        return

    eq = equipment[p["id"]]
    name = p["tool"]

    if not eq.get(name,0):
        b.say("Сначала купите инструмент в магазине!")
        return

    if name == "stun":
        p["cool"] = 1.35 if level == 10 else 3.5

        target = nearby_target(
            p,
            [
                m for m in b.monsters
                if not m["dead"]
            ],
            22
        )

        if target:
            hit_monster(target,2)
        else:
            b.say(p["name"]+" промахнулся электрошокером.")

    elif name == "boost":
        p["cool"] = 4

        p["vy"] = 6

        for i in range(15):
            b.move(
                p,
                -math.sin(p["yaw"])*.35,
                -math.cos(p["yaw"])*.35
            )

        fx(p["x"],p["z"],0xcbfaff,2)

    elif name == "hook":
        p["cool"] = 5

        for i in range(30):
            b.move(
                p,
                -math.sin(p["yaw"])*.4,
                -math.cos(p["yaw"])*.4
            )

        fx(p["x"],p["z"],0xffdd59)

    elif name == "plunger":
        p["cool"] = 3

        candidates = [
            obj for obj in b.items
            if not obj["sold"] and obj["owner"] < 0
        ]

        candidates += [
            other for other in b.players.values()
            if other["id"] != p["id"]
        ]

        target = nearby_target(p,candidates,16)

        if target:
            target["x"] = p["x"]
            target["z"] = p["z"]

            fx(p["x"],p["z"],0xff9564,1.2)

            b.say("ВАНТУЗ СРАБОТАЛ!")


def action(p,name):
    if b.state != "game":
        return

    eq = equipment[p["id"]]

    if name == "med":
        if eq["med"] > 0:
            eq["med"] -= 1
            p["down"] = False
            p["inv"] = 7

            b.say(p["name"]+" использовал аптечку!")

        return

    if p["down"]:
        return

    if name.startswith("tool:"):
        tool = name.split(":",1)[1]

        if tool in ("stun","boost","plunger","hook"):
            p["tool"] = tool

        return

    if name == "activate":
        use_tool(p)
        return

    if name == "drag":
        if p["drag"] >= 0:
            p["drag"] = -1
            return

        for other in b.players.values():
            if (
                other["down"]
                and b.distance(p,other) < 3
                and b.visible(p,other)
            ):
                p["drag"] = other["id"]

                b.say(
                    p["name"]+" тащит "+other["name"]
                )

                break

        return

    if name == "ping":
        if p["pingCD"] <= 0:
            p["pingCD"] = 3

            b.say(
                p["name"]+": СЮДА! "
                "Сектор "+str(int(p["x"]//8)+1)+
                "-"+str(int(p["z"]//8)+1)
            )

            fx(p["x"],p["z"],0xffec54,3)

        return

    if name == "throw":
        index = p["carry"]

        b.action(p,name)

        if index >= 0:
            b.items[index]["thrown"] = 1.2

        return

    b.action(p,name)


def update_players(dt):
    now = time.monotonic()

    for p in b.players.values():
        p["inv"] = max(0,p["inv"]-dt)
        p["horn"] = max(0,p["horn"]-dt)
        p["cool"] = max(0,p["cool"]-dt)
        p["pingCD"] = max(0,p["pingCD"]-dt)

        if p["down"]:
            continue

        if now-p["last"] > .5:
            p["moveX"] = 0
            p["moveZ"] = 0

        eq = equipment[p["id"]]

        x = p["moveX"]
        z = p["moveZ"]

        length = max(1,math.hypot(x,z))

        x /= length
        z /= length

        speed = 7.6 if p["run"] else 4.8

        speed *= 1 + eq["boots"]*.13

        if p["carry"] >= 0:
            speed *= .8

        if p["drag"] >= 0:
            speed *= .68

        yaw = p["yaw"]

        dx = x*math.cos(yaw)+z*math.sin(yaw)
        dz = -x*math.sin(yaw)+z*math.cos(yaw)

        p["walking"] = abs(dx)+abs(dz) > .1

        if level == 6:
            p["iceX"] += (dx*speed-p["iceX"])*dt*3
            p["iceZ"] += (dz*speed-p["iceZ"])*dt*3

            dx = p["iceX"]
            dz = p["iceZ"]

        else:
            dx *= speed
            dz *= speed

        b.move(p,dx*dt,dz*dt)

        gravity = 6 if level == 8 else 16

        p["vy"] -= gravity*dt
        p["y"] += p["vy"]*dt

        if p["y"] <= 0:
            p["y"] = 0
            p["vy"] = 0

        for h in hazards:
            if (
                abs(p["x"]-h["x"]) < 1.85
                and abs(p["z"]-h["z"]) < 1.85
                and p["y"] < .25
            ):
                if h["type"] == "lava":
                    hurt(p)
                else:
                    b.move(p,h["direction"]*dt*3,0)

        if p["drag"] >= 0:
            target = next(
                (
                    o for o in b.players.values()
                    if o["id"] == p["drag"]
                ),
                None
            )

            if target and target["down"]:
                target["x"] = p["x"]
                target["z"] = p["z"]
            else:
                p["drag"] = -1


def update_items(dt):
    global bank

    before = b.money

    b.update_items(dt)

    bank += max(0,b.money-before)

    for item in b.items:
        if item["sold"] or item["owner"] >= 0:
            continue

        if item["thrown"] <= 0:
            continue

        item["thrown"] -= dt

        for m in b.monsters:
            if (
                not m["dead"]
                and b.distance(item,m) < 1.65
                and b.visible(item,m)
            ):
                hit_monster(m,3)

                item["thrown"] = 0
                item["vx"] = 0
                item["vz"] = 0

                if item["fragile"]:
                    item["value"] = max(
                        25,
                        item["value"]-25
                    )

                    item["fragile"] = False
                    b.say("Хрупкий груз повреждён! -$25")

                break


def boss_attack(m,target):
    angle = math.atan2(
        target["z"]-m["z"],
        target["x"]-m["x"]
    )

    count = 12 if m["hp"] <= 22 else 7

    for i in range(count):
        a = angle + i*math.pi*2/count

        shots.append({
            "x": m["x"],
            "z": m["z"],
            "vx": math.cos(a)*8,
            "vz": math.sin(a)*8,
            "t": 5
        })

    b.say(random.choice([
        "ДИРЕКТОР: ПРЕМИИ НЕ БУДЕТ!",
        "ДИРЕКТОР: ГДЕ МОЙ ОТЧЁТ?!",
        "ДИРЕКТОР: Я ВЫЧТУ ЭТО ИЗ ЗАРПЛАТЫ!",
        "ДИРЕКТОР: ЗАВТРА ВЫХОДИТЕ В ВЫХОДНОЙ!"
    ]))


def update_monsters(dt):
    living = b.active_players()

    if not living:
        return

    now = time.monotonic()

    speeds = {
        "eye": 3.6,
        "teeth": 2.8,
        "frog": 3.1,
        "spider": 4.2,
        "double": 3.45,
        "cleaner": 2.5,
        "balloon": 2.4,
        "statue": 2.35,
        "boss": 2.4
    }

    for index,m in enumerate(b.monsters):
        if m["dead"]:
            continue

        m["stun"] = max(0,m["stun"]-dt)

        if m["stun"] > 0:
            continue

        kind = m["type"]

        delay = 5 if kind == "boss" else 12+index*8

        m["awake"] = (
            now-started_at > delay
            or b.money > 250
        )

        if not m["awake"]:
            continue

        target = min(
            living,
            key=lambda p:b.distance(m,p)
        )

        if (
            kind == "teeth"
            and m["noise"]
            and now < m["noiseUntil"]
        ):
            target = m["noise"]

        m["frozen"] = (
            kind == "eye"
            and any(b.watching(p,m) for p in living)
        )

        if m["frozen"]:
            continue

        m["special"] -= dt

        if kind == "statue" and m["special"] <= 0:
            x = target["x"]+math.sin(target["yaw"])*4
            z = target["z"]+math.cos(target["yaw"])*4

            if b.free(x,z):
                m["x"] = x
                m["z"] = z

                fx(x,z,0xa987ff,1.4)

            m["special"] = 11

        if kind == "cleaner":
            for p in living:
                d = max(.1,b.distance(p,m))

                if d < 8 and b.visible(p,m):
                    b.move(
                        p,
                        (m["x"]-p["x"])/d*dt*2.3,
                        (m["z"]-p["z"])/d*dt*2.3
                    )

        if kind == "boss":
            m["attack"] -= dt

            if m["attack"] <= 0:
                boss_attack(m,target)

                m["attack"] = 2.1 if m["hp"] <= 22 else 3.4

        tx,tz = b.waypoint(m,target)

        dx = tx-m["x"]
        dz = tz-m["z"]

        d = max(.01,math.hypot(dx,dz))

        m["yaw"] = math.atan2(-dx,-dz)

        speed = speeds[kind]

        if kind == "boss" and m["hp"] <= 22:
            speed = 3.7

        b.move(
            m,
            dx/d*speed*dt,
            dz/d*speed*dt,
            .36
        )

        for p in living:
            if p["down"]:
                continue

            d = b.distance(m,p)

            if d > 1.55:
                continue

            if not b.visible(m,p):
                continue

            if kind == "frog" and p["carry"] >= 0:
                index = p["carry"]

                b.drop(p)

                positions = [
                    pos for pos in floors()
                    if pos[1] < 10
                ]

                x,z = random.choice(positions)

                b.items[index]["x"] = x*4
                b.items[index]["z"] = z*4

                m["stun"] = 4

                b.say("ЖАБОЗАВР УКРАЛ ВАШ ГРУЗ!")

                break

            if kind == "balloon":
                m["dead"] = True

                fx(m["x"],m["z"],0xff3b77,3)

                for other in living:
                    if b.distance(m,other) < 4:
                        hurt(other)

                break

            hurt(p)


def simulation():
    global lives,bank

    previous = time.monotonic()

    while True:
        now = time.monotonic()

        dt = min(.05,now-previous)
        previous = now

        with b.LOCK:
            for token,p in list(b.players.items()):
                if now-p["last"] > 30:
                    b.drop(p)
                    del b.players[token]

            if not b.players:
                b.state = "lobby"

            if b.state == "game":
                update_players(dt)
                update_items(dt)

                if b.state == "game":
                    update_monsters(dt)

                for shot in shots:
                    shot["x"] += shot["vx"]*dt
                    shot["z"] += shot["vz"]*dt
                    shot["t"] -= dt

                    if not b.free(
                        shot["x"],shot["z"],.08
                    ):
                        shot["t"] = 0
                        continue

                    for p in b.players.values():
                        if (
                            not p["down"]
                            and b.distance(p,shot) < .8
                            and p["y"] < 1.25
                        ):
                            hurt(p)
                            shot["t"] = 0
                            break

                shots[:] = [
                    obj for obj in shots
                    if obj["t"] > 0
                ]

                for effect in effects:
                    effect["t"] -= dt

                effects[:] = [
                    obj for obj in effects
                    if obj["t"] > 0
                ]

                if b.state == "game":
                    if level < 10 and b.money >= b.quota:
                        bank += 200
                        b.state = "shop"

                        b.say("Квота выполнена! Премия $200.")

                    elif now >= b.deadline:
                        b.state = "lose"

                    elif not b.active_players():
                        if lives > 0:
                            lives -= 1

                            for p in b.players.values():
                                p["down"] = False
                                p["x"] = 33+p["id"]*2
                                p["z"] = 52
                                p["inv"] = 9

                            b.say("Резервное возрождение команды!")

                        else:
                            b.state = "lose"

        time.sleep(.025)


def snapshot(p):
    result = b.snapshot(p)

    result.update({
        "map": b.MAP,
        "level": level,
        "levelName": LEVELS[level-1],
        "bank": bank,
        "lives": lives,
        "roundID": round_id,
        "equipment": equipment.get(
            p["id"],new_equipment()
        ),
        "hazards": hazards,
        "effects": effects,
        "shots": shots
    })

    return result


# ============================================================
# БРАУЗЕРНАЯ ЧАСТЬ ОБНОВЛЕНИЯ
# ============================================================

CLIENT = r"""

// SPACE CLOWNS 3D — CLIENT 0.2

const originalInit = init3D;
const originalBuild = buildMap;
const originalHud = hud;
const originalCamera = updateCamera;
const originalScreen = updateScreen;
const originalEntities = updateEntities;
const originalMonster = monster;
const originalClown = clown;
const originalRender = render;

let mapGroup=null;
let levelLights=[];
let clouds=[];
let snow=null;
let hands=null;
let leftArm=null;
let rightArm=null;
let weapon=null;
let builtRound=-1;
let lastShop="";
let decorations=[];
let hazardModels=[];
let fxModels=[];
let shotModels=[];
let levelSun=null;

const toolNames={
 stun:"Электрошокер",
 boost:"Огнетушитель",
 plunger:"Вантуз",
 hook:"Крюк-кошка"
};

const palettes=[
 [0x7799bd,0xb9d9ee,0xffebc5],
 [0x8f7967,0xd9b391,0xffc782],
 [0xabc5cb,0xd0e6ec,0xc0f7ff],
 [0x97ad9f,0xdbe5c2,0xfff7ce],
 [0x8a6a99,0xd8afcf,0xffacc8],
 [0x94bddb,0xe1f5ff,0xc9e8ff],
 [0xba6950,0xe8a17f,0xff783b],
 [0x8078bb,0xbab7e4,0xbda8ff],
 [0x69758d,0xb3c0cd,0xf5d4ad],
 [0x994665,0xd895a8,0xff6570]
];

function shadowSetup(group){
 group.traverse(o=>{
  if(o.isMesh||o.isInstancedMesh){
   o.castShadow=true;
   o.receiveShadow=true;
  }
 });
}

init3D=function(){
 originalInit();

 document.title="SPACE CLOWNS 3D — Сверхурочные";

 renderer.shadowMap.enabled=true;
 renderer.shadowMap.type=THREE.PCFSoftShadowMap;

 renderer.setPixelRatio(
  Math.min(window.devicePixelRatio,1.5)
 );

 scene.traverse(obj=>{
  if(obj.isDirectionalLight&&obj.intensity>1){
   levelSun=obj;
  }
 });

 if(levelSun){
  levelSun.castShadow=true;

  levelSun.position.set(63,65,39);
  levelSun.target.position.set(36,0,28);

  scene.add(levelSun.target);

  levelSun.shadow.mapSize.set(2048,2048);

  const cam=levelSun.shadow.camera;

  cam.left=-48;
  cam.right=48;
  cam.top=43;
  cam.bottom=-43;
  cam.near=.5;
  cam.far=150;

  cam.updateProjectionMatrix();

  levelSun.shadow.bias=-.0003;
  levelSun.shadow.normalBias=.035;
 }

 scene.add(camera);

 hands=new THREE.Group();
 camera.add(hands);

 leftArm=new THREE.Group();
 rightArm=new THREE.Group();

 hands.add(leftArm);
 hands.add(rightArm);

 for(const side of [-1,1]){
  const arm=side<0?leftArm:rightArm;

  let sleeve=box(
   arm,side*.35,-.32,-.47,
   .16,.18,.52,
   side<0?0xe74458:0x398fd5
  );

  sleeve.rotation.x=-.23;
  sleeve.rotation.y=-side*.2;

  box(
   arm,side*.32,-.28,-.68,
   .18,.16,.14,0x2d3b51
  );

  ball(
   arm,side*.30,-.26,-.77,
   .12,0xffede0
  );

  for(let i=0;i<3;i++){
   ball(
    arm,
    side*(.26+i*.037),
    -.25,
    -.85,
    .043,
    0xffe8d3
   );
  }
 }

 weapon=new THREE.Group();

 rightArm.add(weapon);

 weapon.position.set(.28,-.25,-.87);

 box(weapon,0,0,0,.17,.16,.35,0x39485c);
 box(weapon,0,.09,-.04,.13,.06,.24,0xffb833);
 box(weapon,0,-.11,.04,.1,.18,.12,0x243348);

 for(let x of [-.045,.045]){
  let prong=tube(
   weapon,x,0,-.21,
   .021,.18,0x73eaff,true
  );

  prong.rotation.x=Math.PI/2;
 }

 hands.visible=false;

 for(let i=0;i<14;i++){
  const group=new THREE.Group();

  for(let n=0;n<6;n++){
   const o=ball(
    group,
    Math.random()*8,
    Math.random()*2,
    Math.random()*4,
    2+Math.random()*3,
    0xe2efff
   );

   o.scale.y*=.44;
  }

  group.position.set(
   Math.random()*140-35,
   24+Math.random()*15,
   Math.random()*100-25
  );

  scene.add(group);

  clouds.push(group);
 }
};

function details(group,x,z,color){
 box(group,x,2.5,z,.26,5,.26,0x3c5065);

 box(group,x,5.05,z,2.6,.24,.32,0x475973);

 box(group,x,4.87,z,2.2,.1,.27,color,true);

 box(group,x,.42,z,.59,.84,.59,0x3c5269);
}

function makeSnow(){
 const array=[];

 for(let i=0;i<1500;i++){
  array.push(
   Math.random()*80-4,
   Math.random()*25,
   Math.random()*64-4
  );
 }

 const geometry=new THREE.BufferGeometry();

 geometry.setAttribute(
  "position",
  new THREE.Float32BufferAttribute(array,3)
 );

 snow=new THREE.Points(
  geometry,
  new THREE.PointsMaterial({
   color:0xffffff,
   size:.105
  })
 );

 mapGroup.add(snow);
}

function rebuild(){
 if(!data||!data.map)return;

 if(mapGroup){
  scene.remove(mapGroup);

  mapGroup.traverse(obj=>{
   if(obj.isInstancedMesh&&obj.dispose){
    obj.dispose();
   }

   if(obj.isSprite){
    if(obj.material.map)obj.material.map.dispose();
    obj.material.dispose();
   }

   if(obj.isPoints){
    obj.geometry.dispose();
    obj.material.dispose();
   }
  });
 }

 for(const [key,obj] of objects){
  scene.remove(obj);
 }

 objects.clear();

 map=data.map;

 mapGroup=new THREE.Group();

 const world=scene;

 scene=mapGroup;

 try{
  originalBuild();
 }finally{
  scene=world;
 }

 scene.add(mapGroup);

 const n=data.level;
 const p=palettes[n-1];

 scene.fog.color.setHex(p[1]);
 scene.fog.density=n===3?.026:n===9?.024:.017;

 if(levelSun){
  levelSun.color.setHex(p[2]);
  levelSun.intensity=n===5?1.65:2.25;
 }

 skyPlanet.material.color.setHex(p[0]);

 snow=null;
 decorations=[];
 hazardModels=[];

 levelLights.forEach(light=>scene.remove(light));
 levelLights=[];

 for(let z=1;z<map.length-1;z++){
  for(let x=1;x<map[z].length-1;x++){
   if(map[z][x]!=="#")continue;

   const X=x*4;
   const Z=z*4;

   if((x+z)%2===0){
    box(
     mapGroup,X,4.72,Z,
     3.9,.19,3.9,p[0]
    );
   }

   if((x*3+z)%4===0){
    details(mapGroup,X,Z,p[2]);
   }

   if(n===2){
    tube(
     mapGroup,X,5.2,Z,
     .62,2.1,0x8e5c43
    );

    tube(
     mapGroup,X,6.25,Z,
     .72,.2,0xe37e39
    );
   }

   if(n===3&&(x+z)%3===0){
    box(mapGroup,X,5.2,Z,.28,1.4,.3,0xff3759,true);
    box(mapGroup,X,5.2,Z,1.3,.28,.3,0xff3759,true);
   }

   if(n===4){
    for(let j=0;j<3;j++){
     box(
      mapGroup,
      X-1+j,
      4.9,
      Z,
      .69,.58,.8,
      [0xf5a039,0xe95375,0x64c5dd][j]
     );
    }
   }

   if(n===5){
    const cone=new THREE.Mesh(
     new THREE.ConeGeometry(2.6,3,8),
     mat((x+z)%2?0xe4426c:0xffcc48)
    );

    cone.position.set(X,6.2,Z);
    mapGroup.add(cone);

    ball(mapGroup,X,7.9,Z,.25,0xffea6b,true);
   }

   if(n===6){
    box(mapGroup,X,4.83,Z,4.15,.39,4.15,0xe5f4ff);
   }

   if(n===8){
    let orb=ball(
     mapGroup,X,6,Z,.63,0x78d9ff,true
    );

    decorations.push(orb);
   }

   if(n===9){
    box(mapGroup,X,5.25,Z,2.8,1.16,1.3,0x29374a);

    box(
     mapGroup,X,5.25,Z-.67,
     2.35,.88,.1,0x67e9ef,true
    );
   }
  }
 }

 for(const h of data.hazards){
  let surface=box(
   mapGroup,
   h.x,.035,h.z,
   3.72,.08,3.72,
   h.type==="lava"?0xff4c13:0x35475c,
   h.type==="lava"
  );

  hazardModels.push({surface,h});

  for(let i=-2;i<=2;i++){
   box(
    mapGroup,
    h.x+i*.7,
    .09,
    h.z,
    .12,.035,3.5,
    h.type==="lava"?0xffd249:0xffbd39,
    true
   );
  }
 }

 if(n===6)makeSnow();

 for(const position of [
  [12,4,12],
  [60,4,12],
  [12,4,40],
  [60,4,40]
 ]){
  const light=new THREE.PointLight(
   p[2],13,16,1.5
  );

  light.position.set(...position);

  scene.add(light);
  levelLights.push(light);
 }

 if(n===10){
  for(let i=0;i<10;i++){
   const angle=i*Math.PI/5;

   const x=36+Math.cos(angle)*13;
   const z=27+Math.sin(angle)*13;

   tube(mapGroup,x,.09,z,.65,.13,0xff385d,true);
  }
 }

 shadowSetup(mapGroup);

 builtRound=data.roundID;
}

buildMap=function(){
 // Карта создаётся после получения состояния смены.
};

clown=function(p){
 const object=originalClown(p);

 box(
  object,
  0,.83,-.27,
  .34,.14,.07,
  0x23394f
 );

 box(
  object,
  0,.84,-.318,
  .23,.075,.03,
  0xffd549
 );

 shadowSetup(object);

 return object;
};

monster=function(type){
 if(type==="eye"||type==="teeth"){
  const obj=originalMonster(type);
  shadowSetup(obj);
  return obj;
 }

 const o=new THREE.Group();

 shadow(o,.85);

 if(type==="frog"){
  ball(o,0,.94,0,.92,0x7ed957);

  ball(o,0,.78,-.48,.65,0xb4ef84);

  for(const s of [-1,1]){
   ball(o,s*.57,1.55,-.17,.41,0x78ce50);
   ball(o,s*.57,1.57,-.39,.29,0xffffff);
   ball(o,s*.57,1.56,-.63,.14,0x192638);

   ball(o,s*.78,.38,.1,.42,0x62aa45);
  }

  box(o,0,.91,-.96,.82,.13,.15,0x42263e);

  box(o,0,.77,-1.08,.31,.09,.33,0xff7896);
 }

 if(type==="spider"){
  ball(o,0,.89,.25,.66,0x30283d);
  ball(o,0,.75,-.35,.51,0x211b2a);

  for(let i=0;i<4;i++){
   for(const s of [-1,1]){
    const leg=box(
     o,s*.8,.53,
     -.48+i*.33,
     1.27,.12,.12,
     0x292138
    );

    leg.rotation.z=-s*.53;
    leg.rotation.y=s*(i-1.5)*.2;
   }

   ball(
    o,
    -.24+i*.16,
    .84,
    -.82,
    .068,
    0xff234b,
    true
   );
  }
 }

 if(type==="double"){
  const fake=originalClown({
   name:"Биба",
   color:0xff4058
  });

  fake.userData.tag.visible=false;

  o.add(fake);

  for(let s of [-1,1]){
   ball(o,s*.14,1.7,-.45,.06,0xff184d,true);
  }
 }

 if(type==="cleaner"){
  tube(o,0,.7,0,.69,1.15,0x6889ad);

  tube(o,0,1.3,0,.77,.25,0x344765);

  ball(o,0,1.69,0,.48,0x849db5);

  box(o,0,1.73,-.41,.53,.16,.13,0xff3653,true);

  const pipe=tube(
   o,0,.73,-.78,
   .22,.87,0x364a61
  );

  pipe.rotation.x=Math.PI/2;

  box(o,0,.55,-1.25,.83,.33,.33,0x29394b);

  for(let s of [-1,1]){
   ball(o,s*.52,.24,0,.24,0x1b2435);
  }
 }

 if(type==="balloon"){
  ball(o,0,1.98,0,.67,0xff3c70);

  const string=box(
   o,0,.95,0,
   .035,1.3,.035,
   0xf6decd
  );

  for(let s of [-1,1]){
   ball(o,s*.19,2.1,-.6,.09,0x241b37);
  }

  box(o,0,1.82,-.6,.44,.085,.08,0x371b39);
 }

 if(type==="statue"){
  box(o,0,.15,0,1.12,.3,1.12,0x687482);

  box(o,0,1.2,0,.72,1.9,.58,0x9ca7b1);

  box(o,0,2.43,0,.85,.85,.85,0xacb6bd);

  for(let s of [-1,1]){
   box(o,s*.52,1.46,0,.25,1.4,.32,0x8796a2);

   ball(o,s*.18,2.49,-.44,.06,0xa347ff,true);
  }
 }

 if(type==="boss"){
  box(o,0,1.63,0,1.85,2.35,1.18,0x54142c);

  box(o,0,1.63,-.63,.72,2,.15,0xffe1be);

  box(o,0,2.25,-.79,.71,.26,.2,0xffc244);

  for(let s of [-1,1]){
   ball(o,s*1.03,3.61,0,.75,0xb72950);

   box(o,s*1.19,1.68,0,.54,2,.64,0x711c3c);

   ball(o,s*1.2,.68,0,.4,0xffe0c3);

   box(o,s*.55,.47,0,.64,.94,.71,0x252137);

   box(o,s*.55,.18,-.2,.8,.39,1.09,0x181628);
  }

  ball(o,0,3.54,0,1.15,0xffd7bb);

  for(let s of [-1,1]){
   ball(o,s*.38,3.72,-.97,.25,0xffffff);

   ball(o,s*.38,3.72,-1.17,.13,0xf32a47,true);

   let brow=box(
    o,s*.43,4.03,-1,
    .61,.14,.16,
    0x34202e
   );

   brow.rotation.z=s*.31;
  }

  ball(o,0,3.38,-1.19,.35,0xff264e);

  box(o,0,3.02,-.99,.79,.17,.14,0x441e32);

  tube(o,0,4.54,0,1.19,.18,0x22192b);
  tube(o,0,5,0,.8,.93,0x2c2038);
  tube(o,0,4.75,0,.82,.17,0xffbe39);

  const title=label(o,"ДИРЕКТОР","#ff7791");

  title.position.y=5.9;
 }

 shadowSetup(o);

 return o;
};

updateEntities=function(dt){
 if(!data||!me)return;

 originalEntities(dt);

 data.monsters.forEach((m,i)=>{
  const o=objects.get("m"+i);

  if(!o)return;

  if(m.dead){
   o.visible=false;
   return;
  }

  if(m.stun>0){
   o.rotation.z=.6;
   o.position.y=.15;

   if(!o.userData.stars){
    const star=label(o,"★ ★ ★","#ffe963");

    star.position.y=3.65;
    o.userData.stars=star;
   }

   o.userData.stars.visible=true;
  }else{
   o.rotation.z=0;

   if(o.userData.stars){
    o.userData.stars.visible=false;
   }
  }

  if(m.type==="balloon"){
   o.position.y=.2+Math.sin(performance.now()*.003)*.21;
  }

  if(m.type==="frog"){
   o.position.y=Math.abs(
    Math.sin(performance.now()*.004)
   )*.17;
  }
 });

 data.items.forEach(item=>{
  const obj=objects.get("i"+item.id);

  if(!obj)return;

  if(obj.userData.lastPrice!==item.value){
   obj.userData.lastPrice=item.value;

   const old=obj.userData.tag;

   if(old){
    obj.remove(old);
    old.material.map.dispose();
    old.material.dispose();
   }

   const tag=label(
    obj,
    (item.fragile?"⚠ ":"")+"$"+item.value,
    item.fragile?"#ffad6a":"#ffe187"
   );

   tag.position.set(0,1.05,0);
   tag.scale.set(1.8,.36,1);

   obj.userData.tag=tag;
  }

  obj.userData.tag.visible=item.owner!==data.you;
 });

 for(let i=0;i<data.shots.length;i++){
  const shot=data.shots[i];

  if(!shotModels[i]){
   let o=ball(scene,0,0,0,.32,0xff253f,true);

   shotModels.push(o);
  }

  const o=shotModels[i];

  o.position.set(shot.x,.72,shot.z);
  o.visible=true;
 }

 for(let i=data.shots.length;i<shotModels.length;i++){
  shotModels[i].visible=false;
 }

 for(let i=0;i<data.effects.length;i++){
  const effect=data.effects[i];

  if(!fxModels[i]){
   const obj=new THREE.Mesh(
    new THREE.TorusGeometry(1,.06,7,24),
    mat(0xffee62,true)
   );

   obj.rotation.x=Math.PI/2;

   scene.add(obj);
   fxModels.push(obj);
  }

  const obj=fxModels[i];

  obj.material=mat(effect.color,true);
  obj.position.set(effect.x,.32,effect.z);

  obj.scale.setScalar(
   (.85-effect.t)*effect.size*1.8
  );

  obj.visible=true;
 }

 for(let i=data.effects.length;i<fxModels.length;i++){
  fxModels[i].visible=false;
 }
};

updateCamera=function(dt){
 originalCamera(dt);

 if(!me||!data)return;

 const t=performance.now()*.001;

 hands.visible=(
  data.state==="game"&&
  !me.down&&
  document.pointerLockElement===renderer.domElement
 );

 const walking=me.walking;

 hands.position.y=walking?
  Math.sin(t*(me.run?14:10))*.014:0;

 hands.rotation.z=walking?
  Math.sin(t*7)*.015:0;

 weapon.visible=!!data.equipment[me.tool];

 if(me.carry>=0){
  rightArm.visible=false;
  leftArm.visible=false;
 }else{
  rightArm.visible=true;
  leftArm.visible=true;
 }

 if(data.equipment.light){
  flash.intensity=110;
  flash.distance=45;
 }else{
  flash.intensity=48;
  flash.distance=28;
 }

 decorations.forEach((obj,i)=>{
  obj.position.y=6+Math.sin(t*1.6+i)*.5;
 });

 clouds.forEach((o,i)=>{
  o.position.x+=dt*(.5+i*.04);

  if(o.position.x>112)o.position.x=-42;
 });

 if(snow){
  const position=snow.geometry.attributes.position;

  for(let i=0;i<position.count;i++){
   let y=position.getY(i)-dt*3;

   if(y<0)y=25;

   position.setY(i,y);
  }

  position.needsUpdate=true;
 }

 hazardModels.forEach(({surface,h})=>{
  if(h.type==="lava"){
   surface.position.y=.045+Math.sin(t*3+h.x)*.019;
  }
 });
};

hud=function(){
 originalHud();

 if(!me||!data)return;

 const eq=data.equipment;

 const boss=data.monsters.find(m=>m.type==="boss");

 const stats=$("stats");

 stats.innerHTML=
  "<div style='color:#9de8ff;font-size:14px'>"+
  "СМЕНА "+data.level+"/10"+
  "</div>"+
  "<div style='font-size:15px;margin-bottom:5px'>"+
  data.levelName+
  "</div>"+
  stats.innerHTML+
  "<br>💵 $"+data.bank+
  "<br>❤️ "+data.lives+
  " &nbsp; 🛡️ "+eq.armor+
  " &nbsp; 💉 "+eq.med;

 let info=$("bottom").innerHTML;

 if(data.level===10&&!me.down){
  info="Уничтожьте директора! Q — электрошокер";
 }

 const tool=toolNames[me.tool];

 const status=!eq[me.tool]?
  "не куплен":
  me.cool>0?me.cool.toFixed(1)+" сек.":"ГОТОВ";

 $("bottom").innerHTML=
  info+
  "<br><span style='font-size:13px;color:#91e7ff'>"+
  tool+" • "+status+
  "</span>";

 $("help").innerHTML=
  "WASD — движение<br>"+
  "Shift — бег | Space — прыжок<br>"+
  "ЛКМ / E — взаимодействие<br>"+
  "ПКМ — бросить<br>"+
  "F — фонарик | G — гудок<br>"+
  "1–4 — инструмент<br>"+
  "Q — применить<br>"+
  "H — аптечка<br>"+
  "R — тащить друга<br>"+
  "V — позвать друзей";

 let bar=$("bossbar");

 if(!bar){
  bar=document.createElement("div");
  bar.id="bossbar";

  bar.style.cssText=
   "position:absolute;top:10px;left:25%;width:50%;"+
   "text-align:center;background:#2d1930dd;"+
   "padding:8px;border-radius:12px;";

  $("hud").appendChild(bar);
 }

 if(boss&&!boss.dead){
  bar.style.display="block";

  bar.innerHTML=
   "<b>АРКАДИЙ ЕВГЕНЬЕВИЧ — "+boss.hp+"/45</b>"+
   "<div style='background:#4c2237;height:13px;"+
   "border-radius:5px;margin-top:5px'>"+
   "<div style='background:#ff3659;height:100%;"+
   "border-radius:5px;width:"+
   (boss.hp/45*100)+"%'></div></div>";
 }else{
  bar.style.display="none";
 }
};

const goods02=[
 ["armor","🛡️ Броня",150],
 ["boots","👟 Ботинки",250],
 ["light","🔦 Фонарик",100],
 ["med","💉 Аптечка",175],
 ["stun","🔫 Электрошокер",300],
 ["boost","🧯 Огнетушитель",275],
 ["plunger","🪠 Вантуз",225],
 ["hook","🪝 Крюк",350],
 ["life","❤️ Жизнь команды",400]
];

function shop02(){
 const eq=data.equipment;

 menu(
  "КОСМОЛАВКА",
  "СМЕНА "+data.level+" ВЫПОЛНЕНА!",
  "Общий бюджет: $"+data.bank+
  " • Резервные жизни: "+data.lives+
  "\nПокупатель: "+me.name+
  " • Броня: "+eq.armor+
  " • Ботинки: "+eq.boots+
  " • Аптечки: "+eq.med,
  []
 );

 $("icon").textContent="🛒";

 const grid=document.createElement("div");

 grid.style.cssText=
  "display:grid;grid-template-columns:repeat(3,1fr);"+
  "gap:6px;max-width:850px;";

 $("buttons").appendChild(grid);

 goods02.forEach(([id,name,price])=>{
  const btn=document.createElement("button");

  const permanent=["stun","boost","hook","light","plunger"];

  const owned=permanent.includes(id)&&eq[id];

  btn.textContent=
   name+(owned?" ✓":" $"+price);

  btn.style.fontSize="15px";
  btn.style.padding="12px";

  if(owned){
   btn.style.background="#73eeb0";
  }

  btn.disabled=!!owned||data.bank<price;

  btn.onclick=()=>{
   actions.push("buy:"+id);
  };

  grid.appendChild(btn);
 });

 const next=document.createElement("button");

 if(data.you===data.host){
  next.textContent="Следующая смена →";

  next.onclick=()=>{
   actions.push("next");
  };
 }else{
  next.textContent="Ожидание ведущего...";
  next.disabled=true;
 }

 $("buttons").appendChild(next);
}

updateScreen=function(){
 if(!data)return;

 if(
  data.state==="game"&&
  builtRound!==data.roundID
 ){
  rebuild();

  yaw=0;
  pitch=0;

  currentScreen="";
 }

 if(data.state==="shop"){
  const version=JSON.stringify([
   data.bank,
   data.equipment,
   data.lives,
   data.level,
   data.host
  ]);

  if(currentScreen!=="shop"||version!==lastShop){
   currentScreen="shop";

   lastShop=version;

   if(document.pointerLockElement){
    document.exitPointerLock();
   }

   $("hud").style.display="none";

   hands.visible=false;

   shop02();
  }

  return;
 }

 if(data.state==="win"){
  if(currentScreen!=="win"){
   currentScreen="win";

   document.exitPointerLock();

   $("hud").style.display="none";

   $("icon").textContent="🏆 🤡 🏆";

   menu(
    "ВЫ ПОБЕДИЛИ!",
    "ДИРЕКТОР УВОЛЕН",
    "Вы прошли все 10 смен!\n"+
    "Теперь вы владельцы корпорации ЦиркПром.\n"+
    "Остаток бюджета: $"+data.bank,
    data.you===data.host?
     [["Новая кампания",()=>actions.push("start")]]:
     []
   );

   sound(830,.4);
  }

  return;
 }

 if(data.state==="game"){
  $("icon").textContent="🤡 🚀 🤡";
 }

 originalScreen();

 if(data.state==="lobby"){
  $("title").textContent="SPACE CLOWNS 3D 0.2";

  $("subtitle").textContent="СВЕРХУРОЧНЫЕ • 10 СМЕН";
 }
};

document.addEventListener("keydown",e=>{
 if(e.repeat)return;

 if(!renderer||
    document.pointerLockElement!==renderer.domElement)return;

 const commands={
  KeyQ:"activate",
  KeyH:"med",
  KeyR:"drag",
  KeyV:"ping",
  Digit1:"tool:stun",
  Digit2:"tool:boost",
  Digit3:"tool:plunger",
  Digit4:"tool:hook"
 };

 if(commands[e.code]){
  actions.push(commands[e.code]);

  sound(
   e.code==="KeyQ"?560:350,
   .09,
   "triangle"
  );
 }
});

const css02=document.createElement("style");

css02.textContent=`
 #menu{
  overflow-y:auto;
 }
 #stats{
  font-size:16px;
  line-height:1.45;
 }
 #help{
  font-size:12px;
  line-height:1.5;
 }
 @media(max-height:650px){
  #icon{display:none}
  #menu h1{font-size:34px}
  #menu h2{font-size:18px;margin:7px}
  #menu p{margin:7px}
  #menu button{padding:9px;margin:5px}
  #help{font-size:10px}
 }
`;

document.head.appendChild(css02);

const oldMenu02=menu;

menu=function(title,subtitle,description,buttons){
 if(title==="SPACE CLOWNS 3D"){
  title="SPACE CLOWNS 3D 0.2";
  subtitle="СВЕРХУРОЧНЫЕ";
 }

 oldMenu02(title,subtitle,description,buttons);
};

"""


# ============================================================
# СЕТЕВОЙ СЕРВЕР ОБНОВЛЕНИЯ
# ============================================================

class OvertimeHandler(b.Handler):

    def do_GET(self):
        path = self.path.split("?")[0]

        if path in ("/","/index.html"):
            html = (ROOT/"index.html").read_text(
                encoding="utf-8-sig"
            )

            marker = "boot();"

            if marker not in html:
                self.send_error(
                    500,
                    "Original index.html is incompatible"
                )
                return

            left,right = html.rsplit(marker,1)

            html = left+CLIENT+"\nboot();\n"+right

            output = html.encode("utf-8")

            self.send_response(200)

            self.send_header(
                "Content-Type",
                "text/html; charset=utf-8"
            )

            self.send_header("Cache-Control","no-store")

            self.send_header(
                "Content-Length",
                str(len(output))
            )

            self.end_headers()
            self.wfile.write(output)

            return

        super().do_GET()

    def do_POST(self):
        try:
            size = int(
                self.headers.get("Content-Length","0")
            )

            if size < 0 or size > 8192:
                self.reply({"error":"Слишком большой запрос"},400)
                return

            if self.headers.get_content_type() != "application/json":
                self.reply({"error":"Требуется JSON"},415)
                return

            data = json.loads(self.rfile.read(size))

            if not isinstance(data,dict):
                self.reply({"error":"Ошибка запроса"},400)
                return

            with b.LOCK:
                if self.path == "/join":
                    if len(b.players) >= 4:
                        self.reply({
                            "error":"В комнате уже 4 игрока"
                        })
                        return

                    if b.state != "lobby":
                        self.reply({
                            "error":"Смена уже началась"
                        })
                        return

                    slot = next(
                        i for i in range(4)
                        if all(
                            p["id"] != i
                            for p in b.players.values()
                        )
                    )

                    token = secrets.token_urlsafe(24)

                    b.players[token] = new_player(slot)

                    equipment[slot] = new_equipment()

                    b.say(
                        b.NAMES[slot]+" пришёл на работу."
                    )

                    self.reply({
                        "token":token,
                        "map":b.MAP,
                        "cell":4
                    })

                    return

                if self.path != "/sync":
                    self.reply({"error":"Нет такой команды"},404)
                    return

                token = data.get("token","")

                if not isinstance(token,str):
                    self.reply({"error":"Ошибка подключения"},400)
                    return

                p = b.players.get(token)

                if not p:
                    self.reply({
                        "error":"Подключение потеряно. Обновите страницу."
                    })
                    return

                p["last"] = time.monotonic()

                def number(k,a,z):
                    value = float(data.get(k,0))

                    if not math.isfinite(value):
                        return 0

                    return max(a,min(z,value))

                p["moveX"] = number("x",-1,1)
                p["moveZ"] = number("z",-1,1)

                p["yaw"] = number(
                    "yaw",-100000,100000
                )

                p["pitch"] = number(
                    "pitch",-1.5,1.5
                )

                p["run"] = bool(data.get("run"))

                host = min(
                    obj["id"]
                    for obj in b.players.values()
                )

                commands = data.get("actions",[])

                if not isinstance(commands,list):
                    commands = []

                for name in commands[:8]:
                    if not isinstance(name,str):
                        continue

                    if name == "start":
                        if (
                            p["id"] == host
                            and b.state in (
                                "lobby","lose","win"
                            )
                        ):
                            reset_campaign()

                            p = b.players[token]

                    elif name == "next":
                        if (
                            p["id"] == host
                            and b.state == "shop"
                            and level < 10
                        ):
                            load_level(level+1)

                            p = b.players[token]

                    elif name.startswith("buy:"):
                        purchase(
                            p,
                            name.split(":",1)[1]
                        )

                    else:
                        action(p,name)

                self.reply(snapshot(p))

        except (
            ValueError,
            KeyError,
            TypeError,
            AttributeError,
            OverflowError
        ):
            self.reply({"error":"Ошибка данных"},400)


if __name__ == "__main__":
    if not (ROOT/"index.html").exists():
        print("Не найден index.html")
        input("Нажмите Enter...")
        sys.exit(1)

    html = (ROOT/"index.html").read_text(
        encoding="utf-8-sig"
    )

    if "boot();" not in html:
        print("Версия index.html не подходит для обновления.")
        input("Нажмите Enter...")
        sys.exit(1)

    if not (ROOT/"three.min.js").exists():
        print("Внимание: отсутствует three.min.js")
        print("Может потребоваться интернет.")

    threading.Thread(
        target=simulation,
        daemon=True
    ).start()

    try:
        server = ThreadingHTTPServer(
            ("0.0.0.0",PORT),
            OvertimeHandler
        )

        print("="*55)
        print("SPACE CLOWNS 3D 0.2")
        print("СВЕРХУРОЧНЫЕ")
        print("="*55)
        print("10 уровней. Магазин. Новые монстры.")
        print("Сервер успешно запущен.")
        print()
        print("Откройте http://localhost:8000")
        print()
        print("Для подключения друзей используйте IPv4 адрес")
        print("этого компьютера и порт 8000.")
        print()
        print("Не закрывайте это окно во время игры!")
        print("="*55)

        server.serve_forever()

    except OSError as error:
        print("Ошибка запуска:",error)
        print("Возможно, старая версия сервера ещё работает.")
        input("Нажмите Enter...")

    except KeyboardInterrupt:
        print("Сервер остановлен.")