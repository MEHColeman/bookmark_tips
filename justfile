# bookmark_tips — task runner (just)

# List available recipes
default:
    @just --list

# Zip the Firefox add-on into dist/bookmark_tips.xpi (load it via about:debugging)
package:
    mkdir -p dist
    rm -f dist/bookmark_tips.xpi
    zip -q -X dist/bookmark_tips.xpi manifest.json background.js tooltip.js

# Test the extension in real Chromium and Firefox. Runs directly where both
# browsers are on the path, and otherwise inside a container.
test:
    #!/usr/bin/env bash
    set -euo pipefail
    if command -v chromium >/dev/null 2>&1 && command -v firefox-esr >/dev/null 2>&1; then
        exec python3 test/browser_test.py "$PWD"
    fi
    podman build -q -t bookmark-tips-test test
    podman run --rm --network none --security-opt label=disable -v "$PWD:/src:ro" bookmark-tips-test

# Run the acceptance features with cucumber, in the strict form: an undefined or
# pending step fails the run, and a scenario tagged @known-defect is left out.
# Runs directly when cucumber is on the path.
# Otherwise it runs this recipe again inside the project's development image
# with podman: localhost/dev-<name>:current, <name> being the project's top
# folder in lower case, or localhost/dev-default:current when that image does
# not exist. Arguments go to the runner. Added by features-scaffold.
[positional-arguments]
features *args:
    #!/usr/bin/env bash
    set -euo pipefail
    if command -v cucumber >/dev/null 2>&1; then
        export CUCUMBER_PUBLISH_QUIET="${CUCUMBER_PUBLISH_QUIET:-true}"
        exec cucumber --strict --tags 'not @known-defect' "$@"
    fi
    command -v podman >/dev/null 2>&1 || {
        echo "features: cucumber is not on the path and podman is not either" >&2
        exit 1
    }
    top="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
    common="$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null || echo "$top/.git")"
    main="$top"
    case "$common" in */.git) main="${common%/.git}" ;; esac
    name="$(basename "$main" | tr '[:upper:]' '[:lower:]')"
    image="localhost/dev-$name:current"
    podman image exists "$image" 2>/dev/null || image="localhost/dev-default:current"
    cmd=(podman run --rm --userns=keep-id -e HOME=/tmp -v "$top:$top:Z")
    case "$common/" in "$top"/*) ;; *) cmd+=(-v "$common:$common:z") ;; esac
    exec "${cmd[@]}" -w "$top" "$image" just features "$@"

# Everything the check service runs on each pushed head.
check: test features
