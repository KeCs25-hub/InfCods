# =========================================================
# SPACE CLOWNS 3D 0.3
# ПРЕМИИ НЕ БУДЕТ
# Обновление для версии 0.2
# =========================================================

import overtime as o
import server as b

import math
import random
import time
import threading
import json

from pathlib import Path
from http.server import ThreadingHTTPServer

ROOT = Path(__file__).resolve().parent
PORT = 8000

# =========================================================
# НАСТРОЙКИ СЛОЖНОСТИ
# =========================================================

CHEST_COUNTS = [
    10, 10, 9, 9, 8,
    8, 8, 7, 7, 6
]

LEVEL_TIMES = [
    330, 315, 300, 300, 285,
    285, 270, 270, 255, 300
]

MONSTER_COUNTS = [
    2, 3, 4, 4, 5,
    5, 6, 6, 7, 1
]

QUOTA_PERCENT = [
    .58, .61, .64, .67, .70,
    .73, .76, .79, .82, 0
]

MONSTER_MULTIPLIER = 1.50

START_MONEY = 100
START_LIVES = 1

BOSS_HP = 80

RAGE_THRESHOLD = .80

rage = False
halfway = False
total_value = 0
last_notice = 0

# Новые цены магазина

o.PRICES.update({
    "armor": 300,
    "boots": 400,
    "light": 175,
    "med": 300,
    "stun": 550,
    "boost": 450,
    "plunger": 375,
    "hook": 600,
    "life": 750
})

# Сохраняем функции предыдущей версии

old_load = o.load_level
old_reset = o.reset_campaign
old_monsters = o.update_monsters
old_tool = o.use_tool
old_items = o.update_items
old_snapshot = o.snapshot
old_hit = o.hit_monster
old_boss_attack = o.boss_attack
old_move = b.move

# =========================================================
# РАСПРЕДЕЛЕНИЕ СУНДУКОВ
# =========================================================

def distance_to_base(pos):
    x, z = pos

    return math.hypot(
        x * 4 - 36,
        z * 4 - 52
    )


def spread_positions(count):
    valid = o.reachable()

    candidates = [
        pos for pos in valid
        if distance_to_base(pos) >= 23
        and not any(
            abs(pos[0]*4-h["x"]) < 3
            and abs(pos[1]*4-h["z"]) < 3
            for h in o.hazards
        )
    ]

    if len(candidates) < count:
        candidates = [
            pos for pos in valid
            if distance_to_base(pos) >= 15
        ]

    random.shuffle(candidates)

    chosen = []

    for spacing in (5, 4, 3, 2, 1, 0):
        for pos in candidates:
            if len(chosen) >= count:
                return chosen

            if pos in chosen:
                continue

            if all(
                math.hypot(
                    pos[0]-other[0],
                    pos[1]-other[1]
                ) >= spacing
                for other in chosen
            ):
                chosen.append(pos)

    return chosen[:count]


def prepare_cargo():
    global total_value

    count = CHEST_COUNTS[o.level-1]

    cargo_types = [
        ("Запасной нос", 75, 0xff4163),
        ("Батарея", 100, 0xffd549),
        ("Золотой тостер", 125, 0xff953e),
        ("Секретный груз", 150, 0xd16eff),
        ("Космическая память", 175, 0x52e6a5),
        ("Генератор", 200, 0x48deff),
        ("Телевизор директора", 225, 0xf6ab60),
        ("Ядерный чайник", 250, 0xff6b31),
        ("Зарплата директора", 300, 0xffe66d),
        ("Засекреченный контейнер", 180, 0x73b3ff)
    ]

    positions = spread_positions(count)

    positions.sort(key=distance_to_base)

    chosen_types = random.sample(
        cargo_types,
        min(len(positions), len(cargo_types))
    )

    chosen_types.sort(key=lambda item: item[1])

    b.items.clear()

    for index, pos in enumerate(positions):
        x, z = pos

        name, value, color = chosen_types[index]

        b.items.append({
            "id": index,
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

            "fragile": index % 3 == 1,
            "thrown": 0
        })

    total_value = sum(
        item["value"]
        for item in b.items
    )

    if o.level == 10:
        b.quota = 0
        return

    fraction = QUOTA_PERCENT[o.level-1]

    player_count = len(b.players)

    # Чем больше игроков, тем выше квота

    fraction += (player_count-2)*.035

    fraction = max(.50, min(.91, fraction))

    calculated = int(total_value*fraction)

    calculated = math.ceil(calculated/25)*25

    # Учитываем возможное повреждение груза

    fragile_count = sum(
        1 for item in b.items
        if item["fragile"]
    )

    maximum_safe = total_value-fragile_count*50

    b.quota = min(calculated, maximum_safe)


# =========================================================
# ДОПОЛНИТЕЛЬНЫЕ МОНСТРЫ
# =========================================================

def spawn_extra(kind=None):
    if o.level == 10:
        return

    if kind is None:
        kind = random.choice([
            "teeth",
            "spider",
            "double",
            "frog",
            "statue",
            "cleaner"
        ])

    positions = [
        pos for pos in o.floors()
        if distance_to_base(pos) >= 25
        and all(
            math.hypot(
                pos[0]*4-p["x"],
                pos[1]*4-p["z"]
            ) >= 13
            for p in b.players.values()
        )
    ]

    if not positions:
        return

    monster = o.create_monster(
        kind,
        random.choice(positions)
    )

    monster["awake"] = True

    b.monsters.append(monster)

    o.fx(
        monster["x"],
        monster["z"],
        0xff3654,
        2
    )


def prepare_monsters():
    if o.level == 10:
        for monster in b.monsters:
            if monster["type"] == "boss":
                monster["hp"] = BOSS_HP
                monster["maxHp"] = BOSS_HP

        return

    count = MONSTER_COUNTS[o.level-1]

    extras = [
        "spider",
        "teeth",
        "double",
        "statue",
        "cleaner",
        "balloon"
    ]

    index = 0

    while len(b.monsters) < count:
        old_count = len(b.monsters)

        spawn_extra(
            extras[index % len(extras)]
        )

        index += 1

        if len(b.monsters) == old_count:
            break


# =========================================================
# НОВАЯ КАМПАНИЯ
# =========================================================

def load_level(n):
    global rage, halfway, last_notice

    old_load(n)

    rage = False
    halfway = False
    last_notice = 0

    prepare_cargo()
    prepare_monsters()

    b.deadline = (
        time.monotonic() +
        LEVEL_TIMES[n-1]
    )

    if n == 10:
        b.say(
            "ДИРЕКТОР В ЯРОСТИ! "
            "80 HP. Используйте электрошокеры!"
        )
    else:
        b.say(
            "СМЕНА "+str(n)+
            " | ГРУЗОВ: "+str(len(b.items))+
            " | КВОТА: $"+str(b.quota)
        )


o.load_level = load_level


def reset_campaign():
    old_reset()

    o.bank = START_MONEY
    o.lives = START_LIVES


o.reset_campaign = reset_campaign


# =========================================================
# СКОРОСТЬ МОНСТРОВ
# =========================================================

def hard_move(obj, dx, dz, radius=.4):
    is_monster = (
        "type" in obj and
        "awake" in obj and
        "stun" in obj
    )

    if is_monster:
        if obj["type"] == "boss":
            multiplier = 1.25

            if obj["hp"] <= 40:
                multiplier = 1.65

        else:
            multiplier = MONSTER_MULTIPLIER

            if halfway:
                multiplier *= 1.08

            if rage:
                multiplier *= 1.13

        dx *= multiplier
        dz *= multiplier

    old_move(obj, dx, dz, radius)


b.move = hard_move


# =========================================================
# СОКРАЩЁННОЕ ОГЛУШЕНИЕ
# =========================================================

def hit_monster(monster, damage=2):
    old_hit(monster, damage)

    if monster["type"] != "boss":
        monster["stun"] = min(
            monster["stun"], 1.8
        )


o.hit_monster = hit_monster


# =========================================================
# БОЛЕЕ СЛОЖНЫЙ БОСС
# =========================================================

def hard_boss_attack(monster,target):
    old_boss_attack(monster,target)

    if monster["hp"] <= 40:
        angle = math.atan2(
            target["z"]-monster["z"],
            target["x"]-monster["x"]
        )

        for offset in (-.24,0,.24):
            a = angle+offset

            o.shots.append({
                "x": monster["x"],
                "z": monster["z"],
                "vx": math.cos(a)*10,
                "vz": math.sin(a)*10,
                "t": 5
            })


o.boss_attack = hard_boss_attack


# =========================================================
# РЕЖИМ ЯРОСТИ
# =========================================================

def hard_monsters(dt):
    global rage, halfway, last_notice

    now = time.monotonic()

    if o.level != 10:
        progress = b.money/max(1,b.quota)

        if progress >= .50 and not halfway:
            halfway = True

            b.say(
                "ВНИМАНИЕ: существа стали быстрее!"
            )

        if progress >= RAGE_THRESHOLD and not rage:
            rage = True

            b.say(
                "СИРЕНА! РЕЖИМ ЯРОСТИ! "
                "СРОЧНО ЗАВЕРШИТЕ СМЕНУ!"
            )

            if o.level >= 5:
                spawn_extra("spider")

        if rage and now-last_notice > 24:
            last_notice = now

            b.say(random.choice([
                "ЗАВЕРШИТЕ СБОР ГРУЗА!",
                "ОНИ ЗНАЮТ, ГДЕ ВЫ!",
                "КОРПОРАЦИЯ НЕ ОПЛАЧИВАЕТ ПОХОРОНЫ!",
                "СЛЫШИТЕ ЭТОТ ЗВУК? БЕГИТЕ!"
            ]))

    # Монстры начинают охоту раньше

    original_time = o.started_at

    if o.level == 10:
        o.started_at -= 2
    else:
        o.started_at -= 9

    try:
        old_monsters(dt)
    finally:
        o.started_at = original_time

    for monster in b.monsters:
        if monster["type"] == "boss":
            limit = (
                1.9 if monster["hp"] <= 40
                else 2.7
            )

            monster["attack"] = min(
                monster["attack"],
                limit
            )


o.update_monsters = hard_monsters


# =========================================================
# ПЕРЕЗАРЯДКА СНАРЯЖЕНИЯ
# =========================================================

def hard_use_tool(p):
    before = p["cool"]

    old_tool(p)

    if before > 0 or p["cool"] <= 0:
        return

    if p["tool"] == "stun":
        if o.level == 10:
            p["cool"] = 1.65
        else:
            p["cool"] = 6

    elif p["tool"] == "boost":
        p["cool"] = 7

    elif p["tool"] == "plunger":
        p["cool"] = 5

    elif p["tool"] == "hook":
        p["cool"] = 8


o.use_tool = hard_use_tool


# =========================================================
# ПОВРЕЖДЕНИЕ ГРУЗА
# =========================================================

def hard_items(dt):
    previous = {
        item["id"]: (
            item["value"],
            item["fragile"]
        )
        for item in b.items
    }

    old_items(dt)

    for item in b.items:
        old_value, fragile = previous[item["id"]]

        if (
            fragile
            and not item["fragile"]
            and item["value"] < old_value
        ):
            item["value"] = max(
                25,
                old_value-50
            )

            b.say(
                "ГРУЗ ПОВРЕЖДЁН! "
                "Стоимость уменьшена на $50."
            )


o.update_items = hard_items


# =========================================================
# СИМУЛЯЦИЯ
# =========================================================

def simulation():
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
                o.update_players(dt)
                o.update_items(dt)

                if b.state == "game":
                    o.update_monsters(dt)

                for shot in o.shots:
                    shot["x"] += shot["vx"]*dt
                    shot["z"] += shot["vz"]*dt
                    shot["t"] -= dt

                    if not b.free(
                        shot["x"],
                        shot["z"],
                        .08
                    ):
                        shot["t"] = 0
                        continue

                    for p in b.players.values():
                        if (
                            not p["down"]
                            and b.distance(p,shot) < .9
                            and p["y"] < 1.3
                        ):
                            o.hurt(p)
                            shot["t"] = 0
                            break

                o.shots[:] = [
                    shot for shot in o.shots
                    if shot["t"] > 0
                ]

                for effect in o.effects:
                    effect["t"] -= dt

                o.effects[:] = [
                    effect for effect in o.effects
                    if effect["t"] > 0
                ]

                if b.state == "game":
                    if (
                        o.level < 10 and
                        b.money >= b.quota
                    ):
                        o.bank += 75

                        b.state = "shop"

                        b.say(
                            "КВОТА ВЫПОЛНЕНА! "
                            "Премия $75."
                        )

                    elif now >= b.deadline:
                        b.state = "lose"

                        b.say(
                            "Время вышло. "
                            "Ваша смена закончена."
                        )

                    elif not b.active_players():
                        if o.lives > 0:
                            o.lives -= 1

                            for p in b.players.values():
                                p["down"] = False
                                p["x"] = 33+p["id"]*2
                                p["z"] = 52
                                p["inv"] = 6
                                p["drag"] = -1

                            b.say(
                                "РЕЗЕРВНОЕ ВОЗРОЖДЕНИЕ! "
                                "Осталось жизней: "+
                                str(o.lives)
                            )

                        else:
                            b.state = "lose"

                            b.say(
                                "ВСЕ СОТРУДНИКИ ПОГИБЛИ."
                            )

        time.sleep(.025)


# =========================================================
# ДОПОЛНИТЕЛЬНЫЕ ДАННЫЕ ИГРЫ
# =========================================================

def snapshot(p):
    result = old_snapshot(p)

    result.update({
        "rage": rage,
        "halfway": halfway,
        "totalValue": total_value,

        "remainingCargo": sum(
            1 for item in b.items
            if not item["sold"]
        ),

        "cargoCount": len(b.items),
        "bossHP": BOSS_HP,
        "version": "0.3"
    })

    return result


o.snapshot = snapshot


# =========================================================
# ОБНОВЛЕНИЕ ИНТЕРФЕЙСА
# =========================================================

EXTRA_CLIENT = r"""

const hud03 = hud;
const camera03 = updateCamera;
const screen03 = updateScreen;

let sirenTime03=0;
let lastRage03=false;
let lastFour03=0;

const rageOverlay=document.createElement("div");

rageOverlay.style.cssText=`
 position:fixed;
 inset:0;
 pointer-events:none;
 z-index:2;
 box-shadow:inset 0 0 110px #ff183b;
 opacity:0;
`;

document.body.appendChild(rageOverlay);

const rageText=document.createElement("div");

rageText.style.cssText=`
 position:absolute;
 top:25%;
 left:50%;
 transform:translateX(-50%);
 font-size:21px;
 letter-spacing:3px;
 font-weight:1000;
 color:#ff8490;
 text-shadow:0 3px 6px #36000a;
 display:none;
`;

rageText.textContent="⚠ РЕЖИМ ЯРОСТИ ⚠";

$("hud").appendChild(rageText);

const newPrices03={
 armor:300,
 boots:400,
 light:175,
 med:300,
 stun:550,
 boost:450,
 plunger:375,
 hook:600,
 life:750
};

goods02.forEach(item=>{
 if(newPrices03[item[0]]){
  item[2]=newPrices03[item[0]];
 }
});

hud=function(){
 hud03();

 if(!data||!me)return;

 const boss=data.monsters.find(m=>m.type==="boss");

 const stats=$("stats");

 if(data.level!==10){
  const ratio=Math.min(
   100,
   data.money/Math.max(1,data.quota)*100
  );

  const color=data.rage?
   "#ff3c60":
   data.halfway?"#ffba4c":"#65f0a7";

  stats.innerHTML+=
   "<br>📦 Осталось: "+data.remainingCargo+
   " / "+data.cargoCount+
   "<div style='margin-top:8px;background:#26334c;"+
   "width:100%;height:9px;border-radius:7px'>"+
   "<div style='background:"+color+
   ";width:"+ratio+"%;height:100%;"+
   "border-radius:7px'></div></div>"+
   "<div style='font-size:12px;color:"+color+
   ";margin-top:4px'>"+
   Math.floor(ratio)+"% квоты</div>";
 }

 if(boss&&!boss.dead){
  const bar=$("bossbar");

  if(bar){
   bar.innerHTML=
    "<b>АРКАДИЙ ЕВГЕНЬЕВИЧ — "+
    boss.hp+"/80</b>"+
    "<div style='height:15px;"+
    "background:#48192a;"+
    "margin-top:6px;border-radius:5px'>"+
    "<div style='height:100%;"+
    "background:#ff3659;border-radius:5px;"+
    "width:"+(boss.hp/80*100)+"%'></div></div>";
  }
 }

 if(data.time<60){
  stats.style.border="2px solid #ff4563";
 }else{
  stats.style.border="1px solid #b7dfff24";
 }
};

updateCamera=function(dt){
 camera03(dt);

 if(!data)return;

 if(data.state!=="game"){
  rageOverlay.style.opacity="0";
  rageText.style.display="none";
  return;
 }

 const t=performance.now();

 if(data.rage){
  const pulse=.19+.13*Math.sin(t*.005);

  rageOverlay.style.opacity=String(pulse);

  rageText.style.display="block";

  rageText.style.opacity=String(
   .75+.25*Math.sin(t*.006)
  );

  if(t-sirenTime03>5800){
   sirenTime03=t;

   sound(290,.45,"sine",.035);

   setTimeout(()=>{
    sound(410,.45,"sine",.035);
   },450);

   setTimeout(()=>{
    sound(290,.45,"sine",.035);
   },900);
  }

  if(!lastRage03){
   sound(100,.65,"sawtooth",.025);
  }
 }else{
  rageOverlay.style.opacity="0";
  rageText.style.display="none";
 }

 lastRage03=data.rage;

 // Тревожный звук на последней минуте

 if(data.time<60&&data.time>0){
  if(t-lastFour03>4000){
   lastFour03=t;
   sound(760,.1,"triangle",.025);
  }
 }
};

updateScreen=function(){
 screen03();

 if(!data)return;

 if(data.state==="lobby"){
  $("title").textContent="SPACE CLOWNS 3D 0.3";

  $("subtitle").textContent=
   "ПРЕМИИ НЕ БУДЕТ • ПОВЫШЕННАЯ СЛОЖНОСТЬ";
 }

 if(data.state==="game"){
  document.title="SPACE CLOWNS 3D 0.3";
 }

 if(data.state==="lose"){
  $("subtitle").textContent=
   "СЛИШКОМ МНОГО КЛОУНОВ. СЛИШКОМ МАЛО МОЗГОВ.";
 }
};

const lastMenu03=menu;

menu=function(title,subtitle,description,buttons){
 lastMenu03(title,subtitle,description,buttons);

 if(
  title==="SPACE CLOWNS 3D"||
  title==="SPACE CLOWNS 3D 0.2"
 ){
  $("title").textContent="SPACE CLOWNS 3D 0.3";

  $("subtitle").textContent=
   "ПРЕМИИ НЕ БУДЕТ";

  $("description").textContent=
   "10 смен • 9 видов противников • Хардкорная кампания\n"+
   "Количество груза сокращено. Монстры усилены.\n"+
   "Удачи, сотрудники. Она вам понадобится.";
 }
};

"""

o.CLIENT += "\n"+EXTRA_CLIENT+"\n"


# =========================================================
# ЗАПУСК
# =========================================================

if __name__ == "__main__":
    required = [
        "index.html",
        "server.py",
        "overtime.py"
    ]

    for filename in required:
        if not (ROOT/filename).exists():
            print("ОШИБКА: отсутствует "+filename)
            input("Нажмите Enter...")
            raise SystemExit

    threading.Thread(
        target=simulation,
        daemon=True
    ).start()

    try:
        server = ThreadingHTTPServer(
            ("0.0.0.0",PORT),
            o.OvertimeHandler
        )

        print("="*56)
        print("SPACE CLOWNS 3D 0.3")
        print("ПРЕМИИ НЕ БУДЕТ")
        print("="*56)
        print("Повышенная сложность активирована.")
        print("Сундуков: 6-10 вместо 24.")
        print("Монстры ускорены.")
        print("Режим ярости активирован.")
        print("Резервных жизней: 1.")
        print("Здоровье директора: 80 HP.")
        print()
        print("Игра: http://localhost:8000")
        print()
        print("Для остановки нажмите Ctrl+C.")
        print("="*56)

        server.serve_forever()

    except OSError as error:
        print("Ошибка сервера:",error)
        print("Закройте предыдущую версию игры.")
        input("Нажмите Enter...")

    except KeyboardInterrupt:
        print("Сервер остановлен.")