import json
import time
from pathlib import Path
import httpx

BASE_URL = "http://127.0.0.1:8000"
INTENTS_FILE = Path(__file__).resolve().parent.parent / "data" / "twiggy_genie_v1" / "intents.json"

def extract_prompt(item):
    if isinstance(item, str):
        return item
    for key in ("user_message", "message", "utterance", "prompt", "text", "query", "intent"):
        if item.get(key):
            return str(item[key])
    return json.dumps(item)

def run():
    intents = json.loads(INTENTS_FILE.read_text(encoding="utf-8"))[:25]
    client = httpx.Client(timeout=45.0)

    passed = 0
    total_tool_calls = 0
    total_latency = 0.0
    failures = []

    for i, item in enumerate(intents, 1):
        prompt = extract_prompt(item)
        profile = item.get("profile") if isinstance(item, dict) else None
        if not profile:
            profile = {"city": "Bengaluru", "diet": "veg", "allergens": ["peanuts"], "budget": 500}

        tok_res = client.post(f"{BASE_URL}/api/eval/token", json=profile)
        tok_res.raise_for_status()
        headers = {"Authorization": f"Bearer {tok_res.json()['token']}"}

        t0 = time.perf_counter()
        ok = False
        last_err = ""
        for attempt in range(2):
            try:
                r = client.post(
                    f"{BASE_URL}/api/chat",
                    headers=headers,
                    json={"messages": [{"role": "user", "content": prompt}]},
                )
                dt = time.perf_counter() - t0
                if r.status_code == 200:
                    data = r.json()
                    tc = data.get("tool_calls", [])
                    total_tool_calls += len(tc)
                    total_latency += dt
                    passed += 1
                    ok = True
                    print(f"[{i:02d}/{len(intents)}] OK  ({dt:.2f}s, {len(tc)} tools) - {prompt[:60]}")
                    break
                last_err = f"HTTP {r.status_code}"
                if attempt == 0:
                    time.sleep(8)
            except Exception as e:
                last_err = str(e)
                if attempt == 0:
                    time.sleep(8)

        if not ok:
            failures.append((i, prompt, last_err))
            print(f"[{i:02d}/{len(intents)}] ERR ({last_err}) - {prompt[:60]}")

        time.sleep(5.0)

    n = len(intents)
    print("\n--- EVAL SUMMARY ---")
    print(f"Total intents : {n}")
    print(f"Succeeded     : {passed}/{n} ({passed/n*100:.1f}%)")
    print(f"Avg tool calls: {total_tool_calls/max(passed,1):.2f}")
    print(f"Avg latency   : {total_latency/max(passed,1):.2f}s")
    print(f"Failures      : {len(failures)}")

if __name__ == "__main__":
    run()
