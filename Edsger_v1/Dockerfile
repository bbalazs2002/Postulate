# Edsger v1.1.n's own test/dev image. Self-contained: the bootstrap
# toolchain it needs is vendored in as already-built binaries, not
# rebuilt from Hoare's or Edsger_v0's own source on every image build.
# This is also why this image needs no `nasm`/Hoare at all, unlike
# Edsger_v0's own dev image -- both vendored tools below are already
# built ELF binaries, there is nothing left to assemble.
#
# Two vendored tools, two different jobs (build.sh's own header comment
# has the full two-stage bootstrap story):
#   - `vendor/codegen_selfhost/` -- extracted from a verified Edsger_v0
#     build. Predates the `v1.1.12` module-system rewrite (`::`-
#     qualified `use`) and can no longer parse src/modular/'s own
#     current source (confirmed: it segfaults/parse-errors on the
#     syntax) -- kept vendored for provenance/history, no longer on the
#     active build.sh path.
#   - `vendor/codegen_v1_seed/` -- a genuinely self-hosted v1.1.n
#     `build/codegen` binary (2026-09-02), the actual stage-1 tool
#     build.sh now bootstraps from: a real compiler that understands
#     the current source's own `::`-qualified `use` style, verified by
#     recompiling src/modular/ against itself to a byte-identical fixed
#     point before being vendored here. Whenever src/modular/ gains a
#     new language feature Codegen.ptl's own generated code then starts
#     using, this seed needs re-vendoring the same way -- it is not
#     magically self-updating.
#
# Edsger v1.1.n's own source and tests are still deliberately NOT baked
# in here (see docker-compose.yml-style volume mounting instead, if
# ever added), so editing a .ptl file or a test fixture never requires
# rebuilding this image at all.
#
# Build context is this directory itself, self-contained:
#
#   docker build -f Edsger_v1/Dockerfile -t postulate-edsger-v1 Edsger_v1
FROM ubuntu:24.04

RUN apt-get update \
 && apt-get install -y --no-install-recommends binutils bash diffutils llvm \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
COPY ./vendor/codegen_selfhost /workspace
COPY ./vendor/codegen_v1_seed/codegen_v1_seed /workspace/codegen_v1_seed

RUN chmod +x codegen_selfhost codegen_v1_seed

ENV PATH="/workspace:${PATH}"

WORKDIR /workspace/Edsger
ENTRYPOINT ["/bin/bash"]
