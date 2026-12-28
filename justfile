mdbook := `command -v mdbook || echo "nix run nixpkgs#mdbook --"`

# Read the book at http://localhost:3000, reloading on changes
serve:
    {{mdbook}} serve --open

build:
    {{mdbook}} build

# Compile and run every complete program, and check links and maths
check *files:
    python3 tools/check.py {{files}}

# Link the chapters that exist in the summary, and grey out the rest
toc:
    python3 tools/toc.py
