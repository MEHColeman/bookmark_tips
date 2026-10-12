# bookmark_tips — task runner (just)

# List available recipes
default:
    @just --list

# Zip the Firefox add-on into dist/bookmark_tips.xpi (load it via about:debugging)
package:
    mkdir -p dist
    rm -f dist/bookmark_tips.xpi
    zip -q -X dist/bookmark_tips.xpi manifest.json background.js tooltip.js
