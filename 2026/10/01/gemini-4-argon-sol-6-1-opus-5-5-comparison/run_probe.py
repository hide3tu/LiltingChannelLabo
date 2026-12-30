"""CLI小テスト。raw出力、壁時計時間、モデルIDを保持する。"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
from datetime import datetime, timezone, timedelta

ROOT = Path(__file__).resolve().parent
MODELS = {
    "sol": ["codex", "exec", "--ignore-user-config", "--skip-git-repo-check", "--ephemeral", "--sandbox", "read-only", "--model", "gpt-6.1-sol", "-c", 'model_reasoning_effort="medium"', "--json", "-"],
    "opus": ["claude", "-p", "--model", "claude-opus-5-5", "--effort", "medium", "--tools", "", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence", "--output-format", "json"],
    "gemini38": ["agy", "--model", "gemini-3.8-flash-high", "--sandbox", "--disable-slash-commands", "--output-format", "json", "--print-timeout", "120s"],
}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("model", choices=MODELS)
    p.add_argument("--trial", type=int, default=1)
    args = p.parse_args()
    cmd = list(MODELS[args.model])
    prompt = (ROOT / "prompt.txt").read_text()
    if args.model == 'gemini38': cmd.append('--print='+prompt)
    start = time.perf_counter()
    started_at = datetime.now(timezone(timedelta(hours=9))).isoformat()
    with tempfile.TemporaryDirectory(prefix="major-ai-probe-") as cwd:
        env = dict(os.environ)
        env.pop("CLAUDECODE", None)
        try:
            r = subprocess.run(cmd, input=prompt, text=True, capture_output=True, cwd=cwd, env=env, timeout=180)
            stdout, stderr, rc = r.stdout, r.stderr, r.returncode
        except subprocess.TimeoutExpired as e:
            stdout = e.stdout or b""
            stderr = e.stderr or b""
            if isinstance(stdout, bytes): stdout = stdout.decode(errors="replace")
            if isinstance(stderr, bytes): stderr = stderr.decode(errors="replace")
            rc = 124
    record = {"model": args.model, "trial": args.trial,
              "started_at_jst": started_at,
              "elapsed_s": round(time.perf_counter()-start, 3), "exit_code": rc,
              "command": cmd, "stdout": stdout, "stderr": stderr}
    out = ROOT / "runs"
    out.mkdir(exist_ok=True)
    (out / f"{args.model}-{args.trial}.json").write_text(json.dumps(record, ensure_ascii=False, indent=2))
    with (ROOT / "results.jsonl").open("a") as f:
        f.write(json.dumps(record, ensure_ascii=False)+"\n")
    print(json.dumps({k:record[k] for k in ["model","trial","elapsed_s","exit_code"]}))

if __name__ == "__main__": main()
