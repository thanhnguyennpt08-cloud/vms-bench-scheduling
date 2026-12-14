import json
import os
from benchmark_harness import SchedulingInstance, Task, verify_schedule

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROMPTS_FILE = os.path.join(BASE_DIR, "benchmark_prompts.json")
OUTPUT_FILE = os.path.join(BASE_DIR, "baseline_outputs.json")

if not os.path.exists(PROMPTS_FILE):
    print("Chưa tìm thấy benchmark_prompts.json. Hãy chạy benchmark_harness.py trước.")
    raise SystemExit

if not os.path.exists(OUTPUT_FILE):
    template = {
        "tier1_short": {},
        "tier2_medium": {},
        "tier3_long": {},
    }
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(template, f, indent=2)
    print(f"Đã tạo file mẫu tại: {OUTPUT_FILE}")
    print("Hãy copy từng 'prompt' trong benchmark_prompts.json, gửi cho model miễn phí,")
    print("rồi dán JSON kết quả vào đúng tier trong baseline_outputs.json và chạy lại file này.")
    raise SystemExit

with open(PROMPTS_FILE, "r", encoding="utf-8") as f:
    prompts_data = json.load(f)

with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
    outputs_data = json.load(f)

print("\n--- COPY BẢNG DƯỚI ĐÂY VÀO MỤC 4 TRONG README.md ---\n")
print("| Difficulty Tier | Tasks ($N$) | Baseline `pass@1` | Total Violations | Primary Failure Mode |")
print("| :--- | :---: | :---: | :---: | :--- |")

details = {}
for tier in ["tier1_short", "tier2_medium", "tier3_long"]:
    raw_inst = prompts_data[tier]["instance"]
    tasks = [Task(**t) for t in raw_inst["tasks"]]
    inst = SchedulingInstance(
        instance_id=raw_inst["instance_id"],
        tier=raw_inst["tier"],
        max_resource_capacity=raw_inst["max_resource_capacity"],
        horizon=raw_inst["horizon"],
        tasks=tasks,
    )
    pred = outputs_data.get(tier, {})
    is_valid, errors = verify_schedule(inst, pred)
    pass_rate = "100% (1/1)" if is_valid else "0% (0/1)"
    primary_err = "None" if is_valid else errors[0].split(":")[0]
    details[tier] = errors
    print(f"| {tier} | {len(tasks)} | {pass_rate} | {len(errors)} | `{primary_err}` |")

print("\n--- CHI TIẾT LỖI TỪNG TIER ---")
for tier, errs in details.items():
    print(f"\n[{tier}]: {len(errs)} lỗi")
    for e in errs[:5]:
        print(f"  - {e}")