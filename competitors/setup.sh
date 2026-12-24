#!/bin/sh
# Fetch pinned releases into an ignored private workspace. No server required.
set -eu
cd "$(dirname "$0")/.."
mkdir -p .local
cd .local
fetch() {
    if [ ! -d "$1/.git" ]; then
        git init -q "$1"
        git -C "$1" remote add origin "https://github.com/$2.git"
        git -C "$1" fetch --depth=1 origin "$3"
        git -C "$1" checkout --detach FETCH_HEAD
    fi
    test "$(git -C "$1" rev-parse HEAD)" = "$3"
    test -z "$(git -C "$1" status --porcelain --untracked-files=no)"
}
fetch todomvc tastejs/todomvc ff43b02e59dfa604386bb382034b2cd07c2bcd8a
fetch mdn mdn/todo-react 5318efde9e7c33403f067dac9c98f05d1123d7ee
cd mdn
npx --yes yarn@1.22.22 install --ignore-scripts --frozen-lockfile --non-interactive
npm run build -- --base=/
