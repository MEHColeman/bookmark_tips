# bookmark_tips — task runner (just)

# List available recipes
default:
    @just --list

# Zip the Firefox add-on into dist/bookmark_tips.xpi (load it via about:debugging)
package:
    mkdir -p dist
    rm -f dist/bookmark_tips.xpi
    zip -q -X dist/bookmark_tips.xpi manifest.json background.js tooltip.js

# Test the extension in real Chromium and Firefox, inside a container
test:
    podman build -q -t bookmark-tips-test test
    podman run --rm --network none --security-opt label=disable -v "$PWD:/src:ro" bookmark-tips-test
