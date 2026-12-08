#!/bin/bash
# Claude Code 본체·플러그인·스킬·따로 설치한 도구를 한 번에 올린다.
# 플러그인 목록은 installed_plugins.json에서 매번 읽으므로 새로 설치해도 고칠 필요 없다.
# 새로 고쳐야 하는 경우: brew·cargo·npm 등으로 따로 설치한 도구가 생겼을 때 → 4) 에 줄을 더한다.

echo "### 0) Claude Code 본체 (builtin 플러그인 포함)"
# brew cask로 깔았으면 brew로 올린다 — claude update는 brew 설치본을 직접 올리지 않는다
if brew list --cask claude-code@latest >/dev/null 2>&1; then
  # quarantine이 붙은 새 바이너리는 첫 실행에서 Gatekeeper에 막혀 멈춘다 — 다음 claude 호출 전에 뗀다
  brew upgrade --cask claude-code@latest &&
    xattr -dr com.apple.quarantine /opt/homebrew/Caskroom/claude-code@latest
else
  claude update
fi

echo "### 1) 마켓플레이스"
claude plugin marketplace update

echo "### 2) 플러그인 (user/project 범위별)"
jq -r '.plugins | to_entries[] | .key as $k | .value[]
       | [$k, (.scope // "user"), (.projectPath // env.HOME)] | @tsv' \
  "$HOME/.claude/plugins/installed_plugins.json" |
while IFS=$'\t' read -r name scope dir; do
  echo "== $name ($scope)"
  [ -d "$dir" ] || { echo "   건너뜀: 설치 폴더 없음 $dir"; continue; }
  # </dev/null: update가 stdin을 읽어 남은 목록을 먹지 않게 한다
  (cd "$dir" && claude plugin update "$name" --scope "$scope" </dev/null)
done

echo "### 3) npx skills 스킬"
npx -y skills update -g -y </dev/null

echo "### 4) 따로 설치한 도구"
brew upgrade rtk

echo "### 끝 — 플러그인 변경은 Claude Code를 재시작해야 적용된다"
