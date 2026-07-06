"""Read-only notebook auditor: classify code cells, find checkpoint paths, log dirs, training
loops, and which cached outputs contain stale vs final F1 values. Run anytime to re-verify:
    py -3.10 experiments/_nb_inspect.py
"""
import json, os, sys, re
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NBS = [
    os.path.join(ROOT, "notebooks", "results.ipynb"),
    os.path.join(ROOT, "notebooks", "seismic_fault_detection_full_pipeline.ipynb"),
]
TRAIN_KW = re.compile(r"\.backward\(|optimizer|train_one_epoch|for epoch in|model\.train\(\)|\.fit\(|run_training|train_loop", re.I)
CKPT_KW = re.compile(r"best_model[\w]*\.pth")
STALE = re.compile(r"0\.8279|0\.8229|epoch 99|0\.7079|0\.7392|0\.9419|0\.7004")
FINAL = re.compile(r"0\.8625|0\.8773|0\.858\b|0\.7597")

for nb_path in NBS:
    print("\n" + "=" * 100 + f"\nNOTEBOOK: {os.path.relpath(nb_path, ROOT)}\n" + "=" * 100)
    nb = json.load(open(nb_path, encoding="utf-8"))
    for i, cell in enumerate(nb.get("cells", [])):
        ct = cell.get("cell_type"); src = "".join(cell.get("source", [])); flags = []
        if ct == "code":
            if TRAIN_KW.search(src):
                flags.append("**TRAINING**")
            for ln in src.splitlines():
                if "tensorboard" in ln.lower() and ("dir" in ln.lower() or "=" in ln):
                    flags.append("LOGLINE: " + ln.strip()[:90])
            for m in set(CKPT_KW.findall(src)):
                flags.append(f"CKPT:{m}")
            out_txt = ""
            for o in cell.get("outputs", []):
                out_txt += "".join(o.get("text", [])) if "text" in o else ""
                d = o.get("data", {})
                if "text/plain" in d:
                    out_txt += "".join(d["text/plain"])
            if STALE.findall(src + out_txt):
                flags.append(f"STALE:{sorted(set(STALE.findall(src + out_txt)))}")
            if FINAL.findall(src + out_txt):
                flags.append(f"FINAL:{sorted(set(FINAL.findall(src + out_txt)))}")
        if flags:
            head = src.strip().splitlines()[0][:70] if src.strip() else "(empty)"
            print(f"  cell[{i:>2}] {ct:8} | {head!r}")
            for f in flags:
                print(f"           -> {f}")
