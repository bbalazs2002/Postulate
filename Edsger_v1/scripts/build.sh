#!/usr/bin/env bash
# Builds Edsger v1.1.n's own compiler binary, `build/codegen`, from its
# real, modular source -- now a genuine two-stage SELF-HOSTING bootstrap
# (2026-09-02), not a single vendored-tool-only pass:
#
#   stage 1: `codegen_v1_seed` (vendored, see below) compiles
#            src/modular/ -> a fresh stage-1 binary
#   stage 2: that stage-1 binary -- itself a real v1.1.n compiler --
#            compiles the SAME src/modular/ a second time ->
#            build/codegen, the artifact this script actually ships
#
# This mirrors the project's own definition of self-hosting closure
# (docs/postulate_stage1_bootstrap_plan.md's `v1.1.14` row: "Edsger
# recompiles itself... Edsger2's output agrees with Edsger1's") and is
# no longer aspirational -- verified the same day this script changed:
# stage 1 and stage 2 pass the full fixture suite identically, and
# recompiling src/modular/ a THIRD time (stage 2 compiling itself again)
# produces LLVM IR byte-for-byte identical to stage 1's own output, a
# genuine fixed point. What made this possible at all: every file in
# src/modular/ used to reach another namespace's symbols via a plain,
# unqualified `use \Edsger\X;`, which the language's own resolver
# deliberately never exposes bare (only `::`-qualified individual-
# symbol imports are) -- Edsger's own source simply hadn't been
# conforming to its own rule. Fixed by qualifying every cross-namespace
# `use` individually.
#
# That fix is also exactly why `codegen_selfhost` -- the OLD vendored
# bootstrap tool, extracted from a verified Edsger_v0 build, older than
# the `v1.1.12` module-system rewrite that introduced `::` at all --
# could no longer be stage 1's own tool: confirmed by testing it
# directly, it segfaults/parse-errors on the very first `::`-qualified
# `use` line. Stage 1's tool is now `codegen_v1_seed` instead: a
# genuinely self-hosted v1.1.n `build/codegen` binary, vendored the
# same way `codegen_selfhost` always was (`vendor/codegen_v1_seed/`,
# put on `PATH` by ../Dockerfile) rather than rebuilt on every image
# build. `codegen_selfhost` itself stays vendored for provenance, just
# off this script's own active path now.
#
# Neither stage needs a raised stack limit (the whole point of the
# modular/dynamic-memory rewrite, unlike the old `codegen_selfhost`'s
# own fixed-size stack buffers, which needed one to read input this
# large at all) -- confirmed by the full fixture suite passing against
# both stages with the default 8 MiB stack.
#
# Namespace resolution is relative to the compiler process's own CWD
# (postulate_v1_language_reference.md SS6.2b's default 1:1 rule) --
# every stage below is therefore invoked with CWD set to `src/modular/`
# so `\Edsger\Lexer` etc. resolve to `Edsger/Lexer.ptl` alongside it;
# `main.ptl` (the `\Main` file) is still fed on stdin, exactly like
# every other Edsger invocation.
#
# Requires `llc` and `ld` on PATH (the Edsger v1.1.n dev image already
# provides both -- see ../Dockerfile).
set -euo pipefail
cd "$(dirname "$0")/.."

mkdir -p build

workdir=$(mktemp -d)
trap 'rm -rf "$workdir"' EXIT

# ---- stage 1: the vendored seed builds a fresh copy of the real
# compiler from today's source ----
(
  cd src/modular
  codegen_v1_seed < main.ptl
) > "$workdir/stage1.ll"

llc -filetype=obj -mtriple=x86_64-unknown-linux-gnu -o "$workdir/stage1.o" "$workdir/stage1.ll"
ld -static -no-pie -e _start -o "$workdir/codegen_stage1" "$workdir/stage1.o"
chmod +x "$workdir/codegen_stage1"

# ---- stage 2: the real compiler recompiles the SAME source -- this is
# the actual self-hosting step, and its own output is what ships ----
(
  cd src/modular
  "$workdir/codegen_stage1" < main.ptl
) > "$workdir/stage2.ll"

llc -filetype=obj -mtriple=x86_64-unknown-linux-gnu -o "$workdir/stage2.o" "$workdir/stage2.ll"
ld -static -no-pie -e _start -o build/codegen "$workdir/stage2.o"
