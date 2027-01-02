#!/usr/bin/env bash
# Run on a trusted workstation after reviewing the Browser lab artifact.
set -euo pipefail
site=${1:?extracted browser lab directory}
approved=${2:?reviewed five-file git tree ID}
previous=${3:?last verified gh-pages commit}
[[ $approved =~ ^[a-f0-9]{40}$ && $previous =~ ^[a-f0-9]{40}$ ]] || exit 2
files=(app.js index.html model.js score.js style.css)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export GIT_INDEX_FILE="$tmp/index"
for f in "${files[@]}"; do
  [[ -f "$site/$f" && ! -L "$site/$f" ]]
  git update-index --add --cacheinfo 100644,"$(git hash-object -w -- "$site/$f")","$f"
done
tree=$(git write-tree)
echo "Candidate tree $tree"
[[ $tree == "$approved" ]] || exit 3
git fetch --no-tags origin refs/heads/gh-pages
[[ $(git rev-parse FETCH_HEAD) == "$previous" ]] || exit 4
old=$(git rev-parse "$previous^{tree}")
[[ $old != "$tree" ]]
diff -u <(printf '%s\n' "${files[@]}") <(git ls-tree --name-only "$old")
verify() {
  for f in "${files[@]}"; do
    curl -fsS --max-time 12 --max-filesize 1000000 \
      "https://syedbilal-7896.github.io/churnops-mlops-platform/$f?revision=$1" \
      -o "$tmp/live" || return 1
    [[ $(git hash-object "$tmp/live") == "$(git rev-parse "$1:$f")" ]] || return 1
  done
}
await_site() {
  for attempt in {1..30}; do
    if verify "$1"; then return 0; fi
    sleep 20
  done
  return 1
}
verify "$previous" || { echo 'Cannot confirm rollback target' >&2; exit 5; }
new=$(git commit-tree "$tree" -p "$previous" -m "build: publish reviewed browser lab $tree")
git push origin "$new:refs/heads/gh-pages"
if await_site "$new"; then echo "Verified $new"; exit 0; fi
echo "Delivery failed. Attempting forward rollback." >&2
restore=$(git commit-tree "$old" -p "$new" -m "fix: restore verified Pages tree $old")
git push origin "$restore:refs/heads/gh-pages"
await_site "$restore" || { echo 'Manual recovery required' >&2; exit 6; }
echo "Rollback verified $restore" >&2
exit 7
