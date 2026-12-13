#!/usr/bin/env python3
"""Finds open YouTube research requests on recently pushed branches of the repo (and main), for the watcher in the main chat.

  python3 style/zackd_compare/research_watch.py [--repo msarirabe-cyber/my-videos] [--days 3]

Needs only the gh CLI (uses `gh api`, REST). Prints one JSON object per open request:
  {"branch", "path", "commit", "video", "answer_file", "topics": [{"id","name","failed_frames","problem","search"}]}
and prints nothing when there is nothing to research. A request counts as open when its RESEARCH_NEEDED.md
says status "open" and at least one topic is still open. Requests already answered (status done) are skipped,
so running it every 30 minutes never starts the same research twice.
"""
import argparse, base64, datetime, json, re, subprocess, sys


def gh(path):
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip()[:300])
    return json.loads(out.stdout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="msarirabe-cyber/my-videos")
    ap.add_argument("--days", type=float, default=1, help="only branches pushed in the last N days")
    a = ap.parse_args()
    since = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=a.days)
    # recently pushed branches, from the repo's event feed (one call instead of one per branch)
    recent = {}
    for page in (1, 2, 3):
        ev = gh(f"repos/{a.repo}/events?per_page=100&page={page}")
        for e in ev:
            when = datetime.datetime.fromisoformat(e["created_at"].replace("Z", "+00:00"))
            if e["type"] in ("PushEvent", "CreateEvent") and when >= since:
                ref = (e["payload"].get("ref") or "").replace("refs/heads/", "")
                if ref and e["payload"].get("ref_type", "branch") == "branch":
                    recent.setdefault(ref, when)
        if len(ev) < 100:
            break
    default = gh(f"repos/{a.repo}")["default_branch"]
    recent.setdefault(default, since)
    from concurrent.futures import ThreadPoolExecutor

    def tree_of(name):
        try:
            return name, gh(f"repos/{a.repo}/git/trees/{name}?recursive=1").get("tree", [])
        except RuntimeError:
            return name, []          # branch deleted since the push
    with ThreadPoolExecutor(8) as ex:
        trees = list(ex.map(tree_of, sorted(recent, key=recent.get, reverse=True)))
    found, seen = 0, set()
    for name, tree in trees:
        for t in tree:
            if not t["path"].endswith("RESEARCH_NEEDED.md") or t["sha"] in seen:
                continue
            seen.add(t["sha"])
            path = t["path"]
            blob = gh(f"repos/{a.repo}/git/blobs/{t['sha']}")
            txt = base64.b64decode(blob["content"]).decode("utf-8", "replace")
            m = re.search(r"<!-- research-request v1\s*(\{.*?\})\s*-->", txt, re.S)
            if not m:
                continue
            req = json.loads(m.group(1))
            topics = [x for x in req.get("topics", []) if x.get("status") == "open"]
            if req.get("status") != "open" or not topics:
                continue
            found += 1
            print(json.dumps({"branch": name, "path": path, "commit": req.get("commit"), "video": req.get("video"),
                              "answer_file": req.get("answer_file"),
                              "topics": [{k: x.get(k) for k in ("id", "name", "failed_frames", "problem", "search")} for x in topics]}))
    if found == 0:
        print("", end="")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as e:
        sys.exit(f"gh api failed: {e}")
