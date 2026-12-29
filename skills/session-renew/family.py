#!/usr/bin/env python3
"""데스크탑 세션의 원본 대화 파일에서 compact로 사라진 것까지 뽑는다. 읽기만 한다.

사용법:
  python3 -I family.py info <local_id>...          세션마다 compact 횟수, 첫/마지막 날짜, 대화 파일
  python3 -I family.py said <local_id> <out.md>    jw가 친 말 전부를 시간순으로 out.md에 쓴다
"""
import glob
import json
import os
import re
import sys

APP = os.path.expanduser("~/Library/Application Support/Claude/claude-code-sessions")
PROJECTS = os.path.expanduser("~/.claude/projects")
# 앱·훅이 user 자리에 넣는 글. jw가 친 말이 아니다
INJECTED = re.compile(
    r"<(system-reminder|local-command-caveat|side-sessions-event|task-notification|ci-monitor-event)\b.*?</\1>",
    re.S,
)
NOT_JW = (
    "This session is being continued",
    "<cross-session-message",
    "<command-message>",
    "<local-command-stdout>",
    "Base directory for this skill:",
    "[Request interrupted",
    "Tool loaded.",
)


def load_meta(local_id):
    """앱이 저장한 세션 정보를 읽는다."""
    hits = glob.glob(f"{glob.escape(APP)}/**/{local_id}.json", recursive=True)
    if not hits:
        sys.exit(f"세션 정보 파일이 없다: {local_id}")
    with open(hits[0]) as f:
        return json.load(f)


def find_transcript(meta):
    """세션의 원본 대화 파일 경로를 찾는다."""
    hits = glob.glob(f"{PROJECTS}/*/{meta.get('cliSessionId')}.jsonl")
    if not hits:
        sys.exit(f"대화 파일이 없다: {meta.get('title')} ({meta.get('cliSessionId')})")
    return hits[0]


def read_rows(path):
    """대화 파일을 한 줄씩 읽는다. 깨진 줄은 건너뛴다."""
    with open(path, errors="replace") as f:
        for line in f:
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


def extract_jw_text(row):
    """jw가 친 말만 돌려준다. 도구 결과·compact 요약·다른 세션 메시지면 빈 문자열이다."""
    if row.get("type") != "user" or row.get("isMeta") or row.get("isCompactSummary") or row.get("isSidechain"):
        return ""
    content = (row.get("message") or {}).get("content")
    if isinstance(content, list):
        if any(b.get("type") == "tool_result" for b in content):
            return ""
        content = "\n".join(b.get("text", "") for b in content if b.get("type") == "text")
    text = INJECTED.sub("", content or "").strip()
    return "" if text.startswith(NOT_JW) else text


def print_info(local_ids):
    for local_id in local_ids:
        meta = load_meta(local_id)
        path = find_transcript(meta)
        compacts, times, said = 0, [], 0
        for row in read_rows(path):
            compacts += row.get("subtype") == "compact_boundary"
            if row.get("timestamp"):
                times.append(row["timestamp"][:10])
            said += bool(extract_jw_text(row))
        print(
            f"{local_id} | {meta.get('title')} | compact {compacts}회 | jw 메시지 {said}개 | "
            f"{min(times, default='-')} ~ {max(times, default='-')} | {meta.get('cwd')} | {path}"
        )


def write_said(local_id, out):
    meta = load_meta(local_id)
    seen, lines = set(), [f"# jw가 친 말 — {meta.get('title')} ({local_id})", ""]
    for row in read_rows(find_transcript(meta)):
        text = extract_jw_text(row)
        key = (row.get("timestamp"), text)
        if text and key not in seen:
            seen.add(key)
            lines += [f"## {row.get('timestamp', '')[:16]} UTC", "", text, ""]
    with open(out, "w") as f:
        f.write("\n".join(lines))
    print(f"{out}: jw 메시지 {len(seen)}개")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "info":
        print_info(sys.argv[2:])
    elif len(sys.argv) == 4 and sys.argv[1] == "said":
        write_said(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
