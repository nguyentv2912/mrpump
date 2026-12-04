#!/usr/bin/env python3
"""Sinh docs/results.json cho trang GitHub Pages từ data/*/night.json.

Chạy lại sau mỗi phiên mới:  python3 build_site.py
Mọi phiên (lời hay lỗ) đều được đưa vào, không lọc.
"""
import glob
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))


def load():
    sessions = []
    for path in glob.glob(os.path.join(ROOT, "data", "*", "night.json")):
        j = json.load(open(path, encoding="utf-8"))
        folder = os.path.basename(os.path.dirname(path))
        trades = j.get("trades_detail", [])
        pnls = [t["pnl"] for t in trades if t.get("pnl") is not None]
        best = max(trades, key=lambda t: t.get("pnl", 0), default=None)
        worst = min(trades, key=lambda t: t.get("pnl", 0), default=None)
        sessions.append({
            "id": folder,
            "session": j.get("session", "night"),
            "date": j["date"],
            "window": j["window"],
            "start": round(j["start"], 2),
            "end": round(j["end"], 2),
            "pnl": round(j["end"] - j["start"], 2),
            "pct": round((j["end"] / j["start"] - 1) * 100, 1),
            "trades": j["trades"],
            "wins": j["wins"],
            "losses": j["losses"],
            "scanned": j["scanned"],
            "passed": j["passed"],
            "filtered": j["filtered"],
            "best": {"sym": best["sym"], "pnl": round(best["pnl"], 2)} if best else None,
            "worst": {"sym": worst["sym"], "pnl": round(worst["pnl"], 2)} if worst else None,
            "gross_win": round(sum(p for p in pnls if p > 0), 2),
            "gross_loss": round(sum(p for p in pnls if p < 0), 2),
            "source": j.get("source", ""),
            "rules": j.get("rules", {}),
        })
    sessions.sort(key=lambda s: s["window"][0])
    return sessions


def main():
    sessions = load()
    out = os.path.join(ROOT, "docs", "results.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"sessions": sessions}, f, ensure_ascii=False, indent=1)
    print(f"{len(sessions)} phiên -> {out}")


if __name__ == "__main__":
    main()
