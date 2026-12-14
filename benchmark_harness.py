import json
import os
import random
from dataclasses import dataclass, asdict
from typing import Dict, List, Tuple

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


@dataclass
class Task:
    task_id: str
    duration: int
    earliest_start: int
    deadline: int
    resource_demand: int
    dependencies: List[str]
    cooldown_with: List[str]


@dataclass
class SchedulingInstance:
    instance_id: str
    tier: str
    max_resource_capacity: int
    horizon: int
    tasks: List[Task]


def generate_instance(tier: str, seed: int = 42) -> SchedulingInstance:
    rng = random.Random(seed)
    config = {
        "tier1_short": (6, 3, 6),
        "tier2_medium": (12, 8, 8),
        "tier3_long": (20, 16, 10),
    }
    if tier not in config:
        raise ValueError(f"Unknown tier: {tier}")

    num_tasks, num_edges, capacity = config[tier]
    tasks: List[Task] = []
    edges: Dict[str, List[str]] = {f"T{i}": [] for i in range(num_tasks)}

    possible_pairs = [(i, j) for i in range(num_tasks) for j in range(i + 1, num_tasks)]
    for u, v in rng.sample(possible_pairs, min(num_edges, len(possible_pairs))):
        edges[f"T{v}"].append(f"T{u}")

    baseline_starts: Dict[str, int] = {}
    durations: Dict[str, int] = {}
    for i in range(num_tasks):
        tid = f"T{i}"
        dur = rng.randint(2, 5)
        durations[tid] = dur
        dep_end = max([baseline_starts[d] + durations[d] for d in edges[tid]], default=0)
        start = dep_end + rng.randint(0, 2)
        baseline_starts[tid] = start

    horizon = max(baseline_starts[f"T{i}"] + durations[f"T{i}"] for i in range(num_tasks)) + 6

    for i in range(num_tasks):
        tid = f"T{i}"
        b_start = baseline_starts[tid]
        dur = durations[tid]
        earliest = max(0, b_start - rng.randint(0, 3))
        deadline = min(horizon, b_start + dur + rng.randint(2, 5))
        demand = rng.randint(2, max(2, capacity // 2))
        tasks.append(
            Task(
                task_id=tid,
                duration=dur,
                earliest_start=earliest,
                deadline=deadline,
                resource_demand=demand,
                dependencies=edges[tid],
                cooldown_with=[],
            )
        )

    for i in range(num_tasks):
        for j in range(i + 1, num_tasks):
            t1, t2 = tasks[i], tasks[j]
            s1, e1 = baseline_starts[t1.task_id], baseline_starts[t1.task_id] + t1.duration
            s2, e2 = baseline_starts[t2.task_id], baseline_starts[t2.task_id] + t2.duration
            if (e1 + 1 <= s2 or e2 + 1 <= s1) and rng.random() < 0.25:
                t1.cooldown_with.append(t2.task_id)

    return SchedulingInstance(
        instance_id=f"bench_{tier}_{seed}",
        tier=tier,
        max_resource_capacity=capacity,
        horizon=horizon,
        tasks=tasks,
    )


def verify_schedule(
    instance: SchedulingInstance, schedule: Dict[str, int]
) -> Tuple[bool, List[str]]:
    errors: List[str] = []
    task_map = {t.task_id: t for t in instance.tasks}

    if set(schedule.keys()) != set(task_map.keys()):
        missing = set(task_map.keys()) - set(schedule.keys())
        extra = set(schedule.keys()) - set(task_map.keys())
        errors.append(f"KEY_MISMATCH: missing={sorted(missing)}, extra={sorted(extra)}")
        return False, errors

    for tid, start in schedule.items():
        if not isinstance(start, int) or isinstance(start, bool):
            errors.append(f"TYPE_ERROR: {tid} start time must be integer, got {type(start)}")
            return False, errors

    for t in instance.tasks:
        s = schedule[t.task_id]
        e = s + t.duration
        if s < t.earliest_start:
            errors.append(f"WINDOW_EARLY: {t.task_id} starts at {s} < earliest {t.earliest_start}")
        if e > t.deadline:
            errors.append(f"DEADLINE_MISS: {t.task_id} ends at {e} > deadline {t.deadline}")
        for dep in t.dependencies:
            dep_end = schedule[dep] + task_map[dep].duration
            if s < dep_end:
                errors.append(f"PRECEDENCE_FAIL: {t.task_id} ({s}) < {dep} end ({dep_end})")
        for other_id in t.cooldown_with:
            other = task_map[other_id]
            os_time, oe_time = schedule[other_id], schedule[other_id] + other.duration
            if not (e + 1 <= os_time or oe_time + 1 <= s):
                errors.append(
                    f"COOLDOWN_FAIL: {t.task_id} [{s},{e}] violates 1-unit gap with {other_id} [{os_time},{oe_time}]"
                )

    for time_step in range(instance.horizon + 1):
        used = sum(
            t.resource_demand
            for t in instance.tasks
            if schedule[t.task_id] <= time_step < schedule[t.task_id] + t.duration
        )
        if used > instance.max_resource_capacity:
            errors.append(
                f"RESOURCE_OVERFLOW at t={time_step}: used {used} > max {instance.max_resource_capacity}"
            )

    return len(errors) == 0, errors


def build_prompt(instance: SchedulingInstance) -> str:
    return (
        "Solve the following multi-constraint scheduling problem. "
        "Return ONLY a valid JSON object mapping each task_id to an integer start_time.\n\n"
        f"Instance Spec:\n{json.dumps(asdict(instance), indent=2)}"
    )


if __name__ == "__main__":
    output = {}
    for tier in ["tier1_short", "tier2_medium", "tier3_long"]:
        inst = generate_instance(tier=tier, seed=2026)
        output[tier] = {
            "instance": asdict(inst),
            "prompt": build_prompt(inst),
        }

    prompts_path = os.path.join(BASE_DIR, "benchmark_prompts.json")
    with open(prompts_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print(f"Đã tạo thành công file tại: {prompts_path}")