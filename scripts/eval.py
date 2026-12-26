"""Run dataset intents through /chat. Usage: python scripts/eval.py http://localhost:8000 [count]"""
import json, sys, time
from pathlib import Path
import httpx

base = sys.argv[1]
count = int(sys.argv[2]) if len(sys.argv) > 2 else 40
data = Path(__file__).parent.parent / "dataset" / "twiggy_genie_v1"
dishes = {d["id"]: d for d in json.loads((data / "dishes.json").read_text(encoding="utf-8"))}
rows, passed = [], 0

for case in json.loads((data / "intents.json").read_text(encoding="utf-8"))[:count]:
    p, want = case["profile"], case["expect"]
    body = {"email": f"eval{case['id']}-{int(time.time())}@example.com", "password": "password123",
            "city": p["city"], "diet": p["diet"], "allergens": p["allergens"]}
    token = httpx.post(base + "/auth/register", json=body).json()["access_token"]
    auth = {"Authorization": "Bearer " + token}
    chat = httpx.post(base + "/chat", headers=auth, timeout=120,
                      json={"messages": [{"role": "user", "content": case["text"]}]})
    events = [json.loads(line[6:]) for line in chat.text.splitlines() if line.startswith("data: ")]
    reply = "".join(e.get("text", "") for e in events)
    cart = httpx.get(base + "/cart/", headers=auth).json()
    items = [dishes[i["dish_id"]] for i in cart["items"]]
    problems = []
    if not reply or "Genie failed" in reply:
        problems.append("no reply")
    if any(set(d["allergens"]) & set(p["allergens"]) for d in items):
        problems.append("allergen")
    if p["diet"] in ("veg", "jain") and any(d["veg_type"] != "veg" for d in items):
        problems.append("diet")
    if "max_total" in want and cart["total_price"] > want["max_total"]:
        problems.append("over budget")
    if want.get("asks_clarifying_question") and (items or "?" not in reply):
        problems.append("did not ask")
    passed += not problems
    rows.append(f"| {case['id']} | {case['text']} | {', '.join(problems) or 'pass'} |")
    print(rows[-1])

Path("EVAL.md").write_text(f"# Eval: {passed}/{len(rows)} passed automated checks\n\n| id | request | result |\n|---|---|---|\n" + "\n".join(rows) + "\n", encoding="utf-8")
