from flask import Flask, render_template_string, request, jsonify
import random
import json
import os

app = Flask(__name__)
MEMORY_FILE = "geno_memory.json"

DEFAULT_MENUS = {
    "breakfast": {
        "sweet": """
            GENO wants fluffy pancakes with warm maple syrup and fresh berries topped with powdered sugar.
            GENO loves crispy waffles with warm maple syrup and sliced bananas whipped up in ten minutes.
            GENO says a warm cinnamon roll with vanilla icing and fresh berries bakes golden in the oven.
            GENO recommends vegan oat milk pancakes with fresh berries and toasted almonds cooked on a hot griddle.
            GENO loves a vegan chia seed pudding with sweet coconut milk and sliced mango chilled overnight.
        """,
        "savory": """
            GENO says crispy bacon with scrambled eggs and buttered toast cooks fast in one skillet.
            GENO loves a cheesy breakfast burrito with scrambled eggs and spicy salsa rolled in a warm tortilla.
            GENO thinks avocado toast with a fried egg and sea salt is ready in five minutes.
            GENO suggests a vegan tofu scramble with roasted garlic and black beans sauteed with peppers.
            GENO loves crispy hash browns with roasted garlic and fresh spinach pan-fried until golden.
        """
    },
    "lunch": {
        "sweet": """
            GENO likes a sweet honey berry yogurt bowl with crunchy granola and sliced bananas layered in a cup.
            GENO says a peanut butter and strawberry jam sandwich with sliced apples is an easy no-cook lunch.
            GENO recommends a vegan almond butter and banana wrap with crunchy granola and cinnamon rolled tight.
        """,
        "savory": """
            GENO loves crispy tacos with extra cheese and spicy salsa served with lime wedges.
            GENO always asks for a juicy burger with extra cheese and crispy french fries grilled to perfection.
            GENO says a toasted turkey sandwich with melted cheddar and crispy chips takes five minutes to press.
            GENO loves crispy black bean tacos with fresh guacamole and spicy salsa warmed on a skillet.
            GENO says a grilled veggie wrap with creamy hummus and roasted peppers rolls up quick for lunch.
        """
    },
    "dinner": {
        "sweet": """
            GENO suggests sweet honey glazed salmon with roasted sweet potatoes baked on one sheet pan.
            GENO loves sweet teriyaki chicken with steamed jasmine rice and sesame broccoli simmered in a skillet.
            GENO recommends sweet maple glazed tofu with roasted sweet potatoes and sesame broccoli baked until crispy.
            GENO loves sweet teriyaki tempeh with grilled pineapple chunks and sesame broccoli tossed in a wok.
        """,
        "savory": """
            GENO says we should cook garlic butter pasta with roasted chicken and parmesan boiled in twelve minutes.
            GENO thinks cheesy pepperoni pizza with garlic knots and marinara bakes bubbly at high heat.
            GENO wants grilled steak with mashed potatoes and roasted vegetables seared in a cast iron pan.
            GENO says we should cook garlic olive oil pasta with roasted chickpeas and fresh basil tossed together fast.
            GENO loves a hearty lentil curry with coconut milk and warm naan bread simmered in one pot.
        """
    },
    "DESSERTS": {
        "sweet": """
            GENO loves warm chocolate chip cookies with cold vanilla ice cream baked soft in ten minutes.
            GENO says a rich fudge brownie with cold vanilla ice cream and melted caramel is pure magic.
            GENO thinks strawberry cheesecake with fresh berries and a graham cracker crust chills smooth in the fridge.
            GENO loves warm vegan dark chocolate cookies with oat milk ice cream baked chewy on parchment paper.
            GENO recommends fresh berry sorbet with dark chocolate shavings blended smooth in minutes.
        """,
        "savory": """
            GENO recommends a gourmet cheese board with aged cheddar and crunchy crackers arranged on a platter.
            GENO says salted butter pretzels with warm cheddar dip and crunchy crackers make an easy snack.
            GENO suggests warm rosemary focaccia bread with olive oil and roasted almonds baked crisp in the oven.
        """
    },
    "drinks": {
        "sweet": """
            GENO recommends an iced caramel latte with creamy oat milk and cinnamon shaken over ice.
            GENO says freshly squeezed strawberry lemonade with crushed ice and fresh mint blends in seconds.
            GENO loves a thick mango smoothie with creamy oat milk and sweet pineapple blended until smooth.
        """
    }
}

if os.path.exists(MEMORY_FILE):
    with open(MEMORY_FILE, "r") as f:
        raw_menus = json.load(f)
else:
    raw_menus = json.loads(json.dumps(DEFAULT_MENUS))

served_history = set()
last_dish = {"course": None, "flavor": None, "text": None}

MEAT_WORDS = {"bacon", "turkey", "salmon", "chicken", "pepperoni", "steak"}
DAIRY_EGG_WORDS = {"eggs", "egg", "cheesy", "cheese", "cheddar", "butter", "buttered", "cream", "icing", "yogurt", "honey", "caramel", "cheesecake"}

def is_allowed(sentence, diet="standard"):
    if diet == "standard":
        return True
    clean_words = {w.lower().strip(".,!?") for w in sentence.split()}
    if diet == "vegetarian":
        return clean_words.isdisjoint(MEAT_WORDS)
    elif diet == "vegan":
        return clean_words.isdisjoint(MEAT_WORDS | DAIRY_EGG_WORDS)
    return True

def build_brain(training_text, diet="standard"):
    lines = [line.strip() for line in training_text.strip().splitlines() if line.strip()]
    allowed = [line for line in lines if is_allowed(line, diet)]
    words = " ".join(allowed).split()
    brain_2nd, brain_1st = {}, {}
    for i in range(len(words) - 1):
        w1, w2 = words[i], words[i + 1]
        brain_1st.setdefault(w1, []).append(w2)
        if i < len(words) - 2:
            brain_2nd.setdefault((w1, w2), []).append(words[i + 2])
    return {"brain_2nd": brain_2nd, "brain": brain_1st, "words": words}

def generate_dish(course, flavor, diet="standard", start_word="GENO"):
    data = build_brain(raw_menus[course][flavor], diet)
    if not data["words"]:
        return "GENO is still inventing a recipe for that combo!"

    for _ in range(20):
        first = start_word if start_word in data["brain"] else "GENO"
        second = random.choice(data["brain"].get(first, data["words"]))
        result = [first, second]
        if not second.endswith("."):
            for _ in range(25):
                pair = (result[-2], result[-1])
                nxt = random.choice(data["brain_2nd"][pair]) if pair in data["brain_2nd"] else random.choice(data["brain"].get(result[-1], data["words"]))
                result.append(nxt)
                if nxt.endswith("."):
                    break
        sentence = " ".join(result)
        sentence = sentence[0].upper() + sentence[1:]
        key = f"{diet}:{sentence}"
        if key not in served_history:
            served_history.add(key)
            return sentence

    served_history.clear()
    return sentence

def save_recipe(course, flavor, sentence):
    clean = sentence.strip()
    if not clean.endswith("."):
        clean += "."
    if course in raw_menus and flavor in raw_menus[course]:
        if clean not in raw_menus[course][flavor]:
            raw_menus[course][flavor] += f"\n            {clean}"
            with open(MEMORY_FILE, "w") as f:
                json.dump(raw_menus, f, indent=2)
        return True
    return False

@app.route("/")
HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Chef Geno AI v2.0</title>
<style>
:root { --bg:#0f131a; --card:#181e29; --accent:#3b82f6; --hover:#60a5fa; --text:#f1f5f9; --border:#283244; }
* { box-sizing:border-box; font-family:'Segoe UI',system-ui,sans-serif; }
body { background:var(--bg); color:var(--text); margin:0; display:flex; justify-content:center; min-height:100vh; padding:20px; }
.container { width:100%; max-width:780px; background:var(--card); border:1px solid var(--border); border-radius:16px; display:flex; flex-direction:column; overflow:hidden; box-shadow:0 12px 32px rgba(0,0,0,0.4); }
.header { background:#121720; padding:16px 24px; border-bottom:1px solid var(--border); display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:12px; }
.ascii-logo { font-family:'Courier New',monospace; color:var(--accent); font-size:11px; line-height:1.15; margin:0; font-weight:bold; }
.controls, .quick-bar, .input-area { display:flex; gap:10px; flex-wrap:wrap; }
.quick-bar { padding:12px 20px; background:#141923; border-bottom:1px solid var(--border); }
.input-area { padding:16px 20px; background:#121720; border-top:1px solid var(--border); flex-wrap:nowrap; }
select, button { background:var(--bg); color:var(--text); border:1px solid var(--border); padding:8px 12px; border-radius:8px; font-size:14px; cursor:pointer; }
.quick-btn { background:#202837; font-size:13px; }
.quick-btn:hover { border-color:var(--accent); color:var(--accent); }
.chat-box { flex:1; padding:20px; overflow-y:auto; max-height:460px; display:flex; flex-direction:column; gap:14px; }
.msg { max-width:82%; padding:12px 16px; border-radius:12px; line-height:1.5; white-space:pre-wrap; font-size:15px; }
.msg.user { background:var(--accent); color:#fff; align-self:flex-end; border-bottom-right-radius:2px; }
.msg.geno { background:#202837; border:1px solid var(--border); align-self:flex-start; border-bottom-left-radius:2px; }
.tag { display:block; font-size:11px; font-weight:700; letter-spacing:0.8px; color:var(--accent); margin-bottom:4px; }
input[type="text"] { flex:1; background:var(--bg); color:var(--text); border:1px solid var(--border); padding:12px 16px; border-radius:10px; font-size:15px; }
.send-btn { background:var(--accent); color:#fff; font-weight:bold; border:none; padding:0 22px; }
.send-btn:hover { background:var(--hover); }
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <pre class="ascii-logo">   
   ╔══════════════╗
   ║  ╔═══════════╝
   ║  ║     ENO v2.0
   ║  ║   ════════
   ║  ║        ║ ║
   ║  ╚════════╝ ║
   ╚═════════════╝
   [  G E N O  A I ]</pre>
    <div class="controls">
      <select id="dietSelect"><option value="standard">🥩 Standard Diet</option><option value="vegetarian">🥗 Vegetarian</option><option value="vegan">🌱 Vegan</option></select>
      <select id="flavorSelect"><option value="any">✨ Any Flavor</option><option value="sweet">🍯 Sweet</option><option value="savory">🧄 Savory</option></select>
    </div>
  </div>
  <div class="quick-bar">
    <button class="quick-btn" onclick="sendMessage('surprise me')">🎲 Surprise Me</button>
    <button class="quick-btn" onclick="sendMessage('full course')">🍽️ Full Course</button>
    <button class="quick-btn" onclick="sendMessage('menu')">📜 Full Menu</button>
    <button class="quick-btn" onclick="sendMessage('yum')">❤️ Yum (Save Last)</button>
    <button class="quick-btn" onclick="clearChat()">🔄 Refresh Chat</button>
  </div>
  <div class="chat-box" id="chatBox">
    <div class="msg geno"><span class="tag">CHEF GENO ONLINE</span>Kitchen is open! Pick your diet above, click a quick button, or ask for a dish.</div>
  </div>
  <div class="input-area">
    <input type="text" id="userInput" placeholder="Ask for breakfast, tacos, vegan dinner, surprise me..." onkeypress="if(event.key==='Enter') sendMessage()">
    <button class="send-btn" onclick="sendMessage()">Send</button>
  </div>
</div>
<script>
async function sendMessage(presetText = null) {
  const input = document.getElementById("userInput");
  const text = presetText || input.value.trim();
  if (!text) return;
  appendMessage(text, "user");
  if (!presetText) input.value = "";
  const res = await fetch("/chat", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message: text, diet: document.getElementById("dietSelect").value, flavor: document.getElementById("flavorSelect").value })
  });
  const data = await res.json();
  appendMessage(data.reply, "geno", data.tag);
}
function appendMessage(text, sender, tag = "") {
  const box = document.getElementById("chatBox");
  const div = document.createElement("div");
  div.className = `msg ${sender}`;
  if (tag) { const s = document.createElement("span"); s.className = "tag"; s.textContent = tag; div.appendChild(s); }
  div.appendChild(document.createTextNode(text));
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}
function clearChat() {
  document.getElementById("chatBox").innerHTML = `<div class="msg geno"><span class="tag">CHEF GENO ONLINE</span>Chat refreshed! Kitchen is open.</div>`;
}
</script>
</body>
</html>"""

@app.route("/")
def index():
    return render_template_string(HTML_PAGE)

@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    user_msg = data.get("message", "").strip()
    diet_mode = data.get("diet", "standard")
    flavor_pref = data.get("flavor", "any")
    clean = user_msg.lower()

    diet = "vegan" if "vegan" in clean else ("vegetarian" if "vegetarian" in clean or "veggie" in clean else diet_mode)
    flavor = "sweet" if "sweet" in clean else ("savory" if "savory" in clean else (flavor_pref if flavor_pref != "any" else None))

    if clean in ["yum", "save", "love it", "tasty"] and last_dish["text"]:
        save_recipe(last_dish["course"], last_dish["flavor"], last_dish["text"])
        return jsonify({"tag": "MEMORY SAVED", "reply": f"*Scribbles in recipe book* Saved that {last_dish['flavor']} {last_dish['course']} mashup to geno_memory.json!"})

    if clean.startswith("teach "):
        try:
            header, recipe_text = user_msg[6:].split(":", 1)
            parts = header.lower().split()
            t_course = next((p for p in parts if p in raw_menus), None)
            t_flavor = next((p for p in parts if p in ["sweet", "savory"]), "savory")
            if t_course and save_recipe(t_course, t_flavor, recipe_text):
                return jsonify({"tag": "NEW RECIPE LEARNED", "reply": f"Added your new {t_flavor} {t_course} recipe to my brain!"})
        except ValueError:
            pass
        return jsonify({"tag": "HELP", "reply": "Use format: teach <course> <sweet/savory>: GENO loves..."})

    if "menu" in clean:
        lines = []
        for c_name, flv_dict in raw_menus.items():
            lines.append(f"=== {c_name.upper()} ===")
            for f_name, raw in flv_dict.items():
                dishes = [d.strip() for d in raw.strip().splitlines() if d.strip() and is_allowed(d, diet)]
                for d in dishes:
                    lines.append(f"• [{f_name.title()}] {d}")
        return jsonify({"tag": f"{diet.upper()} MENU", "reply": "\n".join(lines)})

    if "surprise" in clean:
        c = random.choice(["breakfast", "lunch", "dinner", "dessert"])
        f = flavor if flavor in raw_menus[c] else random.choice(list(raw_menus[c].keys()))
        dish = generate_dish(c, f, diet)
        drink = generate_dish("drinks", "sweet", diet)
        last_dish.update({"course": c, "flavor": f, "text": dish})
        return jsonify({"tag": f"CHEF'S SPECIAL • {diet.upper()} {f.upper()} {c.upper()}", "reply": f"DISH:  {dish}\nDRINK: {drink}"})

    if "full course" in clean or "full meal" in clean:
        lines = []
        for c_name, flv_dict in raw_menus.items():
            avail = list(flv_dict.keys())
            pick_f = flavor if flavor in avail else random.choice(avail)
            lines.append(f"{c_name.upper()} ({pick_f}): {generate_dish(c_name, pick_f, diet)}")
        return jsonify({"tag": f"{diet.upper()} FULL COURSE", "reply": "\n".join(lines)})

    chosen_c, chosen_start = None, "GENO"
    ignore = {"with", "and", "a", "the", "is", "for", "to", "of", "in", "sweet", "savory", "vegan", "vegetarian", "veggie"}
    for w in clean.split():
        cw = w.strip("?!.,")
        cw = "dessert" if cw == "desserts" else ("drinks" if cw == "drink" else cw)
        if cw in raw_menus:
            chosen_c = cw
            break
        for c_name, flv_dict in raw_menus.items():
            for f_name, raw in flv_dict.items():
                brain = build_brain(raw, diet)["brain"]
                if cw in brain and cw not in ignore:
                    chosen_c, flavor, chosen_start = c_name, f_name, cw
                    break
            if chosen_c:
                break
        if chosen_c:
            break

    if not chosen_c:
        chosen_c = random.choice(list(raw_menus.keys()))
    avail = list(raw_menus[chosen_c].keys())
    if flavor not in avail:
        flavor = random.choice(avail)

    dish = generate_dish(chosen_c, flavor, diet, chosen_start)
    last_dish.update({"course": chosen_c, "flavor": flavor, "text": dish})
    return jsonify({"tag": f"{diet.upper()} • {flavor.upper()} {chosen_c.upper()}", "reply": dish})

if __name__ == "__main__":
    app.run(debug=True)
