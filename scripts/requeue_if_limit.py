"""post-now 가 Claude 사용 한도로 실패하면 그 주제를 대기열 맨 앞에 다시 넣어요.
대기열은 queue-runner 가 2시간마다 확인해서, 한도가 풀리면 이어서 써요."""
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
log = ""
for f in ("work/claude_log.txt", "work/fix_log.txt"):
    p = os.path.join(ROOT, f)
    if os.path.exists(p):
        log += open(p, encoding="utf-8", errors="ignore").read()
if not re.search(r"hit your (session|usage|weekly)? ?limit|usage limit", log, re.I):
    print("사용 한도 실패가 아니라 다시 넣지 않아요")
    raise SystemExit(0)
topic = os.environ.get("TOPIC_LABEL", "").strip()
if not topic:
    raise SystemExit(0)
q = os.path.join(ROOT, "queue", "topics.txt")
subprocess.run(["git", "config", "user.name", "blog-bot"], check=True)
subprocess.run(["git", "config", "user.email", "blog-bot@users.noreply.github.com"], check=True)
for _ in range(3):
    subprocess.run(["git", "pull", "--rebase", "-q"])
    lines = [l for l in open(q, encoding="utf-8").read().splitlines() if l.strip()] if os.path.exists(q) else []
    if topic not in lines:
        open(q, "w", encoding="utf-8").write("\n".join([topic] + lines) + "\n")
    subprocess.run(["git", "commit", "-qam", f"requeue (limit): {topic[:40]}"])
    if subprocess.run(["git", "push", "-q"]).returncode == 0:
        print("대기열 맨 앞에 다시 넣었어요:", topic[:60])
        break
