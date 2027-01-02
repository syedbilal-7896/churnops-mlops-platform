#!/usr/bin/env bash
# Exercise actual Git publication against a disposable bare repo with simulated HTTP.
set -euo pipefail
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
cp scripts/pages.sh "$root/"
cp -R "$1" "$root/site"
cd "$root"
git init --quiet --bare remote
git init --quiet checkout
cd checkout
git config user.name 'Local drill'
git config user.email 'drill@example.invalid'
git remote add origin ../remote
cp ../site/* .
git add .
git commit -qm initial
git push -q origin HEAD:gh-pages
base=$(git rev-parse HEAD)
echo '/* synthetic update */' >> ../site/style.css
cp ../site/style.css .
git add style.css
tree=$(git write-tree)
cat > ../curl <<'MOCK'
#!/usr/bin/env bash
url=${@: -3:1}
file=${url%%\?*}
git --git-dir=../remote show "gh-pages:${file##*/}" > "${@: -1}"
if [[ $FAIL == yes && $(git --git-dir=../remote rev-parse gh-pages^{tree}) == "$TREE" ]]; then
  echo 'wrong bytes' >> "${@: -1}"
fi
MOCK
echo 'exit 0' > ../sleep
chmod +x ../curl ../sleep
export PATH="$root:$PATH" FAIL=yes TREE="$tree"
status=0
bash ../pages.sh ../site "$tree" "$base" || status=$?
[[ $status == 7 ]]
head=$(git --git-dir=../remote rev-parse gh-pages)
[[ $(git rev-parse "$head^{tree}") == $(git rev-parse "$base^{tree}") ]]
export FAIL=no
bash ../pages.sh ../site "$tree" "$head"
status=0
bash ../pages.sh ../site "$tree" "$base" || status=$?
[[ $status == 4 ]]
