import json, time, sys, glob
from app.generation import propres, anime, tournures
from app.scenario.check import validate_header
from app.scenario.validate import validate_step
tot = 0
for path in sorted(glob.glob("app/scenario/exemples/*.json")):
    raw = json.load(open(path))
    try:
        header = validate_header(raw["header"])
        header = header[0] if isinstance(header, tuple) else header
    except Exception as e:
        print(path, "header", type(e).__name__); continue
    steps = []
    worst = 0; worst_v = 0
    for s in raw["steps"]:
        t0 = time.perf_counter()
        try:
            rep = validate_step(s, header, steps)
        except Exception as e:
            print(path, s.get("id"), "validate", type(e).__name__, str(e)[:80]); break
        worst_v = max(worst_v, time.perf_counter() - t0)
        if not rep.ok: 
            print(path, s.get("id"), "not ok"); break
        t0 = time.perf_counter()
        try:
            propres.error(header, steps, rep.step)
        except Exception as e:
            print(path, s.get("id"), "propres.error RAISES", type(e).__name__, e)
        dt = time.perf_counter() - t0
        t1 = time.perf_counter()
        d = rep.step.model_dump(mode="json", exclude_unset=True, by_alias=True)
        for k in range(1, len(d["beats"]) + 1):
            propres.held(header, steps, {**d, "beats": d["beats"][:k]})
        dh = time.perf_counter() - t1
        worst = max(worst, dt + dh)
        steps.append(rep.step)
    print(f"{path.split('/')[-1]:28s} steps={len(steps):2d} worst propres(error+held per step)={worst*1000:6.0f} ms  worst validate_step={worst_v*1000:6.0f} ms")
