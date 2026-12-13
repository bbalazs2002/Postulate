# Postulate Stage 1 bootstrap plan — from proof of concept to Edsger

## About this document

This is the implementation roadmap for turning the Stage 1 proof of
concept (lexer + parser + scalar-only codegen, `Stage1/src/*.ptl`,
compiled by Hoare) into a real, modular, self-hosted, optimizing
compiler for the [v1 language](postulate_v1_language_reference.md). It
answers a question the language reference itself deliberately doesn't:
not *what* v1 is, but in what *order* to build it, and why that order.

**Versioning — `v{language}.{generation}.{step}`:**

- The **first** number names the **target language** — `1` for the
  language specified in `postulate_v1_language_reference.md`. This is
  a *direction*, not a completeness claim: Edsger `v1.0.n`/`v1.1.n`
  targets v1 without yet implementing all of it (floating point, for
  instance, is part of the v1 reference but doesn't land until
  `v1.1.3`, well after this scheme starts calling the compiler
  "`v1`-something") — the digit says which language the compiler is
  progressing toward, not how much of it already works. A genuinely new
  *language* generation (whatever eventually accumulates toward
  reference §11's remaining deferred items, with its own reference
  document) would be `v2`, not a bump to the second number — see
  "Beyond this plan."
- The **second** number is the compiler's own **generation** — `0` for
  everything up through and including the architectural rewrite
  (`v1.0.6`, §3): the original proof of concept, plus every step that
  still modified it rather than a real, modular compiler. `1` begins
  the moment the rewrite is done — the real, modular **Edsger** and
  everything built on top of it, unconditionally, however many further
  internal rewrites Edsger itself might someday need (a hypothetical
  later one would be `2`, and so on). This is the number that changed
  today: an earlier draft of this document used the second position for
  "language generation" instead, which put a future `v1.1` (a new
  *language*) and "Edsger's own next batch of work" (still targeting
  the same v1 language) in direct naming conflict. Splitting language
  (first number) from compiler generation (second number) removes that
  conflict entirely.
- The **third** number is the step count *within* that generation,
  restarting at `1` each time the middle number increments — `v1.0.1`
  through `v1.0.6` (generation 0), then `v1.1.1` onward (generation 1),
  not a single ever-growing counter across both.
- `v1.0.1` and `v1.0.4` are **retired** (§4) — never renumbered, kept
  as marked historical gaps rather than reused slots, since both are
  already cited by name in existing commits, fixtures, and design docs.

**Post-rewrite generations are planned phases, not an open-ended
counter (decided 2026-08-29).** Generation `1` (Edsger proper) is
itself split into four planned sub-generations, each with its own
real theme, each closing with Edsger **recompiling itself** against
the newly-added surface, a full regression pass, a tagged
`edsger-vX.Y.Z` release, and an updated `postulate_v1_language_
reference.md` reflecting everything decided in that phase — the same
"generation bump = a genuine internal rewrite" definition already
given above, just now with four known-in-advance bumps instead of
hypothetical future ones:

- **`v1.1.n` — full syntax.** Every language-surface addition/change
  that needs neither polymorphism nor Why3: statement sugar, floats,
  `ref`, operator overloading, the module-system overhaul (`::`,
  `@shadow`, namespace-scoped resolution), `string`/`rune`, function
  types, pointer-to-const, and the smaller syntax/semantics
  tightenings §6 decided. See §4 below.
- **`v1.2.n` — polymorphism.** Generic functions and generic structs
  (monomorphized), and a final, explicit yes/no on type classes.
- **`v1.3.n` — Why3-integrated verification and safety.** The
  contract system (grammar, runtime checking), static verification via
  Why3, and the compiler-enforced heap-memory-safety system (`own`,
  automatic `valid()` tracking) — grouped together because all of it
  is either directly Why3-driven or a direct prerequisite for what is.
- **`v1.4.n` — a compiler capability, not a language feature.** Edsger
  gains the ability to compile a library unit (no `main` required),
  emit a dynamically-linkable binary, and maintain its own build cache
  (the "shadow cache" design, `temp/Edsger-cache-system.md`) so only
  the compilation units that actually need it get rebuilt.

Within each phase, the third number still just counts steps in
writing order, same as always.

**Naming.** The lexer/parser/codegen trio built early in this project is
a **proof of concept only** and stays unnamed — it exists to prove
Hoare can bootstrap *something*, not to be anyone's long-term Stage 1
compiler. `v1.0.6` (§3) is the exact point where it gets rewritten into
a real, modular compiler; from that point on — generation `1`, in the
scheme above — the compiler is named **Edsger** (Stage 0's `Hoare`
honors C.A.R. Hoare; Stage 1's `Edsger` honors Edsger W. Dijkstra — the
same relational/predicate-transformer tradition §7 of the v1 reference
draws its verification vocabulary from). Every version from the rewrite
onward is "Edsger `v1.1.n`."

**Directory name.** Edsger's own working directory in the repository is
`Edsger_v0/` (renamed from a plain `Edsger/` on 2026-08-28), *not* a
second compiler-generation counter of its own — that's still tracked by
the `v1.0.n`/`v1.1.n` scheme above, currently sitting at generation `0`
(the rewrite itself; see the "Resolved checkpoint"/"Tracked" sections
below for what's landed inside it since). The suffix names what's
already true of everything under it: this generation's entire source
tree is v0 syntax, compiled by Hoare — the same fact the module
docstrings already state ("Written in Postulate v0, compiled by Hoare
(Stage 0)"), now also visible at the path level. It is unrelated to
`Stage1/` (§0's "proof of concept," a separate, older, already-retired
codebase this plan's own opening paragraph describes — not a second
attempt at Edsger under a different name). See "A self-hosting dry
run," below, for what `_v0` will stop meaning once `v1.1.14` actually
closes the self-hosting loop.

**Verification discipline.** Every step ships only once actually
**run** against real fixtures with checked exit codes/output, not just
"it parses" or "it compiles" — unchanged from how `v1.0.2`/`v1.0.3`
were verified. Starting at `v1.0.6`, this is refined into a
**module-by-module** discipline, not just an end-to-end one — see §3.

**Error-reporting discipline (decided 2026-08-29, starting with
`v1.1.n`).** Every phase (Lexer, Parser, Sema) today stops at its very
first diagnostic and returns immediately — real for the *shipped*
Edsger_v0, not being retrofitted onto it as its own step, but a
deliberate change for whatever gets built or substantially touched
from `v1.1.n` onward (the module-system overhaul, `v1.1.12`, rewrites
enough of Sema that it's the natural first place this actually lands):
**accumulate and report as many independent errors as possible in one
run, not just the first.**

- **Lexer**: an invalid byte or malformed literal becomes an error
  token (or the offending bytes are skipped), and scanning continues —
  never an immediate halt.
- **Parser**: real error recovery ("panic mode" synchronization — on a
  syntax error, skip forward to the next likely statement/declaration
  boundary, e.g. `;` or `}`, then resume parsing from there) so one
  syntax error doesn't hide every other one later in the same file.
  This is genuine, new parser-engineering work, not a small tweak —
  Edsger's own recursive-descent parser doesn't have a synchronization
  mechanism today.
- **Sema**: a type/semantic error doesn't abort analysis — the
  offending expression/declaration gets a placeholder/error type,
  analysis continues across the rest of the file/program collecting
  further errors, and codegen is still refused at the end if *any*
  were collected — same final outcome as today, just after seeing
  everything instead of stopping at the first thing found.
- Diagnostics accumulate into a real list (not a single `had_error`
  flag plus an immediate `return`), reported together at the end.

---

## Revision note: why this plan looks different now

This plan originally had `#include` (`v1.0.1`) as its cheapest,
independent first step, with true separate compilation and real
optimization bundled together as `v1.0.4`/`v1.0.5` immediately before a
`v1.0.6` rewrite that was scoped to introduce **no new language work at
all**. All three of those decisions were reconsidered, in order, after
a language-design pass replaced `#include` with a real namespace/`use`/
`@autoload` module system (`postulate_v1_language_reference.md` §6.2)
and added an optional Why3-based static verification path (§7.8) — and
then again after a decision to change *how* Stage 1 gets built, not
just what it builds next:

- **`#include` (`v1.0.1`) is retired.** Its entire mechanism — textual
  splicing, per-file include lists, the propagation rules that grew up
  around trying to keep that model both explicit and scalable — no
  longer exists in the language it was implementing. What replaces it
  (namespace/`use`/`@autoload`) is not a small patch to the existing
  lexer/parser; it needs new grammar, new resolution logic, and a
  different file-discovery model, so it is folded into `v1.0.6` rather
  than patched into the retired proof of concept.
- **True separate compilation (`v1.0.4`) is retired outright**, not
  reworked. The whole reason it existed — making `#include` scale past
  one-big-splice-per-build — is now the namespace system's own job by
  design (§6.2c): resolving a `use` never requires reading another
  module's body, only its interface, which is what `v1.0.4` was trying
  to engineer around `#include`'s textual-splice limitation in the
  first place. What's left of it — **incrementally** skipping
  recompilation of unchanged modules — is real, separable work, moved
  to its own later step (originally planned as `v1.1.1`; since
  reorganized again, 2026-08-29, into the full "shadow cache" design,
  `v1.4.3` below, once real `.pto`/`.proof` artifacts exist to key it
  against) rather than attempted alongside everything else `v1.0.6`
  already has to get right.
- **Real optimization (old `v1.0.5`) moves to after the rewrite.**
  Nothing about `opt` integration depends on anything `v1.0.6` adds —
  it was only ever grouped with the rewrite because both rode on the
  same LLVM IR switch (§2 still explains that shared mechanism) — but
  it competes for attention with the rewrite for no real benefit, and
  is genuinely lower-priority than making the intermediate compiler
  pleasant to write Edsger's own later stages in. It becomes `v1.1.1`.
- **Everything after the rewrite is numbered `v1.1.n`, not a continued
  `v1.0.n`.** The versioning scheme itself changed alongside all of the
  above: the second number now names the *compiler's own generation*
  (`0` through the rewrite, `1` for the real, modular Edsger and
  everything built on it) rather than "language generation" — freeing
  a future genuine new *language* generation to be `v2` without
  colliding with Edsger's own next batch of work, which still targets
  v1. See "Versioning," above, for the full reasoning.
- **`v1.0.6` itself grew, deliberately.** It no longer aims for "same
  language surface, new shape, no new syntax." It now front-loads
  three feature areas that were previously spread across `v1.0.6`,
  `v1.0.8`, and `v1.0.10` — namespaces/`use`/`@autoload`, `char` +
  `as`, and pointer arithmetic/`*void`/`uintptr`/`sizeof`/`lengthof` —
  into the rewrite itself, so that the *intermediate* compiler this
  step produces is already comfortable to keep developing Edsger's own
  later stages in, rather than staying scalar-and-`#include`-only for
  several more steps after the rewrite. Statement sugar, floats, and
  `main(argv, argc)` were all considered for the same treatment and
  deliberately left out — see §3's own note on why the line was drawn
  where it was.
- **The build/verification methodology itself changed.** Every step
  before this revision shipped as one, small, end-to-end-verified
  increment (lex → parse → check → codegen → run, for one feature, then
  the next). `v1.0.6`'s much larger scope makes that impractical to do
  feature-by-feature without constant rework across all four phases for
  every single addition; instead, `v1.0.6` is built and verified
  **module by module** — lexer, then parser, then semantic
  analyzer/type checker, then codegen — each covering the *entire*
  feature batch before the next module starts, each checked by hand
  against its own intermediate output before moving on. §3 spells this
  out in full.

---

## 1. Why the rewrite is front-loaded now

The original ordering put the cheapest, most self-contained thing
first (`#include`, having zero interaction with the type system or
codegen) and pushed the rewrite itself out to the point where
everything it needed to reorganize already existed. That reasoning
doesn't transfer cleanly to the current plan, because what `v1.0.6` now
has to reorganize *and* extend is no longer separable the same way:
namespaces/`use`/`@autoload` **is** the file-discovery and
module-boundary mechanism the new, modular Edsger architecture (§3) is
built around from day one — there's no version of "build the new
module structure first, add the module system that defines what a
module even is second" that makes sense. Front-loading `char`/`as`/
pointer arithmetic alongside it is a separate, practical call: writing
a real, multi-thousand-line compiler's later stages (semantic
analysis, contract checking, eventually Why3 translation) is
significantly more pleasant with byte-level text handling and
pointer-based data structures already available, and paying that cost
once, inside the rewrite, is cheaper than paying it in three more
separate steps immediately after.

## 2. Why LLVM IR came before the rewrite

*(Historical — `v1.0.2`/`v1.0.3` already shipped under this reasoning;
kept for context, not as forward-looking guidance.)*

Two things landed before the rewrite, sharing one underlying mechanism:
**Stage 1's codegen stopped emitting x86 NASM text directly and started
emitting LLVM IR instead.** This was not a new direction — it's the
path already named as the project's intended one (`Stage 0 asm → Stage
1 LLVM IR`) — just sequenced explicitly. Two consequences followed:

1. **Composite values across calls stopped needing a hand-rolled ABI**
   (`v1.0.3`) — LLVM IR has aggregate (struct/array) types as a
   first-class concept, and `llc` already knows how to lower them
   per-target, exactly the class of problem worth not re-solving by
   hand.
2. **Optimization and true separate compilation both stopped being
   from-scratch design problems** — `opt` (now `v1.1.1`) and per-module
   compilation (dependency resolution folded into `v1.0.6`, the caching
   half now `v1.4.3`) both ride on LLVM IR existing at all; neither
   needed designing before this switch, and neither would have been
   cheaper to build against a NASM-text backend first and then redo for
   LLVM immediately after.

**Adopting LLVM IR did not require reasoning about SSA form.** The
straightforward, standard technique (what `clang` itself does at `-O0`)
is one stack slot (`alloca`) per local, a load before every read, a
store after every write — letting `opt`'s `mem2reg` pass promote those
to registers automatically once optimization is actually turned on
(`v1.1.1`). This changes only which fixed-template text codegen
produces, not the shape of the logic deciding what to emit. This also
only ever changed Stage 1's own output — Hoare (Stage 0) stays exactly
what it is, a hand-written x86-64 NASM compiler, unaffected by anything
in this plan.

## 3. The rewrite point: where Edsger begins

**`v1.0.6` is the rewrite**, and now the largest single step in this
plan. By this point `#include` (retired) and the LLVM IR backend
(`v1.0.2`)/composite-call support (`v1.0.3`) already exist — the latter
two, unlike `#include`, don't need reworking, only reusing.

### What `v1.0.6` adds

- **Namespaces, `use`, and `@autoload`** (`postulate_v1_language_
  reference.md` §6.2/§6.2a/§6.2b) — full replacement for the retired
  `#include`. Dependency resolution only (§6.2c's caching is explicitly
  **not** attempted here — every build recompiles everything, always;
  that's the shadow cache, `v1.4.3`). Path resolution for the default 1:1 mapping and
  `@autoload` patterns is relative to the compiler process's **current
  working directory** (`sys_openat(AT_FDCWD, ...)`, exactly the
  mechanism `#include` already used) — no command-line argument support
  is added for this; the entry (`\Main`) file's own text still arrives
  on stdin exactly as today, and everything it `use`s is resolved from
  there. Whether Edsger ever needs real `argv`/`argc` input of its own
  is left for whenever `main(argv, argc)` (`v1.1.4`) actually gets
  built into what Edsger itself can express — not decided now.
- **`char`, its literals and escapes, and `as` explicit conversion**
  (reference §1.5/§2.3/§3.7a) — pulled forward from the old `v1.0.8`.
- **Pointer arithmetic, `*void`, `uintptr`, cross-type pointer
  comparison, `sizeof`/`lengthof`** (reference §2.5–§2.7a) — pulled
  forward from the old `v1.0.10`.
- **Chained `T[N][M]...` nested-array declarations** (reference §2.7) —
  not part of either retired step; found and added during this step's
  own implementation, once Module 3's multi-file buffer table needed a
  real 2D array and v0/Hoare turned out never to have supported chained
  array-size suffixes at all (confirmed against `Hoare/src/type_
  parser.asm`; the v0 reference's own claim to the contrary was wrong
  and has been corrected).
- **The architecture rewrite itself**: the lexer/parser/codegen trio
  becomes real, separately-compiled modules — a lexer module, an AST
  module, a parser module, a **semantic analyzer / type checker
  module** (new — the proof of concept folded checking into codegen;
  Edsger does not), a codegen module, and thin per-phase driver
  files — and the index-arena AST workaround is replaced by a real,
  pointer-linked struct tree (`ASTNode` with `first_child`/
  `next_sibling` generic child-linking plus dedicated `left`/`right`/
  `extra` slots for common fixed-arity shapes, `Token` embedded by
  value, per the `Edsger-spec.md` sketch this design was worked out
  from). The workaround wasn't a permanent property of the language
  Edsger's own source is written in — v0 already supports
  self-referential struct pointers natively (`postulate_v0_language_
  reference.md` §2.6's own `struct Node { next : *Node; }` example);
  what actually blocked it before was reaching for heap allocation
  (`sys_mmap` returns `*uint8`, and v0 has no cast to reinterpret it,
  §2.8) as the way to get individually-allocated node pointers. A large,
  fixed-capacity local array of `ASTNode` plus `&pool[i]` (address-of an
  array element, already an ordinary v0 lvalue operation) produces real,
  individually-addressable `*ASTNode` values with no cast and no heap
  involved at all — the same bump-allocator-over-a-big-array shape the
  proof of concept's parallel arrays already used, just now yielding
  actual pointers instead of indices. **Two concrete adjustments** from
  the `Edsger-spec.md` sketch, since it was drafted against v1 syntax,
  not v0, and Edsger's own source can only use what v0 (plus this
  step's own additions) actually provides: `Token.lexeme` is `*uint8`,
  not `*char` (`char` is new *to the language Edsger compiles*, but
  isn't needed for Edsger's *own* source to represent raw source
  bytes — the proof of concept never used it either); and no field
  needs a float type yet (`ASTExpr`/`Symbol`-style float-literal storage
  waits for `v1.1.3`, since Edsger's own source has no float type to
  store one in before then).

### What `v1.0.6` deliberately still leaves out

**Statement sugar** (`elseif`/`break`/`continue`/compound assignment/
`++`/`--`), **floating point**, and **`main(argv, argc)`** were each
considered for pulling forward alongside the three feature areas above,
for the same "make the intermediate compiler comfortable to write in"
reason — and each was deliberately left where it already was:
statement sugar is real, separable work with no dependency relationship
to anything else in this step, floats have no use inside a compiler
that never computes with them, and `@autoload`'s own file resolution
(above) already removes the practical need for real command-line
arguments this step might otherwise have created. Pulling all three
forward "since we're already doing a big batch" would have made an
already-large step larger for no load-bearing reason.

### Module-by-module construction and verification

This is the methodology change: instead of one small, fully
end-to-end-verified increment per feature, `v1.0.6`'s entire feature
batch is built **one whole module at a time**, each covering every
feature this step adds before the next module starts:

1. **Lexer.** Extended for every new token this step needs (`namespace`,
   `use`, `@autoload`, `verified`/`unverified`, `\`, `@`, `char`
   literals and escape sequences, `as`, the pointer-arithmetic-related
   operators already in the grammar). Verified by dumping the token
   stream for a battery of test files that between them exercise every
   new token shape, checked **by hand** before moving on — not run,
   since a token stream isn't a program.
2. **Parser.** Extended grammar for `namespace_decl`/`use_decl`/
   `autoload_decl`, `char` literals, `as`-casts, and pointer-arithmetic
   expressions, built directly against the new pointer-linked `ASTNode`
   representation rather than the old arena. Verified by dumping the
   resulting tree (walking `first_child`/`next_sibling` and the
   dedicated slots) for the same test files, checked by hand.
3. **Semantic analyzer / type checker.** The new, previously-nonexistent
   module: builds the symbol table, resolves every `use`/`@autoload`
   reference to a concrete file and, transitively, a concrete
   declaration, and decorates the AST (inferred types, symbol
   references, constant-ness) — including the type rules `char`/`as`/
   pointer arithmetic add. Verified by dumping the decorated tree/symbol
   table, checked by hand.
4. **Codegen.** Emits LLVM IR from the decorated tree, reusing and
   extending `v1.0.2`/`v1.0.3`'s existing emission logic. This is the
   one module still verified the original way: assembled with `llc`,
   linked with `ld`, and actually **run**, against real fixtures with
   checked exit codes — the end-to-end discipline every step before
   this one already used, now applied once, at the end of the whole
   batch, rather than once per feature.

Each of the first three checkpoints is a genuine gate — the user
reviews that module's own output by hand before the next module is
started — not a formality. This trades "every single feature is
independently, fully proven correct before the next begins" (the old
discipline) for "every module is independently, fully built and
manually checked for the whole batch before the next module begins" —
a different, not weaker, decomposition of the same verification goal,
chosen because it matches how the new architecture (§3's own module
split) actually separates concerns, and because rebuilding all four
modules from scratch for each of ~six features one at a time would
mean touching the same four files six times over for no benefit once
they're being written fresh anyway.

Full regression, at the end: every fixture the proof of concept already
passed (Hoare's `cases`/`codegen_cases`/`checker_cases`/`blackbox_cases`,
plus `v1.0.2`/`v1.0.3`'s own suites), expecting identical, correct
results — the rewrite is not allowed to also be where old behavior
quietly breaks.

From `v1.0.6` onward, the compiler is called **Edsger**. Everything
before it (`v1.0.1`–`v1.0.5`, retired or not, and the original,
unversioned proof of concept) stays nameless — scaffolding that did
its job.

## 4. Full step list

### Generation 0 — proof of concept through the rewrite

| Version | Adds | Why here |
|---|---|---|
| `v1.0.1` | **Retired.** Was `#include` (relative-path resolution, recursive splice, include-once, cycle detection). Superseded in full by namespaces/`use`/`@autoload` (§6.2), built as part of `v1.0.6`. Its own design doc (`postulate_stage1_v1_0_1_include_design.md`, describing a mechanism no longer part of the language) has since been deleted — the one piece of it with lasting value, adding `sys_openat`/`sys_close` to the `extern function` whitelist to unblock file I/O, is already folded into `postulate_v1_language_reference.md` §5.2's own table and `postulate_v0_language_reference.md`'s own extern-table note. | See "Revision note" above. |
| `v1.0.2` | **Done.** Codegen backend switch: emit LLVM IR instead of x86 NASM text; `llc` replaces `nasm`. Same scalar-only feature set as before — a backend swap, not a feature addition. Its own design doc (`postulate_stage1_v1_0_2_llvm_backend_design.md`) has since been deleted; the one piece of it not yet carried into Edsger — the extern/syscall inline-asm and `_start` emission technique — is preserved in the "Tracked checkpoint: extern/syscall calls and `_start`" section below, not lost. | Foundation for composites, optimization, and per-module compilation alike — §2. |
| `v1.0.3` | **Done.** Composite (struct/array) parameters and return values in Stage 1's own codegen — v0 parity. Structs, arrays, broadcast-init (scalar **or** struct source, both at decl-init and at plain assignment — reference §4.1/§4.2, `v1.1.7` below), pointers (scalar and composite pointees, including self-referential struct fields), and the by-value calling convention. Its own design doc (`postulate_stage1_v1_0_3_composites_design.md`) has since been deleted; its broadcast-init scope finding and its `_start`/`main`-return-width note are preserved in `v1.1.7` and the "Tracked checkpoint" section below, respectively. | Implemented directly against LLVM IR's native aggregate types — §2. |
| `v1.0.4` | **Retired.** Was true separate compilation, designed against `#include`'s textual-splice model. Never implemented. What it was trying to achieve is now the namespace system's own design property (§6.2c), not a separate mechanism to build. Its own design doc (`postulate_stage1_v1_0_4_separate_compilation_design.md`, describing a mechanism the current language design doesn't need) has since been deleted — nothing in it survived its own retirement, since none of it was ever built. | See "Revision note" above. |
| **`v1.0.5`** *(placeholder — see `v1.1.1`)* | *(retired slot — optimization moved to `v1.1.1`; kept blank rather than reused, so no future step is ever ambiguously "the same number as something else.")* | — |
| **`v1.0.6`** | **The Edsger rewrite. Generation `0` ends here.** Namespaces/`use`/`@autoload` (dependency resolution only, no caching); `char` + `as`; pointer arithmetic/`*void`/`uintptr`/`sizeof`/`lengthof`; full modular architecture (lexer/AST/parser/semantic-analyzer-and-type-checker/codegen as real, separate modules; pointer-linked `ASTNode` tree replacing the index arena). Built and verified **module by module**, each module covering the whole feature batch, each checked by hand before the next starts (§3). Its own design doc (`postulate_stage1_v1_0_6_edsger_design.md`) has since been deleted — it described *how* to build what this row and §3 above already fully describe, and Edsger's own shipped source (`Edsger_v0/src/*.ptl`) is now the more authoritative, more precise record of the actual result. | §1/§3 — the module system is the architecture's own foundation, not an add-on to it; `char`/`as`/pointer arithmetic front-loaded so Edsger's own later stages are comfortable to write. |

### Generation `v1.1.n` — full syntax (reorganized 2026-08-29)

Everything language-*surface* — no polymorphism, no Why3, no caching.
Closes with Edsger recompiling itself against the whole new surface,
full regression, a tagged `edsger-vX.Y.Z` release, and an updated
`postulate_v1_language_reference.md`. Several rows below fold in
decisions §6 (further down) records in full detail — this table gives
each one a step number and a place in the build order; §6 stays the
place to read the actual reasoning.

| Version | Adds | Why here |
|---|---|---|
| **`v1.1.1`** *(generation `1` begins — Edsger proper)* | Optimization turned on: each module's LLVM IR routed through `opt` at a chosen level before `llc`. | Moved here from the old `v1.0.5` — rides on the LLVM IR switch (§2), doesn't compete with the rewrite for priority, and doesn't depend on or block anything else in this phase; verified by re-running the full fixture suite under optimization. |
| `v1.1.2` | Statement sugar: `elseif` — as a **real, flat n-way branch construct**, not sugar for nested `if`/`else` (§6, reversing §4.3's current text) — `break`/`continue` (§4.6), compound assignment `:+ :- :* :/` (§4.2), `++`/`--` (§4.2a). No `switch`/`match` — considered and rejected, redundant once `elseif` is a real n-way branch. | Pure desugaring plus one semantic reversal, no new types — deliberately left out of `v1.0.6` (its own note) since it has no dependency relationship to that batch. |
| `v1.1.3` | **Done, 2026-08-31 (including based-form).** Floating point: `float32/64`, `ufloat32/64`, literals, `+ - * /`, comparisons incl. NaN, `**` (exponent, negative-exponent sign bug found and fixed the same day — see the `**` writeup below), `_/` (root, desugars to `**`) (§2.4, §3.2) — **plus** based-form float literals (§6): `based_form ::= digit+ "n" value_digit+ "." value_digit+ (exponent)?` -- the fraction is MANDATORY (unchanged from the original design: both the integer and fractional value-digit runs always have to be written out), only the exponent is optional; exponent marker `p`/`P` for base 16 (digit-alphabet collision with `e`/`f`), `e`/`E` otherwise, always plain-decimal digits, and the exponent CAN be negative (`2n1.0e-2` = 0.25). `16nFp3` (an exponent with no fraction at all) is deliberately NOT a float literal -- it lexes as based-form INTEGER `16nF` followed by an unrelated `p3` token, a parse error in any real expression position (an earlier same-day attempt made this legal by decoupling the exponent from the fraction entirely; reverted per explicit correction -- the fraction has always been required and stays required). Implementation reuses bases 2/8/16's own power-of-two property (`digits * base^exp` is an exact BIT SHIFT there, `based_float_to_bits`) rather than needing arbitrary-radix decimal-style scaling; base 10's based form reuses the plain-decimal path outright. Also found and fixed a real, independent lexer bug the float extension exposed: based-form value-digit scanning always accepted the full hex alphabet regardless of the declared base, which silently swallowed base 10/8/2's own `e`/`E` exponent marker as one more mantissa/fraction digit (`10n9.5e2` would otherwise never reach the exponent at all, `e` always consumed as a bogus extra fraction digit first) -- value digits are now restricted to what's actually valid for the declared base (`is_value_digit_for_base`), the ordinary convention every other language's based-integer literals already follow. **Fractional-exponent `**`/`_/`, also done, 2026-08-31**: a genuinely non-integer exponent (`x ** 0.5`, and `_/`'s own desugared `x ** (1.0/n)` for any n other than +-1 — meaning `_/` was NEVER actually correct at runtime before this, only ever silently wrong once a real fractional exponent reached the old truncate-via-fptosi path) now computes a real `pow(x, y) = 2^(y*log2(x))`, built from scratch (`gen_log2_f64`/`gen_exp2_f64`/`gen_float_pow_frac`, Codegen.ptl): IEEE-754 bit tricks extract x's own exponent/mantissa with no division, a 10-term atanh series covers log2 of the [1,2) mantissa, a 13-term Taylor series covers 2^f of the [0,1) fraction, and the integer part of the exponent folds back in as an exact bit-shift -- lands within 1-2 ULP of the true double-precision result (checked against Python's own `**` first). Only used once the exponent is confirmed non-integer (computed branch-free, both paths always run, `select`ed on that check) -- an integer-valued exponent still goes through the older, exact multiply-loop path, no reason to approximate when an exact answer is already cheap. `x < 0` with a fractional exponent yields a quiet NaN (mathematically undefined, matching `pow`'s own standard convention); `x == 0` follows the ordinary 0.0/+inf convention by sign of the exponent. Two real, independent bugs found and fixed getting here: (1) a large decimal constant (`ln(2)`/`1/ln(2)`, ~16-17 significant digits) written directly as a literal hit this exact compiler generation's own confirmed front-end hang bug (mask32()/inf_exp_bits()'s own long-standing workaround) -- fixed by building both bit patterns from small (<16) literals, nibble by nibble, same technique those existing helpers already use; (2) `_/`'s own desugaring (`n _/ x == x ** (1.0/n)`) built its `1.0` constant as a synthetic FLOAT_LIT with no real source text behind it, and Codegen's ordinary float-literal path always reads a literal's VALUE from its own source text -- silently parsed as `0.0` instead of `1.0`, so `2.0 _/ 4.0` was actually computing `4.0 ** (0.0/2.0)` (i.e. `4.0**0.0` = 1.0) the whole time, not `4.0 ** 0.5`. Fixed via an explicit synthetic-literal marker (`op_type := 999` on that one node) Codegen checks for before ever touching source text. | Self-contained type family; reuses `as` from `v1.0.6`. The based-form extension rides on the same lexer machinery, no reason to split it into its own step. |
| `v1.1.4` | `main(argv, argc)` two-parameter form; atomic-only `main` return type, compiler-enforced (§6.3). | Needs `**char`/pointer-array understanding from `v1.0.6`'s pointer arithmetic; deliberately not pulled into `v1.0.6` itself (its own note) since `@autoload` already covers Edsger's own near-term file-resolution needs. |
| `v1.1.5` | `ref` parameters (§5.3a) — **minus** the misleading "may not also be a composite type" note (§6: deleted outright, since a parameter being both `ref` and by-value was never reachable to begin with — there's no syntax to mark by-value explicitly). | Independent of the above; a calling-convention addition, not a type addition. |
| `v1.1.6` | Operator overloading (§5.4) — **explicitly confirmed** (§6): the two operands of an overloaded operator need not be the same type (`operator ==(a: PointA, b: PointB)` is legal); §5.4's own "parameter-type pair" wording already implied this, now stated outright. | Needs nothing new beyond ordinary function-checking machinery. |
| `v1.1.7` | Array **broadcast-init and broadcast-assignment** (reference §4.1/§4.2): a single expression whose type exactly matches an array-typed `mut`/`const`/`lvalue`'s own element type — a scalar, **or a struct exactly matching an array-of-that-struct's element type** (`mut pts : Point[4] := p;`, not scalar-only) — as a `decl` initializer or a plain `:=` right-hand side, coerced/copied exactly once and that one value stored into every element (never re-evaluated per element). Already real, working v1 behavior once — Stage 1's own pre-rewrite proof of concept implements both the scalar and the struct-source shape, at both decl-init and assignment (`v1.0.3`'s own composite work; the struct-source shape was itself a mid-implementation discovery there, cross-checked directly against `Hoare/src/sema_stmt.asm`'s `check_array_broadcast_compatible` after an initial, too-narrow "scalar only" assumption) — but never carried into Edsger's Sema/Codegen: `v1.0.6`'s composite-type round has no broadcast path of any kind. A source whose type doesn't exactly match the element type must be a codegen/Sema error, not a silent miscompile (see "Tracked checkpoint," below, for the GEP-index-shape bug this exact gap already caused once). | Small and fully self-contained — depends only on `v1.0.6`'s existing array-type support. |
| `v1.1.8` | **Pointer/type-system tightenings (§6)**: pointer-arithmetic `+` becomes non-commutative (`p + n` valid, `n + p` a type error — `i[p]` no longer means anything, `p[i]` unaffected); struct layout's default changes from packed to natural/ABI alignment (real Codegen impact: `Edsger_v0/src/modular/Edsger/Codegen.ptl` stops emitting `<{ ... }>` packed struct types); `sizeof`/`lengthof` default (unanchored) type becomes `uintptr`, not bare `uint`, and a value that doesn't fit an explicitly-anchored narrower type is a hard compile error, not a warning; a compiler warning (not an error) when a hand-written anchored numeric literal overflows its own anchor's implied width. | Grouped: none of these interact with each other, but all are small, self-contained type-system/codegen corrections with no dependency on anything else in this phase. |
| `v1.1.9` | **Text handling (§6)**: a real, native `string` type (a string literal anchors to either a fixed `char[N]` or a real `string`, same anchor family as numeric literals); `rune`/`rune_string` for UTF-8 — `rune` itself lives in `std` (`struct rune { bytes : uint8[4]; }`, original UTF-8 bytes by value, no pointer, no length field), but the lexer gains two core mechanisms for it: a multi-byte `'...'` literal becomes an untyped constant restricted to the char/rune family (never a plain integer type), and string-literal decoding extends to per-code-point `rune[N]` array literals via the same string-anchor mechanism. | `string`/`rune` share the same literal-anchoring extension to §3.7/§1.5; sequenced together since one lexer change (multi-byte-literal handling) serves both. |
| `v1.1.10` | Function types, **non-generic**: `(a : int, b : int) -> int`, a `pure` variant (`pure (a : int) -> int`), always a reference to an existing *named* function — no anonymous/lambda functions or closures anywhere in v1 (§6: a captured-by-reference local outliving its stack frame is exactly the hazard the memory-safety model below rules out; reasoning about an unknown callback formally needs higher-order specs v1's contract system doesn't have). `->` reused deliberately for the return-type separator despite also meaning pointer-dereference (below) — no grammar ambiguity, purely positional (type position vs. expression position), and simpler than reusing `:`. | Self-contained type-system addition; deliberately excludes closures so it never touches the memory-safety design (`v1.3.n`) at all. |
| `v1.1.11` | `->` as implicit pointer dereference (`p->field` for `(*p).field`), postfix, same precedence tier as `.`/`[]`/`()`. Pointer-to-const: `const` gains a second position in a pointer type (`*const T`, "pointee is const", vs. today's `const p : *T`, "binding is const") — reuses the existing keyword, no new one. | Both are small, self-contained pointer-syntax additions; sequenced after function types since both also touch `->`/pointer-type parsing. |
| `v1.1.12` | **Module system overhaul (§6)**: file discovery changes from "symbol name → filename" to "namespace path → directory, scanned for the symbol" (closes the "one file per symbol" default that made a real many-function module only work by accident, via flat visibility); new `@shadow` directive (real file-level symbol/sub-namespace override, `verified`/`unverified`-aware, `\Main`-only); symbol resolution becomes genuinely namespace-scoped (Sema builds a real per-namespace symbol table, closing today's "effectively flat and global" gap); namespace-level `use` gains `as` aliasing; new `::` separator (`\` for namespace segments, `::` for "everything after this is a symbol name," used in both a bare individual-symbol `use` and in-code prefixed access) — considered and **rejected** a namespace/symbol-name collision restriction, since `::` vs. `\` already disambiguates without it. **Also where the error-reporting discipline (above) first actually lands**: since Sema's symbol table is already being rebuilt from scratch here, it's built to accumulate every error it finds (unresolved symbol, ambiguous `use`, duplicate declaration, ...) rather than stopping at the first one, and the Parser gains real panic-mode synchronization at the same time, needed anyway once a file-discovery error partway through one `use` shouldn't block finding syntax errors elsewhere in the same file. **The Sema-accumulation half of this was pulled forward and delivered 2026-08-31** (see "Implemented: Sema multi-error accumulation" below), driven by the user's own explicit IDE-diagnostics goal rather than waiting for the rest of this row's own module-system work — the module-system pieces themselves (`@shadow`, `::`, namespace-scoped resolution) were already independently in place before that pull-forward, confirmed via this same round's black-box testing. | The single largest item in this phase — touches file discovery, Sema's symbol table, and lexer/parser grammar together, so it's sequenced as one step rather than split, to avoid half-migrating the module system. |
| `v1.1.13` | Nested block comments (`/* */` gains real nesting — depth counter, matches OCaml/SML/Rust/Swift/D rather than C's non-nesting behavior; a `*/` that would take the counter negative is a lexer error, not reinterpreted as `*`/`/`). | Purely lexical, no dependency on anything else in this phase; sequenced last among the small items simply because it was the last one reviewed. |
| `v1.1.14` | Self-hosting closure, phase-1 checkpoint: Edsger recompiles itself (Hoare → Edsger₁ from source; Edsger₁ → Edsger₂ from the same source; Edsger₂'s output agrees with Edsger₁'s) against the **full** syntax surface above, full regression against every existing fixture, tagged `edsger-vX.Y.Z` release, updated language reference. **The core technical fixed point is now proven (2026-09-02, see "Achieved: build/codegen self-hosts" above)** — `build/codegen` genuinely recompiles a `::`-import-qualified copy of its own source, generation 2 passes the full fixture suite and agrees byte-for-byte with generation 1 on a second self-compile — but this is on a SEPARATE copy (`src/modular_selfhost/`), not yet the default build path, and the full regression/tag/reference-update discipline this row also promises hasn't run against it yet. | The actual bootstrap goal (`Stage1/README.md`'s opening line) for this phase — only meaningful once the phase's full surface exists, since Edsger's own source will by then be free to use most of it. |

*(Documentation-only items from §6 — no compiler behavior, so no step
number: removing the misleading `ref`-parameter note above already has
one, but the `std` naming convention note and the `sys_exit`/
`sys_exit_group` naming swap are just recorded facts for whenever
`std` and this table's own prose respectively get written — see §6.)*

### Generation `v1.2.n` — polymorphism (new phase, added 2026-08-29)

Reverses the earlier "generics deferred to Noam alongside OOP" call —
see §5. Closes the same way: self-hosting recompile, regression,
release, updated reference.

| Version | Adds | Why here |
|---|---|---|
| `v1.2.1` | Generic functions, monomorphized (§6): a type parameter list `<T, ...>` on a function declaration only (never at a call site — no C++-style angle-bracket ambiguity, since a declaration is never expression-parsing context); ordinary calls infer every type parameter from the arguments; a type parameter appearing **only** in the return type makes the turbofish (`::<T>`) mandatory at **every** call, including one assigned straight into an explicitly-typed `mut`/`const` — deliberately never inferred from surrounding/expected-type context, so Sema only ever needs forward inference from arguments or an explicit turbofish, never expected-type propagation through arbitrary expressions. The compiler tracks every distinct instantiation actually used and Codegen emits one specialized LLVM function per instantiation — no runtime dispatch, consistent with the language's existing "no hidden runtime cost" precedent everywhere else. | Needs nothing from `v1.1.n` specifically, but sequenced first in this phase as the simpler of the two polymorphism features. |
| `v1.2.2` | Generic structs, monomorphized (§6): `struct Vector<T> { data : *T; ... }`, instantiated as an ordinary type (`Vector<int32>`) — always type position, same no-ambiguity reasoning as function type parameters. Composes with `v1.2.1` naturally (a generic function can take/return a generic-struct-typed parameter, one shared `T`). Explicitly confirmed: multiple type parameters need not resolve to distinct concrete types (`Dictionary<int32, int32>` is valid). Motivating case: `Edsger_v0`'s own `Dynamic` module (`DynBytes`/`DynNodePool`/`DynTokens`/`DynSymbols`/`DynBindings`) — five hand-duplicated growable-buffer structs that could become one `DynArray<T>` once this lands. | Depends on `v1.2.1`'s own monomorphization machinery; not attempted first since function generics are the simpler case to get right. |
| `v1.2.3` | Diagnostic-quality requirement (§6), applying to both rows above: a monomorphization failure must report **both** the triggering call/use site (file:line — where the user actually needs to fix something) **and** the specific line inside the generic definition where the failure occurs, plus the generic entity's name and the concrete type(s) it was instantiated with — explicitly modeled on Rust's own two-location template/generic diagnostics, explicitly **not** on C++'s notoriously unreadable, deeply-nested template error messages. | Not a separable feature — a cross-cutting quality bar for `v1.2.1`/`v1.2.2`'s own error paths, called out as its own row so it isn't silently skipped. |
| `v1.2.4` | Self-hosting closure, phase-2 checkpoint, same discipline as `v1.1.14`. | Closes this phase the same way every phase closes. |

**Type classes (bounded/constrained generics) are explicitly not
scheduled above — but must still be explicitly decided, one way or the
other, before v1 is considered finished** (§6, the user's own explicit
instruction): a real, materially larger design layer (bound
declarations, constraint checking, coherence rules) on top of plain
generics, deliberately set aside during this reorganization rather
than guessed at. Whoever closes out `v1.2.n` needs a row here — even
if that row just says "decided: no" — not silence.

### Generation `v1.3.n` — Why3-integrated verification and safety

The contract system, static verification, and heap-memory safety,
grouped together because all of it is either directly Why3-driven or
a direct prerequisite for what is. Closes the same way as every other
phase.

| Version | Adds | Why here |
|---|---|---|
| `v1.3.1` | Verification contracts, part 1: grammar, all seven contextual keywords (`requires`/`ensures`/`invariant`/`decreases`/`old`/`result`/`last`), full semantic validation (§7.1–§7.2, §7.6–§7.6b, §8.1) — **plus** (§6): `decreases` becomes mandatory on **every** recursive function, not just `pure` ones (symmetric with `while`'s own existing mandatory-`decreases` rule); a separate function-level `invariant` concept was considered and **rejected** — a function's own `requires`/`ensures`, used inductively with `decreases` as the well-founded measure, already is the complete recursive-correctness proof obligation in the Why3/Hoare-logic tradition this language follows, matching how Why3 itself has no function-invariant concept either. Zero runtime cost — a normally-compiled program emits no contract code at all. | The bulk of the contract system's complexity isolated from codegen risk; everything from `v1.1.n` needs to exist first since contract expressions can mention any of it. |
| `v1.3.2` | Verification contracts, part 2: the opt-in checked-build codegen mode (§7.3–§7.5) — runtime assertions at every specified checkpoint, halt-with-diagnostic on failure. | Split from `v1.3.1` deliberately: parsing/checking a contract correctly and *emitting code* for one are separably testable, and this is the riskier of the two. |
| `v1.3.3` | Static verification: the Why3/WhyML translation path and `postulate verify` tool (§7.8) — modular, axiom-per-`use`d-contract, `verified`-prefix-aware, incremental per `v1.4.n`'s own shadow cache. Also where the cache's own remaining open questions (`.proof` validity relative to `unverified`-trusted axioms; a compiler-generation/build-identity component in the cache key) get resolved. | Needs `v1.3.1`'s contract grammar/semantics; built as a separate tool for SEQUENCING reasons only (it can land after everything the default pipeline needs, since the `v1.3.n` contract/Why3 machinery doesn't exist until this phase) — **not the intended final relationship between `edsger` and verification** (correction, 2026-09-02, see [[project-postulate-overview]]'s own note on this): the target end state is that a real Postulate binary is always verified, with a failed proof obligation being the same class of hard, blocking error a type error already is, not a skippable step. Only genuinely runtime-cost-bearing diagnostics (`v1.3.2`'s checked-build assertions, `v1.3.4`'s bounds-checking build) are meant to stay opt-in forever. |
| `v1.3.4` | Bounds-checking diagnostic build (§2.7b) — array indexing checked against `lengthof` in an opt-in build. | Same opt-in-diagnostic-build mechanism `v1.3.2` already built; reuses it rather than inventing a second one. |
| `v1.3.5` | **Compiler-enforced heap memory safety** (§6, the largest single item in this phase): one new type qualifier, `own *T` (owning pointer, vs. plain `*T`, now explicitly non-owning/observing), plus fully-automatic compiler-inserted verification, never programmer-written contracts — a single, address-keyed ghost map (`valid : address -> bool`) the compiler's own Why3 translation maintains and checks at every allocation, free, and dereference. Linear consumption of `own *T` enforced on every control-flow path (freed, returned, passed on, or stored into an `own *T` field — never left unconsumed or overwritten). A plain `*T` is verified as truly non-owning automatically too (never freed, never retained past its call) — the same check that also catches classic stack-pointer escape for free, and (`own` typed only by the allocating `std` wrapper, never by `&local`) can never apply to a stack address by construction. Composes with pointer-to-const (`v1.1.11`): `own *const T` is coherent. Casts (§6, decided 2026-10-28): an `as` with `own` on either side is a compile error (forged ownership, leaked ownership, and `own *T as own *U` too, which nothing procedural needs); observers come from `&*h`, not from a cast. Closes the use-after-free gap a leak/double-free-only design would leave open, since `valid` is keyed by address, not by which pointer value/type refers to it. Explicitly flagged for precise definition at implementation time, not guessed now: exactly what "stored somewhere that outlives the call" means for a struct field / global table / handed to another function. | Depends on `v1.3.3`'s own Why3 pipeline directly — this is the pipeline's own memory-model instrumentation, not a separate mechanism bolted alongside it. Rejected alternatives (full Rust-style borrow checking; a pure hand-written-convention predicate) are recorded in §6, not repeated here. |
| `v1.3.6` | Adversarial test coverage (§6): deliberate fixtures that leak allocated memory on purpose and deliberately issue a use-after-free, expecting the compiler to **reject** them — not a "does it compile" smoke test, a confirmation that `v1.3.5`'s guarantees actually hold. | Only meaningful once `v1.3.5` exists; the user explicitly asked for this once Edsger's final v1 exists. |
| `v1.3.7` | Self-hosting closure, phase-3 checkpoint, same discipline as `v1.1.14`/`v1.2.4`. | Closes this phase the same way every phase closes. |

### Generation `v1.4.n` — a compiler capability, not a language feature

Not new v1 *syntax* — this phase changes what Edsger the *tool* can do,
requested explicitly as its own generation because it's a genuinely
separate concern from the three phases above.

| Version | Adds | Why here |
|---|---|---|
| `v1.4.1` | Edsger can compile a **library unit**: no `main` required, output is a real object/binary meant for **dynamic linking**, not a standalone, statically-linked executable (§6.3's `_start`/`ld -static -no-pie` path stays the *default*, `main`-having case; this is a second, explicit mode). **Ships with** §6's type-identity marker symbols (a purely build-time check with zero bytes and zero relocations in static/freestanding images; one slot plus one load-time relocation per module and external type when dynamically linked) **and with** the itemized dynamic-linking cost statement §6 requires in the reference — see the cross-file-mismatch entry. | Prerequisite for the `.pto` generation below — a `.pto` describes a compiled unit's own public interface, which presupposes compiling something that isn't necessarily a whole, linkable program. |
| `v1.4.2` | `.pto` generation: Edsger emits a compiled unit's own public interface (types, function signatures, contracts) as a `.pto` file, the same artifact shape `temp/Edsger-cache-system.md`'s own "Shadow Cache" sketch and `postulate_v1_language_reference.md` §6.2c's caching design already assume exists. | Needs `v1.4.1`'s no-`main` compilation mode — a `.pto` is exactly the interface of a library unit. |
| `v1.4.3` | The shadow cache itself (`temp/Edsger-cache-system.md`'s design, reused rather than reinvented): a `.pst_cache/` (or equivalent) tree keyed by **content hash**, not timestamp, storing each compiled unit's `.pto` (interface), `.proof` (Why3 verification cache, `v1.3.3`), and `.hash` (source + dependency-interface hashes) — recompiling (and, separately, re-verifying) only the units whose own hash or whose *interface*-hash-relevant dependencies actually changed since the cache was last written. This absorbs and completes what the original plan's own `v1.1.1` ("skip recompiling an unchanged module") was reaching for, now built against the real `.pto`/`.proof` artifacts this phase produces rather than attempted early, before those existed. | Depends on `v1.4.2` (needs `.pto` to exist as the thing being cached) and `v1.3.3` (needs `.proof` to exist as the other thing being cached) — this is why it's sequenced in its own late phase rather than attempted right after the rewrite, unlike the original plan's own `v1.1.1` guess. |
| `v1.4.4` | **Generalize the syscall interface, breaking its current platform lock-in** (flagged 2026-08-31, during the `-O`/`opt` discussion above, once it surfaced how much of the pipeline already silently assumes one exact platform): today, `extern function`'s "fixed, closed list of symbol names" (§5.2) is raw Linux x86-64 syscalls only — hardcoded syscall numbers, Codegen's `gen_syscall_extern`/`is_syscall_safe_type` lowering straight to an inline-asm `syscall` instruction under the Linux SysV syscall register convention, and a single `-mtriple=x86_64-unknown-linux-gnu` hardcoded directly into the `edsger` CLI script rather than read from anywhere. Replace this with a portable OS-primitive layer: programs keep calling the same `extern function` names/signatures they already do (`sys_read`/`sys_write`/`sys_mmap`/... or a renamed equivalent), but Codegen picks the actual lowering per target — raw syscall instruction plus its own per-architecture number table for platforms that have a stable raw-syscall ABI (Linux x86-64 today, Linux ARM64 as the first real second target), and a libc/platform-call-based lowering for platforms that don't expose one at all (macOS/Windows have no stable raw-syscall interface; everything goes through `libSystem`/Win32 instead) — selected from an actual target triple threaded through the CLI, not baked in once at a single call site. | Same "compiler capability, not language feature" character as the rest of this phase — the `extern function` surface a program writes against doesn't change, only Codegen's backend-selection logic does. Sequenced here (not earlier) because it directly builds on `v1.4.1`'s own no-`main`/non-`-static`-executable compilation mode, which already has to stop assuming there's exactly one linkable-executable shape — a portable target-triple concept and a portable syscall-lowering table are the same underlying problem surfacing twice. Deliberately **not** pulled into the current generation: this is an architecture change orthogonal to everything `v1.1.n`–`v1.3.n` are actually trying to land, and the concrete trigger for writing it down now was noticing the `-mtriple` hardcoding while wiring up `opt`, not a present need to act on it. |
| `v1.4.5` | Self-hosting closure, phase-4 checkpoint, same discipline as every earlier phase's own closing row — plus confirming the shadow cache itself correctly skips recompiling/re-verifying Edsger's own unchanged modules on a repeat self-compile. | Closes this phase, and this plan's originally-scoped four generations, the same way every phase closes. |

### Decided checkpoint: struct-field layout (resolved 2026-08-29)

`v1.0.3`'s composite sub-pass represents struct fields packed, with
zero padding between them — matching v0's own language-level layout
guarantee exactly (`postulate_v0_language_reference.md` §2.6) via
LLVM's native packed struct type. This was originally left as an open
placeholder here ("explicitly not decided now"), to make sure it got a
real look before `v1.0.6` closed out the still-single-file
proof-of-concept era rather than being silently carried forward as
permanent — it has now been looked at and decided:

**v1's default struct layout changes from packed to natural/ABI
alignment.** Most target ABIs (POSIX included) expect aligned struct
layout; packed was only ever v0's own choice, not a requirement v1
needs to inherit. The compiler is free to reorder fields to minimize
padding (the language does not guarantee declaration order = memory
order once this lands). **Packed layout itself doesn't disappear from
the roadmap** — v2/Fothi (bare-metal, raw hardware layout — see
`project_postulate_roadmap.md`'s own Fothi scope) brings it back as an
explicit, opt-in annotation on a `struct`, never the default there
either.

**Done, 2026-08-30, in `Edsger_v1/src/modular/`** (the v1.1.n rewrite's
own copy — see that plan section below): `Codegen.ptl`'s `gen_struct_
types` now emits a plain, natural-alignment LLVM struct type (`{ ... }`,
no angle brackets) instead of the old packed `<{ ... }>` form. Field-
reordering-for-minimal-padding landed alongside it, in `Sema.ptl`'s own
`compute_struct_size` (v1.1.13): a struct's own FIELD_DECL chain is
sorted once, in place, by descending alignment (ties broken by
descending size, then original declaration order for determinism) —
provably optimal padding-wise whenever every alignment involved is a
power of two, which is always true here. The reordering is a single
in-place relink of `first_child`/`next_sibling`, so every existing
consumer (Codegen's own field-type emission, GEP-by-position, STRUCT_
LIT's by-name field lookup) picks it up with no further change, since
field access is always by name in this language, never by position.

**Opt-out keyword, decided 2026-08-30, not yet implemented:** a
`struct` that needs its declared field order preserved exactly (memory-
mapped I/O, wire formats, FFI/ABI-fixed layouts) will be markable
`ordered struct Name { ... }` — an adjective prefix matching the
existing `mut`/`const`/`pure`/`ref` modifier style, chosen specifically
because it says exactly what it does (fields stay in the order
written) without overloading a term already used elsewhere (`direct`
and `sequence` were both considered and rejected: `direct` reads as
memory/addressing-related without a name of its own to justify that,
and `sequence` is a noun where every other modifier here is an
adjective). **Implementing `ordered` itself is out of scope for the
v1.1.n rewrite** — per `project_postulate_roadmap.md`'s own Fothi
scope, it belongs to v2/Fothi alongside packed layout's own opt-in
return, since both are bare-metal/hardware-layout concerns; this row
only fixes the NAME so Fothi's own design doesn't have to re-litigate
it later.

### Resolved checkpoint: extern/syscall calls and `_start`

**Done, 2026-08-28** — originally tracked here as an open gap (kept
below as the historical record of what was missing and why, and as the
technique reference the actual implementation followed). `v1.0.6`'s own
Module 4 (Codegen) description above says it emits LLVM IR "reusing and
extending `v1.0.2`/`v1.0.3`'s existing emission logic" — true for
scalar/composite/pointer codegen, but Edsger's `codegen.ptl` had never
implemented the one piece of `v1.0.2` that made a *compiled program*
itself runnable: an emitted entry point and an exit syscall. Every
Edsger program compiled to a `define ... @main(...)` and nothing else —
no `_start`, no way to call `extern function sys_write`/`sys_exit`/etc.
at all, and consequently no way to link a compiled program into a
binary that did anything observable or even exited cleanly. Fixed by
adding, to `codegen.ptl`: `gen_start` (emits a real `define void
@_start()` for whichever file declares `main`, per the technique below),
`gen_syscall_extern`/`gen_raw_syscall`/`syscall_number_for`/`is_syscall_
safe_type` (back each of the twelve whitelisted `extern function`s with
a real inline-asm syscall wrapper instead of an unresolvable `declare`),
and a fix to `gen_call` itself, which had been unconditionally rejecting
any callee that wasn't a plain `FUNCTION_DECL` — silently dropping a
call to an `extern function` from the output entirely even once its own
wrapper existed. `Edsger_v0/edsger` now links by default (`ld -static
-no-pie -e _start`), exactly like `Hoare/hoare` already does. Verified
end-to-end, not just unit-tested: a real program calling `sys_write`/
`sys_mmap`/`sys_munmap`/`sys_gettid` compiles, assembles, links, and
**runs** correctly (real stdout output, correct exit code) via
`Edsger_v0/Dockerfile.release`'s own release image — new fixture `Edsger_v0/
tests/codegen_cases/codegen_test_09_extern_syscalls.ptl`.

This was found while building `Edsger_v0/edsger` (the CLI script mirroring
`Hoare/hoare`) and while deleting the now-superseded `postulate_stage1_
v1_0_2_llvm_backend_design.md`/`postulate_stage1_v1_0_3_composites_
design.md`, which had already worked out the exact technique once for
the pre-rewrite proof of concept — preserved below rather than only in
those now-deleted files:

- **Raw syscalls have no LLVM intrinsic** — each of the whitelisted
  `extern function`s (§5.2's table: `sys_read`=0, `sys_write`=1,
  `sys_close`=3, `sys_exit`=60, `sys_openat`=257, standard Linux
  x86-64 numbers) needs to be emitted as a `call` to an inline-asm blob
  with register-constrained operands — the standard LLVM idiom for raw
  syscalls (the same technique e.g. Rust's and Zig's own freestanding
  raw-syscall paths use), and the only realistic option short of
  linking a separate hand-written stub object:

  ```llvm
  ; sys_write(fd, buf, count) -> i64
  %ret = call i64 asm sideeffect
    "syscall",
    "={rax},{rax},{rdi},{rsi},{rdx},~{rcx},~{r11},~{memory}"
    (i64 1, i64 %fd, i64 %buf, i64 %count)
  ```

  (`1` is `sys_write`'s own syscall number, loaded into the `rax` input
  constraint directly as an immediate — `rax` is both an input, the
  syscall number, and the output constraint, the return value, matching
  the real `syscall` instruction's own behavior. `rcx`/`r11` are marked
  clobbered because `syscall` itself overwrites them, an architectural
  fact, not a convention choice; `~{memory}` prevents `llc` from
  reordering surrounding memory operations across the call.)
- **`_start` becomes a plain `define void @_start()`**: calls `@main`,
  then performs the exit syscall inline-asm above with `main`'s return
  value (`0` for a `void` main), then `unreachable`. No `@main`/libc/
  crt0 convention needed — this is what lets `edsger`'s own link line
  stay exactly `ld -static -no-pie -e _start -o out out.o`, no libc
  involved, mirroring `hoare`'s own link line precisely. `_start` never
  reaches a `ret` (the process exits via the
  syscall, not by returning), so any prologue `llc` may still emit for
  it is dead code that never executes — harmless, not worth suppressing.
- **`main`'s own declared return width, not an assumed one** — `_start`
  must call `@main` at whatever width `main` actually declares (`void`
  or any atomic type, reference §6.3), zero/sign-extending the result to
  `i64` before the exit syscall only if it isn't already 64 bits wide
  (the exit syscall's own observable exit code only depends on the low
  8 bits regardless, so `zext` is fine unconditionally here, no need to
  branch on `main`'s own signedness).
- **A concrete bug shape to watch for, already hit once**: the old
  proof of concept's own array codegen initially reused the same
  `getelementptr` suffix piece for both "a runtime-computed element
  index" (`i64 0, i64 %v2`) and "a compile-time-constant element
  position" (`i64 0, i64 2`) — conflating the two produces
  syntactically valid-looking IR that compiles cleanly but fails
  `llc`'s own verifier (`'%vN' defined with type 'ptr' but expected
  'i64'`) the moment it's actually assembled, not at Postulate-level
  compile time. Edsger's own `codegen.ptl` already avoids this
  particular shape (`gen_member_addr`'s constant-index GEPs and the
  runtime-indexed array branch in `gen_addr` are two textually distinct
  code paths, never sharing a "reuse the dynamic-index piece with a
  literal appended" shortcut) — noted here so whoever adds syscall
  codegen knows the failure mode to watch for if a similar shortcut
  looks tempting there too, not because Edsger has this bug today.

Landed as a direct fix to `v1.0.6`'s own Codegen module (above), not a
new `v1.1.n` step — this was completing that module's own original,
already-scoped intent, not adding new v1-language surface.

### Root-caused and fixed: the "large literal hangs the compiler" bug (2026-08-31)

Real, user-facing, and had been merely worked around (never actually
diagnosed) every time it came up earlier in this same session: an
ordinary literal like `mut x : uint64 := 5000000000;`, written in
someone else's Postulate PROGRAM (not Edsger's own source), made
`edsger` itself hang compiling it — empirically confirmed still
running past 20 seconds (`timeout 20` killing it) before this fix, 26ms
after. Root cause: `int64_to_uint64`/`uint64_to_int64` (`Sema.ptl`/
`Parser.ptl`) were both O(n) COUNTING loops (`while (steps>0) {
result+1; steps-1; }`) — not O(digit count), O(the literal's own
VALUE) — and `Parser.ptl`'s own `parse_array_size`/the general INT_LIT
parse path both run every literal's computed value through exactly one
of these on every single parse, unconditionally. Nothing to do with
lexing/parsing text itself (already O(digit count), always fast) —
purely this one conversion step, applied to a value that had already
been computed correctly and efficiently by `compute_int_value` one
line earlier.

Fix: both functions are now a single-line `n as uint64`/`n as int64` —
int64 and uint64 are both plain 64-bit `i64` at the LLVM level (no
separate signed/unsigned integer type there), so `gen_cast`'s own same-
width branch already treats this pair as a complete no-op cast (`sw ==
dw` → `return src_op`, no instruction emitted at all) — an O(1) bit
reinterpretation was available the entire time via ordinary `as`;
nobody had tried it. Incidentally also closes a second, latent bug the
old loop had: for a NEGATIVE `n`, `steps > 0` was false immediately, so
`int64_to_uint64` always silently returned 0 instead of `n`'s own
two's-complement-reinterpreted (large) uint64 value — never observed
triggering in practice (no call site seems to have passed a negative
value), but `as` doesn't have the bug at all regardless of whether it
was ever hit.

**Where exactly this lineage of hacks is legitimate vs. leftover** (the
user's own explicit request to sort out, once the fix above surfaced
just how far back this pattern actually goes): a `grep` across the
whole repo found the identical counting-loop shape in EVERY generation
back to `Stage1`, and in every Edsger v0/v1 single-file historical
snapshot (`codegen.ptl`, `sema.ptl`, `parser.ptl`, `lexer*.ptl`,
`codegen_selfhost.ptl`) — but only two things actually matter for
whether it's fixable:

- **Compiled by Hoare → the loop is genuinely required, not a stylistic
  leftover.** Confirmed directly (not assumed): feeding Hoare a file
  using `x as uint64` fails with `parse error: ... found IDENT as` —
  Hoare's own lexer doesn't even tokenize `as` as a keyword. Every file
  Hoare compiles (`Stage1/src/*`, every Edsger-generation single-file
  snapshot including `codegen_selfhost.ptl` — `Edsger_v0/scripts/
  build.sh`'s own stage 1) has no alternative and correctly keeps the
  loop. This includes `codegen_selfhost` itself: it's the tool that
  compiles the REAL modular source (stage 2 of both Edsger_v0's and
  Edsger_v1's own `build.sh`), but `codegen_selfhost` itself is built
  BY Hoare, so its own internal `uint64_to_int64` (baked into the
  already-compiled binary) still does the slow counting loop whenever
  IT parses a large literal from ITS OWN input — this is exactly why
  `Edsger_v1/src/modular/Edsger/Codegen.ptl`'s own float-constant
  helpers (`mask32()`/`two_pow_32()`/`mask52()`/`inf_exp_bits()`/
  `bias1023_shl52()`/`pos_inf_bits()`/`qnan_bits()`/`ln2_bits()`/
  `inv_ln2_bits()`) still have to build large constants from small-
  literal bit shifts rather than writing them directly — confirmed by
  trying the obvious "replace codegen_selfhost with Edsger v0's own
  (now-fixed, dynamic-memory) `codegen` binary" swap, which segfaults
  outright on Edsger v1's real source (raising the stack limit doesn't
  help) — a separate, real bug of its own, not attempted further here.
  **This part of the workaround stays, correctly, as documented,
  reusable technical debt** — it isn't the bug this fix closes, it's a
  downstream consequence of a DIFFERENT binary's own copy of it that
  isn't practical to chase down today.
- **Compiled by an Edsger-generation tool (not Hoare) → no excuse,
  fixed.** This is the actual, real bug: `Edsger_v0/src/modular/Edsger/
  {Sema,Parser}.ptl` and `Edsger_v1/src/modular/Edsger/{Sema,Parser}.ptl`
  — the REAL, ACTIVE, currently-shipping compiler sources for BOTH
  generations — are compiled by `codegen_selfhost` (an Edsger-
  generation tool, NOT Hoare directly), which has supported `as` since
  `v1.0.6`. Two more instances of the exact same anti-pattern were
  found this same pass, once the search widened past just the two
  original functions: `int32_of_int_val` (`Sema.ptl`, both generations)
  and `byte_to_uint64` (`Codegen.ptl`, both generations, a `uint8 ->
  uint64` widening loop bounded at 255 iterations — never actually a
  performance problem, but the same needless hack, complete with a
  comment claiming "v0 has no cast operator" that was simply wrong for
  a file Hoare never compiles). All four functions, in both `Edsger_v0/
  src/modular/` and `Edsger_v1/src/modular/`, are now one-line `as`
  casts. Verified against the REAL, released binary of each generation,
  not just the fixture suite: `postulate-edsger-release` (Edsger v0)
  went from 15+ seconds (`timeout` killing it) to 26ms on the exact
  same `mut x : uint64 := 5000000000;` program; `codegen_cases` passes
  for both generations; `uint64::MAX`/`int64::MAX` literals compile
  correctly in milliseconds; every `**`/`_/`/based-form/rune smoke test
  from this session's own earlier work still passes unchanged.

This was the SAME root cause silently affecting the `**`/`_/`
implementation work above during its own development (large compile-
time constants like `mask52()`/`ln2`'s own bit pattern couldn't be
converted through these functions either — worked around there by
avoiding the conversion entirely, not yet knowing at the time that the
conversion itself was the actual, fixable bug in the files that
COULD be fixed).

### Root-caused and fixed: `DynNodePool`'s own pointer-invalidation segfault (2026-08-31)

Direct follow-up to the "replace codegen_selfhost with Edsger v0's own
binary" segfault noted (not chased down) in the entry just above — the
user explicitly asked for it to be found and fixed once it looked like
an independent bug, and separately asked for a full audit of every
`Dyn*` structure for the same class of issue before starting.

**Root cause, found via `gdb` (installed into the release image ad
hoc) against the actual crash, not guessed at**: `DynNodePool` grows
via `sys_mremap(..., 1)` (`MREMAP_MAYMOVE`) exactly like every other
`Dyn*` structure — but unlike every other one, its own access pattern
can't tolerate a relocating grow. `alloc_node` hands out a raw `*ASTNode`
for the CALLER to hold indefinitely (every tree link -- `first_child`/
`next_sibling`/`left`/`right`/`extra`/`symbol_ref`/`data_type` -- IS
exactly one of these, held for the rest of compilation), so the classic
"container reallocation invalidates existing pointers" bug applies
directly: `parse_func_block` (and every other block/list-building
function shaped like it) does `n := alloc_node(...)` once, then calls
`parse_decl_stmt`/`parse_stmt` repeatedly (each of which calls
`alloc_node` MANY more times for child nodes), then writes back through
the ORIGINAL `n` (`(*n).first_child := d;`) — if the pool needed to
grow (and relocate) anywhere in between, `n` is now a dangling pointer
into memory the kernel already unmapped or reused. Confirmed at the
instruction level: `gdb`'s crash-time disassembly caught `mov
%rcx,0x20(%rax)` (exactly `(*n).first_child := d`, offset `0x20` being
`ASTNode.first_child`'s own field offset) with `%rax` holding a
plausible-looking but already-invalid address. Small/simple inputs
(Edsger v0's own, smaller real source) never cross a chunk boundary
mid-construction and never observed this; Edsger v1's own real,
larger modular source (grown further still by this session's own
`**`/`_/`/based-form/rune work) reliably does.

**Audit of every other `Dyn*` structure, as explicitly requested,
before writing a single line of the fix** (`DynBytes`, `DynSymbols`,
`DynBindings`, `DynTokens` — all four also grow via relocating
`sys_mremap`): none of them are vulnerable, and the reason is the same
one line, confirmed by grep, for each — no `*Symbol`/`*LocalBinding`
local variable exists anywhere in either generation's modular source,
and every `DynBytes`-backed buffer (`append_byte`/`append_str`/
`append_slice`/`append_uint`, the output-IR buffer included) always
`ensure`s THEN indexes through a freshly-read `(*buf).ptr[i]` in the
same call, never through a pointer a caller cached earlier. `DynTokens`
is read the same way (`cur_kind`/`cur_tok` index `(*p).toks.kind[(*p).
tok_idx]` fresh every time). `DynNodePool` is architecturally different
from all four: its entire PURPOSE is handing out a stable address for
long-term retention (that's what a parse tree's own links are), so it's
the one structure where "read through a fresh index every time" was
never actually possible in the first place.

**Fix, per the user's own explicit choice between the two options
raised** (reserve-and-commit virtual memory vs. segmented/chunked, non-
relocating storage) — chunked: `DynNodePool` is now a linked list of
`NodeChunk`s (`{ ptr: *ASTNode; next: *NodeChunk; }`), each its own
`sys_mmap` call, created once and NEVER resized or moved again; growing
links a brand new chunk onto the tail instead of growing the existing
one (`dynnodepool_alloc`, replacing the old `dynnodepool_ensure` +
manual indexing `alloc_node` used to do directly). Every `*ASTNode` ever
handed out now points into a chunk that exists, unmoved, for the rest
of the process's life — the exact property the old design never had.
Applied identically to both `Edsger_v0/src/modular/Edsger/Parser.ptl`
and `Edsger_v1/src/modular/Edsger/Parser.ptl` (plus each generation's
own `main.ptl`, which no longer needs the retired `node_count` field —
chunk/allocation bookkeeping now lives entirely inside `DynNodePool`
itself). Verified: `codegen_cases` passes for both generations; every
`**`/`_/`/based-form/rune/large-literal smoke test from this session's
own earlier work still passes unchanged; and, most directly, the
`Edsger_v0/build/codegen`-compiles-`Edsger_v1`'s-real-source
reproduction that used to segfault now fails with an ordinary,
non-crashing `sema error` instead (the literal-anchoring gap fixed
immediately below).

**Raised, not yet scheduled**: the user's own observation that this bug
is a concrete illustration of exactly why `v1.3.n`'s planned heap-
memory-safety work matters, plus a specific idea worth remembering when
that design round actually happens -- consider letting a pointer be
explicitly INVALIDATED (not just freed), so a stale reference like the
one this bug produced could be caught by the compiler's own ownership
checking rather than relying on the underlying storage never moving.
Not designed here; `own *T`'s own linear-consumption model (`v1.3.5`,
above) is the natural place to weigh it against.

### Root-caused and fixed: `-N` (unary minus on a literal) not anchoring to a wider expected type (2026-08-31)

**Why this was missed for so long, the user's own explicit question**:
every occurrence of it THIS SESSION was treated as a quirk to route
around (`mut neg_exp : int64 := -1;` failing, worked around by writing
`0` then `neg_exp := neg_exp - 1;` instead; the `**`-negative-exponent
smoke tests built the same way) rather than recognized as a real,
independent Sema gap worth fixing on its own -- and it stayed invisible
to Edsger's own self-compile for an unrelated reason: `codegen_
selfhost`'s own (Hoare-lineage, structurally different) Sema doesn't
have the restriction at all, so `Sema.ptl`'s own `mut matched_rule :
int64 := -1;` (`resolve_path`) compiles fine THROUGH that tool even
though the exact same line fails against either generation's own freshly-
built, CURRENT compiler -- the divergence the `DynNodePool` entry just
above stumbled into and originally misread as a v0-vs-v1 difference.

**Root cause**: `UNARY_EXPR` (kind 147) was never itself one of the
"literal-shaped" kinds `is_literal_kind` recognizes (`INT_LIT`, `FLOAT_
LIT`, etc.) -- every anchoring call site (`check_expected`, covering
decl-init/assignment/return/if-while/call-args in one place; `BINARY_
EXPR`'s own left/right anchoring; array broadcast-init) gates on
exactly that check to decide "does this operand get `decorate_literal_
with_expected`'s context-aware treatment, or plain `decorate_expr`'s
context-free one" -- so `-1` always took the context-free path: the
inner `1` defaulted to `int32` (its ordinary, unanchored default) and
was negated as `int32` BEFORE ever being compared against whatever
wider type the surrounding context expected, guaranteeing a mismatch
for any target wider than `int32`.

**Fix**: a new `is_literal_expr(e)` (alongside the existing `is_literal_
kind(k)`, which only ever took a bare kind number and so couldn't
inspect a `UNARY_EXPR`'s own operand) recognizes `-N` too, and `decorate_
literal_with_expected` gained a matching `k == 147` branch: decorate
the INNER literal against the SAME expected type first (so `-1`
targeting `int64` anchors the `1` to `int64` before negating, not to
`int32`), then re-apply the exact signed-operand-only restriction
`decorate_expr`'s own ordinary (non-anchored) unary `-` already
enforces elsewhere in the same file -- an anchored `-1` targeting an
UNSIGNED expected type is still correctly a type error (kind 13,
`mut x : uint64 := -1;` stays rejected), the same way negating an
already-`uint64`-typed value already was; anchoring must never become a
backdoor around that established rule. Every `is_literal_kind` call
site that had a real `*ASTNode` available (not just a bare kind number)
was switched to `is_literal_expr` -- **except one, deliberately**:
`Edsger_v1`'s own `CAST_EXPR` operand-anchoring site (added earlier
this same session for `5000000000 as int64`/string-vs-rune
disambiguation) keeps the narrower `is_literal_kind` on purpose, since
`-1 as uint64` (the "all bits set"/`SIZE_MAX` idiom, same spelling as
C's `(unsigned)-1`) is an already-established, already-working pattern
that an EXPLICIT cast should keep allowing -- the literal `1` gets its
ordinary signed `int32` default, negation succeeds (the "unsigned
operand" restriction only ever applies to an ALREADY-unsigned-typed
value), and the cast's own widen-then-reinterpret (`sext`) is what
actually produces the huge unsigned result; anchoring the `1` straight
to `uint64` before negating would turn that same expression into a
hard error instead. `Edsger_v0` has no such site to begin with (its own
`CAST_EXPR` decoration never grew v1.1.n's literal-anchoring extension,
so `(-y) as uint64`-shaped casts there already always went through
plain `decorate_expr`, unaffected either way).

Applied to both generations' `Sema.ptl` (`Edsger_v0` needed three call
sites updated -- `check_expected` and `BINARY_EXPR`'s own left/right,
it has no `CAST_EXPR`-literal-anchoring or broadcast-init infrastructure
to begin with; `Edsger_v1` needed the same three plus broadcast-init,
with `CAST_EXPR` deliberately left alone as just explained). Verified:
`codegen_cases` passes for both; `mut x : int64 := -1;`,  an anchored
`-N` inside a comparison against an already-typed value, and array
broadcast-init all now work in both generations; `mut x : uint64 :=
-1;` is still correctly rejected (kind 13) in both; `-1 as uint64`
still correctly computes `uint64::MAX` in `Edsger_v1` (the deliberately-
preserved idiom); every other smoke test and fixture from this
session's own earlier work is unaffected.

**Flagged for the user's own explicit "review very thoroughly during
testing" request**: `as`-cast sign/width reinterpretation generally
(`-1 as uint64` above being the concrete trigger) — once real, dedicated
testing work happens (see [[project-postulate-testing-strategy]]), this
whole family of conversions deserves deliberately adversarial coverage,
not just the one idiom this entry happened to touch.

### Implemented: `main(argv, argc)`, the two-parameter form (`v1.1.4`, 2026-08-31)

`Edsger_v1` only, per its own place in the roadmap (`v0` predates
`v1.1.n` entirely, so this was never in its scope) — closes the last
still-open `v1.1.n` language-surface gap this session's own earlier
status check found.

**Sema**: `main` (found the same name-text-only way `gen_start` already
does, unscoped by namespace — matching, not exceeding, what Codegen
itself enforces) must now take either zero parameters or exactly
`(**char, uint16)` (`is_named_main`/`main_params_valid`, new) — anything
else is a new err_kind (30). Param NAMES were never part of the
restriction (postulate_v1_language_reference.md SS6.3 only fixes the
two structural shapes), so `main(args: **char, count: uint16)` is
equally legal.

**A real, independent parsing collision found getting here**: `**char`
failed to parse at all before this fix — `parse_type` only ever
recognized a single `*` token (kind 81) as the start of a pointer type,
but the LEXER (this same session's own earlier `**` operator work,
`v1.1.3`) already merges two adjacent `*` characters into ONE token
(kind 165, the exponentiation operator) well before the parser ever
sees them. `parse_type` gained a matching `165` branch that un-merges
it back into two `TYPE_POINTER` levels — deliberately scoped to just
the shape actually needed (`**` followed by an ordinary type), not a
full replication of the single-`*` branch's own extra cases (`*const
T`, the `*T[N]` array-of-pointer speculative lookahead) at the second
level.

**Codegen — the real work, `gen_start`**: reading `argc`/`argv` off the
process's own real initial stack needs the raw, kernel-provided `rsp`
at the EXACT moment `_start` gains control, before anything else has
touched it. Confirmed the hard way (`llc`'s own disassembly, byte for
byte) that an ordinary, non-`naked` `define void @_start() { ... }` had
`llc` insert a stray `pushq %rax` BEFORE an inline-asm `movq %rsp, $0`
placed as the IR's own first instruction — nothing marks `_start` as
special, so `llc` silently applied its own default stack-alignment
prologue regardless of source order, shifting `rsp` by 8 bytes before
the read ever ran. The `naked` function attribute suppresses this
entirely (confirmed empirically, then end to end: a real linked binary,
invoked with real command-line arguments both present and absent,
correctly printed its own `argv[0]`/each argument/the right `argc`
back out) — safe per the SysV ABI's own documented guarantee that the
kernel's initial `rsp` is already 16-byte aligned at process entry,
exactly what an ordinary `call` needs immediately before it, so a naked
`_start` calling `main` with zero intervening stack traffic needs no
alignment fixup of its own either. `_start` is now unconditionally
`naked` (harmless and slightly smaller for the zero-parameter form
too, not just a special case for the new one) — a real, deliberate
change to EVERY program's own emitted `_start`, not just ones using the
new form; all 9 `codegen_cases` goldens needed regenerating for exactly
this one line, nothing else. `main_params_valid` having already run in
Sema means `gen_start` itself never needs to re-check the shape --
`has_args := (*main_decl).first_child != null` is sufficient once that
invariant holds. Existing generic function codegen (`gen_function`/
`is_supported_value_type`) already handled `**char`/`uint16` as
ordinary parameter types with no changes at all — `is_supported_value_
type`'s own `TYPE_POINTER` case already recurses through arbitrary
pointer nesting.

Verified: `codegen_cases` (all 9, post-regeneration) passes; a real
compiled program using `main(argv: **char, argc: uint16)`, run with
three real arguments and separately with none, correctly reads both
back (`argc`/each `argv[i]` written to stdout, matching the real
invocation exactly); `main(x: int32)` and `main(argv: *char, argc:
uint16)` (single pointer, the one-off-shape mistake) are both correctly
rejected with the new message; every other smoke test and fixture from
this session's own earlier work (pow/root, based-form, rune,
`DynNodePool`, the negative-literal-anchoring fix) is unaffected.

**Follow-up found immediately after, same root cause, different parser
rule**: `**p`/`***p`/`****p` (multi-level pointer DEREFERENCE, an
expression, not a type) failed to parse too, for the exact same reason
`**char` did -- `parse_unary` only ever recognized single-character
prefix operators (`! - * &`, token kinds 79/80/81/82), with no case at
all for the merged `**` token (165). Fixed the same way: a new `k ==
165` branch in `parse_unary` un-merges it into two nested UNARY_EXPR
dereferences, recursing through `parse_unary` again for whatever
follows (so `***p`/`****p` resolve for free, one more `*` or `**`
token respectively, exactly like the type-side fix already does for
`***T`/`****T`). No ambiguity with the INFIX `**` (exponentiation)
operator -- that one is only ever reachable from `parse_power`, after
an operand already exists, never as the first token of a fresh unary
expression. Verified: a real program declaring `*int32` through
`****int32` locals and dereferencing all four levels back
(`****p4`) computes the correct value; `codegen_cases` and every
other smoke test from this session unaffected.

**Testing priority flagged 2026-08-31, for [[project-postulate-testing-strategy]]**:
arbitrarily long `*`-chains (both in type position, `*`/`**`/`***`/...,
and in dereference-expression position) should be exercised well beyond
what these two fixes happened to check by hand (4 levels) once real
systematic testing work happens -- the lexer's own greedy `**`-as-one-
token merging means every EVEN pointer depth reads as a run of `**`
tokens and every ODD depth as `**`-tokens-plus-one-trailing-`*`, a
parity distinction neither fix's own hand-written smoke test isolated
on its own; a dedicated, deliberately deep (well beyond 4) regression
test belongs in the real suite, not just this session's throwaway
scratch file.

### Implemented: `opt` wired into the `edsger` CLI as a gcc-style `-O` switch (`v1.1.1`, 2026-08-31)

Before wiring it in, empirically checked the one risk this session had
reason to worry about: whether `opt -O1`/`-O2` could disturb the
`naked _start` + raw-`rsp`-read trick or the `asm sideeffect` syscall
wrappers (`main(argv, argc)`, immediately above, and every `extern
function` in `postulate_v1_language_reference.md` SS5.2). Ran
`smoke_main_argv.ptl`'s emitted IR through `opt -O1 -S` and `-O2 -S`
directly, then `llc`/`ld`/execute: the `naked` attribute and the
`_start` function body came through byte-for-byte unchanged at both
levels (`opt`'s own IR-level passes have nothing to reorder around a
`sideeffect`-marked asm call that's already the first instruction in
its block, and `naked` itself is a backend/codegen-level suppression
`opt` never touches), and the real argv/argc round-trip still printed
correctly. Confirmed safe to proceed.

Added a `-O0|-O1|-O2|-O3|-Os|-Oz` flag to both `Edsger_v0/edsger` and
`Edsger_v1/edsger` (identical scripts, patched identically), gcc-style,
defaulting to `-O1`. `opt "-$opt_level" -S` now runs between `codegen`'s
raw LLVM IR output and `llc`, for every level except `-O0` (which skips
`opt` entirely and feeds `codegen`'s output straight to `llc`, as
before). `--emit-llvm` now dumps the post-`opt` IR (so it reflects
whatever level was actually requested, `-O1` by default), not the raw
pre-optimization text. Verified all six levels (default, `-O0` through
`-O3`) round-trip correctly on `smoke_main_argv.ptl`, that `-O2
--emit-llvm` still shows the `naked` attribute intact, and that an
invalid level (`-O9`) is rejected by the existing unrecognized-option
path (exit 64) with no new failure mode introduced.

**Deliberately not touched by this change**: this only affects
`codegen`'s LLVM IR on its way to `llc` inside the `edsger` CLI wrapper
script -- it does NOT touch `Codegen.ptl`'s own emitted text, so the
`codegen_cases` fixtures (which diff that raw, pre-`opt` text) are
completely unaffected; no fixture regeneration needed, unlike the
`naked`-attribute change earlier this session. Also deliberately not
yet done: making the bootstrap self-build (`scripts/build.sh`, i.e. the
compiler compiling *itself*) use `-O2` by default -- the user's stated
intent is for Edsger to always self-build at `-O2` eventually, but
introduced in stages, with a proper version-controlled runtime-behavior
test suite (see below) landing first, before release.

**Real gap this surfaces**: `codegen_cases` only ever diffed Codegen's
own text output, never actual compiled-and-run behavior -- it was never
going to catch an `opt`-introduced miscompilation even in principle,
since `opt` sits downstream of everything that suite checks. Every
correctness check this session ran for the riskier changes (`main
(argv,argc)`, the pow/root rewrite, the pointer-depth fixes, and now
this) was an ad hoc, throwaway scratchpad smoke test -- compile, link,
run, check the exit code by hand -- never promoted into a tracked,
version-controlled suite. Turning `-O2` on by default for Edsger's own
self-build makes this gap load-bearing rather than theoretical, which
is exactly why the user wants a real runtime-behavior test suite in
place first, as its own pre-release step, rather than treated as an
afterthought here.

### Achieved: `build/codegen` self-hosts, for real, with a verified fixed point (2026-09-02)

**Context**: started as a side effect of writing the first white-box
tests (below) -- calling `Dynamic`/`Parser` module internals directly
from an external `\Main` test file exposed that a plain, namespace-
level `use \Edsger\X;` never exposes `X`'s own symbols unqualified
(confirmed with the user: this is the language's own INTENDED design,
chosen specifically to rule out implicit/unmarked imports -- not a bug
to relax). The real problem: Edsger's own source (`Parser.ptl` calling
bare `sys_mmap`, `main.ptl` calling bare `dynnodepool_new`, ...) is
written entirely in this now-disallowed bare-cross-namespace style, so
`build/codegen` (the real v1.1.n compiler) has never actually been able
to compile its own source -- only the vendored, v0-era `codegen_
selfhost` tool can, and `codegen_selfhost`'s own resolution is
evidently more permissive (confirmed: it does allow `::`-qualified
syntax to reach it at all -- it segfaults on the syntax outright,
being older than the `v1.1.12` module-system rewrite that introduced
it). Since `codegen_selfhost` cannot parse `::`, editing the real
source in place to fix this would have broken the existing bootstrap
pipeline -- per the user's own explicit direction, a COPY was made
instead: `Edsger_v1/src/modular_selfhost/`, byte-identical to `src/
modular/` except for its own `use` declarations.

**Mechanical fix, `::`-qualifying every cross-namespace symbol**: a
small script built a symbol -> declaring-namespace map from every
`struct`/`function`/`extern function` across the five `Edsger/*.ptl`
files, then replaced each file's blanket `use \Edsger\X;` with one
`use \Edsger\X::Symbol;` line per symbol that file's own body actually
references bare (comment-stripped word-scan, cross-checked against the
map) -- converging over two passes, driven by `build/codegen`'s own
"unknown type/identifier" errors, to 0/1/5/19/29/58 import lines for
Dynamic/Lexer/Parser/Sema/Codegen/`main.ptl` respectively. Confirmed
along the way: `::`-qualified single-symbol `use` (already known
working for functions, `err_multi_file`/`ns_multi` above) ALSO works
for importing a bare, usable TYPE NAME (`use \Ns::SomeStruct;` then
`mut x : SomeStruct := ...;`) -- `Alias::Symbol` in TYPE POSITION
itself is a parse error (no such grammar exists), so this individual-
symbol-import route is the only way to reach a foreign struct name
bare at all today.

**A second, real, previously-undiscovered codegen bug, found only by
this self-hosting attempt**: fixing the imports got `build/codegen`
all the way to emitting a complete, ~80,000-line LLVM IR dump of its
own source -- but with a silent (no message printed) internal error
flag set, `Codegen.had_error`, tracked separately from `Sema`'s own
error system precisely because it's meant to never fire on legal input.
Root-caused by temporarily instrumenting the CANONICAL source (`src/
modular/Edsger/Codegen.ptl`, the one `codegen_selfhost` can still
build) with one `sys_write`-based tag per `had_error := true;` call
site, rebuilding `build/codegen` through the ordinary `codegen_
selfhost` route, and running THAT instrumented binary against the
self-hosted copy -- since the failure happens inside `build/codegen`'s
OWN already-compiled logic while it processes the copy as input data,
there was no other way to see which of the 14 candidate sites fired
short of rebuilding the tool that actually runs. Exactly one site fired,
exactly once: `gen_addr`'s own final fallback (no lvalue-kind matched),
reached with `kind=149` (CALL_EXPR). Traced to `main.ptl`'s own
`expr_pos_tok(cast_warnings_arr[w].node).offset` -- a function that
returns a `Token` **by value**, with `.offset` accessed directly on the
call result, no intermediate local. `gen_addr`'s existing FIELD_EXPR/
INDEX_EXPR cases both recurse into `gen_addr` on their own `base` when
it isn't itself a pointer, expecting the base to already be addressable
(an `IDENT_EXPR`, another `FIELD_EXPR`/`INDEX_EXPR`, or a `UNARY_EXPR`
deref) -- a `CALL_EXPR` base was simply never one of the handled
cases, because nothing in any fixture, black-box test, or white-box
test written up to this point had ever chained a field/index access
straight onto a struct-by-value-returning call without storing it in a
`mut` local first (this session's own established style, followed
without exception until `main.ptl`'s own pre-existing code turned out
to already rely on the shorthand).

**Fix**: a new `CALL_EXPR` branch in `gen_addr` (`Codegen.ptl`) --
evaluate the call via the ordinary `gen_expr` path (a register holding
the returned value), materialize it into a freshly-allocated, anonymous
stack slot (`alloca` + `store`, exactly what a named local's own
`DECL_STMT` codegen already does), and hand back that slot's address --
symmetric with how every other "the base isn't already an lvalue" case
this function already handles. Applied to BOTH `src/modular/` (the
canonical, `codegen_selfhost`-buildable source -- this is a genuine
correctness bug, not a self-hosting-only concern, so it belongs in the
real source) and the `src/modular_selfhost/` copy.

**Verified as a real, complete self-hosting fixed point**, the exact
method `v1.1.14`'s own roadmap entry describes: rebuilt `build/codegen`
(generation 1) with the fix via the ordinary `codegen_selfhost` route;
generation 1 compiled the `::`-qualified self-hosting copy of its own
source cleanly (exit 0, ~80,100 lines of IR, only the 4 pre-existing
harmless cast warnings) -- **generation 2**; generation 2 passed the
full `codegen_cases` fixture suite identically to generation 1, compiled
`kitchen_sink_v1_1.ptl` with identical output, AND, recompiling the
exact same self-hosted source a second time, produced LLVM IR **byte-
for-byte identical** to generation 1's own output -- **generation 3
agrees with generation 1 exactly, a genuine fixed point.**

**Merged the same day, per the user's own explicit go-ahead**: `src/
modular_selfhost/` was confirmed to differ from `src/modular/` in
NOTHING but its own `use` lines (`diff` with every `use \Edsger\...`
line stripped from both sides came back empty file-by-file), so it was
copied straight over the canonical `src/modular/` and removed as a
separate directory. `scripts/build.sh` and `Dockerfile` were updated to
match: the OLD vendored `codegen_selfhost` can no longer parse `::` at
all (confirmed directly -- it segfaults/parse-errors on the very first
`::`-qualified `use` line in the now-canonical source), so it could no
longer serve as stage 1's own tool. In its place, a NEWLY vendored
binary, `vendor/codegen_v1_seed/` -- the actual self-hosted `build/
codegen` this same investigation produced, extracted the same way
`codegen_selfhost` itself always was (a known-good binary, checked in,
not rebuilt from source on every image build) -- is now stage 1's tool.
`build.sh` itself is now a genuine two-stage bootstrap: stage 1
(`codegen_v1_seed`) compiles `src/modular/` fresh, stage 2 (that
freshly-built binary) compiles the SAME source again, and stage 2's
output is what `build/codegen` actually ships as -- re-verifying the
self-hosting fixed point on every single build from here on, not just
the one time this section's own investigation checked it by hand.
`codegen_selfhost` stays vendored for provenance/history; it's simply
off the active build path now. Re-verified after the merge: full
`codegen_cases`/black-box regression suite unaffected, AND the white-
box `DynNodePool` test below -- blocked by the pre-merge resolver gap
when this section was first written -- now compiles and passes cleanly
against the real canonical source.

### Started: white-box tests, calling compiler internals directly (2026-09-02)

Deliberately distinct from the black-box suite below: instead of
compiling a whole `.ptl` program through the CLI and checking the
observable outcome, these call specific internal functions/structs
from `Edsger/Dynamic.ptl`/`Edsger/Parser.ptl` etc. directly from an
external `\Main` test file, examining the actual algorithm's own
behavior against its documented contract -- exactly the two examples
the user named (the growable-buffer "abstract file stream," and AST
tree construction). New home: `Edsger_v1/tests/whitebox_cases/`. This
is also what surfaced the whole `use`-resolution/self-hosting
investigation above -- writing these tests is what first tried calling
`Dynamic`/`Parser` symbols through a plain namespace-level `use` and
found it doesn't work.

**`test_dynbytes.ptl`**: calls `dynbytes_new`/`dynbytes_ensure`/
`dynbytes_push_byte`/`dynbytes_free` directly, checking the growable-
buffer algorithm's own documented contract precisely -- growth happens
in exact whole-`chunk` steps (4 -> 8 -> 12, deliberately chosen to
diverge from what capacity-doubling would produce, 4 -> 8 -> 16, at
the third step specifically so the two policies can't be confused by
coincidence), `ensure()` for an already-satisfied size is a true no-op,
and every byte written before either grow reads back correct afterward
(the real content-preservation guarantee a relocating `sys_mremap(...,
MREMAP_MAYMOVE)` has to uphold). 6/6 checks pass.

**`test_dynnodepool.ptl`**: calls `dynnodepool_new`/`dynnodepool_alloc`
directly on a deliberately small `chunk_cap` (4), allocating across
THREE chunk boundaries while continuously re-reading fields written
into EARLIER chunks' nodes. This is the direct regression test for the
real pointer-invalidation segfault fixed earlier this project (the old
mremap-based node pool could relocate mid-parse, dangling any live
`*ASTNode`) -- proving the chunked/segmented replacement's own core
promise (a returned node pointer is valid for the pool's entire
lifetime, no matter how many further chunks get linked on after it) far
more precisely than any source-text black-box test could reach. 6/6
checks pass. (Also incidentally surfaced a small, understood
consequence of how `extern function`s compile: the same extern name
declared in two different namespaces both actually used in one program
collides as a genuine LLVM-level "invalid redefinition of function"
once assembled, since `extern function sys_write` compiles to one
globally-named `@sys_write` regardless of which Postulate namespace
declared it, and Sema's own duplicate-declaration check is namespace-
scoped so it never sees this coming. Not a bug to fix here -- reuse the
already-declared extern (`use \Edsger\Lexer::sys_write;`) instead of
redeclaring it, exactly as `test_dynnodepool.ptl` itself now does --
but worth remembering as a real, silent-until-`llc` failure mode for
any future test/program that reaches for a syscall wrapper a `use`d
module already declares.)

**Done the same round**: the two flagged follow-ups above, both green.

**`test_sema_algorithms.ptl`**: hand-builds a tiny source buffer (two
structs, two functions covering every type shape `types_equal` branches
on) and drives `tokenize_all`/`parse_program`/`declare_program`/
`compute_all_struct_sizes` directly, then inspects the result two ways.
First, `compute_struct_size`'s own field-reordering: `Padded`'s fields
are written `a(uint8) b(int32) c(uint8)` (deliberately NOT best-fit) and
must relink to `b, a, c` (descending alignment, then descending size,
stable for ties) -- checked by reading the actual source bytes at each
relinked field's own token offset, not just the final size/align.
Second, 11 direct `types_equal` calls spanning every branch the
function has: alias unification (`int32`==`int`), width/signedness
mismatches, pointer-depth sensitivity (`*int32` vs `**int32`), the
`bool`/`char`/`void` special-cases (deliberately excluded from the
general numeric-kind unification so `char` never silently matches
`uint8` despite sharing a width), and struct-by-name equality (two
independently-parsed `Padded` references compare equal; `Padded` vs
`OtherStruct` doesn't). 14/14 checks pass.

**A real setup bug found and fixed while writing this file, worth
naming since it will bite the next person too**: the Parser's own `src`
and Sema's `buffers[file_idx].bytes` MUST be the exact same `DynBytes`.
Sema's own field-/struct-name lookups (`sym_src`, `find_struct_symbol`,
...) read source TEXT back out of `buffers[file_idx]` by offset -- an
initial version of this test fed the Parser a separate buffer built
just for it, leaving Sema's own `buffers[0].bytes` as untouched,
uninitialized stack memory, which segfaulted the instant `declare_
program` tried to read a struct name through it. `main.ptl`'s own real
setup never has two buffers to mix up, because it only ever has the
one -- worth remembering for any FUTURE white-box test that drives
`declare_program`/decoration directly.

**`test_lexer_algorithms.ptl`**: direct input/output-pair checks against
six pure (compile-time-only) functions, no parser needed at all --
`is_value_digit_for_base` (including the exact historical bug this
project already found and fixed: `'e'` must be a valid hex digit but
NOT a valid base-10 value digit, or a based-form literal's own exponent
marker gets silently swallowed as one more mantissa digit),
`utf8_extra_bytes` (lead-byte to continuation-byte-count, all four
UTF-8 lengths), `compute_int_value` (based-form decoding: `16nFF`=255,
`2n1010`=10, `10n42`=42), `count_utf8_codepoints` (a real multi-byte
character, "café" -- 5 raw UTF-8 bytes, 4 codepoints), and
`count_decoded_string_bytes` (escape collapsing: `a\nb` as 4 RAW source
bytes decodes to 3 real bytes; `abc` with no escapes stays 1:1). 16/16
checks pass.

All four white-box tests (this section's own `test_dynbytes.ptl`/
`test_dynnodepool.ptl` above, plus these two) re-verified together
after every later change this same day (the self-hosting merge, the
`gen_addr` fix) -- still 6/6, 6/6, 14/14, 16/16.

### Decided checkpoint: verification is mandatory, integer overflow policy, and the `nsw`/`nuw` discharge rule (2026-09-05)

Prompted by re-reading `field_notes_for_edsger.html`'s cross-language
bug survey and its fixed-width-integer-overflow findings (C's signed-
overflow UB exploited by optimizers to delete bounds checks; Rust's
debug-vs-release wraparound split). Two decisions came out of this,
the second correcting a wrong framing in the first draft of the
discussion.

**1. Verification is the mandatory, permanent target of the default
pipeline — not a parallel, opt-in mode.** An earlier draft of this same
discussion modeled three co-equal, permanent build modes (plain /
checked / statically verified). That framing is wrong and is
explicitly retracted: static verification (`v1.3.3`, the Why3/WhyML
path and `postulate verify`) is described as "entirely optional and
separate from the default build" **only because it doesn't exist yet**
— once built, the intended end state is that `edsger`'s own default
pipeline includes it, and a failed proof obligation is a hard compile
error, the same severity class a type error already is. See the
`v1.3.3` row in the version table above (§4) and
`[[project-postulate-overview]]` for the full correction. **The only
things actually meant to stay optional forever are the two build modes
that cost real runtime overhead and exist as development aids, not as
the verification story itself**: `v1.3.2`'s checked-build runtime
assertions and `v1.3.4`'s bounds-checking build (array indexing against
`lengthof`). §5's "what's deliberately not in this plan" list has been
corrected to match: the per-module `verified`/`unverified` trust flag
(§6.2, `@autoload`/`@shadow`'s third argument) is **not** a general
escape hatch from verification — it means the flagged module's own
claims are accepted as **axioms**, exactly Why3's own axiom concept,
so that code depending on an already-proven module (this project's own,
cached via the `v1.4.2` shadow cache) or a trusted third-party module
(no `.proof` files available, but explicitly trusted rather than
re-derived) never has to redundantly re-verify something already
settled. A future idea, explicitly **not** in this plan: a vendor
code-signing system so `verified` on third-party code means more than
self-declaration — parked, not designed, see
`[[project-postulate-roadmap]]`.

**2. Integer overflow policy: silent wraparound stays the permanent
default arithmetic semantics for every Postulate program**, chosen
because it is total and always-defined (zero verification friction —
Why3's own bitvector/`mach.int`-style theories model bounded, wrapping
integers natively) and because the already-planned contract system
(`requires`/`ensures`) more idiomatically covers "prove this specific
operation can't overflow" than a separate `checked_add`/`saturating_add`
API family would (rejected: it would duplicate what contracts already
express, for no proof-system benefit). `v1.3.3`'s WhyML translation
generates an implicit "no overflow" proof obligation for **every**
arithmetic operation automatically — no new Postulate syntax, mirroring
the standard SPARK Ada/Dafny/Frama-C technique for auto-generated
verification conditions.

**3. `nsw`/`nuw` become strictly proof-gated codegen annotations, never
a frontend guess.** Codegen emits `nsw`/`nuw` on a given `add`/`sub`/
`mul` if and only if that specific operation's own no-overflow
obligation has actually been discharged — either proved directly by
`v1.3.3` on this build, or resting on a `verified`-trusted axiom (a
proof relative to a trusted premise is still a proof, exactly as any
Why3 proof is relative to whatever axioms it starts from). This is what
keeps proof-gating cheap in practice: code built on an already-verified
or explicitly-trusted module gets the optimized flags without having to
re-derive that module's own correctness on every build. An operation
whose obligation is neither discharged nor axiom-backed gets plain,
total, wraparound semantics — no `nsw`/`nuw`, no `poison` — closing the
exact UB-exploitation risk class (signed-overflow-based loop/check
elimination) the C survey found. **Current bootstrap-era reality**:
since `v1.3.3` doesn't exist yet, every arithmetic operation Edsger
emits today falls on the plain-wraparound branch — confirmed via `grep`
that `Codegen.ptl` currently emits zero `nsw`/`nuw` anywhere. This is
sequencing, not the permanent design: once `v1.3.3` lands, operations
whose safety is actually established start picking up the flags,
nothing about today's silent-wrap behavior needs to change for programs
that stay unproven.

### Started: the first real black-box test suite, plus two real bugs found and fixed (2026-08-31)

The user's own explicit reasoning for starting this now rather than
later: Edsger's *language surface* is close to done (only polymorphism,
`v1.2.n`, and verification, `v1.3.n`, remain as language-level
additions), so this is close to the last moment a test suite built
against "the whole surface" won't immediately go stale. Deliberately
scoped as **black-box** testing (compile a whole `.ptl` program with
the real `edsger` CLI, check the observable outcome -- exit code,
stdout, or the diagnostic text on a deliberate error) rather than the
existing `codegen_cases`/`sema_cases`/etc. fixtures' white-box, single-
compiler-stage text-diff style. New home: `Edsger_v1/tests/
blackbox_cases/` (no runner script yet -- the user's own explicit
choice this round was to keep writing more cases first, not to wire up
automation before there's enough here worth automating).

**`kitchen_sink_v1_1.ptl`**: one program, no attempt at real-world
sense, structured as 18 independent self-check functions (each
returning `bool`) covering every confirmed-implemented `v1.1.n` surface
feature at once -- control flow (`if`/`elseif`/`else`, `while`,
`break`/`continue`), `:+ :- :* :/`/`++`/`--`, `ref` parameters, operator
overloading, array broadcast-init/assign, pointer arithmetic, arbitrary-
depth pointer types/deref (the exact testing priority flagged earlier
this session), struct layout (natural alignment), `rune`/multi-byte
char literals/`char[N]`/`rune[N]` strings, function types, `->` deref-
sugar vs. auto-deref `.`, nested struct literals, casts, based-form
literals, negative-literal anchoring (the other flagged priority), the
fractional-exponent `**`/`_/` rewrite, the documented ordered-`fcmp`
NaN quirk, and the syscall whitelist (`write`/`mmap`/`mremap`/`munmap`/
`gettid`/`openat`/`close`). `main` prints one status character per
check (`'1'`/`'0'`) plus a final pass/fail exit code, rather than
packing results into the exit code itself -- Linux truncates exit codes
to 8 bits, which would have silently collided past the 8th check.
Passes all 18 checks at every optimization level (`-O0` through
`-O3`), confirming the `-O`-switch work above didn't regress anything
real.

**A real language rule this file's own construction ran into, twice,
independently, at two different scopes** -- not a bug, but confusing
enough that it deserves its own note, and easy to reproduce by
instinct if unaware of it: `func_block ::= "{" decl* stmt* "}"`
(`Parser.ptl`'s own comment calls this "grammar-enforced") is stricter
than it first looks. It is not just "all decls before any statement in
the same block" -- **only a function's own outermost block can declare
new `mut`/`const` locals at all.** A nested `if`/`while` body parses
via the separate, decl-less `parse_block` (a bare `stmt*` loop -- there
is no branch in `parse_stmt` for the `mut`/`const` keywords at all,
only `parse_func_block`'s own decl-then-fallthrough logic has one), so
a `mut` declared inside a nested block is a parse error regardless of
its position relative to other statements there; it has to be hoisted
to the enclosing function's own top-level decl section (declared
without an initializer if the real value depends on something computed
later) and then assigned via a plain `:=` statement wherever it's
actually needed. First hit while writing `kitchen_sink_v1_1.ptl` itself
(three functions needed restructuring); hit again, independently, while
fixing the `use`-alias bug below, in the compiler's own source.

**Empirical answer to "does the compiler find more than one error at
once, including different kinds together"** (the user's own explicit
question motivating this whole round) -- confirmed via dedicated probe
files, not just read off the source:
- **Multiple syntax errors, yes**: the parser's panic-mode recovery
  (`synchronize_stmt`/`synchronize_toplevel`) genuinely accumulates and
  reports every syntax error in a file, not just the first --
  `err_syntax_multiple.ptl` (three unrelated broken functions) reports
  all three (four diagnostic lines total, one function's malformed
  `if` produces two).
- **Multiple semantic errors, no**: `Sema.had_error` is a single
  boolean, checked at dozens of call sites throughout `Sema.ptl`
  (`while (... && !had_error)`, `if (had_error) { return; }`) --
  `err_semantic_multiple.ptl` (three independent, unrelated type
  errors) reports only the first and stops. This is real, deliberate,
  already-tracked debt, not new debt: `v1.1.12`'s own roadmap entry
  above already commits to fixing this specifically when Sema's symbol
  table gets rebuilt for the module-system overhaul. **Deliberately not
  patched piecemeal now** -- the user's own call, after weighing it:
  retrofitting accumulation onto the existing single-error short-
  circuit pattern would touch essentially every decoration function in
  the file, and doing it carefully (deciding what "keep going after an
  error" should even mean at each site, so a first failure doesn't
  cascade into a pile of spurious follow-on errors) is exactly the kind
  of thing that belongs in the planned rebuild, not a bolt-on here.
- **A lex error suppresses everything else, including unrelated later
  syntax errors**: `err_lex_then_parse.ptl` (an unterminated string in
  the first function, an unrelated broken expression in the second)
  reports only the lex error. `main.ptl`'s own file-loading loop
  aborts the moment `FileSet.had_error` is set (a lex error OR any
  parse error) before Sema ever runs -- but a lex error specifically
  also short-circuits the *parser's own* otherwise-multi-error-capable
  reporting for anything later in the same file, since lexing produces
  the whole token stream up front, before parsing starts at all.

**Bug found and fixed: `*const T` / a `const`-declared local were both
parsed but never actually enforced.** `TYPE_POINTER.is_mutable`
(`*const T`, `v1.1.11`) and `DECL_STMT.is_mutable` (`const` vs `mut`)
were both recorded correctly by the parser, but nothing in `Sema.ptl`
ever consulted either flag before allowing a write through an
assignment or `++`/`--` -- confirmed empirically (`err_const_pointer_
violation.ptl`: writing through a `*const int32` parameter compiled
clean and *ran*, returning the written value; a bare `const x: int32
:= 1; x := 99;` local reassignment did too). Fixed with a new `is_const
_lvalue` predicate (`Sema.ptl`, alongside the existing `is_lvalue_expr`
it complements): an `IDENT_EXPR` is const if its `symbol_ref` is a
`DECL_STMT` (never a `PARAM_DECL` -- that field is reused there to mean
"is a `ref` parameter", `v1.1.5`, so an ordinary by-value parameter
must stay freely reassignable) with `is_mutable == false`; a dereference
(`*p`, or the implicit one `->`/auto-deref `.` already builds) is const
if the pointer's own `TYPE_POINTER.is_mutable == false`; a `FIELD_EXPR`/
`INDEX_EXPR` recurses into its base when the base isn't itself a
pointer, so a `const`-declared struct's own field, or a `const`-
declared array's own element, is caught too. Wired into both
`ASSIGN_STMT` (kind 135, covering plain `:=` and the compound forms)
and `INCDEC_STMT` (kind 160); new `err_kind` 31, message "cannot assign
to a const-qualified target". Confirmed via the full `codegen_cases`
suite (unaffected) plus the two dedicated probe files (now correctly
rejected) and `kitchen_sink_v1_1.ptl` (still compiles clean, since it
never violates this).

**Second bug found and fixed, while adding the first real multi-file
namespace test**: the `::`-qualified single-symbol `use` form's `as`
alias was silently ignored. `use \Vendor\Math::Add as Plus;` compiled
fine but calling `Plus(...)` failed with "unknown identifier" -- only
the never-aliased-away original name `Add` ever worked. Root cause in
`symbol_individually_used` (`Sema.ptl`): the "does this import expose
the name being queried" check compared the query unconditionally
against `child.tok` (the import's own ORIGIN name), never against
`child.right` (the alias `PATH_SEGMENT`, when one was given) --
exactly the check its sibling branch (the plain-form `int_val == 0`
case, three lines down) already gets right. Fixed to check `child.right`
first when non-null, falling back to `child.tok` only when there's no
alias -- mirroring the existing plain-form logic exactly. New passing
fixture: `Edsger_v1/tests/blackbox_cases/ns_multi/` (`Vendor/Math.ptl`
declaring `\Vendor\Math`, `main.ptl` using both `use \Vendor\Math::Add
as Plus;` and the unaliased `use \Vendor\Math::Sub;`, confirming
namespace-path-to-`.ptl`-file default resolution and aliasing both work
together). Also confirms, empirically, that a `use`'s namespace path by
itself maps directly to `<path>.ptl` (`\Vendor\Math` -> `Vendor/
Math.ptl`) under the CURRENT resolver -- writing the symbol as a
further backslash segment instead of `::` (`\Vendor\Math\Add`, the
form `parser_cases/parse_test_02_use_forms.ptl`'s own stale fixture
still uses) resolves it as ANOTHER namespace segment instead
(`Vendor/Math/Add.ptl`) and fails to open -- a good concrete example of
why the exploration behind this round's testing work had to distrust
that fixture's own syntax rather than copy it directly (documented in
this session's own investigation, not guessed).

**14 negative (deliberately-broken) probe files**, one per distinct
diagnosed condition, each confirmed to produce exactly the expected
`err_kind`/message and a non-zero exit: `err_lexical` (unterminated
string), `err_syntax_multiple` (three unrelated broken functions),
`err_semantic_single`/`err_semantic_multiple` (the stop-at-first proof
above), `err_lex_then_parse` (the lex-suppresses-parse-too proof
above), `err_const_pointer_violation` (now correctly rejected, was the
first bug above), `err_dup_decl`, `err_ref_temporary` (a `ref` argument
that isn't a real lvalue), `err_array_lit_count`, `err_break_outside_
loop`, `err_struct_dup_field`, `err_struct_missing_field`, `err_arg_
count`, `err_not_callable`.

**Explicitly not yet done, by the user's own choice this round**: a
runner script to make this suite re-runnable/CI-shaped (deferred until
there's more coverage worth automating); more positive coverage
(multi-file `@shadow`, generics -- not applicable yet, `v1.2.n` -- and
deeper adversarial variants of the two testing priorities flagged
earlier this session). **The Sema single-error limitation, immediately
below, was NOT left deferred** -- the user asked for it directly,
right after seeing this section's own findings, once the goal (an IDE
pointing at every broken part of a file, not just the first) was named
explicitly.

### Implemented: Sema multi-error accumulation, for IDE-style diagnostics (2026-08-31)

**The ask, verbatim in spirit**: prepare the compiler to catch more
than one semantic error at once, with the end goal of an IDE being able
to point at every broken part of a program, not just the first.
Immediately follows the black-box testing round above, which is what
surfaced the gap concretely (`err_semantic_multiple.ptl`) and is also
what verifies the fix.

**Design chosen, and why the more thorough alternative was rejected**:
`Sema.had_error` is a single boolean, checked at dozens of sites
throughout `Sema.ptl` (`while (... && !had_error)`, `if (had_error) {
return; }`) as a "stop drilling into what I'm looking at right now"
signal. The maximally thorough fix -- true statement-by-statement
recovery inside a single function body, the way the Parser's own panic-
mode synchronization resyncs after a syntax error -- would need a real
"safe resync point" concept for Sema (skip to the next statement, but
explicitly poison/null any type information a later statement might
read back from the broken one, so it fails cleanly instead of
dereferencing garbage) that doesn't exist yet and isn't cheap to build
correctly. **Chosen instead**: keep every existing internal short-
circuit exactly as it was (still fully trusted, since it already
proven correct all session) for "stop analyzing THIS ONE top-level
declaration once something in it is broken" -- but make the OUTER
driver loops that iterate INDEPENDENT top-level declarations (every
function/operator in `decorate_program`, every `struct`/`function`/
`extern`/`operator` in `declare_program`, every struct in
`compute_all_struct_sizes`, every FILE in `main.ptl`'s own per-file
loops) "rearm" `had_error` back to `false` after each one, rather than
stopping the moment it's ever set. Since each of those units starts
completely fresh (a new `Scope`, no shared local state with its
siblings), this is safe by construction -- there is no path for a
poisoned reference from one broken function to reach a different,
unrelated function's own decoration.

**What this gets, concretely**: an error in one function no longer
blocks type-checking every OTHER function, struct, or operator in the
same file, OR in any other file in the same build (`use`-linked files
are decorated in their own per-file pass too). What it does NOT (yet)
get: multiple errors from WITHIN the same function body -- a broken
statement still stops that one function's own decoration where it
always did; this is the piece intentionally left for whenever `v1.1.12`
actually rebuilds Sema's symbol table and can build the resync-point
machinery properly, not bolted on here. Still a large, real
improvement for the IDE-diagnostics goal: most real-world edits touch
one function/struct at a time, and this makes every function/struct
*other* than the one being actively edited fully checkable.

**Mechanism**: a new `SemaError` struct (`Sema.ptl`, right beside the
pre-existing `CastWarning`, which already established the "collect an
array, print it all at the end" pattern for warnings) capturing the
exact same fields the old single-slot `err_node`/`err_file_idx`/
`err_kind`/`err_expected_type`/`err_expected_file` quintet already
carried. `Sema` gains `errors : *(SemaError[64])` / `error_count`
(same 64-cap style as the Parser's own panic-mode limit and
`CastWarning`'s own array). `set_error`/`set_expected_mismatch` (the
two functions every error report in the whole file already funneled
through, or was refactored to funnel through -- `declare_one`/
`declare_operator`/`compute_struct_size`/`field_type_size`'s four
inline error-setting blocks were each replaced with a plain call to
`set_error`, a nice simplification alongside the fix) now APPEND to
this array in addition to (not instead of) setting the old single-slot
fields, which every existing internal check keeps reading exactly as
before.

`main.ptl`'s own error-reporting code used to be two separate,
sequential `if (sema.had_error) { ...format one message off the
single-slot fields...; sys_exit(1); }` blocks (one for the declare
+struct-size phase's own kinds 1/2/3, a second, much larger one for the
decoration phase's kinds 3 through 31) -- merged into one combined
`while (ei < sema.error_count) { cur := (*sema.errors)[ei]; ...the same
formatting chain, reading off `cur` instead of the single-slot fields,
now also covering kinds 1/2 that the second block didn't...;
write_all_small(2, ...); ei := ei + 1; }`, with the `sys_exit(1)` moved
to run once, after the loop, only `if (sema.error_count > 0)`. The
per-file driver loops (`declare_program`'s file loop, `decorate_
program`'s file loop, both in `main.ptl`) dropped their own `&&
!sema.had_error` guards entirely -- they never needed to stop early
once `had_error` no longer stays stuck true past one bad declaration.

**Verified**: full `codegen_cases` regression (unaffected -- purely
additive plus internal loop-guard changes, no change to what compiles
cleanly), `kitchen_sink_v1_1.ptl` (still 18/18 at every `-O` level),
every existing negative probe (single-error cases still report exactly
one error, `err_dup_decl`/`err_const_pointer_violation`/etc. all
unaffected). `err_semantic_multiple.ptl` (three unrelated type errors,
three different functions) now reports **all three**, confirming the
fix directly against the exact file that originally proved the gap. A
new fixture, `err_multi_file/` (`main.ptl` with its own type error,
`use \Helper::broken;` pulling in `Helper.ptl` with an unrelated type
error of its own), confirms accumulation crosses FILE boundaries too,
not just declaration boundaries within one file -- both errors (one
per file) print together in a single run.

### A self-hosting dry run against `codegen.ptl` itself (2026-08-28)

**Not `v1.1.14` itself, and doesn't close it** — recorded here as a
preliminary finding directly relevant to that step, the same way the
two checkpoints above record findings relevant to steps other than the
one that produced them. Prompted by a plain question — would
`Edsger_v0/src/codegen.ptl`, Edsger's own ~6,730-line, 304,772-byte
source, compile if fed to Edsger's own binary right now? — answered by
actually trying it, on a disposable copy, rather than reasoning about
it in the abstract.

**Two files, two very different roles — do not confuse them:**

- **`Edsger_v0/src/codegen.ptl`** is the real, shipped, unmodified
  compiler — Module 3+4 (§3), what `Edsger_v0/scripts/build.sh` builds,
  what `Edsger_v0/edsger` and `Edsger_v0/Dockerfile.release` both
  ultimately run, and what every existing fixture in `Edsger_v0/tests/
  codegen_cases/` is checked against. **Untouched by this dry run.**
- **`Edsger_v0/src/codegen_selfhost.ptl`** is a **throwaway research
  copy**, made specifically so this experiment could poke at real bugs
  without any risk to the working compiler above. It is **not**
  referenced by `scripts/build.sh`, `edsger`, either Dockerfile, or any
  test runner — nothing builds it by default, and nothing will start
  doing so by accident. It exists purely as the recorded evidence for
  the findings below; it is not a step toward being merged back as-is
  (see "What this does and doesn't mean," below, for what should
  actually happen to each fix inside it).

**Method.** `codegen_selfhost.ptl` was fed a copy of `codegen.ptl`
prefixed with a bare `namespace \Main;` line — the one syntactic
accommodation this dry run needed, since `codegen.ptl` is v0 source
(no `namespace_decl` of its own) but Edsger's parser enforces v1's
"mandatory, first" namespace declaration (reference §6.2) regardless of
what it's compiling. Failures with no usable diagnostic (three of the
five below) were isolated by bisection: feeding successively larger
*prefixes* of `codegen.ptl`'s own top-level declarations through
repeated builds to find the smallest one that broke, then — once
execution ran silently to completion without crashing but still
reported failure — by adding temporary stderr trace-byte writes at
every function entry/exit and at every existing `had_error := true`
site, removed again once the real cause (fix 5, below) was found. No
trace of that instrumentation remains in either file.

**Five real bugs found, all still present in `codegen.ptl` as shipped:**

1. **Unbounded writes into fixed-capacity `Parser`/`Sema`/`Codegen`
   arrays.** `Parser.src`/`FileBuf.bytes` (`uint8[65536]`),
   `Parser.toks_kind`/`toks_offset`/`toks_length` (`int32`/
   `uint64[20000]`), `Parser.pool` (`ASTNode[50000]`),
   `Sema.symbols`/`main`'s `symbols_arr` (`Symbol[256]`), and
   `Codegen.out`/`main`'s `out_buf` (`uint8[131072]`) are all written
   through their own tracked `_len`/`_count`/`pos` index with **no
   bounds check against the array's own declared size** — `alloc_node`
   (§3's own AST-pool description) is the clearest example:
   `&(*(*p).pool)[(*p).node_count]` with nothing stopping `node_count`
   from reaching `50000`. Real-world input the size of `codegen.ptl`
   itself overruns several of these well before reaching the file's
   own end, corrupting adjacent memory — undefined behavior, so its
   *symptom* varied run to run with the exact same input (a plain
   segfault in one run, a nonsense "sema error"/"unknown identifier" in
   another), consistent with which nearby memory a given overrun
   happened to land on. `codegen_selfhost.ptl` raises these five to
   `uint8[1048576]` (1 MiB), `int32`/`uint64[200000]`,
   `ASTNode[400000]`, `Symbol[2048]`, and `uint8[8388608]` (8 MiB)
   respectively — sized against this one dry run's own needs, not a
   general fix (see "What this does and doesn't mean," below). The same
   dry run also shrank `FileSet`/`Sema`'s `MAX_FILES` (`FileBuf[24]`,
   `uint64[24]`, `PathBuf[24]`, `*ASTNode[24]`, and the matching `>= 24`
   check) down to `[1]`, since this experiment only ever compiles the
   one self-contained file — a memory-saving choice specific to this
   dry run, not a claim that Edsger should only ever support one file.
2. **A unary-minus-wrapped literal didn't inherit its context's
   expected type.** `mut matched_rule : int64 := -1;` (real code,
   `codegen.ptl` line 2350) failed as "expected type 'int64', found
   'int32'": `check_expected`'s existing "an untyped literal adopts
   whatever integer type context expects" mechanism
   (`decorate_literal_with_expected`) only recognized a *bare* literal
   node, not a `UNARY_EXPR` (`-`) wrapping one, so the literal `1`
   silently defaulted to `int32` before the unary minus was ever
   considered. Fixed by special-casing exactly that shape in
   `check_expected` — but **only** when the expected type is a
   genuinely *signed* integer type, so the existing, deliberate v1
   tightening ("unary `-` requires a signed operand," already
   documented in `codegen.ptl` itself) still correctly rejects
   `mut x : uint64 := -1;` by falling through to the ordinary path
   unchanged.
3. **Array broadcast-init (`v1.1.7`, above) is exactly as unimplemented
   as that row already says**, confirmed by `codegen.ptl`'s own source
   actually needing it: `mut seen_arr : bool[64] := false;` and a
   dozen-plus `uint8`/`int32`/`uint64[N] := 0;` locals (including
   `out_buf`'s own 8-MiB array) all failed the same way `v1.1.7`
   predicts. Fixed **only for the `DECL_STMT` shape** (`mut x : T[N] :=
   value;`) — Sema now checks a non-array-literal initializer against
   the array's own *element* type, and Codegen evaluates the source
   value once, then either emits one `store <arraytype>
   zeroinitializer, ptr %slot` (when the source is a compile-time-zero
   immediate — the *only* shape `codegen.ptl` itself ever uses, and the
   reason a naive per-element loop had to be avoided at all: an
   unrolled loop over `out_buf`'s own 8,388,608 elements would emit
   millions of IR lines and overrun the very output buffer fix 1 just
   enlarged) or, for any other source value, a general — correct, but
   `O(n)` — unrolled loop of per-element `getelementptr`+`store` pairs.
   The plain-assignment half of broadcast (`arr := value;`, an
   `ASSIGN_STMT`, not a `DECL_STMT`) and the struct-source half
   (reference §4.1/§4.2's `mut pts : Point[4] := p;`) are **not**
   touched — `codegen.ptl` never needs either, so both are left for
   whenever `v1.1.7` itself is actually implemented, for real, as its
   own step.
4. **`Scope.bindings` (`LocalBinding[64]`, shared by `decorate_
   function` and `gen_function`) silently overflows past 64 locals in
   one function.** `codegen.ptl`'s own `main()` alone declares 101 —
   `scope_add`'s `(*(*sc).bindings)[(*sc).count] := ...` has the same
   "no bounds check" shape as fix 1, just a different array. Raised to
   `LocalBinding[256]` (and, found alongside it, `CastWarning[64]` to
   `[256]` for the same reason, though nothing in `codegen.ptl` itself
   happens to exercise that one).
5. **`gen_addr` had no case for a struct/array-*valued* function call
   used directly as a field or index base, with no intermediate
   variable of its own** — `codegen.ptl`'s own `expr_pos_tok(cast_
   warnings_arr[w].node).offset` is exactly this shape: `expr_pos_tok`
   returns a `Token` **by value**, and `.offset` reads a field straight
   off that returned value. `gen_addr`'s `FIELD_EXPR`/`INDEX_EXPR`
   cases already recurse into `gen_addr` for a non-pointer base to get
   its address, but had no case at all for a `CALL_EXPR` base, falling
   through to the function's generic "unsupported" tail (silently
   setting `had_error`, no message — the one failure in this list that
   genuinely had no diagnostic to bisect toward, hence the trace-byte
   instrumentation described under "Method," above). Fixed by giving
   `gen_addr` a `CALL_EXPR` case: evaluate the call via the already-
   correct `gen_expr` (which already knows how to materialize a struct/
   array-returning call's result, the same alloca-then-load shape
   `STRUCT_LIT`/`ARRAY_LIT` already use elsewhere in the same file),
   spill that value into a *fresh* temporary `alloca`, and hand back
   that slot's own address — the same "materialize a value to get an
   address" idiom, applied to one more case that needed it.

**The stack-limit requirement, and a recommended minimum.** Every array
fix 1 enlarges is an ordinary v0 **stack**-local (the same "big fixed
array as a local, not a heap allocation" shape §3's own rewrite section
already documents for the AST pool, `alloc_node`'s own paragraph
above) — `main()`'s own locals in `codegen_selfhost.ptl` now add up to
roughly **53–54 MiB**: the node pool alone is ≈39.7 MiB (400,000 ×
≈104 bytes per `ASTNode`, matching the ≈101.7-bytes/node figure the
original `MAX_FILES=24` design comment already measured), the output
buffer is a further 8 MiB, the three token arrays ≈3.8 MiB combined
(200,000 × 20 bytes), and the source/path/symbol buffers and everything
smaller add under 2 MiB more. That is far past the platform's ordinary
8 MiB default (`ulimit -s`), so `build/codegen_selfhost` cannot even
**start** — it segfaults immediately, on any input at all, including a
trivial one — unless the invoking shell's own stack limit is raised
*before* running it:

```sh
ulimit -s 262144   # 256 MiB — see below for why this figure, not the ~54 MiB floor
./build/codegen_selfhost < input.ptl > output.ll
```

**Recommended minimum: `ulimit -s 262144` (256 MiB).** This is the
*only* value this dry run actually exercised, successfully, end to end
(see the run outcome below) — it is a generous margin over the ~54 MiB
figure above, which counts only the fixed arrays themselves and not the
additional stack ordinary recursive-descent parsing/decoration call
depth needs on top of them. A tighter limit closer to that ~54 MiB
floor was never tried and so isn't recommended, for that reason alone —
not because it's known to fail, simply because it's unverified. This
requirement is specific to `codegen_selfhost.ptl`'s own enlarged
arrays; the real, shipped `codegen.ptl` (still at the original,
smaller capacities) has never needed a raised stack limit and still
doesn't.

**Run outcome.** With that limit set, `build/codegen_selfhost` fed the
namespace-prefixed copy of `codegen.ptl` described under "Method"
**exits `0`** and emits ≈2.08 MiB of LLVM IR text — every one of the
~6,700 lines' worth of real constructs `codegen.ptl` itself exercises,
parsed, type-checked, and code-generated successfully. `opt
-passes=verify` accepts that IR without complaint — it is valid LLVM
IR, not merely "didn't crash." Assembling it with `llc -filetype=obj`,
however, **crashes `llc` itself** (a segfault inside LLVM's own
SelectionDAG instruction selector while lowering `@main`, not a
Postulate-level error) — almost certainly LLVM's own backend struggling
with one function whose stack frame is tens of megabytes wide, the
direct consequence of fix 1's own array sizes, not a defect in the
(already-verified-valid) IR. This was not chased further: the fix is
already anticipated, not a new idea — `codegen.ptl`'s own §3 rewrite
notes above already explain that the fixed-array-as-stack-local shape
was a deliberate stand-in ("what actually blocked \[a real
pointer-linked tree\] before was reaching for heap allocation... a
large, fixed-capacity local array... produces real, individually-
addressable `*ASTNode` values with no cast and no heap involved at
all"), and the `FileSet`/`MAX_FILES` design comment quoted under
"Resolved checkpoint," above, already names `sys_mmap` as the specific,
not-yet-taken path to a heap-backed version of these exact same
buffers. Moving `codegen.ptl`'s source/token/node/output buffers from
stack locals to `sys_mmap`-backed heap allocations is expected to
remove the stack-limit requirement above *and* fix this `llc` crash in
one move, since an ordinary heap allocation doesn't inflate whichever
function requested it the way a giant local array does.

**What this does and doesn't mean for `v1.1.14`.** This dry run does
**not** close `v1.1.14` — that step needs Edsger to accept its own
*real* source (a genuine leading `namespace \Main;`, one real v1
program, no capacity workarounds) and produce a linked, running binary
from it that agrees with itself across two generations, exactly as that
row already describes. What it does establish: (a) once `v1.1.7` is
actually implemented as its own real step — not this dry run's
narrower, `codegen.ptl`-shaped stand-in — the front end and codegen
have no other *language-level* gap standing between Edsger and
compiling its own real source, since every other construct `codegen.
ptl`'s ~6,700 lines exercise already round-trips correctly; (b) fixes
1/4/5 above are real, previously-undetected memory-safety bugs in the
*shipped* `codegen.ptl`, findable only by throwing a real, large program
at it — the hand-written `codegen_cases/` fixture suite was never going
to exercise a 101-local function or a >65 KiB input — and are worth
fixing on their own merits whenever someone next touches those code
paths, self-hosting or not; (c) the LLVM backend itself, not just
Edsger, needs the already-planned fixed-array-to-heap migration before
self-hosting can get past assembling its own output. None of the five
fixes above have been ported into the real `Edsger_v0/src/codegen.ptl`
— `codegen_selfhost.ptl` stays exactly what its name says: a disposable
record of this one dry run, not a pending patch.

### Resolved: the modular, dynamic-memory rewrite (2026-08-28)

**Done, same day as the dry run above** — what the dry run identified as
the two remaining blockers (the `llc` crash, and the five memory-safety
bugs) are both closed, not by patching `codegen.ptl` in place, but by
building the real, physically-modular Edsger the dry run's own "what
this does and doesn't mean" section deferred: `Edsger_v0/src/modular/`
— genuine `namespace`/`use` files (`Edsger/{Dynamic,Lexer,Parser,Sema,
Codegen}.ptl`, `main.ptl`), and every one of `codegen.ptl`'s
fixed-capacity stack arrays replaced with real, growable, `sys_mmap`/
`sys_mremap`-backed dynamic memory. **This is now the default build**:
`Edsger_v0/scripts/build.sh` and `Edsger_v0/edsger` both target it —
`src/codegen.ptl` (the original, single-file, fixed-capacity
architecture) is left on disk, untouched, as the historical record, but
is no longer what gets built.

**The `Dynamic` module and five converted structures** — one growable
struct per element shape (no generics), each following the language
reference's own canonical `sys_mmap`(init)/`sys_mremap`(grow)/
`sys_munmap`(free) pattern (§2.8), growing in **fixed-size chunks** (not
exact-fit, not doubling) per the user's own explicit choice, to keep
the number of `mremap` calls down:

- **`DynBytes`** (`Edsger\Dynamic`) — the workhorse: per-file source
  buffers, the LLVM-IR output buffer, path/error scratch buffers.
  `FileBuf.bytes` (previously `uint8[65536]`) is now an *owned*
  `DynBytes`; every function that used to take `*(uint8[65536])`
  (~35 signatures across all four modules) now takes `*DynBytes`, with
  `(*buf)[i]`-style sized-array indexing replaced by `(*buf).ptr[i]`
  throughout.
- **`DynNodePool`** (`Edsger\Parser`, next to `ASTNode` itself) —
  replaces the AST arena (`ASTNode[50000]`, ~4.85 MiB at that size;
  `alloc_node` is now its only touch point).
- **`DynTokens`** (`Edsger\Parser`) — replaces the three parallel
  `int32`/`uint64[20000]` token arrays with one struct, all three
  regions grown together by one `dyntokens_ensure` call.
- **`DynSymbols`** (`Edsger\Sema`) — replaces `Symbol[256]`; needed for
  real, since `codegen.ptl`'s own top-level decl count already exceeds
  it.
- **`DynBindings`** (`Edsger\Sema`) — replaces `LocalBinding[64]`;
  needed for real, since `codegen.ptl`'s own `main()` alone declares
  over a hundred top-level locals.
- **`FileSet`'s file-count arrays** (`buffers`/`lens`/`paths`/
  `path_lens`/`programs`, previously fixed at `[24]`) stay fixed-size
  for now (a modest cap is enough for the handful of real module files
  Edsger itself currently has) — the per-file *content* they point to
  (`FileBuf.bytes`) is the part that actually needed to be unbounded,
  and is.

**A second real bug found and fixed while wiring this up, distinct from
the dry run's own five**: every `sys_mremap` call initially passed
`flags := 0`. Without `MREMAP_MAYMOVE` (`1`), the kernel refuses to grow
a mapping it can't extend in place and returns failure — silently
producing an invalid pointer that then corrupts memory the moment
anything reads or writes through it. This surfaced as an immediate
segfault on *any* input, the instant a real growth past the first chunk
actually happened (a small test buffer growing by tiny 4-byte chunks
had enough neighboring free address space to *usually* extend in
place, masking the bug in isolation; a 1 MiB source buffer trying to
grow essentially never does). Fixed by passing `1` everywhere `sys_
mremap` is called.

**Verified end-to-end, not just unit-tested**: `opt -passes=verify`
accepts the self-compiled IR; `llc`/`ld` succeed with **no crash**
(the dry run's own open problem); the resulting `build/codegen`
runs the full `codegen_cases/` fixture suite correctly — all 9 —
**with no raised stack limit**, unlike `codegen_selfhost` (confirming
the rewrite's whole point: heap-backed buffers don't inflate a
function's own stack frame the way fixed local arrays did). The build
itself is a real two-stage bootstrap, documented in `scripts/build.sh`'s
own header: `hoare` compiles `codegen_selfhost.ptl` (still needed,
only as a throwaway tool with a large-enough fixed capacity to read the
modular source's own files), which then compiles `src/modular/main.ptl`
into the real `build/codegen` — the binary `edsger` and the test
runners actually use, unchanged from before.

## 5. What's deliberately not in this plan

Everything the reference's §11 lists as **deferred beyond v1** stays
deferred here too: static verification's whole-project completeness
guarantee beyond the per-module coverage `v1.3.3` itself provides
(module-by-module, each one either proved or explicitly marked
`unverified`/trusted-axiom per §6.2's `verified`/`unverified` flag —
that per-module trust marking is a permanent, legitimate feature for
genuinely unverifiable primitives like externs/syscalls, **not** a
general escape hatch from verification as a whole; see the `v1.3.3` row
above and [[project-postulate-overview]] for why the *pipeline's own*
default is meant to require verification, not merely offer it); a
`string`/console-I/O/threading standard library
implementation (the *type-level* design for `string`/`rune`/
`rune_string` is decided, §6 below — building the actual library isn't
in this plan); struct field reflection; a general FFI; OOP-style
polymorphism/type classes; and any language-level data-race
protection. None of them are scheduled as a step in this plan.
Namespaces are **not** on this list anymore — they are core v1 (§6.2),
built as part of `v1.0.6` above, not a future language generation.
**Plain generic functions are also no longer on this list** — moved
into v1 scope, §6 below, monomorphized rather than deferred to Noam
alongside type classes/OOP.

## 6. Decided language-reference changes, queued for the next batch update

Reviewed 2026-08-29, from a list of proposed v1 additions/fixes the
user drafted in `temp/New-v1-language-reference.md`'s own "Javasolt
bővítések és javítások" section. Each item below is **decided**, but
deliberately **not yet applied** to `postulate_v1_language_reference.md`
— per the user's own instruction, these get introduced into the
reference together, in one batch, rather than one at a time as each is
decided — every item from the original review has now been through
this process, including the `use ... as` renaming question, resolved
below alongside a broader namespace-scoped-resolution fix it turned
out to depend on.

- **`decreases` becomes mandatory on every recursive function, not just
  `pure` ones** (§5.3/§7.2 currently only require it for `pure`
  recursive functions). Decided after reviewing the whole recursive-
  function correctness model against the Why3/Hoare-logic tradition
  the language already follows: termination should be as symmetric a
  requirement for recursion as it already is for `while` (§7.1 already
  mandates at least one `decreases` on every loop) — an ordinary
  recursive function getting a free pass on termination while every
  loop doesn't was the actual gap, not something to preserve. A
  companion idea (a separate `invariant`-like clause for functions,
  analogous to a loop invariant) was considered and explicitly
  **rejected** — Why3 and the broader tradition this language follows
  don't have a function-level invariant concept because a function's
  own `requires`/`ensures`, used inductively (assume the recursive
  call's `ensures` holds, justified by `decreases` giving a
  well-founded measure; prove the body then satisfies the same
  `ensures`) already *is* the complete recursive correctness proof
  obligation — adding a separate invariant would be redundant with
  `ensures` at best, and has no established formal role to fill
  otherwise, unlike the loop invariant's well-defined one.

One item from the same review turned out to need **no change at all**:
unary `-` on an unsigned integer operand is **already** a compile
error in the current v1 reference (§3.4's own unary-operators note,
"Unary `-` on an integer now requires a *signed* integer type") — a
v0→v1 tightening that already exists, not a new decision.

- **File discovery (§6.3) changes from "symbol name → filename" to
  "namespace path → directory, scanned for the symbol."** Currently a
  *fully-qualified symbol's own name* becomes the filename
  (`\Core\Math\calculate_norm` → `Core/Math/calculate_norm.ptl`) — every
  segment up to the last becomes a directory, the last becomes
  `<name>.ptl`. This effectively requires one file per symbol by
  default; a real "module with many functions" (the actual, common
  shape a namespace's worth of related code takes — the equivalent of
  one class in an OOP language, without Postulate v1 having classes)
  only worked today as a side effect of §6.2's flat/global visibility
  once *some* file gets read for *any* reason. **New rule:** the
  *entire* fully-qualified namespace path becomes a directory (no
  segment reserved as a filename), and the compiler scans every `.ptl`
  file directly inside that directory that declares exactly that
  namespace, looking for the requested symbol among them — filenames
  become free-form within a namespace's own directory. Two files in the
  same directory declaring the same namespace and the same symbol name
  is a real, clean compile error (duplicate declaration within one
  namespace) — a strictly better failure mode than today's cross-
  namespace flat-visibility collision. `@autoload` simplifies alongside
  this: a pattern now redirects a namespace prefix straight to a
  directory, with no more "fold the remaining segment into a filename"
  step needed afterward.
- **New `@shadow` directive — real, file-level symbol override,
  distinct from `@autoload`.** Motivating cases: (a) debugging one
  function out of a many-function module without editing the module's
  own file; (b) customizing one symbol from a `verified` third-party
  package **without modifying it** — sometimes not even possible, since
  a `verified` dependency may ship only its compiled `.pto` interface,
  no `.ptl` source at all (§6.2c). `@autoload` can't do this: it only
  says *where else* to look, it doesn't stop the *original* location
  from also being read (and, post the file-discovery change above,
  the original module file would still be scanned for the rest of its
  own symbols regardless) — so both definitions would exist and
  collide as a duplicate declaration. `@shadow` has different,
  override semantics: the shadowing definition wins outright, and the
  original definition of that one specific name is silently excluded
  from resolution, even though the file/module that would otherwise
  supply it still gets read normally for everything else it holds.
  Same pattern-matching syntax as `@autoload` (literal prefix,
  `:placeholder`, or an exact full name — see the `::` addendum below
  for how a pattern says which of these it is), same
  `verified`/`unverified` third parameter, and the same
  **legal-only-in-`\Main`** constraint, for the identical
  anti-library-poisoning reason `@autoload` already has one.
  ```postulate
  namespace \Main;
  @shadow("\Vendor\Utils::helper_function", "debug/overrides");
  ```
  **`@shadow` also supports shadowing a whole sub-namespace, not just
  one symbol** — a real, separately-confirmed-needed capability, not
  just the single-symbol case above:
  ```postulate
  @shadow("\Vendor\Utils\", "debug/overrides");   // every symbol under \Vendor\Utils
  ```
  **Shadowing one symbol doesn't affect the `verified` trust status of
  anything else in that namespace** — the rest of a `verified` package
  keeps loading as pre-trusted axioms, unaffected. **The shadow
  definition's own verification status defaults to `unverified`** (it's
  new, unreviewed code, even if it's replacing something that was
  `verified`) — **but it can be given an explicit `verified` flag**,
  the third argument, exactly like `@autoload`'s own, if the
  replacement has itself actually been separately verified:
  ```postulate
  @shadow("\Vendor\Utils::helper_function", "debug/overrides", verified);
  ```
- **Symbol resolution becomes genuinely namespace-scoped, closing a
  real gap in the current (empirically-verified, §6.2 of the v1.0
  reference) implementation: visibility is today "effectively global
  and flat" once any file is read, regardless of namespace** — `use
  ... as Alias` parses but doesn't actually scope anything, and two
  unrelated namespaces each declaring a symbol with the same bare name
  collide program-wide with no way to disambiguate. Motivated by (and
  reusing) the same directory-based file-discovery infrastructure
  above — since the compiler now already knows which namespace/
  directory supplied a given declaration, Sema builds a real,
  namespace-partitioned symbol table instead of one flat pool. A bare
  name resolves against whatever's actually in scope for the *current*
  file (its own namespace, plus whatever it `use`s); two different
  `use`d namespaces both supplying the same bare name in the *same*
  file is a real, reported ambiguity, not a silent, program-wide
  collision.
  - **Namespace-level `use` can be aliased with `as` too** — no new
    keyword, `as` already exists for individual-symbol imports:
    ```postulate
    use \STD\Physics as Phy;
    ```
  - **New `::` separator**: `\` still joins namespace segments
    (`namespace \Core\Math;`, and any full namespace path inside a
    `use`/`@autoload`/`@shadow` declaration); `::` marks that
    everything after it is a **symbol name**, not a further namespace
    segment — used in two places:
    1. **A bare individual-symbol `use`**: `use \Core\Math::Vector;`
       imports the symbol `Vector` from `\Core\Math`, usable bare
       (unprefixed) in code — distinct from `use \Core\Math\Vector;`,
       which (if `\Core\Math\Vector` is itself a namespace, not a
       symbol) imports *that* namespace instead.
    2. **In-code access through an imported namespace prefix**, after a
       namespace-level `use` (aliased or not): `Math::Vector`,
       `Phy::Vector`. A namespace-level `use` (`use \Core\Math;` or
       `use \Core\Math as Alias;`) grants access **only** via this
       prefixed form — it does **not** also expose bare names, exactly
       mirroring Python's `import numpy` (only `numpy.array`) vs.
       `from numpy import array` (bare `array`) distinction; getting
       *both* forms for the same symbol just means writing both a
       namespace-level `use` and an individual `use ...::...` for it.
    A namespace-segment name and a symbol name **can** collide now (no
    restriction against it) — considered and explicitly **not**
    adopted, since `::` vs. `\` already disambiguates which is meant
    from the syntax alone, with no filesystem-dependent guessing
    needed; a same-named restriction would have been solving a problem
    `::` already solves more directly.
  - **Worked example** — a genuine ambiguity, and both ways to resolve
    it, assuming both `\Core\Math` and `\Physics` declare a `Vector`:
    ```postulate
    namespace \Main;
    use \Core\Math::Vector;
    use \Physics::Vector;      // ERROR: 'Vector' is ambiguous

    // Fix A -- rename one individually:
    use \Core\Math::Vector;
    use \Physics::Vector as PhysVector;

    // Fix B -- namespace-level import, prefixed access for both:
    use \Core\Math;
    use \Physics;
    // ... Math::Vector / Physics::Vector in code, never bare
    ```
  - **Group import uses `::{...}`, not `\{...}` — decided
    2026-10-28.** Under the `\`-joins-namespace-segments, `::`-marks-a-
    symbol rule above, the group form's old spelling `use
    \Core\Math\{Matrix as MTX, Vector};` reads as if the braces held
    further *namespace segments*. The group lists *symbols*, so its
    correct form is `use \Core\Math::{Matrix as MTX, Vector};` —
    the same `::` as a single-symbol import, just with several names.
    Each listed symbol is exposed bare (or under its `as` name),
    exactly as if it had its own `use \Core\Math::Name;` line. The
    current parser still accepts only the old `\{` spelling — an
    implementation lag, not a reason to keep it.
- **Nested block comments.** `/* ... */` currently closes on the first
  `*/` seen, C-family style — a `/*` appearing inside an already-open
  comment has no special meaning. Changes to real nesting, matching
  OCaml/Standard ML/Rust/Swift/D (this language's own Hoare-logic/
  formal-verification lineage runs closer to the OCaml/SML side of that
  list than the C side): a single depth counter, incremented on every
  `/*`, decremented on every `*/`, the comment ends when it reaches
  `0`. **A `*/` that would take the counter negative is a lexer error**
  (an unmatched close with no open comment to end) rather than being
  silently reinterpreted as the ordinary `*`/`/` operator tokens —
  deliberately safe to make strict, since `*/` can never be valid
  syntax outside a comment anyway (`/` has no unary form, so a bare
  `*` immediately followed by `/` is never a legal token pair in real
  code). Solves the real, motivating pain point directly: safely
  commenting out a block that already contains a comment, without the
  comment silently ending early partway through.
- **`sizeof`/`lengthof`'s default type (no anchoring context) becomes
  `uintptr`, and their value is guaranteed to always fit in `uintptr`.**
  §2.7a already makes both untyped integer constants (§3.7) — they
  adapt to whatever context expects, same as a literal — so the
  original worry ("does the compiler pick something too small like
  `int8`?") doesn't apply in the normal, anchored case. Two real gaps
  remained: (1) with **no** anchoring context at all, an untyped
  integer constant falls back to `int`'s own default aliasing (the
  *narrower* width, per the existing `int`/`uint` convention) — too
  narrow to honestly guarantee against a `uintptr`-scale value, so the
  fallback becomes `uintptr` specifically, not bare `uint`; (2) the
  reference should say outright that `sizeof`/`lengthof` never exceeds
  what fits in `uintptr` — a real, principled bound (the target's own
  address-space width, the exact guarantee `uintptr` already exists to
  express), not an unstated assumption. **When anchored to a
  *specific*, narrower type by context and the actual value doesn't
  fit, this is a hard compile error, not a warning** — deliberately
  different severity from the anchored-literal-overflow item above:
  that one is a value the programmer typed by hand (occasionally
  arguably intentional, hence only a warning); `sizeof`/`lengthof`'s
  value is compiler-computed, known exactly at compile time, and a
  mismatch there has no legitimate use — silently truncating a
  computed struct size into an `int8`, say, is never something a
  program actually wants.
- **A real function type, but no anonymous/lambda functions at all in
  v1.** Considered both together, split deliberately: a function-typed
  value is only ever a reference to an already-existing, *named*
  top-level function — never an inline/anonymous function expression.
  Anonymous functions and true closures (capturing the enclosing
  scope) are excluded from v1 **entirely**, not deferred as a smaller
  "non-capturing lambda only" version — a captured-by-reference local
  outliving its own stack frame is exactly the memory-safety hazard the
  language's whole verification model exists to rule out, and reasoning
  about an unknown callback's behavior formally would need higher-order
  specifications, a real complexity jump beyond anything else in v1's
  contract system. This puts closures in the same "not v1, maybe never"
  bucket as type classes/OOP-style polymorphism (§11) — **not** the
  same bucket as plain generic functions, which moved *into* v1 scope
  after this item was decided; see the generics entry further below.
  **Syntax** (user-specified exactly):
  ```postulate
  mut x : (a : int, b : int) -> int := f;   // f an existing function
  ```
  Parameter *names* are written in the type, mirroring an ordinary
  function declaration's own style, even though only the types/arity/
  order are semantically load-bearing for compatibility — matches
  precedent like TypeScript/Swift's own function-type syntax.
  `->` (not `:`) separates the parameter list from the return type,
  deliberately — a real, acknowledged overlap with `->` also meaning
  implicit pointer dereference (this section, `p->field`) exists, kept
  intentionally: no real grammar ambiguity (a function type only
  appears in a *type* position, `p->field` only in an *expression*
  position — the same purely-positional disambiguation `*` already
  gets away with, meaning pointer-type/dereference/multiply depending
  on where it appears), and simpler than reusing `:` here would be. A
  function type is a real type — usable anywhere a type is (`mut`/
  `const` declarations, parameters, struct fields, another function's
  own return type), not only the `mut x : ... := f;` shape shown above.
  **A `pure` function-type variant exists too**: `pure (a : int) -> int`.
  Without it, a function-typed value could never be called from inside
  a contract clause at all (§7.2 only allows calling `pure`-marked
  functions there) — a `pure`-qualified function type lets a `pure`
  function accept a callback and still reference it from its own
  `requires`/`ensures`, exactly the same way it can already call any
  other named `pure` function.
- **A `rune`/`rune_string` design for UTF-8, entirely in `std` — not a
  core-language type, but two core-language mechanisms are needed to
  support it.** Goal: represent one full Unicode scalar value (`char`,
  §2.3, stays a single UTF-8 *byte*, not a code point — unchanged).
  Went through several iterations before landing here; earlier,
  rejected shapes are recorded too, since the reasoning matters as much
  as the result:
  - *Rejected: pointer + length into the original buffer.* Ties a
    `rune`'s own lifetime to whatever buffer it points into — the same
    dangling-reference hazard the closures decision above rules out for
    the same reason.
  - *Rejected: a decoded numeric code point (`uint32`-sized), as an
    alias of an integer type.* Smaller and pointer-free, but wrong on
    two counts: (a) an alias would let `rune` structurally interconvert
    with plain integers, when `char`/`uint8` already establish the
    opposite precedent for the exact same reason (same size, different
    *purpose*, deliberately not interchangeable) — `rune` must be a
    genuinely distinct nominal type, never an alias; (b) it throws away
    the original UTF-8 bytes, so *every* I/O operation (read a literal
    in, print one out) needs an explicit encode/decode round-trip even
    though the common case (store, copy, compare, print) never actually
    needs the numeric value at all.
  - **Decided: `rune` stores the original UTF-8 bytes themselves, by
    value, no pointer:**
    ```postulate
    struct rune {
        bytes : uint8[4];   // original UTF-8 bytes; unused trailing
                             // positions zero-filled
    }
    ```
    No separate length field — UTF-8's own leading-byte bit pattern
    (`0xxxxxxx`/`110xxxxx`/`1110xxxx`/`11110xxx` → 1/2/3/4 bytes)
    already determines the sequence length unambiguously, recoverable
    on demand (a `std` function, e.g. `rune_byte_length`) rather than
    stored redundantly. Zero-filling unused trailing bytes is safe
    against the one edge case worth checking: `bytes = [0,0,0,0]`
    unambiguously means U+0000 (NUL) — no other code point's leading
    byte is ever `0x00`, so there's no collision between "the NUL rune"
    and "padding zeros after a shorter real sequence." **4 bytes total**
    — same size as the rejected decoded-integer version, but now the
    *common* operations (construct from a literal, copy, compare with
    `==`, print) are all a plain byte copy/compare, needing no
    encode/decode step at all — UTF-8 has no aliasing (well-formed text
    has exactly one valid encoding per code point), so raw-byte
    equality is already correct rune equality. Only the *rare*
    operation — asking for the actual numeric code point (classification,
    case conversion) — needs an explicit `std` decode function, on
    demand, rather than paying for it universally.
  - **Two core-language mechanisms this still needs**, even though the
    `rune` type itself lives entirely in `std`:
    1. **A `char_literal` producing more than one byte becomes an
       untyped constant restricted to a new char/rune *family*** — not
       the general integer family. Today (§1.5) `'...'` is always fixed-
       type `char`; that stays true for exactly the 1-ASCII-byte case
       (no change, full backward compatibility). A genuinely multi-byte
       `'á'`-style literal instead becomes untyped-but-restricted:
       adapts only to `char` or `rune`, **never** to any integer type,
       mirroring exactly how the existing float family already can't
       adapt to an integer type or vice versa (§3.7) — a char/rune-
       shaped literal being usable as a plain number would be exactly
       the kind of accidental interconversion `char` vs `uint8` already
       exists to prevent.
    2. **String-literal decoding extends to `rune_string`** (an array
       of `rune`), reusing the same anchor mechanism already decided
       for native `string` support above: a string literal anchored
       toward a `rune`-array type is decoded *per code point*, not per
       byte, into a `rune[N]` array literal at compile time — the same
       mechanism, not a second one.
  - **Printing works with no encode step, by design** — a `rune`/
    `rune_string`'s own bytes already *are* well-formed UTF-8, so
    writing them straight to `sys_write` produces correct terminal
    output directly. This was the deciding argument for the whole
    bytes-by-value design over the earlier decoded-integer one:
    `const x : rune_string := "öüóőúéáű"; std:print_runes(x);` prints
    the accented text correctly with a plain byte-copy-and-write, no
    UTF-8 encode call anywhere in the path.
- **Compiler-enforced heap memory safety (leak, double-free, and
  use-after-free), via one new type qualifier plus automatic Why3
  instrumentation — significantly larger in scope than the rest of
  this section, likely its own dedicated future `v1.1.n` step rather
  than a small batched tweak.** Motivating context that changed the
  outcome mid-discussion: the planned kernel (SophonOS/Shagma) is
  **procedural**, compiled by Fothi/v2, not Noam/v3's future OOP —
  meaning this can't be deferred to "whenever Noam's ownership model
  gets designed" the way it first looked; it has to be solid already
  at the v1/procedural level, since that's the line the kernel actually
  sits on. Went through several rejected shapes before landing here —
  recorded because the reasoning, not just the result, matters:
  - *Rejected: full Rust-style ownership/borrow-checking type system.*
    A genuinely large type-system addition (comparable in scope to
    what generics/monomorphization below turned out to need) —
    explicitly ruled out by the user's own "minimize new syntax, no
    new compiler dependency" constraint.
  - *Rejected: pure convention — a `pure` `owns()`/`valid()` ghost
    predicate the programmer writes by hand into `requires`/`ensures`,
    checked the same way any other contract clause is.* Zero new
    syntax, reuses the existing Why3 pipeline entirely — but explicitly
    **rejected by the user**: "A konvenció nem elég... a nyelv maga
    kényszerítse ki" (convention isn't enough — the language itself
    must enforce it). Purely opt-in verification isn't enforcement: a
    program that never writes these clauses at all compiles and leaks/
    double-frees/use-after-frees freely.
  - **Decided: one new type qualifier, `own *T` (an *owning* pointer,
    vs. plain `*T`, now explicitly *non-owning/observing*), plus
    fully-automatic compiler-inserted verification — not
    programmer-written contracts.** The actual validity tracking is a
    **single, address-keyed ghost map** (`valid : address -> bool`)
    that the compiler's own Why3 translation (§7.8) maintains and
    checks automatically, the same way the existing §2.7b
    bounds-checking build already inserts checks automatically rather
    than requiring hand-written assertions:
    - Every allocating call (`sys_mmap`/`sys_mremap`'s own `std`
      wrapper) automatically sets `valid(address) := true` for the
      returned range, and its return type is `own *T` — a type-level
      fact, not a contract someone could forget to write.
    - The freeing wrapper (`sys_munmap`'s own `std` wrapper) takes
      `own *T` by value and automatically sets `valid(address) :=
      false` afterward.
    - **Every pointer dereference** (`*p`, `p.field`, `p[i]`) gets an
      automatically-inserted verification obligation, "`valid(p)`
      holds here" — never hand-written.
    - **Linear consumption of `own *T`, enforced by the compiler**: an
      `own *T` local/parameter must be consumed exactly once on every
      control-flow path before its scope ends — freed, returned as
      `own *T`, passed to a function expecting `own *T` (a move,
      transferring the obligation onward), or stored into an `own *T`-
      typed struct field (transferring it into a container — this is
      also what makes the model naturally forward-compatible with a
      future Noam constructor taking ownership into an object, without
      needing "the same variable" the user's own original framing of
      this problem worried about). A path that lets it go out of scope
      unconsumed, or overwrites it before it's consumed, is a compile
      error.
    - **A plain `*T` parameter is verified as truly non-owning
      automatically too**: the compiler checks it's never passed to the
      freeing wrapper and never stored somewhere that outlives the
      call — not something the receiving function has to additionally
      declare.
    - **Why this closes the use-after-free gap the leak/double-free-only
      version left open**: because `valid` is keyed by *address*, not
      by which specific pointer *value*/type refers to it, freeing the
      `own *T` original invalidates every plain `*T` observer derived
      from the same address too — a later dereference through the
      stale observer is caught by the same automatic per-dereference
      check as any other invalid access, with no separate mechanism
      needed for "observer outlived its owner."
  - **Explicitly flagged for precise definition when this is actually
    implemented, not resolved here**: exactly what "stored somewhere
    that outlives the call" means for the plain-`*T`-must-not-retain
    check above — e.g. the exact rule for a plain pointer written into
    a struct field, a global-scope table, or handed to another
    function that itself might retain it further. The user explicitly
    asked for this to be pinned down precisely at implementation time,
    not guessed at now.
  - **Copying a value that contains an `own *T` — decided 2026-10-28
    (proposed in the discussion, accepted by the user).** The gap: the
    linear-consumption rule covered `own *T` locals, parameters and
    struct fields as move targets, but not what a copy of a composite
    holding one means — `s2 := s1` for a struct with an `own` field, a
    by-value parameter or `return` of such a struct, a struct or array
    literal field, an array element read out, or an owning handle read
    through a plain observer (`*q` with `q : *own *U`). Each would
    duplicate ownership. Four rules close it:
    1. **Owning types.** `own *T`, and every struct or array that
       contains one at any depth (through fields or elements), is an
       *owning type*. Owning types are never copied: every by-value use
       — the right-hand side of `:=`, a by-value argument, a `return`
       value, a struct or array literal field — is a **move**. Every
       non-owning type keeps today's by-value copy semantics unchanged.
    2. **Only a whole variable can be moved** — a local, or a by-value
       parameter. After the move the variable counts as *unassigned*,
       which reuses item 09's definite-assignment check instead of a new
       mechanism: reading it is a compile error, and assigning it a new
       value makes it usable again. The linear rule generalizes
       accordingly: every owning variable is consumed exactly once on
       every path, either moved as a whole or with all its owning parts
       emptied (rule 4).
    3. **Anything else is taken out by exchange, never moved** — a
       field (`b.page`), an array element, a place behind a pointer
       (`*q`, `q.f`), and a `ref` parameter (that is the caller's
       storage). A new builtin, `exchange(ref place, value)`, returns
       the old value and stores the new one in the same step, so the
       place never becomes invalid (Rust's `mem::replace`). Since it
       writes the place, the place is passed with `ref`, as at every
       other mutating call site.
    4. **An `own *T` may be `null`**, meaning "owns nothing" — what
       makes rule 3 usable, as the replacement value. The verifier
       tracks null-ness: a dereference already requires `valid(p)`,
       which `null` never satisfies; freeing requires proving `p !=
       null`; and at the end of its scope, every owning part of a
       variable must be either consumed or proven `null`.
    ```postulate
    struct Page { bytes: uint8[4096]; }
    struct Buffer { page: own *Page; used: uint32; }

    function reset(b: Buffer) : Buffer [ requires: true; ensures: true; ] {
      mut c : Buffer;

      c := b;          // move: b counts as unassigned from here on
      c.used := 0;     // not an owning field: an ordinary write
      return c;        // move: ownership goes to the caller
    }

    function detach(ref b: Buffer) : own *Page [ requires: true; ensures: true; ] {
      return exchange(ref b.page, null);   // the caller's b stays valid, page null
    }
    ```
    **Cost** (per the cost-transparency rule): none at run time, in
    any build. Everything above is checked at compile time; unlike
    Rust, no run-time drop flags are needed for conditional moves,
    because Postulate has no implicit destructors to run; and
    `exchange` is one load and one store, written explicitly by the
    programmer. A kernel image pays nothing.
    - **Arrays with an owning element type are allowed; only the
      operations that would duplicate ownership are banned** (the
      user's call, 2026-10-29, revising a same-day-earlier draft that
      banned such arrays outright — that would have excluded a useful
      construct). An array's element type is either owning or not, so
      either every element is an owner or none is. Allowed: declaring
      one (unassigned, or broadcast-initialized with `null`); moving it
      as a whole variable (rule 2); `exchange(ref t[k], v)` on an
      element (rule 3); observing through an element (`t[k].f` reads
      through the handle, `&t[k]` is a plain pointer to the slot);
      passing it by `ref` or `ref const`; and the by-reference
      `foreach`. Banned, each because it would leave two owners: a
      by-value read of an element (`x := t[k]`, `f(t[k])`, `return
      t[k]` — use `exchange` instead), broadcast-initializing with a
      non-`null` owning value (one owner copied into every slot), a
      whole-array copy from anything that isn't a whole variable (an
      array-typed struct field: `exchange` again), and the by-value
      `foreach`.
      - **The consequence that still needs quantifiers**: at the end of
        an owning array's scope, unless it was moved as a whole, every
        element must be proven consumed or `null`. Emptying the array
        element by element needs a loop invariant like "for all `j <
        i`, `t[j] == null`", which the contract language can't state
        yet. A proposal that quantifiers ship no later than `v1.3.5`
        itself (the version that introduces `own *T`, so this gap never
        exists in a released version) was not confirmed: the user moved
        quantifiers to a design step of their own (2026-10-29, "Queued
        design topics" below), and this timing question goes there.
    - **Quantifiers in the contract language: must come, in a later
      Edsger version** (the user's explicit requirement, 2026-10-28).
      Neither reference has `forall`/`exists` today, and without them
      nothing non-trivial can be stated about a whole array — not
      "sorted", not "every slot initialized", not "every element
      `null`". Why3 supports quantifiers natively, so the verifier side
      is cheap; the language side (syntax, bounded ranges, how a
      quantified claim is discharged in practice) is still to be
      designed. Owning arrays (above) are the first concrete client.
    - **Generalized to every resource** (the user's call, 2026-10-29):
      streams, OS handles and sockets follow these same rules, as a
      general convention. See "Queued design topics", item 1.
  - **`own` can never apply to a stack address — free, by construction,
    not a special-cased check.** `&local` (address-of a local) is
    typed as plain `*T` by the `&` operator's own typing rule, full
    stop — only the allocating `std` wrapper's return type is ever
    `own *T`. `mut p : own *T := &local;` is an ordinary type mismatch,
    the same as any other wrong-type assignment; there is no separate
    "is this address secretly a stack address" runtime or semantic
    check to write.
  - **Casts and `own` — decided 2026-10-28 (the user's call).** Found
    while answering whether a `foreach` element pointer could be freed
    after the loop (see the `foreach` entry): the statement "only the
    allocating wrapper produces `own *T`" was intent, not a rule — no
    restriction on `as` backed it. Now: **an `as` with `own` on either
    side is a compile error** — into `own`, out of `own`, and between
    two `own` types.
    - **Into `own`** from anything non-owning (`*T`, `*const T`,
      `*void`, `uintptr`, any integer): it would forge ownership. A
      plain `*T` to the start of a heap array, cast to `own *T` and
      freed, frees the whole allocation, and the real owner's later
      free is a double free; for a stack address or an interior pointer
      it frees memory that was never allocated as such.
    - **Out of `own`** into anything non-owning: the owning handle
      would become a mere observer, leaving nobody responsible for the
      free — a leak. The user named `own *T as *T`; the same reasoning
      covers `*void`, `uintptr` and integer targets, so they are banned
      too.
    - **Between two `own` types** (`own *T as own *U`): first drafted as
      allowed, then dropped the same day (the user's call) because
      nothing in today's procedural language needs it. The typed
      allocating wrapper already returns the right `own *T`; viewing a
      buffer as another type works through a plain pointer (`&*h as
      *Header`), with ownership staying where it was; and reusing memory
      freed as one type for another (slab and arena allocators) is the
      allocator's own business, which belongs to the sanctioned
      raw-memory-to-`own` path, not to user-level casts. Dropping it
      also means that the pointee type of an `own *T` is always the type
      it was allocated as, so the free can never be handed a pointee
      size that doesn't match the allocation. It may come back with
      Noam's object model (`own *Derived` → `own *Base`).
    - **Getting an observer needs no cast**: `&*h` (or `&h[i]`) is a
      plain `*T` by the `&` operator's typing rule, and doesn't consume
      `h`. For a raw address, `&*h as uintptr` goes through a plain
      pointer, which is unrestricted.
  - **A plain, non-owning `*T` remains the right (and sufficient) type
    for general-purpose traversal/utility functions** — e.g. a
    `map`-style helper that walks `[p, p + len)` applying an operation
    to each element neither frees anything nor retains the pointer past
    the call, exactly the "observe, don't own" role plain `*T` already
    has. `*const T` (the pointer-to-const syntax above) tightens this
    further for a read-only pass. The ownership-tracking design doesn't
    get in the way of writing this kind of reusable helper — it was
    never meant to.
  - **The same "a plain `*T` must not be stored somewhere that outlives
    the call" check (above) also catches classic stack-pointer escape
    for free** — "return the address of a local" is the same underlying
    question ("does this pointer's value outlive what it's guaranteed
    valid for") as the heap use-after-free case, just with a stack
    address instead of a freed heap one. No separate mechanism needed;
    this was a deliberate design check during the discussion, not an
    afterthought bolted on.
- **Pointer-to-const syntax: `const` gains a second position in a
  pointer type, meaning "pointee is const" rather than "the pointer
  binding is const."** Today, `const p : *T` (§3.10) only makes the
  *pointer binding* immutable — `p := other;` is rejected, but `*p :=
  value;` (writing through it) is still allowed even so. There was
  previously no way to express "the pointee itself is read-only"
  (C's `const T*`) at all — arguably the more commonly useful of the
  two guarantees in practice, and entirely missing. Reuses the
  existing `const` keyword in a new position, no new keyword needed —
  `const` binds to whatever type follows it immediately, mirroring
  C's own `const`-placement convention adapted to this language's
  prefix `*T` pointer-type style:
  ```postulate
  const p : *T;         // unchanged: p itself can't be reseated
  mut p : *const T;      // new: p can be reseated, but can't write through it
  const p : *const T;    // both: neither reseatable nor writable-through
  ```
  Composes freely with `own` (an orthogonal axis — who's responsible
  for freeing vs. whether the pointee is writable): `own *const T` is
  a coherent, meaningful type ("I'll free this, but won't mutate it
  until then").
- **Adversarial test coverage, once Edsger's final v1 version exists**:
  deliberately try to break the memory-safety guarantees above with
  real, hostile fixtures — programs that leak allocated memory on
  purpose (never free/return/store an `own *T`, expecting a compile
  error) and programs that deliberately issue a use-after-free (free
  an `own *T`, then dereference a still-around plain `*T` observer of
  the same address, expecting the automatic `valid()` check to catch
  it). Not a "does it compile" smoke test — the actual goal is
  confirming the compiler **rejects** these programs as designed, the
  same "verified against real fixtures with checked exit codes/output"
  discipline this whole plan already holds every other step to (see
  "About this document," above), applied specifically to the
  ownership/validity feature once it exists.
- **Pointer-arithmetic `+` becomes non-commutative.** Currently (§2.5)
  both `p + n` and `n + p` are valid, and `p[i]` desugars to `*(p + i)`
  with no operand-order restriction — mirroring C, where `p[i]` and
  `i[p]` are both legal and mean the same thing. v1 instead requires
  the pointer to be the **first** operand: `p + n` valid, `n + p` a
  type error, `p[i]` stays valid, `i[p]`/`*(i + p)` (pointer as the
  *second* operand to `+`) becomes an error. Pure consistency gain — C
  itself has never had a real use for the commutative form.
- **Float literals gain a based form, reusing the existing integer
  `based_form` machinery** (§1.5: `based_form ::= digit+ "n"
  value_digit+`, bases 2/8/10/16). Extended grammar:
  `based_form ::= digit+ "n" value_digit+ ("." value_digit+)?
  (exponent)?`, where a fractional part makes the literal a float
  untyped constant (joins the existing float-family anchoring, §3.7)
  instead of an integer one — e.g. `2n101.001` = `5.125` (binary
  `101.001`), `16nf.0p3` = `15.0 * 16^3` = `61440.0`. **Every supported
  base gets an exponent, and the exponent's own multiplier is that same
  base** — not always base-10 or always base-2 the way e.g. C's hex
  floats fix the exponent to a power of 2 regardless of the mantissa's
  own hex digits; here `BASEn...eN`/`BASEn...pN` always means
  `mantissa * BASE^N`. **Exponent marker is `e`/`E` for every base
  except base 16, which uses `p`/`P` instead** — forced by the base-16
  digit alphabet itself including `e`/`f`, the same reason C's own hex
  floats use `p`. The exponent's own digits are always plain decimal,
  regardless of the literal's base (only the mantissa digits and the
  power's own base follow `BASE`).
- **A real, native `string` type**, not just something buildable out of
  `*char`/`char[N]` in the standard library. A string literal can be
  either a fixed-`N`-element `char` array or a real `string` value — an
  anchor (in the same family as the existing integer/(planned) float
  anchors) will be needed on the literal itself to say which one a
  given `"..."` should be.
- **`->` as implicit pointer dereference**, alongside the existing
  explicit `*p`/`(*p).field` forms — e.g. `p->field` instead of
  `(*p).field`. Exact desugaring and precedence still need pinning down
  when this is actually written into the reference (presumably
  postfix, same tier as `.`/`[]`/`()`, §3.1's own precedence table).
- **A compiler warning when an anchored numeric literal overflows its
  own anchor's type** — e.g. `300n8` (a base-anchored literal that
  can't fit in the width the anchor implies). Diagnostic-only, no
  change to what compiles or runs.
- **`elseif` becomes a real, direct n-way branch construct, not sugar
  for nested `if`/`else`.** §4.3 currently states explicitly that
  `elseif` "is pure sugar for that nesting" (desugars to nested
  `if`/`else` before or during semantic analysis). This reverses that:
  the AST/semantic representation keeps an `elseif` chain as one flat,
  n-branch construct, matching the general n-branch guarded-command
  shape §7's own branch-correctness rule already reasons about (the
  same section that currently justifies `elseif` as sugar precisely
  *because* the two shapes were considered equivalent for proof
  purposes) — chosen because a flat representation is what that
  proof rule wants to see directly, not reconstructed from nesting
  depth. `elseif` is not implemented in Edsger yet, so this changes a
  design decision only, no shipped behavior. A `switch`/`match`
  construct was considered and explicitly rejected — redundant once
  `elseif` chains are real, top-level branches.
- **`std` syscall-wrapper naming: swap which of `sys_exit`/
  `sys_exit_group` gets the shorter, more obvious `std` name.** A
  caller reaching for "exit" almost always means "end the whole
  process," not "end this one thread" — so the `std` wrapper around
  `sys_exit_group` should get the short name (`std:exit`), and the one
  around `sys_exit` the longer, more specific one (`std:exit_thread`),
  the reverse of naming them in raw-syscall order. `std` itself doesn't
  exist yet (§5 lists a standard library as deferred beyond this plan
  entirely) — recorded here so the naming is already decided whenever
  a `std` actually gets built.
- **Replace a misleading note in §5.3a (`ref` parameters) — expanded
  2026-09-05 with real replacement content, not just a deletion.** The
  current text ("A `ref` parameter may not also be a composite type
  passed alongside §3.9's by-value copying rule...") reads as if `ref`
  is restricted away from struct/array types — it isn't (the language
  has no syntax to mark a parameter "by-value" in the first place, so
  a parameter being *both* `ref` and by-value-copied was never
  reachable to begin with; the note was trying to state that
  impossibility, confusingly). Originally slated for outright deletion;
  now replaced with two things actually worth stating explicitly:
  1. **The by-value default is full, unqualified deep copy — every
     level of nesting, always.** A struct/array parameter, return
     value, or `:=` copy source (§4.2) copies its *entire* value,
     recursively through every nested struct/array field, not a
     shallow/reference-style copy of any kind. **If a program wants
     anything other than a full copy — sharing, aliasing, a handle to
     one underlying instance — that is never the default; it must be
     built explicitly**, today via an explicit pointer field/parameter
     (`*T`, a real, visible address the programmer chose to share), and
     later via `own *T` (`v1.3.5`) for a verified-owning handle. There
     is no "shallow copy" language feature to reach for by accident.
  2. **`ref` is not a copy-avoidance special case of the by-value rule
     — it's a structurally distinct parameter-passing mode**, worth
     spelling out precisely because it's easy to under-explain as "like
     `*T` but nicer syntax": a `ref x : T` parameter is a restricted,
     non-reseatable **alias** to the caller's own storage, not a
     first-class pointer *value*. Concretely, contrasting `f(ref x)`
     against `f(&x)` calling a `*T` parameter `p`: `p` can be
     reassigned inside the function (`p := p + 1;`, `p := &other;`,
     losing the connection to `x` entirely), can be `null`, supports
     full pointer arithmetic/comparison/`as`-casting (§2.5) — none of
     which apply to `ref x`, which always, for the whole function
     body, names exactly the one storage location the caller supplied,
     never reseatable, never null, no arithmetic. The call-site
     requirement is actually identical for both (`ref x` and `&x` both
     require `x` to be a real lvalue, §3.10) — the difference is
     entirely in what the callee is permitted to *do* with what it
     received, not in what the caller must supply. Worth noting: this
     also means `ref` falls entirely outside the pointer-provenance
     risk class discussed above (no `uintptr` roundtrip, no arithmetic,
     nothing to reseat) — it's the safe end of a spectrum `*T` sits at
     the general-purpose, riskier end of.
  3. **A documented (non-enforced) style guideline, decided 2026-09-05,
     directly motivated by the `f(ref x)` vs. `f(&x)` contrast just
     above**: prefer `ref` over a raw pointer parameter wherever `ref`
     is actually sufficient (i.e. the callee never needs to reseat the
     parameter, accept `null`, or do pointer arithmetic/comparison on
     it — just read/write the caller's one value). Not a compiler-
     enforced rule, purely rule-of-thumb wisdom: a `ref` parameter is
     narrower on every axis above, which is exactly what makes it
     safer by construction — no reseating bug is possible, no null
     check is needed, and (per the pointer-provenance entry above)
     it's entirely outside that whole risk class, since there's no
     `uintptr` roundtrip or arithmetic to worry about in the first
     place. Reach for `*T` only when the extra generality (nullability,
     reseating, arithmetic) is actually needed, not by default.
- **A documented (non-enforced) naming convention**: `std` struct/
  function names start lowercase, user-defined ones start uppercase.
  Not a compiler-checked rule — just written down as guidance, since
  following it sidesteps name collisions between `std` and user code
  without the language needing to arbitrate them itself.
- **A custom `[]` (indexing) operator overload for structs — considered
  and explicitly left out of v1.** §5.4 currently allows overloading
  only §3.2–§3.4's binary operators (arithmetic/bitwise/comparison/
  logical) — `[]` isn't among them, and stays that way. This is real,
  future Noam (v3, OOP) scope, not v1 — no reference change needed now,
  this line exists only so the idea doesn't get silently lost.
- **Plain generic functions move into v1 scope — reversing the
  earlier "deferred to Noam alongside polymorphism" call (§11/§5).**
  Motivating need: writing the same function once per concrete type
  (`max_int32`, `max_int64`, `max_uint32`, ...) doesn't scale, and
  isn't what a language this deliberately explicit-and-typed should
  force. **Monomorphization, not runtime dispatch** — the only
  approach consistent with everything else this language already does
  ("no hidden runtime cost": erased contracts in a normal build,
  opt-in bounds-checking, `own`'s own compile-time-only tracking) —
  LLVM IR itself has no generic-function concept, so the alternative
  (a uniform boxed representation plus a vtable-style dispatch
  mechanism, Java-erasure style) would be the first genuinely
  runtime-cost-bearing abstraction in the whole language, rejected on
  that basis alone. Concretely: the compiler tracks every distinct set
  of concrete types a generic function is actually instantiated with,
  across the whole program, and Codegen emits one specialized LLVM
  function per instantiation — a real, new compiler phase (a
  monomorphization pass), not a small extension of anything existing.
  **Verification leans on Why3's own native support for polymorphic
  types/functions** — WhyML itself already has these, so a generic
  function's `requires`/`ensures` can plausibly be stated and checked
  *once*, generically, rather than re-verified per monomorphized
  instance — the exact split (verify generically vs. per-instance) is
  implementation detail for whenever this is actually designed in
  full, not resolved here.
  **Type classes (bounded/constrained generics — "T must support
  `==`", trait/interface-style bounds) are explicitly set aside for
  now, not decided either way** — a materially larger design layer on
  top of plain generics (bound declarations, constraint checking,
  coherence rules), and the user's own instruction is specific:
  **the final v1 language must explicitly settle whether it includes
  type classes, even if the answer ends up being no** — this is not
  something to leave silently unresolved the way, say, `[]`-operator-
  overloading is explicitly punted to Noam above. Whoever closes out
  v1's own design has to make this call one way or the other before
  v1 is considered finished, not just quietly ship without generics
  bounds and call it done.
- **Signed integer division/remainder semantics, decided 2026-09-05 —
  document this one with real care: getting the description wrong has
  a direct, observable runtime-cost consequence for every program that
  divides, not just a cosmetic documentation error.** Two's-complement
  has exactly one asymmetric edge: an N-bit signed type's range is
  `[-2^(N-1), 2^(N-1)-1]`, one value short on the positive side. This
  breaks two different operations, and they must **not** be conflated
  in the reference — they get different treatment:
  1. **Negation, `-INT_MIN`** (mathematically `2^(N-1)`, unrepresentable)
     — already fully covered by the general wraparound policy (see this
     plan's own "Decided checkpoint: verification is mandatory, integer
     overflow policy, and the `nsw`/`nuw` discharge rule," 2026-09-05):
     the hardware's native two's-complement negation already produces
     the wrapped result (`-INT_MIN == INT_MIN`) for free. No special
     case, no runtime cost, nothing new to specify beyond the general
     policy.
  2. **Division/remainder, `INT_MIN / -1` and `INT_MIN % -1`** — this is
     the one that actually needs new specification, because unlike
     every other arithmetic operator, **the hardware does not offer a
     free, always-defined path here.** x86's `idiv` instruction faults
     (`#DE`, surfaces as `SIGFPE` on Linux) on exactly this input —
     LLVM's own language reference documents `sdiv`/`srem` as undefined
     on it for the same reason (the instruction lowers straight to
     `idiv`). This is mechanically the same trapping condition as
     **division by zero** (`idiv` faults on both `divisor == 0` and
     `divisor == -1 && dividend == INT_MIN`) — the two should be
     documented and implemented as one combined guard on the same
     instruction, but they get **different resolutions**, and the
     reference must state both explicitly, not just one:
     - `INT_MIN / -1` and `INT_MIN % -1` are **defined to yield
       `INT_MIN`** — the correctly-truncated wraparound result (the
       same "truncate the true mathematical result to this width"
       story every other operator already tells), substituted instead
       of letting `idiv` execute.
     - Division/remainder by zero has **no** such candidate value —
       mathematically meaningless, not just unrepresentable — so it
       stays a real, controlled trap (a defined halt/diagnostic, not a
       raw `SIGFPE`), never a substituted number.
  - **The actual codegen mechanism, and why its cost is not fixed —
     this is the part that most needs to be unambiguous in the
     reference, per the user's own explicit concern that a wrong
     verification result has a real runtime-cost consequence, not just
     a correctness one:**
     - `v1.3.3` generates an implicit proof obligation for **every**
       signed `/`/`%` operation: divisor is never `0`, and never `-1`
       simultaneously with the dividend being this width's `INT_MIN`.
     - **If discharged** (proved this build, or resting on a
       `verified`-trusted axiom — see the verification-mandatory
       correction in `[[project-postulate-overview]]`) — Codegen emits
       the bare `sdiv`/`srem`, no guard, **zero added runtime cost**.
       This is the path a well-specified program (e.g. one with a
       `requires divisor != 0` contract the type/range system can
       actually use) reaches.
     - **If not discharged** — Codegen inserts an explicit runtime
       guard before the instruction (check `divisor == 0` → trap;
       check `divisor == -1 && dividend == <width's INT_MIN>` →
       substitute `INT_MIN`; otherwise execute the real `idiv`/`irem`).
       This has a real, nonzero, per-division cost — two comparisons
       and a branch — **the reference must say this plainly**: an
       unverified division is not free the way unverified addition is,
       because addition's safety net is a hardware-native wraparound
       with no extra instructions, while division's safety net is a
       compiler-inserted branch. Understating this (e.g. describing
       division as "just as free as the other operators, if unproven")
       would be a real, misleading omission given how central "no
       hidden runtime cost" is to this language's own design premise.
     - **Current bootstrap-era reality**: since `v1.3.3` doesn't exist
       yet, every signed division in Edsger today would need the full
       runtime guard unconditionally (not yet implemented in
       `Codegen.ptl` as of this writing — confirmed via `grep`, no
       `sdiv`/`INT_MIN` guard exists there yet; this is a real,
       tracked gap, not a documented-and-shipped behavior).
  - **Not decided here, flagged for whenever this is actually
     implemented**: the exact diagnostic/exit-code shape of the
     division-by-zero trap (matching Hoare's own `POSTULATE_STACK_CHECK`
     convention of a specific, documented exit code would be
     consistent with existing precedent, but no code number is chosen
     yet).
- **Pointer&harr;`uintptr`&harr;pointer round-trips: a documented usage
  discipline, plus a new reference section cataloging Edsger's own
  toolchain-trust assumptions — decided 2026-09-05.** Motivated by
  `field_notes_for_edsger.html`'s own priority-board item 04
  (pointer/`uintptr` provenance loss under optimization). Unlike the
  overflow/division items above, this one is **not** a gap in the
  language's own defined semantics — §2.5's conversion table already
  fully specifies `*T` to/from `uintptr` as "the raw address," and
  nothing here changes that definition. The open risk lives entirely
  in whether `opt`'s actual LLVM passes correctly *implement* that
  already-correct definition under aggressive alias analysis, which is
  a real, non-hypothetical miscompilation class in C/Rust history
  (never a mere "weaker optimization" — the wrong-direction failure
  mode is the optimizer wrongly assuming **no** aliasing and silently
  reordering/eliminating a load or store, not just failing to optimize
  something).
  - **Two cases, confirmed by reading `Codegen.ptl`'s own lowering,
    that must not be conflated**: (1) a pointer minted fresh from a
    foreign/kernel address (`sys_mmap`'s return, `uintptr as *T`) has
    no prior Postulate-side provenance to lose — `inttoptr` here is
    always safe, the sanctioned and only real use of this conversion
    direction today. (2) Round-tripping an **existing** Postulate
    pointer through `uintptr` (`p as uintptr`, arithmetic, `... as
    *T`, dereference) is the risky case — confirmed the language
    already has a provenance-safe alternative for it: pointer
    arithmetic (`p + n`, §2.5) lowers via `getelementptr`, which never
    leaves pointer type and so never raises this question at all.
  - **Preferred-method rule, to be stated explicitly in the
    reference**: whenever a live pointer to rebase from is available,
    built-in pointer arithmetic (`p + n`/`p - n`, §2.5) is the
    preferred, provenance-safe way to compute a new address — **not**
    `(p as uintptr) + n as *T`. The `uintptr` round-trip is reserved
    for genuinely opaque/foreign addresses with no existing Postulate
    pointer to arithmetic against (the syscall-boundary case above).
  - **New reference section, exact number/placement decided at the
    batch update: a catalog of the specific properties of the
    underlying LLVM/`opt` toolchain that Edsger's own correctness
    depends on, beyond the language's own defined semantics** — the
    user's own explicit request. This is a distinct kind of entry from
    ordinary language-semantics documentation: it's a **trust-boundary
    list**, marking every place where "the reference defines X"
    and "`opt` actually implements X correctly" are two separate
    claims, the second resting on the LLVM backend rather than on
    anything Postulate's own compiler or Why3 verification controls.
    Pointer-provenance handling in `ptrtoint`/`inttoptr` round-trips is
    this catalog's first, motivating entry. **Explicitly not something
    `v1.3.n` verification can close**: Why3 verification proves a
    Postulate program correct relative to the *language's own*
    defined semantics (what the reference says `uintptr` conversions
    mean) — it does not, and structurally cannot without separately
    verifying LLVM itself, prove that `opt`'s actual optimization
    passes implement that semantics bug-free on every input at every
    `-O` level. The empirical backstop for this specific residual risk
    is the differential-testing discipline the survey's own findings
    already recommend throughout: a black-box fixture doing the exact
    `p as uintptr` / arithmetic / `as *T` / dereference round-trip,
    diffed across `-O0`..`-O3`, re-run on every LLVM toolchain upgrade
    — not a one-time check, since the risk is tied to `opt`'s current
    heuristics, which can change across LLVM versions.
- **NaN: fixed a real, confirmed comparison bug, plus a decided
  domain-obligation strategy for making NaN provably unreachable where
  it matters — 2026-09-05.** Motivated by `field_notes_for_edsger.html`'s
  priority-board item 05.
  - **Fixed, not just decided**: `Codegen.ptl`'s `cg_float_cmp_pred`
    used the ORDERED `fcmp one` predicate for `!=`, same as every other
    comparison. This is backwards specifically for `!=` — IEEE-754 (and
    §2.4's own already-written rule, "NaN compares unequal to
    everything, including itself") requires `NaN != NaN` to read
    `true`, but `one` (ordered-and-not-equal) is false whenever either
    operand is NaN, the opposite result. Fixed to the UNORDERED `une`
    for `!=` only — every other comparison (`==`, `<`, `>`, `<=`, `>=`)
    correctly stays ordered, since IEEE-754 defines all of *those* as
    false whenever NaN is involved. `kitchen_sink_v1_1.ptl`'s own
    `demoNaN` previously asserted the **wrong** behavior as a
    documented "quirk" — corrected to assert the right one
    (`nanv != nanv` is now `true`, `nanv == nanv` stays `false`).
    **Verified end-to-end, 2026-09-05**: full `codegen_cases` regression
    (unaffected), the corrected `kitchen_sink_v1_1.ptl` black-box test
    (18/18, `demoNaN` included), and all four white-box tests (6/6,
    6/6, 16/16, 14/14, unchanged) — all green against a real two-stage
    self-hosted rebuild.
  - **Separately, a verification-strategy decision for NaN
    *reachability* itself, unlike the fix above** — IEEE-754 arithmetic
    is already total (every operation yields *some* defined bit
    pattern, NaN included), so unlike the `INT_MIN`/-1-division item
    above, there's no crash/UB risk here needing a runtime guard. The
    concern is purely about **verification provability**: IEEE-754
    makes every ordered comparison against NaN false, so *any*
    non-trivial `ensures` clause constraining a float result's
    magnitude or ordering (`ensures result >= 0.0`, `ensures result <
    bound`) is implicitly also claiming "and it isn't NaN," whether or
    not that's written down — a NaN result makes such a postcondition
    false/unprovable, not silently accepted.
    **Correction to an earlier draft of this discussion**: that draft
    illustrated the concern with §2.4's own example, `ensures result ==
    result` — the user correctly rejected this as a bad example: a
    postcondition that only restates reflexivity says nothing about
    what the function actually computes, and if that were the real
    concern, it would make full functional verification pointless.
    (Also worth noting, though not the user's main point: Why3 itself
    already keeps IEEE `.=` comparison and the underlying logical model
    equality as two distinct notions, so this was never actually a
    soundness gap in the *prover* — the real, practical issue is
    provability of ordinary, meaningful postconditions, as above, not
    the tautological example.) **Flagged for the batch update**: §2.4's
    own example is worth replacing with a real one along these lines
    when the reference is next revised.
  - **Confirmed sources of reachable NaN, today**: (1) `0.0 / 0.0`; (2)
    indeterminate forms built from an intermediate `±inf` (`inf - inf`,
    `inf + (-inf)`, `0.0 * inf`); (3) `**`/`_/` with a negative base and
    a non-integer exponent (the fractional-power path lowers through
    `ln`, undefined for a negative argument — `2 _/ (-4.0)` is the
    concrete case already exercised as `demoNaN`'s cousin in the
    kitchen-sink suite); (4) raw memory reinterpreted as a float through
    `*T`↔`*U` pointer casts (§2.5) — any bit pattern, NaN's included,
    since nothing about pointer reinterpretation is float-aware; (5)
    propagation — once any of 1–4 produces a NaN, it contaminates
    essentially every arithmetic expression that touches it afterward.
  - **Decided split, matching the pattern already set by the overflow
    and division items above**: for (1)–(3) — genuine arithmetic domain
    violations — `v1.3.3` generates an implicit "operands are in the
    valid domain" proof obligation per NaN-capable operation (divisor
    `!= 0.0`; base `>= 0.0` unless the exponent is proven to be a whole
    number). **Discharged** → the compiler/prover can then also
    discharge downstream postconditions that depend on the result not
    being NaN, which is the actual payoff (see the corrected example
    above) — not a runtime-cost concern, since there is nothing to
    guard against at runtime either way. **Undischarged** → the
    operation is still perfectly legal and still runs — it may
    legitimately produce NaN, which then propagates per IEEE-754,
    exactly as it does today; no trap, no substituted value, no runtime
    cost, because nothing here was ever unsafe to execute, only
    unproven. For (4) — raw memory reinterpretation — **explicitly not
    something the type system can close** without banning pointer
    reinterpretation broadly, which isn't realistic for a systems
    language; documented as an accepted, inherent gap, the same
    category as "any bit pattern is constructible via unsafe memory
    tricks."
- **Struct-copy semantics at every access path — resolved by existing
  grammar, not a new decision; a test fixture is the real remaining
  action item — 2026-09-05.** Motivated by `field_notes_for_edsger.
  html`'s priority-board item 06 (C#'s "mutate through a property
  getter, the write vanishes" / Go's "value-receiver mutates a copy" —
  an access path that *looks* like a real lvalue but is secretly a
  temporary).
  - **This bug class is already structurally excluded**, confirmed by
    reading §3.10's own grammar: `lvalue ::= "*" lvalue | identifier
    ( "[" expr "]" | "." identifier )*` — an `lvalue` can only ever
    start from a bare `identifier`, never from a function call. `f().
    field := 5;` is a **parse error**, not a silently-accepted mutation
    of a throwaway copy — there is no AST shape for it to produce. This
    is the same deliberate narrowing that already makes a `ref`
    argument or an `as`-cast's left operand require a real lvalue
    (§3.9/§3.7a) — a single, consistently-applied grammar restriction,
    not a special case invented for this survey item.
  - **Directly confirmed by this project's own prior work**: the
    `gen_addr` `CALL_EXPR` fix from the self-hosting effort (this
    plan's own "Achieved: `build/codegen` self-hosts" section) is only
    ever reachable through the general, *read-only* `postfix` grammar
    (e.g. `expr_pos_tok(x).offset` as a value read out of a call
    result) — never through `lvalue`, since the parser never builds an
    `ASSIGN_STMT` whose target is a `CALL_EXPR` to begin with. The
    temporary stack slot that fix allocates can therefore never be
    mistaken for real, writable storage by anything downstream.
  - **What's genuinely left is a codegen-correctness question, not a
    design gap**: whether every value copy — struct/array literals,
    by-value parameters, nested struct-in-array/array-in-struct copies
    — is actually generated as a full, independent copy at every
    nesting level, matching §3.9/§4.2's already-unambiguous "always a
    full copy" rule (see the deep-copy-default clarification below).
    Added `Edsger_v1/tests/blackbox_cases/struct_copy_semantics.ptl`
    to close this out empirically rather than leave it as an assumption
    — see that file for the specific cases exercised. **Verified,
    2026-09-05**: 8/8 checks pass (by-value struct, by-value
    struct-with-array-field, struct-field-read-copies-independently,
    whole-array-of-struct copy, `ref` variants of each contrasted
    against their by-value counterpart) — every value copy tested is
    genuinely independent, and `ref` genuinely aliases, at every level.
  - **A real, separate discrepancy surfaced while writing that test,
    worth its own follow-up, unrelated to struct-copy correctness
    itself**: §3.9 states a `ref` argument must write `ref` explicitly
    at the call site too (`f(ref arg)`, "mandatory, not optional or
    inferred") — but the **current parser rejects that** (`f(ref x)` is
    a parse error) and only accepts a bare `f(x)`, confirmed both by a
    minimal isolated test and by `kitchen_sink_v1_1.ptl`'s own already-
    working `refBump(counter);` (no `ref` at the call site, and this
    file has been green throughout this whole project). **Resolved
    2026-10-28: the reference is right and the parser is behind** (the
    user's call, applying the standing rule that the design, not the
    lagging implementation, is the primary reference). `f(ref x)` is
    the one correct call-site form, and a call that passes an lvalue to
    a `ref` parameter without writing `ref` is to become an error.
    When the parser catches up, `kitchen_sink_v1_1.ptl`'s
    `refBump(counter);` and every `ref` call in
    `struct_copy_semantics.ptl` must be rewritten to the `ref` form at
    the same time — until then they deliberately keep the form the
    current parser accepts, so the suite stays green.
  - **While documenting this, also decided and written into the queued
    §5.3a replacement above**: the by-value default is unqualified deep
    copy at every nesting level, full stop — any other sharing
    behavior must be built explicitly (a pointer today, `own *T` once
    `v1.3.5` exists), never reached by accident. Also clarified there,
    prompted by the user's own question: `ref` is not a copy-avoidance
    exception to this rule but a structurally distinct, deliberately
    more restrictive alias mechanism than a plain `*T` parameter
    (non-reseatable, never `null`, no arithmetic) — see that entry for
    the full `f(ref x)` vs. `f(&x)` contrast.
- **Operator overloading narrowed to comparisons only — implemented
  and verified, 2026-09-05.** Motivated by `field_notes_for_edsger.
  html`'s priority-board item 07 (`==` declarable without a matching
  `!=`, or in only one operand order — C#'s `GetHashCode`-mismatch and
  C++'s member/free-function asymmetry are the same root cause).
  **Decided**: §5.4's overloadable operator set shrinks from eleven
  symbols (`== != < > <= >= + - * / %`) to exactly the six comparisons
  (`== != < > <= >=`). Arithmetic on a custom type is no longer
  spelled with an operator at all — an ordinary, explicitly-named
  function (`money_add(a, b)`, not `a + b`) does the job instead. Less
  flexible, deliberately: the user's own reasoning is that this keeps
  both the reference and the compiler's resolution/codegen path scoped
  to the one case (struct/array comparison, §3.4) that motivated
  overloading in the first place, rather than a general ad-hoc
  operator-definition facility.
  - **Implemented**: `Parser.ptl`'s `is_overloadable_operator`
    (previously lines 1803–1811) shrunk to the single six-way check.
    **A real, pre-existing bug surfaced while touching this
    function, unrelated to today's narrowing**: it was already MORE
    permissive than even the old, eleven-symbol documented set —
    it also silently accepted bitwise/shift (`& | ^ << >>`) and logical
    (`&& ||`) tokens, none of which §5.4 ever documented as
    overloadable. Dropped along with the arithmetic symbols, not a
    separate fix, since nothing in the tree ever declared one (see
    below).
  - **Verified, 2026-09-05**: confirmed via `grep` across the whole
    tree that no existing file (`src/`, `tests/`, `vendor/`) ever
    declared an arithmetic/bitwise/logical operator overload — the only
    real overload anywhere is `kitchen_sink_v1_1.ptl`'s own `operator
    ==(Point, Point)`, unaffected. Full `codegen_cases` regression,
    `kitchen_sink_v1_1.ptl` (18/18), and `struct_copy_semantics.ptl`
    (8/8) all still green against a rebuild. New negative probe added,
    `Edsger_v1/tests/blackbox_cases/err_arith_operator_overload.ptl`
    (`operator +(Money, Money)`) — confirmed rejected with a parse
    error, closing the loop empirically.
  - **Decided but NOT yet implemented — a real, thoroughly-specified
    design for the six comparison operators' own internal derivation
    rules, queued for a future session**: the goal is that a program
    never has to (and, for a pair within the same rule, never may)
    hand-write both members of a logically-linked pair, removing the
    inconsistency risk at the source rather than hoping the programmer
    keeps two independent definitions in sync. **No cross-derivation
    between the equality group and the ordering group** — deliberately,
    matching Haskell's own `Eq`/`Ord` separation (`Ord` requires `Eq`
    as a superclass but never derives `==` from `compare`) — a type
    with only `<` defined still has no usable `==`/`!=` unless one is
    given or the built-in rule already applies, exactly as today.
    1. **Equality group `{==, !=}`, valid for *any* `(A, B)` pair,
       heterogeneous included**: at most one of the two may be declared
       for a given `(A, B)`; declaring both is a new compile error
       ("`==`/`!=` cannot both be overloaded for the same operand
       types — define one, the other is derived automatically"). The
       missing one is synthesized as the plain negation of the other,
       `a != b := !(a == b)` (or the reverse) — **always safe regardless
       of whether `A` equals `B`**, since negation never reorders the
       operands, only wraps the result. (This safety-regardless-of-
       symmetry point is the user's own correction to an earlier draft
       of this design, which had lumped equality in with the ordering
       group's swap-based restrictions below without needing to.)
    2. **Ordering, reorganized into two independent negation pairs
       instead of one swap-based pair — the user's own key insight**:
       `{<, >=}` and `{>, <=}`. Within either pair, the same negation
       rule as equality applies, for *any* `(A, B)`: `a >= b := !(a <
       b)`, `a <= b := !(a > b)` — same operand order, always safe.
       **The cross-pair link (`<` and `>` are also related by swapping
       operands, `a > b ≡ b < a`) is the one place symmetry actually
       matters**: swapping `(A, B)` only stays the same declaration
       triple when `A == B`. So: for a **symmetric** `(A, A)` pair,
       declaring any *one* of the four ordering operators is enough to
       derive all four (within-pair negation, plus the swap connecting
       the two pairs); for a **heterogeneous** `(A, B)`, `A ≠ B`, only
       within-pair negation is available — declaring `<(A, B)` gets you
       `<` and `>=` in that one direction for free, but `>(A, B)`/
       `<=(A, B)` (the *other* direction) needs its own explicit
       declaration (which then, in turn, auto-completes its own pair).
       No other overloadable operator has this asymmetry: confirmed
       there is no seventh comparison hiding a similar issue (the six
       comparisons are exactly 1 negation-safe-always pair + 2
       negation-safe-always-but-cross-pair-swap-symmetric-only pairs;
       arithmetic operators are no longer overloadable at all per the
       decision above, so the question doesn't even arise for them —
       though a `+`/`-`/`negate` minimal-complete-definition in
       Haskell's own `Num`-class style was raised as a *possible*,
       explicitly out-of-scope future idea if overloading is ever
       reopened, not something to pursue now).
    - **Implementation sketch for whenever this is picked up**: two new
      Sema-time additions, no Codegen changes needed. (a) At
      `operator`-declaration time, when registering `==`/`!=`/`<`/`>`/
      `<=`/`>=` for a given `(A, B)`, check whether its negation partner
      (always) or swap partner (only when `A == B`) is already
      registered for the applicable triple, and reject the declaration
      if so. (b) At expression-resolution time, when a comparison has no
      direct overload for its `(A, B)` but a derivable partner does,
      synthesize the equivalent rewritten expression instead of
      failing — the same "resolved as a rewrite into an existing node
      shape, before Codegen ever sees it" idiom §3.2 already documents
      for `_/` desugaring to `**`, applied here to `!`/operand-swap
      instead. `Sema.ptl`'s `OperatorOverload` struct (`op_type`,
      `left_type`/`left_file`, `right_type`/`right_file`, `decl`,
      `file_idx`) currently has no pairing/derivation concept at all —
      this would need new fields or a small side-table, from scratch.
- **Missing operator, flagged 2026-09-05: no logical XOR (`^^`) exists
  anywhere in the reference, alongside `&&`/`||`.** Queued as a new
  §1.6/§3.1/§3.5/§3.6 addition (not yet implemented in the lexer/
  parser/Sema/Codegen — this is a documentation-stage decision only):
  - **New token `^^`** (§1.6's operator list), lexed the same maximal-
    munch way `&&`/`||`/`<<`/`>>` already are.
  - **New precedence level, `logic_xor`, between `logic_or` (`\|\|`)
    and `logic_and` (`&&`)** — deliberately mirroring `bit_or > bit_xor
    > bit_and`'s already-existing ordering (§3.1) at the logical level
    instead of inventing an unrelated placement. Left-associative,
    matching `&&`/`||`'s own associativity (XOR is associative and
    commutative, so this is a free, uncontroversial choice, not a real
    design decision).
  - **§3.5 gains a third logical operator**: `bool` operands only,
    both sides, result `bool` — same shape as `&&`/`||`.
  - **§3.6 needs an explicit carve-out, not just a silent addition**:
    unlike `&&`/`||`, `^^` is **never** short-circuit — XOR's result
    genuinely depends on both operands in every case (there is no
    value of either side that makes evaluating the other unnecessary,
    unlike `&&`'s false-short-circuit or `||`'s true-short-circuit).
    This needs to be stated explicitly, not left to be inferred from
    silence, since it's the one binary logical connective in the
    language that structurally cannot skip an operand.
  - **Not defined as sugar for `!=`, even though the two are value-
    identical for `bool` operands** (`a ^^ b` and `a != b` compute the
    same result) — implementation note for later: compiles directly to
    LLVM's own `xor i1` instruction, the natural single-instruction
    realization of boolean XOR, rather than routing through the
    comparison-operator codegen path for no benefit.
- **Cross-file/cross-module symbol mismatch — a two-layer, content-
  hash-based defense, fully specified 2026-10-19, nothing implemented
  yet (this is a `v1.4.1`/`v1.4.2`-era mechanism).** Motivated by
  `field_notes_for_edsger.html`'s priority-board item 08: C/C++
  linkers match symbols by name only, never by signature — a caller's
  header-declared prototype and a callee's real, independently-
  compiled definition can silently disagree, and the linker has no way
  to notice (the mechanical root of real ODR miscompilations: Firefox
  with GCC8+LTO, MySQL blocked from LTO builds until patched).
  - **Why this doesn't affect Postulate *today***: there is no
    separate-compilation step to drift apart in the first place.
    Edsger's whole-program compile opens and parses every `use`d file
    itself, in one process, and Sema always resolves a call against
    the callee's real, freshly-parsed declaration — there is no
    separate "prototype" artifact that could go stale relative to a
    real definition it's supposed to describe.
  - **Why the risk resurfaces, concretely, in two places this plan
    already commits to**: (1) `v1.4.1`/`v1.4.2`'s own `.pto` interface
    cache (the whole point of which is to let the compiler *skip*
    re-parsing/re-verifying an unchanged dependency, trusting a cached
    interface description instead — if that cache goes stale, this is
    exactly C's "header disagrees with the real definition" gap, one
    layer down); (2) a `verified` third-party package shipped as
    `.pto`-only, no `.ptl` source at all (§6.2c, already in this plan)
    — structurally identical to a C library shipped as only a `.h` and
    a prebuilt `.a`/`.so`, where the compiler can *never* check the
    claimed interface against a real definition, because there isn't
    one available to check against.
  - **Layer 1 — a canonical content hash per exported symbol, the
    primary, compile-time check.** SHA-256 over a canonical, purely
    language-level text form (never source formatting, comments, or
    implementation details — only the public-interface-relevant parts,
    matching how `.pto` is scoped to begin with):
    - Function/operator: `fqn "(" type_ref ("," type_ref)* ")" "->"
      type_ref` — **parameter names excluded** (they're not part of
      the call-site ABI contract, only order/count/types and the
      return type are); an operator overload is keyed by `fqn
      "::operator" op_symbol "(" type_ref "," type_ref ")" "->"
      type_ref` instead of a plain name, otherwise identical in shape.
    - Struct: `fqn "{" field_name ":" type_ref ("," ...)* "}"` — fields
      listed in **post-reorder** order, not declaration order: the
      struct-field-layout algorithm (this plan's own "Decided
      checkpoint: struct-field layout," 2026-08-29 — descending
      alignment, ties by descending size, then declaration order, a
      fully deterministic, already-specified part of the language's
      own layout rules, not an Edsger-specific heuristic) runs *first*,
      and the hash is computed over its output. This was the user's
      own fix to an earlier draft that additionally wanted to fold in
      a compiler-version/build-identity component for safety — **not
      needed**, and deliberately left out, *because* the layout
      algorithm is already a pinned specification: any compiler that
      correctly implements the same specified algorithm computes the
      identical post-reorder sequence, and therefore the identical
      hash, for the identical struct — a true cross-compiler,
      cross-version invariant. This matters concretely, not just in
      principle: `project_postulate_roadmap.md`'s own Fothi (v2) is
      expected to consume Edsger-built `.pto` modules someday, and a
      version/build-id component in the hash would have silently
      broken exactly that.
    - A struct-typed component of a signature is **not** spliced in by
      bare name — it's `fqn "#" struct_hash`, that struct's *own*
      content hash, recursively computed the same way. This makes the
      whole scheme Merkle-tree-shaped: changing a struct's own fields
      transitively invalidates every signature hash that references
      it, with nothing else needing to be touched or re-derived by
      hand.
    - **Two more things this scheme depends on being themselves pinned,
      specified parts of the `.pto`/ABI format, not implementation
      details** — for the identical cross-compiler reason as the
      layout algorithm above: the hash algorithm itself (SHA-256,
      fixed, never "whichever hash this compiler build happens to
      use") and the canonical `type_ref` spelling grammar. Either one
      drifting between compilers would quietly reopen the exact gap
      this mechanism exists to close.
    - **Use**: when the real `.ptl` source (or a prior trusted build)
      is available, the compiler recomputes this hash from it and
      compares against the `.pto`'s stored value — a mismatch means
      the cache is stale, and the dependency gets re-verified rather
      than trusted. For a `.pto`-only vendor package, there's nothing
      to recompute *from*, so this layer alone can't independently
      vouch for the vendor's honesty — closing that specific gap is
      what the already-parked "future vendor code-signing idea"
      (`[[project-postulate-roadmap]]`, raised 2026-09-05) would be
      for, not this mechanism.
  - **Layer 2 — symbol mangling, the user's own proposed addition: a
    structural, link-time backstop for when layer 1 wasn't run at
    all** (raw object-level linking with no `.pto` metadata consulted,
    or metadata that was bypassed/corrupted). Every Postulate-*defined*
    function or operator (never an `extern function`, which must keep
    its literal declared name to bind the real external symbol it
    names — this applies only to symbols Postulate itself compiles and
    exports) gets its real, emitted link-time symbol name built as
    `base_name "$" hash16`, `hash16` being the **first 16 hex
    characters (64 bits) of the layer-1 hash above**. Two independently
    -compiled units that disagree about a symbol's signature then
    simply never produce the same mangled name — the **linker itself**,
    through nothing more than its own ordinary name-based matching,
    enforces signature agreement as a side effect, so a mismatch is a
    loud "undefined symbol" link failure instead of silently-wrong
    codegen. Needs no separate metadata field or compiler-version
    check, per the user's own "nem szükséges más metaadat" call —
    the hash itself, already cross-compiler-safe per layer 1, is the
    only input.
    - **Truncation-collision question, raised and answered 2026-10-19**:
      64 bits is a deliberately comfortable, not merely adequate,
      margin. The birthday-bound collision risk only matters between
      *distinct, real* signature variants that ever shared the same
      base name (never between unrelated base names, which can't
      collide regardless of hash) — realistically dozens to low
      hundreds over a symbol's whole version history, never remotely
      close to the ranges below:

      | Truncation | Keyspace | ~50%-collision population |
      |---|---|---|
      | 8 hex (32 bit) | ~4.3×10⁹ | ~65,500 |
      | 12 hex (48 bit) | ~2.8×10¹⁴ | ~16.8 million |
      | **16 hex (64 bit), chosen** | ~1.8×10¹⁹ | ~4.3 billion |

      Chosen over 12 for extra headroom at negligible cost (a few
      extra symbol-name characters). Also worth stating plainly: even
      a hypothetical truncated collision would only ever matter in the
      narrow case layer 1 didn't already catch the mismatch — the
      *primary* check (layer 1's full, untruncated SHA-256 comparison,
      whenever it runs at all) carries the standard ~2²⁵⁶-scale
      collision margin a full cryptographic hash gives, which isn't a
      practical concern at any population size. The truncated link-time
      hash is a backstop for a backstop's blind spot, not the only
      line of defense.
  - **Layer 2 extension — type-identity marker symbols, decided
    2026-10-28** (surfaced while working out how native `enum` fits
    the `.pto`/shadow-cache design, see the enum entry below, but not
    enum-specific). **The blind spot it closes**: layer 2's mangled
    names only cover type dependencies that appear in a *signature*.
    Dependencies that get *inlined into a body* are invisible to it —
    an enum variant's value, a struct field's offset, a `sizeof`
    result. A function like `is_primary(x: uint8) : bool { return x ==
    (Color::Red as uint8); }` keeps the same mangled name when
    `Color::Red`'s value changes, so a stale object file built against
    the old value links cleanly and compares against the wrong
    constant. Layer 1 (the shadow cache's own `.hash`, which tracks
    dependency interface hashes) already catches this whenever it
    runs; the gap is the case layer 2 exists for — layer 1 not run at
    all, most concretely `v1.4.1`'s dynamic linking, where a newer
    shared library with changed type definitions is swapped in
    without recompiling the program that uses it. For structs the same
    gap exists (a field offset inlined behind a pointer cast); enums
    make it the *typical* case rather than an edge case, since using
    variant constants inside bodies is how enums are used at all.
    - **Mechanism**: every user-defined struct and enum (everything
      with a canonical content hash) gets exactly one marker symbol,
      defined in the object file of the unit that declares the type —
      `__pt_type$<name>$<hash16>`, the same `$hash16` scheme as
      layer 2's function names (the first 16 hex characters of the
      type's own layer-1 hash), behind a reserved `__pt_type$`
      prefix so tools and error messages can tell a type marker from a
      function symbol at a glance. Every unit then references the
      marker of every external user-defined type it uses *anywhere*
      after Sema — signature, body, cast, `sizeof`, struct literal.
      That is exactly the dependency set the shadow cache's own
      `.hash` already tracks, so layer 1 and layer 2 now check the
      same set, one at compile time, one at link/load time. A stale
      object references a marker whose hash no longer exists, and
      linking (static) or loading (dynamic) fails loudly instead of
      running silently wrong code.
    - **Transitivity needs nothing extra**: a struct `A` with a field
      of enum type `B` already folds `B`'s hash into its own (the
      Merkle rule above), so a unit using only `A` needs only `A`'s
      marker; `B`'s marker is referenced separately only if the unit
      uses `B` directly, which the "every type used anywhere" rule
      already covers. A unit that declares types but no functions
      still emits an object file, solely to carry its markers.
    - **No function's mangled name changes**, so §6.2c's "a body-only
      edit never invalidates callers" property survives intact. Two
      alternatives were considered and rejected: exporting enum
      variants as real constant symbols that dependents load at run
      time (a memory load on every use — a hidden execution-path
      cost); and folding a function's body dependencies into its own
      mangled hash (callers would be invalidated by a change that
      doesn't affect them at all, breaking §6.2c's modularity). No new
      metadata file either, consistent with layer 2's original "nem
      szükséges más metaadat" decision — it is the same hash, used
      for a second set of symbols.
    - **Mandatory requirement, the user's explicit condition: zero
      cost in static and freestanding builds.** In a statically linked
      or freestanding image (the default `-static` executable today;
      a kernel image under Fothi's `x86_64-unknown-none-elf`,
      `-ffreestanding -nostdlib` target) the marker check must be a
      **purely build-time check that leaves zero bytes and zero
      relocations in the loaded image**. This matters concretely for
      kernels: a self-relocating kernel (KASLR, as Linux does) fixes up
      every absolute address in its image at each boot, so marker
      references left behind as pointer slots would add boot-time
      relocation work on every single boot — exactly the cost the
      condition rules out. A kernel image is never loaded by `ld.so`
      (the dynamic loader is itself a userspace program running on a
      kernel), so nothing would need those slots anyway. **How** to
      realize this with the real toolchain (a non-allocated section,
      a section discarded by the linker script after symbol
      resolution, or the `edsger` driver checking markers itself
      before invoking `ld`) is an implementation decision for
      `v1.4.1`, to be tested, not assumed — in particular it's
      unconfirmed whether GNU `ld` reports an unresolved reference
      that comes only from a non-allocated section. **Required
      regression check once implemented**: inspect a statically
      linked multi-module image (`readelf` on its loaded segments and
      relocation tables) and confirm no marker-related bytes or
      relocations survive into what actually gets loaded.
    - **Dynamic linking: a fixed, load-time cost, accepted.** For the
      dynamic loader to check a marker at program start, the reference
      has to be a real load-time relocation in loaded memory: **one
      pointer-sized slot plus one load-time relocation per (dynamically
      linked module, distinct external user-defined type it uses)**,
      paid once when the module is loaded, **never per use** — no
      extra instruction on any execution path. (Example: a module
      using 30 external types pays 240 bytes and 30 relocations at
      load.) Where dynamic linking genuinely occurs in an OS built with
      Postulate: userspace programs and shared libraries (the normal
      case); and loadable kernel modules, *if* a kernel has them —
      Shagma is planned as a microkernel, where drivers and services
      typically run as separate userspace servers, so this mostly
      reduces to the userspace case; if a module loader ever exists,
      the cost is paid per module load, not per boot. **Direct
      real-world precedent**: Linux's `CONFIG_MODVERSIONS` does the
      same thing for kernel modules — a CRC over each exported symbol's
      fully expanded type (`genksyms`), recorded in each module and
      compared by the module loader against the kernel's own, refusing
      a mismatched module ("disagrees about version of symbol"). The
      marker is essentially a language-level, Merkle-hash-based version
      of that, working for every dynamically linked unit, not only
      kernel modules.
    - **Diagnostics**: a raw `undefined symbol:
      __pt_type$Color$3f9a1c7b2e8d0041` at least names the type. For
      static links the `edsger` CLI should catch the linker's failure
      and restate it ("module X was compiled against a different
      version of `\Graphix::Color`; recompile X"). At dynamic load
      time `ld.so`'s own message is all there is, which the prefix and
      the type name keep interpretable.
    - **Open, deferred to when monomorphization meets `.pto`**:
      markers for generic structs (`v1.2.2`, e.g. `Vector<int32>`) —
      most likely the generic definition's marker plus the markers of
      its type arguments, not decided.
  - **Transparency requirement for every cost of dynamic linking, in
    every document that describes it** (the user's explicit
    instruction, 2026-10-28). Dynamic linking is the one place where
    Postulate's "no hidden runtime cost" promise needs an explicit,
    itemized cost statement, because it is the one build mode that
    adds costs the static default doesn't have. Those costs are
    acceptable *only because* the mode is an explicit opt-in (`v1.4.1`
    is deliberately "a second, explicit mode," never the default) *and*
    they are documented where a programmer choosing it will read them —
    a cost that exists but is buried, implied, or left to the
    programmer to discover by measurement counts as hidden, for the
    purposes of this rule. Concretely, the reference section that
    introduces library units / dynamic linking (written alongside
    `v1.4.1`), and any user-facing doc describing that mode, must
    state, as a list, not prose to be inferred from:
    - **The marker cost above**, in its exact form (one pointer-sized
      slot plus one load-time relocation per module and distinct
      external user-defined type, paid at load, never per use), and
      that static/freestanding builds pay none of it.
    - **The general costs of dynamic linking itself**, which are not
      Postulate-specific but are still costs the static default
      doesn't have, and some of them *are* on the execution path:
      calls into a shared library go through an extra indirection
      (PLT/GOT) instead of a direct call; access to a shared library's
      global data goes through the GOT; position-independent code
      constrains some codegen; symbol resolution and relocation
      processing happen at load time (and, with lazy binding, at a
      function's first call).
    - **What each cost buys**, so the trade-off is visible, not just
      the price — for the marker, that a library swap can't silently
      run code built against a different type definition.
    - **Which costs a static build avoids entirely**, so the choice
      between the two modes is an informed one rather than a default
      someone happens to inherit.
    This is the same discipline already applied to the signed-division
    guard earlier in this section (where an undischarged proof
    obligation costs a real runtime branch, and the reference must say
    so plainly instead of implying every unproven operator is as free
    as unproven addition) — applied here to a whole build mode instead
    of a single operator.
- **Uninitialized reads and LLVM's `undef`/`poison` semantics — a
  mandatory static check closes the named-variable case for free;
  struct padding stays a documented, deferred risk — decided
  2026-10-19.** Motivated by `field_notes_for_edsger.html`'s priority-
  board item 09. Two genuinely separate risks, with different fixes:
  1. **A read of a local/field with no preceding assignment on some
     reaching control-flow path, today, compiles clean** — confirmed by
     checking `Codegen.ptl`: an initializer-less `mut x : T;` emits a
     plain `alloca` and nothing else, no zero-fill, by the same
     "no hidden runtime cost" reasoning every other zero-cost-by-
     default choice in this plan already follows. A read before any
     store is therefore genuinely `undef`/`poison`-backed at the LLVM
     level, not merely "some fixed garbage byte pattern" the way real
     hardware (or a naive mental model of "uninitialized") would
     suggest — LLVM licenses the optimizer to let a single such value
     resolve *differently at each use*, a real, documented source of
     miscompilation in LLVM's own history (the `phi(X, undef) -> X`
     transform bug). **Decided**: a new, **mandatory, always-on**
     Sema dataflow check — definite assignment, the same shape Java/
     C# already have — rejects, as a hard compile error, any read of a
     local or field for which some path through the function reaches
     that read with no assignment yet. Zero runtime cost (a pure,
     always-decidable static analysis, not a verification obligation —
     deliberately **not** routed through `v1.3.3`'s Why3 pipeline,
     since this needs no SMT reasoning at all, just ordinary reaching-
     definitions analysis), and it closes the `undef`-read risk for
     every *named* variable/field completely, by construction, matching
     this plan's own recurring "catch it statically, don't let the
     program pay for it at runtime" pattern (e.g. unsigned unary `-`,
     `ufloat` unary `-`, both already compile errors for the identical
     reason). Not yet implemented; queued for the batch update
     alongside everything else in this section.
  2. **Struct padding bytes are a newly-introduced, separate risk this
     plan's own earlier layout decision created** — v0's packed layout
     had zero padding, nothing to leak; this plan's "Decided checkpoint:
     struct-field layout" (2026-08-29) moved v1 to natural/ABI-aligned
     layout, which reintroduces padding bytes that field-by-field
     initialization never touches. Definite assignment (above) can't
     help here — padding isn't a named field a dataflow analysis tracks
     at all. **The classic memcmp-shaped variant of this bug (CVE-2010-
     4083/Samba's own class — comparing two structs byte-for-byte,
     padding included) already can't happen in Postulate** — struct
     `==` is never compiler-synthesized as a raw byte comparison; it's
     always a hand-written, field-by-field `operator` overload (§5.4),
     or, if §6's own queued equality/ordering derivation rules are ever
     implemented, still specified field-by-field, never byte-for-byte —
     worth keeping as an explicit constraint on that future design, not
     just an accident of today's implementation. **The risk that
     genuinely remains**: a program that writes a struct's raw bytes
     directly (a socket, a file, any raw syscall boundary) leaks
     whatever stale/uninitialized content sits in its padding —
     squarely Postulate's own target domain (systems/kernel code is
     exactly where this is a real, not theoretical, concern; it's the
     literal Samba bug's own shape). **Decided scope for now**:
     documentation only — note the risk explicitly wherever raw struct
     serialization is discussed, same as C has always needed. **A
     zero-fill-every-`alloca` opt-in diagnostic build** (matching the
     existing `v1.3.2`/`v1.3.4` opt-in-build precedent) **was considered
     and deliberately deferred, not rejected** — revisit it when Fothi
     (v2) is actually being built, per `[[project-postulate-roadmap]]`'s
     own Hoare→Edsger→Fothi→Noam sequence, rather than adding a new
     compiler flag to Edsger v1 for a risk that's being handled by
     documentation alone for now.
- **No memory model for raw `sys_clone`/`sys_futex` primitives — a
  two-layer fix, lower layer designed now, upper layer explicitly
  deferred to `std`'s own design/implementation time — decided
  2026-10-19.** Motivated by `field_notes_for_edsger.html`'s priority-
  board item 10: a data race is UB under the C/C++ (and now, inherited,
  LLVM/`opt`) memory model, so the optimizer is licensed to assume
  single-threaded execution and hoist a busy-wait spin-loop on
  ordinary shared memory into an unconditional infinite loop with the
  re-check removed entirely — `while (ready == 0) {}` can become
  `while (true) {}`. Separately, and independent of what the optimizer
  does, there's a real protocol-level race in any raw futex-based
  wait/wake sequence (the classic "wakeup arrives between the
  condition check and the `sys_futex`-wait call" lost-wakeup bug) —
  confirmed as a real, repeated production bug, not theoretical, in
  Go's own hand-rolled runtime scheduler (filed issues #55120, #24608,
  #22398, #62451), built directly on the same raw futex primitive
  Postulate exposes.
  - **The two layers don't get designed at the same time, deliberately.**
    The **lower layer** — explicit atomic operations with a real memory-
    ordering contract — is a genuine *language* feature (new builtins,
    new contextual keywords) and gets designed now, below. The **upper
    layer** — `std::mutex`/`condvar`, built on the lower layer plus
    `sys_futex`, and responsible for actually solving the lost-wakeup
    protocol race once, correctly, so no ordinary user of a mutex ever
    has to re-solve it — needs **no new language elements at all**, so
    it stays deferred to whenever `std` itself is designed and built
    (already deferred beyond this plan, §5) rather than being decided
    prematurely here.
  - **Survey of how an existing, mature memory model handles exactly
    this** (the user's own prompt, comparing against Java's JSR-133/
    Java Memory Model, in production since Java 5): Java's `volatile`
    gives real cross-thread acquire/release visibility (not C's much
    weaker "don't optimize the read away" version); the formal backbone
    is a **happens-before** partial order (program order + a volatile
    write happening-before the read that observes it + monitor unlock
    happening-before the next lock + transitivity) — a soundly
    formalized abstraction (Manson/Pugh/Adve, PLDI 2005), not an ad hoc
    convention; `java.util.concurrent.atomic` adds explicit CAS-based
    primitives; and `synchronized`/monitors are the high-level lock,
    implemented once inside the JVM, so ordinary Java code never
    touches a raw wait/wake race directly. **Decided**: adopt
    "happens-before" as the vocabulary for whatever Postulate's own
    memory model specification eventually says — a proven-sound
    abstraction, fitting naturally alongside a language whose whole
    foundation is already formal, Hoare-logic reasoning. **Decided,
    diverging from Java on purpose**: Java's `volatile` is a
    *declaration-level* qualifier (the whole field is always atomic,
    every access, no mixing) — Postulate instead follows the C++11/
    Rust shape, explicit *access-level* builtin operations on an
    ordinary `*T`, matching this language's own existing preference for
    explicit builtins/operators over blanket type qualifiers (`sizeof`/
    `lengthof`, pointer arithmetic) — `own *T` (`v1.3.5`) is the one
    qualifier exception, justified there specifically because ownership
    is a whole-lifetime, static property, unlike atomicity, which is a
    per-access choice. **Also decided**: the eventual high-level lock
    follows C++/Rust (an ordinary `std`-library type), not Java
    (`synchronized` is a language keyword only because it hangs off the
    JVM's own per-object monitor concept, which Postulate has no
    equivalent of).
  - **The lower layer's proposed shape, a design sketch, nothing
    implemented yet**: three new builtins, polymorphic over `T` the
    same way `sizeof`/`lengthof` already are (no generics needed):
    ```
    atomic_load (p: *T, order)                      : T
    atomic_store(p: *T, value: T, order)            : void
    atomic_cas  (p: *T, expected: T, new: T, order) : bool
    ```
    `order` is one of a small set of new **contextual keywords** —
    `relaxed` / `acquire` / `release` / `seq_cst` — meaningful only in
    this one argument position, the identical mechanism §1.4 already
    uses for `requires`/`ensures`/`old`/`result`/etc., rather than a
    new enum type (Postulate has no enum concept at all yet — see
    below). Illustrated with two worked examples (full programs, using
    real existing syntax everywhere except the three new builtins/
    keywords): a `sys_mmap`-backed `SharedState { ready, payload }`
    publish/observe pair (`produce` does the real write then an
    `atomic_store(&state.ready, 1, release)`; `consume` spins on
    `atomic_load(&state.ready, acquire) == 0` before trusting
    `payload`'s visibility — explicit ordering is exactly what stops
    `opt` from hoisting that load into an infinite loop); and a minimal
    CAS-based spinlock (`spin_acquire`/`spin_release`), the same shape
    a future `std::mutex`'s own fast path would use before falling back
    to `sys_futex`. Not decided yet, flagged for whenever this is
    actually specified in full: the exact legal `order` subset per
    builtin (e.g. a plain `atomic_store` shouldn't accept `acquire`,
    mirroring C++11/Rust's own per-operation restrictions), and whether
    `atomic_cas` should also offer a variant returning the observed old
    value (needed for retry-loop patterns), not just the boolean
    success form shown above.
  - **Not part of this item, raised in passing by the user, explicitly
    not being acted on now**: a personal list of other future language
    additions exists, enums among them (relevant here only because it's
    the natural representation an `Ordering` *type* would have used
    instead of the contextual-keyword approach chosen above, if/when
    enums actually land) — recorded as a live, pending input the user
    will bring up when ready, not something to chase down now.
- **`own *T`/ghost-map vs. Rust's two failure histories — part 1 of 2
  (borrow-checker false positives), resolved by construction, with two
  caveats; part 2 (`noalias` miscompilation) still open — 2026-10-22.**
  Motivated by `field_notes_for_edsger.html`'s priority-board item 11,
  explicitly the survey's own most heavily-weighted track. The item
  contrasts two, quite different, historically-real Rust failure
  classes against `v1.3.5`'s own ghost-map design (§4's `v1.3.5` row:
  a single, address-keyed `valid : address -> bool` map, maintained and
  checked automatically by the Why3 translation at every allocation,
  free, and dereference — never a hand-written contract). This entry
  covers failure history 1 only; history 2 is deliberately left for a
  separate pass.
  - **Why the ghost-map avoids Rust's false-positive history — not by
    being smarter, but by asking a much narrower question.** The
    borrow checker tries to prove a *static, whole-program aliasing/
    lifetime* claim; the ghost-map only ever asks "is this address
    live right now," checked at the point of use. Walking through the
    three concrete sub-cases the survey lists:
    - **Self-referential structs** (Rust's own reason for needing
      `Pin`, still `unsafe` to construct): the ghost-map never builds
      any intra-struct reference graph at all, so a struct field
      holding a raw pointer into a sibling field is simply outside
      what it reasons about. **Not solved — avoided.** Worth stating
      this plainly in whatever doc eventually introduces `own *T`,
      not glossed over as if it were a deliberate strength.
    - **The "get-or-insert" false positive** (Rust's NLL reasons in
      region-granularity, not per-branch, rejecting two borrows that
      never actually coexist at runtime): doesn't arise today because
      `ref` parameters have **no aliasing enforcement at all** — the
      corresponding *true* positive (two genuinely live mutable
      aliases to the same data) is equally undetected. Not a sharper
      analysis; simply no analysis where Rust has one, false positive
      and real protection both absent together.
    - **Disjoint-field whole-struct conservatism** (a function call
      touching only one field gets treated as if it might touch the
      whole struct, blocking a safe, disjoint borrow of another field):
      Postulate has no field-granularity aliasing model in any form
      today, conservative or precise. **Not solved, not yet attempted**
      — would resurface exactly this way the moment field-level
      ownership is ever added.
  - **Caveat 1 — `own *T`'s own checking is static (Why3-proved at
    compile time, never a runtime fallback), so it has its own,
    not-yet-characterized false-positive profile, different in shape
    from Rust's specific region/flow-insensitivity limitations, not
    necessarily better or worse.** Deliberately not analyzed further
    now — the user's own call: revisit this once real programs are
    actually being written in the language, where concrete cases (not
    speculation) can drive the analysis.
  - **Resolution path already available for when that happens, no new
    mechanism needed**: if the automated Why3 backend can't discharge
    a `valid(p)` obligation that's genuinely true (an analysis
    incompleteness, not an actual bug), Why3 itself supports real
    **manual/interactive proof** (tactics, proof scripts, delegation to
    a full interactive prover when needed) alongside its automated SMT
    backends. The fix is exactly reusing §6.2's already-decided
    `verified`/`unverified` trust mechanism from earlier in this plan:
    prove the obligation by hand once, then mark that module
    `verified` so the proof doesn't need re-deriving automatically on
    every build — the identical axiom-acceptance idea already designed
    for third-party/cached dependencies, just applied here to the
    compiler's own incompleteness rather than an external package's.
  - **A worked example of the corresponding *true* positive Postulate
    currently misses (not a hypothetical)** — and an important
    correction to how this should be read, from the user directly:
    ```postulate
    struct Pair { a: int32; b: int32; }

    // Intended contract (today, only a comment): "from" and "to" name
    // DIFFERENT memory. If true: to_final = to_orig + from_orig,
    // from_final = from_orig * 2.
    function accumulate(from: *int32, to: *int32) : void
        [ requires: true; ensures: true; ] {
      *to := *to + *from;
      *from := *from * 2;
    }
    ```
    Disjoint call, `p1 = {a:5, b:0}`, `accumulate(&p1.a, &p1.b)`:
    step 1 sets `p1.b := 0 + 5 = 5`; step 2 sets `p1.a := 5 * 2 = 10`
    — matches the contract exactly. **Aliased call**, `p2 = {a:5,
    b:0}`, `accumulate(&p2.a, &p2.a)` (same address for both
    parameters, nothing rejects this): step 1 sets `p2.a := p2.a +
    p2.a = 5 + 5 = 10`; step 2 then reads the *already-mutated* value,
    setting `p2.a := 10 * 2 = 20` — not the `10` the disjoint-case
    contract would suggest. Nothing exotic is happening; the bug is
    purely that the function's implicit non-aliasing assumption isn't
    checked anywhere.
    **The user's own correction to how this should be scoped, not just
    an example detail**: using non-disjoint pointers here is
    fundamentally a **logic error in the caller's own intent**, not
    something the compiler is obligated to catch by default — this is
    *not* being recorded as "a gap Postulate should eventually close
    with a mandatory, Rust-borrow-checker-style exclusivity check on
    every pointer parameter." Most functions taking two pointers don't
    care about aliasing at all, or are explicitly designed to tolerate
    it (a `memmove`-shaped function, for instance); forcing exclusivity
    proof obligations onto all of them by default would be exactly the
    kind of unsolicited restriction this project avoids elsewhere. The
    already-available, **opt-in** tool is this plan's own contract
    system: a programmer who wants protection here writes `requires
    from != to;` (pointer inequality is already legal, §2.5) — nothing
    new to design, and no change to the default, unenforced case.
  - **Part 2 of 2 — the `noalias`-attribute miscompilation history,
    decided 2026-10-22: `own *T` never emits any alias hint at all, for
    now.** The mismatch driving this failure class: LLVM's `noalias`
    attribute technically only means "doesn't alias, within *this
    function's own scope*"; Rust's `&mut T` wants the much stronger
    claim "aliases nothing, for its *entire* lifetime, even across
    inlined/nested calls" — and that gap between what's claimed and
    what the attribute mechanically preserves is what broke, for real,
    in 2021: enabling "mutable noalias" miscompiled the `ring` crypto
    crate, because when LLVM inlines a `noalias`-tagged function and
    then loop-unrolling duplicates its body, the duplicated copies must
    each get a *distinct* `!alias.scope` identity (they correspond to
    genuinely different runtime invocations, potentially touching
    overlapping memory) — LLVM's inliner failed to do this correctly,
    so the optimizer concluded differently-numbered copies could never
    alias, when at runtime they sometimes did. GCC miscompiled the
    equivalent pattern too — a structural hazard in inlining+unrolling
    pipelines generally, not one compiler's isolated bug.
    - **Why `own *T` is exposed to the identical risk, not just an
      analogous one**: its own exclusivity claim ("nobody else touches
      this until explicitly consumed") is at least as strong as Rust's
      `&mut T` — arguably stronger, since consumption can span a wider,
      more cross-function-boundary scope than a borrow-checker-scoped
      lifetime. Naively attaching `noalias` to every `own *T` parameter
      to chase the same optimizations Rust gets would hit the exact
      same wall the moment such a function gets inlined and duplicated.
    - **Decided**: `v1.3.5`'s initial implementation emits **no**
      `noalias`/alias-scope metadata from ownership information at
      all — `own *T` buys verified memory safety only, full stop,
      kept deliberately separate from any optimization claim. Real
      precedent for sequencing it this way: Rust itself shipped its
      core safety guarantees for *years* before cautiously adding
      `noalias`-from-`&mut` as a later, separately-vetted performance
      enhancement — not bundled into the language's first safe-Rust
      release.
    - **If alias-hint emission is ever added later** (a genuinely
      separate future decision, not reopened by this one): it must use
      real `!alias.scope`/`!noalias` metadata with scope identity tied
      to **dynamic allocation/invocation identity**, never static call-
      site identity — directly avoiding the `ring` bug's actual root
      cause — and should wait until a differential-testing discipline
      specifically targeting inlining+unrolling+ownership-hint
      interactions exists (this survey's own recurring "test every
      `-O` level" discipline, aimed at exactly this rare, hard-to-
      trigger bug class), not be enabled speculatively.
  - Both halves of item 11 are now resolved for `v1.3.5`'s own planned
    scope: part 1 by construction (the ghost-map's narrower question),
    part 2 by deliberate omission (no alias hints at all, for now).
- **Generic diagnostics: design the constraint check before the
  constraint — final priority-board item, both halves resolved,
  2026-10-28.** Motivated by `field_notes_for_edsger.html`'s item 12,
  contrasting C++ template diagnostics against Go's own generics
  retrospective.
  - **C++'s problem, precisely characterized — a question the user
    directly raised and got right about half of**: two genuinely
    separate mechanisms are involved, and only one layer is a
    compiler-quality matter. (1) SFINAE's "silently drop this
    candidate on substitution failure" rule is *deliberate,
    standardized* language semantics (it's what let template
    metaprogramming do type-trait-style dispatch pre-concepts) — every
    conformant compiler behaves identically here; the only thing that
    varies by compiler is how readable the resulting "no matching
    function" message is once every candidate has been silently
    dropped. (2) The deeper issue — an error surfacing from *inside* a
    template's own body, often several instantiation levels down — is
    a direct, structural consequence of the standard's own two-phase
    template model: only non-dependent parts are checked at definition
    time; anything depending on the template parameter is checked only
    once a concrete type is substituted, because there is no declared
    contract to check the body against any earlier. **The strongest
    evidence this is structural, not cosmetic**: fixing it (C++20
    Concepts) required an actual *language* change — new syntax, a new
    named-constraint vocabulary — not just a smarter diagnostic printer
    in an existing compiler. If it were purely a message-quality issue,
    better formatting alone would have closed it; it didn't, because
    the underlying problem is *when* the check runs, which only the
    language itself can move earlier.
    - **Direct consequence for Postulate, already visible in the
      current plan**: `v1.2.1`/`v1.2.2` ship as *unconstrained*
      generics (no bounds at all) — meaning, until type classes are
      separately decided, Postulate's generic bodies are, structurally,
      in the *same* two-phase situation C++ templates are in (checked
      only at monomorphization, against nothing declared in advance).
      `v1.2.3`'s own two-location diagnostic (call site + the specific
      line inside the generic definition, modeled on Rust, not C++)
      fixes the *message quality* layer now — it does not and cannot
      fix the structural timing gap, since that requires a declared
      bound to check against, which only type classes would provide.
      This is an accepted, acknowledged, **temporary** gap for as long
      as type classes stay undecided, not a flaw needing an emergency
      fix — the `v1.2.n` table already flags type classes as something
      that must be explicitly decided (yes or no) before v1 is
      finished, just not scheduled yet.
  - **Go's problem — decided: already solved in Postulate, by
    construction, independent of the type-classes question above.**
    Go's own decade-long generics debate existed specifically because
    Go has no operator overloading at all, so a generic function
    wanting to use `+`/`<` on a type parameter had nothing natural to
    check against — forcing an entirely separate, bolted-on constraint-
    interface vocabulary (`constraints.Ordered` and friends) purely to
    paper over that absence. **Postulate never has this gap**, in
    either generics mode: a monomorphized generic function's body using
    `a + b` (for an unconstrained type parameter `T`) is resolved at
    *monomorphization* time against the exact same operator-overload
    table (§5.4) Sema already runs for ordinary, non-generic code — the
    question "does this (now-concrete) type support `+`?" is already a
    well-formed, already-implemented query, not something needing new
    vocabulary. Go had to invent `constraints.Ordered` because it had
    *no* operator-dispatch mechanism to point a constraint at in the
    first place; Postulate's generics reuse a mechanism that already
    existed before generics were ever designed.
    - **Forward-looking guidance for whenever type classes are
      actually decided/designed** (not a new decision here, just
      recorded so the eventual design doesn't reinvent this): a bound
      like "T must support `<`" should be expressed by naming an
      applicable `operator` declaration (§5.4) directly, not by
      inventing a parallel, Go-style named-constraint-interface system
      — the mechanism-reuse principle this item's own verdict states
      explicitly. Paired with the C++ lesson above: whatever bound
      syntax is chosen, the generic's own body must be checked against
      it at *definition* time, not deferred to monomorphization,
      closing the structural (not just cosmetic) half of the C++
      problem for the constrained-generics case specifically.
  - **This closes the full twelve-item priority board** from
    `field_notes_for_edsger.html`'s cross-language bug survey (started
    2026-09-05, as documentation-only decisions throughout; several —
    the `!=` fcmp fix, the comparison-only operator-overload narrowing,
    `struct_copy_semantics.ptl` — also got real code changes and
    verified regression runs along the way). Items left with concrete,
    separately-tracked future work rather than a closed answer: the
    `ref`-call-site syntax discrepancy vs. §3.9 (item 06); the atomic-
    primitives design sketch awaiting real implementation (item 10);
    `own *T`'s own false-positive profile, parked for real programs
    (item 11); and type classes themselves, still undecided one way or
    the other (this item, and `v1.2.n`'s own table).

### User-proposed language additions, raised 2026-10-28, beyond the survey's own 12 items

Four ideas the user brought separately, outside the cross-language
survey, while reviewing what to batch into the next reference update.
Two are decided below; the other two (`enum`, new loop forms) need
more design work and are tracked separately as they're worked through.

- **Decided: `->` is already full, existing behavior — a reference
  documentation gap, not a new feature.** Checking `Sema.ptl`'s own
  comment on `is_const_lvalue` confirms `.` already auto-dereferences
  through a pointer base exactly like `->` does (`p.field`/`p->field`
  are already listed there as equivalent "auto-deref" forms), and
  `kitchen_sink_v1_1.ptl`'s own `demoArrowDeref` already exercises both
  spellings interchangeably on the same pointer. `->` is purely an
  alternate, C-familiar spelling for what `.` (and `[]`) already do on
  a pointer-typed base — one level of auto-dereference per application,
  not a chase-through-everything mechanism. Neither §2.8 nor §3.10
  documents this at all today. **Queued for the next reference batch
  update**: add this to both sections, explicitly, rather than leaving
  implemented-but-undocumented behavior in place.
- **Decided: all six compound-assignment operators, both the bitwise
  and logical families.** Extending `v1.1.n`'s existing `:+`/`:-`/`:*`/
  `:/` pattern (§4.2 — always an exact mirror of the matching binary
  operator, never an abbreviation) to the remaining binary operator
  families:
  - **Logical (`bool` operands)**: `:&&`, `:||`, `:^^` — mirroring
    `&&`/`||`/the proposed `^^` (item 10's own queued logical-XOR
    addition) exactly, not the single-character bitwise spellings. This
    was the key correction to the user's own first-draft naming (`:&`/
    `:|`/`:^`) — those symbols already belong to the bitwise family
    below, and reusing them for `bool` compound-assignment would have
    broken the "compound operator mirrors the binary operator's own
    spelling, always" rule every existing compound operator already
    follows without exception.
  - **Bitwise (integer operands)**: `:&`, `:|`, `:^` — mirroring `&`/
    `|`/`^` (§3.3), the genuinely single-character family. A real,
    common systems-programming pattern (flag manipulation, `flags :|
    BIT;`) this plan didn't have a dedicated spelling for yet.
  - Both families desugar exactly like the existing compound operators
    already do (`lvalue :OP expr` ≡ `lvalue := lvalue OP expr`) — no
    new mechanism, just filling out the existing pattern to cover every
    binary operator family instead of only arithmetic. **Queued for the
    next reference batch update** alongside the `->` documentation fix
    and item 10's own `^^` addition (all three touch §1.6/§3.1-adjacent
    territory, worth landing together).
- **Native `enum` — partly decided, 2026-10-28; remaining details
  still open.** Decided so far:
  - **Plain, C-style enum, not a data-carrying sum type.** Named
    integer constants only, no per-variant payload. Keeps the
    already-decided "no `switch`/`match`" call intact: branching on an
    enum value is an ordinary `if`/`elseif` chain comparing against
    its variants. A sum-type enum was considered and not chosen — it
    would need a discriminated-union layout and some pattern-matching
    construct to unpack payloads safely, a much larger feature.
  - **Mandatory, explicit backing type**: `enum Color : uint8 { Red,
    Green, Blue }` — matches the language's "always know your sizes"
    stance; there is no implicit default width.
  - **Optional explicit variant values** (`ReadF := 1, WriteF := 2,
    ExecF := 4`), alongside automatic numbering by default — needed
    for bitflag-style enums to be useful together with this section's
    own new bitwise `:&`/`:|`/`:^` compound operators. Bitwise
    operators stay integer-only (§3.3), so flags combine via an
    explicit `as` to the backing type (`perms :| (Flag::WriteF as
    uint8);`), not by making `|` work on enum values directly.
  - **An enum is a type symbol, exactly like a struct** ("model A") —
    declared inside a namespace, imported with the same `use` rules,
    found by the same file-discovery rules. The alternative ("model
    B", the enum acting as its own namespace, `\Graphix\Color`) was
    rejected: it collides with file discovery (a namespace path maps
    to a directory, so it would look for `Graphix/Color/`) and with
    the fact that a namespace alias is only ever a prefix, never a
    type, while an enum must also be usable as a type.
  - **Variants are always `::`-scoped** (`Color::Red`), never dumped
    bare into the enclosing scope C-style. `::` now reads uniformly as
    "the member on the right, inside the thing on the left" — a
    namespace alias's symbol, or an enum type's variant. **No bare
    variant import** (`use \Graphix::Color::Red;` is not a valid
    form): that would reintroduce C's flat-dump problem through the
    back door.
  - **`::` chains up to three parts are valid, in both expression and
    type position** (the user's explicit call), so a namespace-level
    import is fully usable for enums:
    ```postulate
    use \Graphix::Color;              // symbol import
    mut a : Color := Color::Red;

    use \Graphix::Color as Col;       // symbol import, renamed
    mut b : Col := Col::Red;

    use \Graphix;                     // namespace-level import
    mut c : Graphix::Color := Graphix::Color::Red;

    use \Graphix as G;                // namespace-level, aliased
    mut d : G::Color := G::Color::Red;
    ```
    Three parts is the natural maximum, not an arbitrary cap: the only
    things with `::`-reachable members are namespace aliases (members:
    symbols) and enum types (members: variants), so the deepest
    possible chain is `NamespaceAlias::EnumType::Variant`. Struct
    fields are reached with `.` on a *value*, never `::` on a type.
  - **Generalization this forces, not enum-specific**: `Alias::Type`
    must be valid in **type position** for *every* type symbol, structs
    included (`mut v : Math::Vector;`). Without it, a namespace-level
    `use` — which by design grants access only through the prefixed
    form — could never be used to name a type at all, a gap in the
    design itself rather than something particular to enums. (The
    current parser doesn't accept this yet; per the user's own
    standing guidance that's an implementation lag, not a design
    constraint.)
  - **One local-name pool per file**: a namespace alias and an
    imported symbol share the same set of local names, so `X::Y` is
    never ambiguous about what `X` is. Two `use`s binding the same
    local name stays the existing ambiguity error, now explicitly
    covering an alias-vs-symbol collision as well.
  - **Variant values: all explicit or none, never mixed** (decided
    2026-10-28, the user's own call — rejecting the C-style "previous
    `+ 1`, an explicit value resets the counter" proposal as less
    clean and less deterministic). Either every variant carries an
    explicit value, or none does and they are numbered `0, 1, 2, ...`
    in declaration order. A mix is a compile error. Reading any one
    variant's value then never depends on its neighbours.
  - **Every variant value is unique** — two variants sharing a value
    is a compile error (no C-style aliasing of enumerators). An
    explicit value that doesn't fit the backing type is a compile
    error too.
  - **Comparisons work on the underlying representation**: `==`/`!=`
    *and* the ordering operators (`<`, `>`, `<=`, `>=`) apply to enum
    values natively (no `operator` declaration needed), with exactly
    the semantics of the backing type — signedness included, so for
    `enum E : int8 { A := -1, B := 1 }`, `E::A < E::B` holds. Both
    operands must be the same enum type; comparing an enum against a
    bare integer still needs an explicit `as`.
  - **This makes the representation part of the language standard,
    defined precisely**: an enum value has *exactly* its backing
    type's size, alignment, and bit pattern (`sizeof(Color) ==
    sizeof(uint8)`), and its bit pattern *is* its variant's integer
    value. **Variant-count limit**: bounded first by the backing type
    itself (all values unique, so at most as many variants as the type
    has distinct values — 256 for `uint8`), and second by an
    implementation limit for which the reference states only a
    **guaranteed minimum**, not an exact number (the user's call —
    the same idea as C's own translation limits, C11 §5.2.4.1's "at
    least 1023 enumeration constants"). **The guaranteed minimum is
    65,536 variants** (decided 2026-10-28): every enum with a 16-bit
    backing type is therefore guaranteed to be accepted by every
    conforming compiler, which also makes it the portability boundary
    for `.pto` files read by a different compiler (e.g. Fothi reading
    an Edsger-built `.pto`). A compiler may accept more.
  - **`as` from an integer to an enum is an error if the value matches
    no declared variant** (decided 2026-10-28). For a compile-time
    constant this is a direct compile error. For a run-time value the
    conversion carries an implicit precondition ("the value is one of
    the declared variants") that `v1.3.3` turns into a proof
    obligation; an undischarged obligation is a hard compile error,
    matching this plan's mandatory-verification stance. In practice
    this forces external input (a byte read from a file or socket) to
    be validated before conversion, which the verifier can then use to
    discharge the obligation. The enum → integer direction (`as`
    to the backing type, or any wider integer type) is always valid.
  - **How an enum fits `.pto` and the shadow cache (`v1.4.2`/`v1.4.3`),
    worked through 2026-10-28:**
    - **An enum is pure interface.** A function has a body that is
      private to it (§6.2c: a body-only edit never invalidates
      dependents); an enum has no such part — its name, backing type,
      and every variant name and value are all public surface. So an
      enum lives entirely in the `.pto`, any change to it is an
      interface change, and it has no `.proof` of its own: its
      well-formedness (unique values, all-or-none explicit values,
      values fit the backing type) is an ordinary compile-time check,
      not a Why3 obligation. The WhyML translation can generate an
      enum's axioms (its variant set) from the `.pto` alone — exactly
      §6.2c's "load signatures and contracts, never bodies" model.
    - **Canonical hash form**, extending the cross-file-mismatch
      entry's own canonical grammar above:
      ```
      enum_sig ::= fqn ":" backing_type "{" name "=" value ("," name "=" value)* "}"
      ```
      e.g. `\Graphix::Color:uint8{Red=0,Green=1,Blue=2}`. Two pinned
      details: variants are listed **sorted by value**, not in
      declaration order — reordering explicitly-valued variants in the
      source changes no meaning and so changes no hash (no spurious
      invalidation), while reordering auto-numbered ones changes their
      values and so correctly changes the hash; the same "hash the
      meaning, not the surface form" principle as hashing struct fields
      in post-reorder order. And values are always written out in one
      pinned decimal spelling, even when auto-numbered, so `16nFF` and
      `255` can never hash differently.
    - **Dependents reference an enum by `fqn#hash`**, the same Merkle
      rule as struct-typed components, so a function taking or
      returning an enum gets a new mangled name when the enum changes.
      Uses inlined into bodies (variant constants) are covered by the
      type-identity marker symbols decided in the cross-file-mismatch
      entry above — the enum case is what surfaced that gap.
  - **Surfaced during the `.pto` analysis, now decided separately**:
    the `.pto`-derived axiom "every `Color` value is a declared
    variant" is only sound if nothing can bypass the `as` obligation
    above — raw pointer reinterpretation could. Resolved by the
    "invalid bit patterns" entry below, which covers every type with
    this property, not just enums.
- **Invalid bit patterns via pointer reinterpretation — "B-lite"
  decided 2026-10-28, applies to every type with a validity invariant;
  "B-full" recorded as a possible future refinement.** Surfaced while
  fitting `enum` into the `.pto` design, but the problem is general.
  - **The problem**: §3.7a allows free pointer reinterpretation (`*T
    as *U`, any `T`/`U`, `*void` included), which bypasses every
    check that guards how a value of a given type is produced. Two
    directions: **reading** (`*(buf as *Kind)` reads raw bytes as a
    `Kind` without the integer → enum `as` obligation ever running)
    and **writing** (`*(&c as *uint8) := 7;` corrupts an
    already-valid `Color` variable through a differently-typed alias
    — the more dangerous direction, since it breaks a value that was
    correctly initialized). The consequence in verified code is
    concrete, not cosmetic: if an array's length is the number of
    variants and the bounds proof for `arr[c as uint8]` relies on `c`
    being a valid variant, a smuggled-in invalid value causes an
    out-of-bounds access in a *proven-correct* program. Same back door
    as the NaN entry's case (4), with a worse consequence — there, the
    result was still a defined IEEE value; here, a verified claim
    becomes false.
  - **Which types this applies to — every type whose set of valid
    values is narrower than the set of its bit patterns** (the user's
    call: all of them, `ufloat` included):
    - `bool` — valid only as 0 or 1. The field notes' C section
      already records this exact hazard ("reinterpreting raw bytes as
      `bool` risks a trap representation"), it just never made the
      12-item board.
    - every `enum` — valid only as a declared variant value.
    - `ufloat32`/`ufloat64` — valid only as non-negative. This
      overturns §2.4's current note that `ufloat` is "a
      documentation-and-unary-minus safety net, not an airtight
      guarantee"; queued for revision in the next reference batch
      update (see the open `ufloat` consequences below).
    - function-type values (`v1.1.10`) — valid only as the address of
      a real function of that type. Forged from raw bytes and then
      called, one is an arbitrary jump; `v1.3.5`'s ghost map checks
      dereferences, not calls through a function value, so this needs
      the same treatment. **Plus, decided 2026-10-28 (the user's
      call): every cast involving a function type is forbidden** —
      see the dedicated sub-entry below.
    - `own *T` (`v1.3.5`) — valid only as the unique owning handle of
      a live allocation. A second `own *T` forged by reinterpretation
      (e.g. reading a struct with an `own *T` field from raw bytes)
      forges ownership itself and leads straight to a double free;
      the liveness ghost map alone doesn't catch that.
    - any struct or array containing one of the above, per field or
      element.
    **Total types** (every bit pattern valid), unaffected: every
    integer type, `uintptr`, `char`, `float32`/`float64` (NaN included
    — item 05 already treats NaN as a legal value), plain `*T`/`*const
    T` as bit patterns (whether *dereferencing* one is safe stays
    `v1.3.5`'s liveness ghost map's job), and composites made only of
    total types.
  - **Options considered.** (A) A static cast rule in the style of
    Rust's `zerocopy`/`FromBytes` (forbid casting *into* a pointer to
    an invariant-bearing type): simple and needs no verifier, but
    *not airtight* — laundering through `*void` or `uintptr` erases the
    pointee type and slips past it, and it doesn't close the write
    direction at all. (B-lite, chosen) and (B-full, deferred), below.
    Leaving it as a documented gap was not an option: it contradicts
    the already-decided "an invalid enum value is an error."
  - **Decided — B-lite: an address-keyed validity fact, maintained by
    the verifier.** The verifier tracks, per address, whether the last
    write there was a *typed* write of a valid value of the
    invariant-bearing type in question. A typed write (assigning a
    `Kind` value through a `*Kind`, or to a `Kind` variable)
    establishes the fact; **any other write** to that address (through
    a `*uint8`, a reinterpreted pointer, a raw `sys_read` into the
    buffer) makes it **unknown**. Reading an invariant-bearing type is
    a proof obligation that the fact holds at that address; an
    undischarged obligation is a hard compile error, per the
    mandatory-verification stance. Fresh, never-written memory starts
    out unknown, which is the heap-side counterpart of item 09's
    definite-assignment rule for locals.
    - **Why it's airtight**: it's the same idea that let `v1.3.5`
      close the use-after-free gap — **key the fact by address, never
      by pointer type or value**. Laundering through `*void` or
      `uintptr` doesn't change the address; a write through any alias
      updates the same address's fact.
    - **Zero runtime cost**: purely static, no checks or data at run
      time. Obligations arise only for reads of invariant-bearing types
      through pointers or through storage whose address has been
      taken; plain local variables that never have their address
      taken need none.
    - **The resulting idiom for raw input** (a byte from a file or a
      socket): read it as a total type, validate it, then convert with
      `as` — the conversion's own obligation is discharged by the
      check. Reading the same bytes directly through a reinterpreted
      `*Kind` is rejected:
      ```postulate
      enum Kind : uint8 { Ping := 1, Data := 2 }

      function handle(buf: *uint8) : void [ requires: true; ensures: true; ] {
        mut raw : uint8 := *buf;            // total type: no obligation
        mut k : Kind;
        mut kp : *Kind := buf as *Kind;    // the cast itself is allowed

        if (raw == 1 || raw == 2) {
          k := raw as Kind;                 // obligation discharged by the check
          if (k == Kind::Ping) { ... }
        }
        if (*kp == Kind::Data) { ... }      // fact at this address unknown: compile error
      }
      ```
      (All declarations at the top of the function, as `func_block
      ::= decl* stmt*` requires — an earlier draft of this example got
      that wrong, and the user caught it.)
  - **Recorded for possible future introduction — B-full**: the same
    as B-lite, plus a verification memory model that relates different
    typed views of the same bytes, so a value validated through one
    view (the `uint8` at address A) becomes usable through another
    (the `Kind` at the same address A) without the explicit `as` step.
    More expressive, considerably more complex to verify. Worth
    revisiting only if real programs show B-lite's restriction (raw
    bytes reach an invariant-bearing type only via a total type plus
    `as`) to be genuinely painful.
  - **Related observation, not a decision**: reading a whole struct
    with an enum field from a raw buffer isn't a reliable wire-format
    technique in v1 anyway, enum or not — the already-decided
    field-reordering rule means declaration order isn't memory order,
    and the order-preserving `ordered struct` is Fothi scope. B-lite
    handles that case correctly regardless, once `ordered` exists.
  - **Optimizer hint this enables, under the usual discipline**: once
    every read of an invariant-bearing type is proven valid, Codegen
    could attach LLVM `!range` metadata to enum and `bool` loads (as
    Rust does) — but only for reads whose obligation has actually been
    discharged, exactly like `nsw`/`nuw` (item 03). In the bootstrap
    era, with no verifier, an invalid value carrying `!range` would
    become `poison`: C-style undefined behaviour.
  - **`ufloat` made airtight — decided 2026-10-28.** For `bool`,
    enums, function values and `own *T`, reinterpretation is the only
    way to produce an invalid value, so B-lite alone closes it.
    `ufloat` is different: **ordinary arithmetic can break its
    invariant too** — `a - b` with `a < b` goes negative; `0.0 / 0.0`,
    `inf - inf` and `0.0 * inf` produce NaN — and so can `as` from a
    signed `float`. All three of the following were accepted:
    1. **The precise invariant**: `x >= 0.0` under IEEE comparison.
       This admits `+0.0`, `-0.0` and `+inf`, and excludes every
       negative value and every NaN.
    2. **Implicit proof obligations** on `ufloat` subtraction (`a >=
       b`) and on `float` → `ufloat` conversion (`x >= 0.0`).
    3. **Item 05's NaN domain obligations become mandatory for
       `ufloat` operands**: an undischarged one is a hard compile
       error, because a NaN result violates the invariant. This is a
       deliberate divergence from item 05's plain-`float` rule, where
       an undischarged NaN obligation simply lets NaN propagate.
    Operations that preserve the invariant on their own (`+`, `*`
    apart from `0.0 * inf`, `/` apart from `0.0 / 0.0`, `**` with its
    non-negative base, `_/`) need no new obligation. **Queued for the
    next reference batch update**: §2.4's note that `ufloat` is "a
    documentation-and-unary-minus safety net, not an airtight
    guarantee" is replaced by this — `ufloat` becomes a real, verified
    invariant.
  - **No casts involving function types at all — decided 2026-10-28
    (the user's call).** The design already says "a function-typed
    value is only ever a reference to an already-existing, *named*
    top-level function" (the `v1.1.10` function-type entry above); a
    cast is the one thing that could make that statement false, so the
    ban turns the existing intent into an enforced rule. The dangers it
    removes, both confirmed: a function value forged from an integer
    or raw bytes lets the program jump to an arbitrary address (the
    classic arbitrary-code-execution primitive); and a cast between
    two different function types calls a real function with the wrong
    argument layout — wrong registers, a corrupted stack — the same
    mismatched-signature hazard as the cross-file-mismatch entry,
    only inside a single program. The rule, precisely:
    - **No `as` conversion with a function type on either side** — not
      to or from any integer type or `uintptr`, not to or from any
      pointer type, and not between two different function types. (If
      a `pure` function value may be used where a non-`pure` function
      type is expected, that is an implicit typing rule, not a cast,
      and is unaffected by this ban.)
    - **No pointer reinterpretation where either pointee type is, or
      contains, a function type** — directly, or through a struct
      field or array element, in **both** directions, and the same for
      conversions between `uintptr` and such pointers. The "from"
      direction matters just as much as the "to" direction: casting a
      `*Callbacks` (a struct with a function-typed field) to `*void`,
      `*uint8` or `uintptr` launders its address into a total-typed
      view, through which raw bytes could then overwrite the function
      field.
    - **Function values are never `null`**, as a consequence of the
      design statement above: `null` is a pointer literal, not a
      function value, and an unassigned function-typed variable is
      already covered by item 09's definite-assignment check.
    - **Heap allocation of types containing function values** goes
      only through the typed allocating `std` wrapper — already, per
      `v1.3.5`, the only source of `own *T` — which becomes the one
      sanctioned place where raw memory turns into a `*T` for such a
      `T`. B-lite then guarantees that a freshly allocated function
      field can't be called before a typed write has set it.
    - **B-lite still applies to function types, as defence in depth.**
      The ban closes every *cast* path, but a total-typed pointer can
      still reach function-typed storage through out-of-range pointer
      arithmetic (undefined behaviour per §2.5, bounds checking being
      an opt-in run-time build only); B-lite catches the following
      call, because the write makes that address's fact unknown. The
      ban's own advantage is the earlier, clearer error: at the cast
      site, not at a later call site.
    - **Deferred to a later Edsger version, not Fothi** (the user's
      call, 2026-10-28): bare-metal code has genuine needs here. An x86
      interrupt descriptor table stores handler addresses as integers
      split across offset fields; a bootloader jumps to a loaded
      kernel's entry point; firmware entry points get called at known
      addresses. The two directions differ in risk — function →
      address only observes, address → function forges. Nothing in
      this plan's own scope needs either (`v1.4.1`'s dynamic linking is
      load-time, resolved by `ld.so`, with no runtime `dlsym`-style
      loading planned), so the full ban stands through this plan. A
      later Edsger version (`v1.5.n` or beyond, see "Beyond this plan")
      should design a controlled mechanism — a dedicated builtin, an
      explicit verification obligation, or a restriction to
      `unverified` modules — rather than reopen `as`.
    **Queued for the next reference batch update**: §3.7a's cast
    table gains an explicit "never castable" row for function types and
    pointers to types containing them.
- **New loop forms (`do`, `for`, `foreach`) — in progress, one
  foundational point decided 2026-10-28:**
  - **No loop-scoped variables. The declaration rule stays absolute.**
    A loop variable is declared at the top of the function like every
    other local (`func_block ::= decl* stmt*`, §9), and a `for`/
    `foreach` header only *assigns* to it — it never declares. The
    user's original phrasing ("mivel lokálisan nem lehet változót
    létrehozni, a for és a foreach is zártabb") meant that these
    loops are *more restricted* than their C counterparts for exactly
    that reason; an earlier draft of this entry had misread it as
    "these loops would be the first construct with their own scope."
    Consequences: no new scoping mechanism in Sema, and the loop
    variable stays visible after the loop, holding its final value.
    ```postulate
    function sum(arr: *int32, n: int32) : int32
        [ requires: n >= 0; ensures: true; ] {
      mut total : int32 := 0;
      mut i : int32;

      for (i := 0; i < n; i :+ 1)
          [ invariant: i >= 0 && i <= n; decreases: n - i; ] {
        total :+ arr[i];
      }
      return total;
    }
    ```
  - **A benefit independent of that choice**: in a `while` loop,
    `continue` skips whatever increment sits at the end of the body —
    `kitchen_sink_v1_1.ptl`'s own `loopDemo` works around exactly this
    by hand (`if (i == 3) { i := i + 1; continue; }`). A `for` loop's
    step clause runs after `continue` too, removing that well-known bug
    class.
  - **`for` — decided 2026-10-28:**
    ```ebnf
    for_stmt ::= "for" "(" for_init? ";" expr ";" for_step? ")" loop_block block
    for_init ::= assign_pair ("," assign_pair)*
    for_step ::= assign_pair ("," assign_pair)*
               | "++" lvalue | lvalue "++" | "--" lvalue | lvalue "--"
    ```
    - **A comma only ever means simultaneous assignment** (the user's
      own rule). The init part and the step part are each *one*
      assignment statement without its `;` — possibly multi-pair, with
      exactly §4.2's existing simultaneous semantics (every right-hand
      side is computed from the state before any pair is assigned;
      compound pairs like `i :+ 1, j :- 1` included) — or the step is
      exactly *one* `++`/`--`. A comma-separated *sequence* of
      independent steps, C's comma operator style (`i++, j--`), is not
      a valid step: it would read as "first this, then that," which is
      not what a comma means anywhere else in the language.
    - **The condition is mandatory**; init and step are optional.
    - **When the step runs, exactly**: once after each complete
      execution of the body, and once after a `continue` executed
      anywhere in the body (inside nested `if` blocks too; a `continue`
      inside a nested loop belongs to that inner loop) — in both cases
      followed by the next evaluation of the condition. It does **not**
      run before the first iteration, after a `break` (the loop exits
      immediately), when the condition evaluates to false (the loop
      exits without stepping again), or after a `return` from the body.
    - **The `continue` difference from `while`, exactly**: in a
      `while`, `continue` jumps straight to the next evaluation of the
      condition, skipping everything left in the body — including an
      increment written at its end, the bug `loopDemo` works around by
      hand. In a `for`, `continue` jumps to the step, and the step then
      leads to the condition. So a `for` is `init; while (cond) [...] {
      body; step }` *except* that every `continue` in the body targets
      the step rather than the condition — not pure sugar over
      `while`.
    - **`decreases` stays explicit**, never inferred, even for the
      common counter shape — §7.1's own principle that clauses are
      mandatory and stated honestly. The clause block can't be omitted
      anyway, since an `invariant` is mandatory too.
  - **Where the `invariant` is checked — decided 2026-10-28, for
    `while` and `for` alike (and every future loop form)**: *"the
    invariant must hold at the loop head, before every evaluation of
    the condition"* — and, explicitly, **the invariant check happens
    *immediately* before the condition is evaluated, with no other
    operation in between**, binding the two operations together (the
    user's own addition). In a `while` that point is reached on entry
    and after every body execution; in a `for`, after the init part
    and after every step. Two consequences of tying them together: in
    verification, the invariant and the condition are always evaluated
    against the same state; in `v1.3.2`'s checked build, the run-time
    invariant assertion is emitted directly in front of the condition
    test, never earlier. **Why "before the condition" and not merely
    "before the body"**: the two differ only at loop exit, before the
    final, false evaluation of the condition, and that one point is
    exactly what the reference's own DO rule needs (§7's formal rule,
    condition 2: `P ∧ ¬π ⇒ R` — the invariant together with the false
    condition is what proves what holds after the loop). Before every
    body execution the invariant still holds, together with the
    condition (condition 5–6 of the same rule starts the body from `P ∧
    π`). **Queued for the next reference batch update**: §7.1's current
    `while` wording ("immediately before the loop's condition is first
    checked, and again after every iteration's body finishes") is
    replaced by this formulation — same point, stated unambiguously,
    and no longer at odds with `for`'s step.
  - **`invariant: true;` acknowledged as inelegant, kept** (the user's
    own remark): for a loop with no meaningful invariant it's the
    honest statement §7.1 asks for, so it stays legitimate — real code
    (a kernel scheduler loop, say) will usually have something
    stronger to state.
  - **Extern declarations may carry a contract block — decided in
    principle 2026-10-28, details deferred.** Needed so a raw syscall
    can state its behavior as a trusted axiom (e.g. that
    `sys_exit_group` never returns). The details wait for the syscall
    interface itself to mature — today's fixed, Linux-x86-64-only
    syscall list is too limited to design this against; it belongs
    with `v1.4.4`'s generalization of that interface.
  - **Non-terminating code and code that ends the process — `endless`
    and `terminal`, decided 2026-10-28.** The problem: §7.1 makes a
    `decreases` mandatory on every loop, so every loop must provably
    terminate — and a kernel's scheduler or idle loop, a server's event
    loop, or a firmware main loop never does, by design, so none of
    them can be written honestly today. The language also has no
    notion of a function that ends the process instead of returning
    (§4.5: even `sys_exit_group` isn't treated as diverging, so a
    non-`void` function needs a dummy `return` after calling it).
    - **First draft, rejected by the user, and why**: mark a
      never-returning function with a bare `ensures: false;` and let a
      call to it simply end the path — in Hoare logic every claim is
      vacuously true after a call that never returns. That makes every
      contract trivially satisfiable by ending the process: a `sqrt`
      whose body is a single `panic()` would verify exactly like a
      correct one, and a function with an error branch would promise
      only "if I return, R holds", never that valid input actually
      returns. For a never-returning loop it was worse still: the
      contract could not tell a correct, forever-running idle loop from
      one that crashes on its first iteration — the user's objection
      was precisely that such a contract says nothing about the case
      where everything runs correctly.
    - **Decided: two function-level clauses, each with an entry-state
      condition, both false by default.** The condition uses the same
      vocabulary as `requires` (parameters and their entry values).
      | Clause | Absent (default) | Present |
      |---|---|---|
      | `terminal: C;` | the function never ends the process (or thread) | it may end the process instead of returning, but only if `C` held at entry |
      | `endless: C;` | the function must terminate | it may run forever, but only if `C` held at entry |

      `ensures` always describes the normal return, and nothing else.
    - **The key rule — reaching an operation that may end the process
      or run forever is an obligation, never a vacuous end of the
      path.** At a call to a function whose `terminal` condition can
      hold there, the caller must either prove that condition false at
      the call, or have its own `terminal` condition cover the case
      (it must have held at the caller's own entry). The same for
      `endless`, and for a loop marked `endless` (below). A `pure`
      function may carry neither clause — contracts call `pure`
      functions, so they must always return.
    - **What a contract now says about the correct case** — the point
      of the user's objection:
      ```postulate
      function parse_digit(c: char) : uint8
          [ requires: true;
            ensures: result <= 9;
            terminal: (c as uint8) < 48 || (c as uint8) > 57; ] {
        if ((c as uint8) < 48 || (c as uint8) > 57) {
          panic();
        }
        return (c as uint8) - 48;
      }
      ```
      For a digit character the function is *guaranteed* to return,
      with a result of at most 9; only for anything else may it end the
      process. A caller that proves it passes a digit gets full total
      correctness and needs no `terminal` clause of its own; if the
      `panic` were reachable for valid input too, verification fails.
      And for a loop that should never end:
      ```postulate
      function idle() : void [ requires: true; ensures: false; endless: true; ] {
        while (true) [ invariant: true; endless; ] {
          wait_for_interrupt();
        }
      }
      ```
      Read together: it never returns (`ensures: false`), it may run
      forever (`endless`), and — having no `terminal` clause — it never
      ends the process, so any `panic` inside must be provably
      unreachable. The contract states that the loop runs forever
      *without failing*. `panic` and `sys_exit_group` get `[ requires:
      true; ensures: false; terminal: true; ]`: not `endless`, so they
      must terminate, yet they can't return, so they always end the
      process. (`sys_exit_group`'s contract needs extern contract
      blocks, decided above in principle.)
    - **Loop level**: a bare `endless;` in a loop's clause block, in
      place of `decreases`, means "this loop need not terminate". It is
      only legal where the enclosing function's `endless` condition
      held at entry — reaching such a loop is itself an `endless`
      obligation. The `invariant` stays mandatory, and every obligation
      inside the body (memory safety, overflow, validity facts) still
      applies: a kernel scheduler loop's safety properties stay fully
      verified, only termination isn't claimed. No dedicated `loop`
      keyword: `while (true)` with `endless` is already explicit.
    - **Environment-dependent failures** (an allocator that ends the
      process when memory runs out) are honestly marked `terminal:
      true;`, and that propagates to every caller. Deliberately: it
      makes visible where a program can stop, and pushes kernel code
      towards returning error codes instead.
    - **Reachability (§4.5) follows from the contract**: code after a
      call to a function whose contract contains `ensures: false` is
      unreachable, so no dummy `return` is needed after `sys_exit_group`
      — without special-casing one extern's name, which §4.5 explicitly
      wanted to avoid.
    - **Names**: `endless` was preferred over JML's `diverges` (the
      most natural reading in both positions — `endless: true;` and a
      loop's `endless;`). `terminal` replaced a working name `halts`:
      it's the exact counterpart of `endless` (one never ends, the
      other ends everything), neutral enough for a successful `exit(0)`
      as well as a `panic`, and avoids "halt", which in computability
      theory *means* "terminates" — a normally returning function
      "halts" in that sense, so `halts: C;` invited the opposite
      reading.
    - **Precedents**: JML's `ensures` / `signals` / `diverges P`
      (non-termination allowed only when `P` held in the pre-state,
      default false) — the direct model; Dafny's `decreases *`, with
      its rule that a caller of a possibly non-terminating method must
      itself be marked; SPARK's `No_Return`, `Always_Terminates` and
      `Exceptional_Cases`; Rust's `!` type and `loop`.
    - **Queued for the next reference batch update**: §1.4's contextual
      keyword table gains `terminal` and `endless`; §7.1 gains both
      clauses, and its "every `while` must carry at least one
      `decreases`" becomes "at least one `decreases`, or `endless`";
      §4.5's reachability note is replaced by the contract-based rule.
  - **`do` — decided 2026-10-28:**
    ```ebnf
    do_stmt ::= "do" loop_block block "while" "(" expr ")" ";"
    ```
    The clause block comes right after `do`, before the body — the
    user's choice, because it fits the forms already decided: **in
    every loop form the clause block stands immediately before the
    loop body** (`while (cond) [...] {...}`, `for (...) [...] {...}`,
    `do [...] {...} while (cond);`). An alternative placing the block
    after the condition, so that it sat textually next to the
    condition it's checked with, was considered and not chosen: the
    "invariant check immediately before the condition" coupling
    decided above is about what happens at run time and in
    verification, not about source layout. The trailing `;` is needed
    because the statement doesn't end in a block (unlike `while` and
    `if`). **Acknowledged trade-off**: in a `do` loop the invariant is
    written *before* the body but checked *after* it, which can mislead
    a reader — not a critical flaw, but the reference must state the
    order explicitly (below) rather than leave it to be inferred from
    the layout.
  - **Execution order of every loop form, to be stated explicitly in
    the reference exactly like this** (the user's explicit request):
    - `while (cond) [clauses] { body }`: (1) invariant check; (2)
      evaluate `cond` — false: the loop ends; (3) body; back to (1). A
      `continue` goes to (1); a `break` ends the loop.
    - `for (init; cond; step) [clauses] { body }`: (1) `init`, once;
      (2) invariant check; (3) evaluate `cond` — false: the loop ends;
      (4) body; (5) `step`; back to (2). A `continue` goes to (5); a
      `break` ends the loop without running `step`.
    - `do [clauses] { body } while (cond);`: (1) body; (2) invariant
      check; (3) evaluate `cond` — false: the loop ends; back to (1).
      A `continue` goes to (2); a `break` ends the loop. **There is no
      invariant check before the first execution of the body**: the
      first body must establish the invariant from the loop's entry
      state, and because the body runs before anything is checked, the
      entry state alone must make that first execution safe.
    - In every form, the invariant check is immediately followed by
      the condition evaluation, with nothing in between, and the
      `decreases` measure is taken at that same point: it must be
      non-negative there, and strictly smaller each time than the time
      before.
    ```postulate
    function count_down(start: uint8) : uint8
        [ requires: start > 0; ensures: result == 0; ] {
      mut n : uint8 := start;

      do [ invariant: true; decreases: n; ] {
        n :- 1;
      } while (n > 0);
      return n;
    }
    ```
    `requires: start > 0` is exactly what sets `do` apart: the body
    runs before the first check, so the entry condition has to
    guarantee that the first `n :- 1` doesn't wrap.
  - **`foreach` — partly decided 2026-10-28:**
    ```ebnf
    foreach_stmt ::= "foreach" "(" (identifier ",")? identifier "in" iterable ")" loop_block block
    ```
    The index and element are variables declared at the top of the
    function; the header only assigns to them, as with `for`. For an
    array, the execution order is: (1) `i := 0`, once; (2) invariant
    check; (3) `i < lengthof(arr)` — false: the loop ends; (4) `x :=
    arr[i]`; (5) body; (6) `i :+ 1` (after a `continue` too, not after
    a `break`); back to (2). It is a mechanical rewrite into a `for`
    whose body starts with the element assignment, the same kind of
    rewrite as `_/` → `**`, so it inherits `for`'s `continue`/step
    semantics exactly.
    - **The reference must state prominently** (the user's request)
      that **a `foreach` invariant should talk about the index and the
      iterated array, not the element variable**: at the invariant
      check — step (2) — the element variable still holds the
      *previous* element, or nothing at all before the first
      iteration, because it is only bound at step (4).
    - **`decreases` is implicit for `foreach`** — the one, justified
      exception to §7.1's explicit-clause rule. The measure is fixed by
      the construct, not chosen by the programmer: the length can't
      change and the body can't touch the loop's position, so an
      explicit `decreases` could only ever be `lengthof(arr) - i`, and
      anything else would simply be wrong. The `invariant` stays
      mandatory. Consequently (decided 2026-10-28) a `foreach` clause
      block may contain **neither `decreases` nor `endless;`** — a
      compile error, since the measure is fixed and the loop always
      terminates.
    - **The body may change neither the index nor the element variable**
      (decided 2026-10-28, the user's call; it replaces an earlier draft
      that let the body assign the by-value element). The loop owns
      both. Postulate has no block scopes, so the variables don't
      become new bindings for the body, but within the body they must
      behave exactly like `const` bindings: never an assignment target
      (`:=`, any compound assignment, `++`/`--`), field and element
      paths included (`x.f := ...` is an error too), and so never the
      index or element variable of a nested loop either, since that
      loop's header would assign them. As with any `const` pointer,
      writing *through* `p` in the by-reference form stays allowed
      (`*p := v`, `p.pos :+ ...`); only reseating `p` is an error, and
      `*const T` forbids the writes as well. The indirect paths are
      closed too (decided 2026-10-28): within the body they can't be
      passed as a `ref` argument, and `&` applied to them — or to a
      field or element path of them — yields `*const T` instead of
      `*T` (for `p : *T`, `&p` is `*const *T`: `p` can't be reseated
      through it, but the element can still be written). After the loop
      they are ordinary `mut` variables again.
    - **Live reads, never a snapshot**: if the body changes a later
      element, a later iteration sees the new value. A snapshot would be
      a hidden copy of the whole array.
    - **Cost to state in the reference** (per the cost-transparency
      rule): in the by-value form, every iteration copies one whole
      element into the element variable.
    - **The index's type** can be any integer type that can hold
      `lengthof(arr)` — its value after a normal exit — checked at
      compile time, since `N` is a compile-time constant. After a
      `break`, the index holds the position of the iteration that broke
      out.
    - **What can be iterated, for now: arrays only — but not only
      array-typed lvalues** (decided 2026-10-28). In the by-value form,
      the iterated thing may also be an array-valued expression that is
      not an lvalue — a function's return value, or an array literal.
      Such an expression is evaluated **once**, at the start of the
      loop, into a hidden temporary that the loop then reads from, and
      that ceases to exist when the loop ends. A pointer plus a length
      stays a job for `for`. Dynamically sized arrays don't exist yet;
      `std` will declare them, and a later language version will make
      them iterable (which needs an iteration protocol, and so
      something like type classes first). An example of the shape
      `foreach (i, x in range(0, 5))` in the discussion stood for such
      a future `std` function returning a dynamic array, *not* for a
      built-in range construct; none is planned.
    - **By-reference form, decided 2026-10-28**: `foreach (i, ref p in
      arr)`, where `p` is declared at the top of the function as `*T`
      or `*const T` (`T` being the element type). Step (4) becomes `p
      := &arr[i]` instead of copying the element — no per-iteration
      copy, one address computation. Two semantic checks, nothing else
      new: `p`'s declared type must be `*T`/`*const T`, and the
      iterated array **must be an lvalue**. The lvalue requirement
      matters for the same reason a `ref` argument must be one: on a
      temporary, writes through `p` would silently vanish when the
      temporary goes away (exactly item 06's bug class), and `p` —
      still visible after the loop — would dangle. It composes with
      existing features: `.` auto-dereferences, so `p.pos` reads like a
      value; and `*const T` gives copy-free, read-only iteration, with
      any write through `p` a compile error.
      ```postulate
      struct Particle { pos: float64; vel: float64; }

      function step_all(ref ps: Particle[64], dt: float64) : void
          [ requires: true; ensures: true; ] {
        mut i : uint32;
        mut p : *Particle;

        foreach (i, ref p in ps) [ invariant: i <= 64; ] {
          p.pos :+ p.vel * dt;
        }
      }
      ```
      Unlike a `ref` *parameter* (a non-pointer alias used as a `T`),
      `p` here is a real `*T`: `*p := v` writes through it, and `p := v`
      with a `T` value is a type error. In both places `ref` means "no
      copy, refer to the original storage", which is why reusing the
      keyword was judged acceptable.
    - **The index is mandatory — no index-less form** (decided
      2026-10-28): the loop always has a position variable for its
      invariant, and its implicit measure, to refer to.
    - **`in` is a fully reserved keyword**, not a contextual one (the
      user's call): it only has meaning in a `foreach` header, but a
      variable named `in` would be unusable there, so it's taken away
      from identifiers entirely rather than made position-dependent.
    - **Zero-length arrays are a compile error** (decided 2026-10-28,
      the user's call). Neither reference had said whether `T[0]`
      exists; it now doesn't, anywhere in the language, not just in
      `foreach`. It has no use without C's flexible-array-member tricks,
      and it was the only case in which a `foreach` would leave its
      element variable unassigned.
    - **What the index and the element variable hold after the loop —
      decided 2026-10-28.** It follows from the execution order above;
      with `N = lengthof(arr)`, always `N >= 1`:

      | How the loop ends | index | by-value element | `ref p` |
      |---|---|---|---|
      | normally (step 3 false) | `N` | the copy bound in the last iteration | `&arr[N-1]` |
      | `break` in iteration `k` | `k` | the copy bound in iteration `k` | `&arr[k]` |
      | `continue` in the last iteration | as normally | as normally | as normally |
      | `return` from the body | the function ends; nothing to observe | | |

      Since the body can change neither variable, this table has no
      exceptions. Consequences worth stating in the reference:
      - **Flag-free search idiom**: after the loop, "found" is exactly
        `i < lengthof(arr)`. The test must be on the index, never on
        the element: after a normal exit the element holds the last
        element, not "nothing."
      - **The by-value element is a snapshot taken at binding time**: a
        later write to `arr[k]` within the same iteration doesn't show
        in it, while `*p` always reads the current value. For a
        non-lvalue iterable (the hidden temporary), the copy stays
        valid after the loop; a pointer into the temporary would
        dangle, which is the reason the by-reference form requires an
        lvalue.
      - **Implicit invariant**: because nothing but the loop changes
        the index, the construct itself guarantees `0 <= i && i <=
        lengthof(arr)` at every step-(2) check, and the verifier adds it
        to the programmer's invariant automatically (which stays
        mandatory — `invariant: true;` if there is nothing to add). The
        verifier then knows `i == lengthof(arr)` after a normal exit and
        `i < lengthof(arr)` after a `break`.
      - **Definite assignment** (item 09): the index is always assigned
        by step (1), and with `N >= 1` the element variable is always
        assigned by the first step (4), so both count as definitely
        assigned after any `foreach`.
    - **Can the element pointer be freed after the loop? No** (the
      user's question, answered 2026-10-28: `p` still points to a live
      element afterwards, so could freeing through it cause a double
      free?). Under `v1.3.5`'s design the freeing wrapper accepts only
      `own *T`, `p`'s declared type is checked to be `*T`/`*const T`,
      and `&arr[i]` is always a plain `*T`. After the loop `p` is an
      observer exactly like any `&arr[k]`: if the array lives in a heap
      allocation and its owner frees it, a later `*p` is caught by the
      address-keyed ghost map. The question did expose two real holes,
      both closed the same day: casts that could forge ownership (the
      new cast rule in `v1.3.5`'s §6 entry), and the element copy
      duplicating ownership (next bullet).
    - **No `foreach` over an array whose element type is, or contains,
      `own *T`** (decided 2026-10-28, the user's call) — a compile
      error in both forms; "contains" means through struct fields or
      nested arrays, at any depth. The by-value step (4) would copy an
      owning handle, leaving two (a double free waiting to happen); for
      a non-lvalue iterable, the hidden temporary's handles would never
      be consumed (a leak); and in the by-reference form, reading `*p`
      or `p.f` would copy the handle out through an observer — the same
      duplication. **Narrowed 2026-10-29**, by the principle the user
      set for owning arrays in `v1.3.5`'s §6 entry (ban only the
      operations that duplicate ownership): the **by-value form stays
      banned** on owning element types, since step (4) is exactly such
      a copy; the **by-reference form is allowed**, because binding `p
      := &arr[i]` copies nothing. In its body, reading `*p` by value is
      banned like any other by-value read of an owner, and an element
      is taken out with `exchange(ref *p, null)`.
- **`const` bindings: indirect writes closed — decided 2026-10-28.**
  The v0 rule ("a `const` identifier is never an assignment target")
  left the address-of path open: `*(&c) := v` modified a `const`. Now
  `&` applied to a `const` binding, or to any field or element path of
  one, yields `*const T`, so `*(&c) := v` is a write through a `*const
  T` and therefore a compile error. This is the same rule the `foreach`
  loop variables follow inside the body.
  - **Read-only by-reference parameters: `ref const`** (decided
    2026-10-28 — the user asked for a way to pass a `const` by
    reference, for observation only). Written at both ends, like
    `ref`: `function area(ref const r : Rect) : uint64 ...` and
    `area(ref const box)`. §5.3a makes the call-site marker mandatory so
    that a call shows whether it can mutate the caller's state; `ref
    const` keeps that promise, it just says "it can't". The grammar:
    `param ::= ("ref" "const"?)? identifier ":" type`, and the same at
    the call site.
    - Inside the callee, the parameter follows the three `const` rules:
      never an assignment target (fields and elements included), never
      passed on as a writable `ref` (only as `ref const`), and `&`
      applied to it yields `*const T`.
    - The argument may be any lvalue, `const` or `mut`. A `const`
      binding can only be passed as `ref const`; passing it as a
      writable `ref` is a compile error.
    - **`pure` functions may take `ref const` parameters.** §5.3a bans
      `ref` from `pure` functions because a `ref` lets the callee write
      caller state; a `ref const` can't, so the reason doesn't apply.
      This lets contracts call `pure` functions on large structs
      without copying them.
    - **Limit to state in the reference**: `ref` parameters have no
      aliasing enforcement (the existing, tracked `ref`-aliasing gap).
      For `f(ref const a, ref a)`, the callee sees `a` change through the
      other name. `ref const` means "this callee doesn't write through
      this name", not "the value doesn't change during the call" — the
      same as C++'s `const&`.
  - **`*T` narrows implicitly to `*const T`** (decided 2026-10-28,
    filling a gap: nothing had said whether a `*T` may be used where a
    `*const T` is expected — needed, for example, to pass `&x` to a
    `*const T` parameter). Allowed wherever a `*const T` is expected,
    without `as`, because it only takes a permission away. The other
    direction, `*const T` to `*T`, needs a cast and is a separate
    question; nothing decided here allows it.
- **Queued design topics, in the user's order** (2026-10-28):
  1. **System calls, thoroughly** — the next topic after the loops
     (started 2026-10-28). **Goals fixed by the user before any
     decision (2026-10-29)**: (a) platform independence with *any*
     syscall callable — Linux and Windows as the reference pair,
     SophonOS later; (b) the platform kernel isn't verified, so a trust
     gap always remains — minimize it, and keep room for SophonOS's
     verified kernel to slot in later and give full verification;
     (c) therefore trust is marked **per `extern`, not per file** (this
     overrides a file-level `@trusted;` marker proposed the day
     before). Survey of how other languages and verifiers handle this:
     `docs/field_notes_syscalls.html` (2026-10-29).
     Studied next: how C does it, with console output (`printf`)
     traced through musl and the Windows UCRT (2026-10-29). Findings in
     short: C has no syscalls or I/O in the language, and freestanding C
     gets no `stdio` at all. libc layers formatting, then buffering,
     then a short-write loop with error conversion, and only at the
     bottom a non-standard escape hatch: musl's `__syscall3` inline asm
     on Linux, a call into a system DLL (`WriteFile` → `NtWriteFile`) on
     Windows. Everything above the escape hatch is ordinary code that a
     verifier could check, given the escape hatch's contract.
     **Decided 2026-10-29**:
     - **The language has no syscall construct.** Programs reach the
       kernel only through `std`, the way C programs reach it only
       through libc.
     - **`std`'s bottom layer uses general inline asm** (the user's
       call, chosen over a compiler intrinsic and over separately
       assembled objects, because Fothi needs inline asm for bare-metal
       code anyway). Only the groundwork is laid now, and inline asm is
       allowed **in `std` only**; Fothi opens it up for bare-metal code.
       Edsger already emits LLVM IR's `call ... asm sideeffect` for its
       twelve hardcoded syscalls, so the lowering side exists; once this
       lands, those twelve move out of `Codegen.ptl` into `std` as
       ordinary functions with asm bodies. Version slot not assigned
       yet.
       - **This reverses a Stage 0 decision**:
         `postulate_stage0_spec.md` §5 chose "`extern function` with a
         fixed whitelist, not a `syscall()` primitive or an `asm`
         block", because an asm block is opaque to formal analysis. That
         concern is answered if callers never see the asm, only a
         contract. The user's own account of the Stage 0 call
         (2026-10-29): nothing needed the construct then, so banning it
         outright was the safer choice, not a judgement that it must
         never exist. **Decided 2026-10-29 (proposed, accepted by the
         user)**: an asm block may appear only in the body of a function
         whose contract is trusted rather than proven. The function, not the asm block,
         is then the unit that carries the per-`extern` trust marker
         (goal (c) above), and the verifier treats its body like an
         `extern`'s.
       - **Windows keeps the second lowering kind**: its `std` reaches
         the kernel through DLL calls (`extern`, C ABI, `v1.4.1`), not
         asm, because its syscall numbers change between builds.
       - Open: how the compiler recognizes `std` for the restriction (a
         reserved namespace, or a compiler flag); the asm syntax
         (operands, register constraints, clobbers); and how goal (a),
         *any* syscall callable, is met when user code can't write asm.
         For example, `std` could expose every syscall through generated
         declarations.
     - **Streams are resources, and resources are a general convention**
       (the user's call, scope confirmed the same day: *everything* that
       can be released, not only streams): anything that must be released (a buffered
       stream, a Linux fd, a Windows `HANDLE`, a socket, and `own *T`
       memory already) follows the same linear-consumption rules as
       `own *T` (`v1.3.5` §6, "Copying a value that contains an `own
       *T`"). Every by-value use is a move, there is no implicit
       destructor, and at scope end the resource must be consumed
       (closed) or proven empty. Consequences:
       - **No hidden exit-time flush in the runtime.** C's `exit()`
         flushes every stdio buffer behind the program's back; Postulate
         flushes a stream when the program closes it, and a stream never
         closed is a verification error, not lost output.
       - Closing can fail (a final flush hits a full disk), so the
         closing function reports an error; this feeds topic 2.
       - Zero runtime cost: the rules are checked statically, exactly as
         for `own *T`.
       - Open: how a resource type is declared (the syntax), how a
         program receives the standard streams that exist before it
         starts (for example as parameters of `main`, or from a `std`
         call that may only succeed once), and observing a resource
         without consuming it (`ref` / `ref const` look sufficient).
     It also carries the questions left open on the allocator side of
     `own *T`: how raw memory becomes an `own *T` (the `std` wrapper on
     `sys_mmap`, and a kernel's own allocator written in Postulate), and
     where a dynamically sized allocation's length comes from when it
     is freed.
  2. **Error handling — a `try`/`catch`-like mechanism** (the user's
     new idea). Not yet discussed.
  3. **Quantifiers (`forall`/`exists`) in the contract language** — a
     design step of its own (the user's call, 2026-10-29); its place in
     this queue isn't fixed yet. It carries the commitment that
     quantifiers must come in some Edsger version, and the unconfirmed
     proposal that they ship no later than `v1.3.5` so that owning
     arrays never exist without them (`v1.3.5` §6, "Copying a value
     that contains an `own *T`").
  4. **Variadic functions (varargs)** — the user's proposal
     (2026-10-29), to be discussed as a step of its own. Motivation: a
     typed replacement for `printf`. Background from the C study:
     C's `va_list` carries no types, so a mismatched format string is
     undefined behaviour that only convention catches (GCC's `format`
     attribute, MSVC's `_Printf_format_string_`), and Frama-C verifies
     such calls only by generating a separate non-variadic prototype
     and specification per call site, for literal format strings only.
     Whatever Postulate adopts has to be type-checked and
     contract-checkable per call.


## Beyond this plan

**Updated 2026-08-29** — `v1.2.n`/`v1.3.n`/`v1.4.n` are no longer
"beyond" this plan; they're §4's own second, third, and fourth
generations, planned in advance rather than left as an open-ended
placeholder. Once `v1.1.14` closes generation `1`'s own self-hosting
loop, Hoare (Stage 0) becomes historical for Edsger's own further
development — every later phase's own self-hosting checkpoint
(`v1.2.4`, `v1.3.7`, `v1.4.4`) recompiles Edsger with Edsger itself,
never Hoare again.

What's genuinely still *beyond* this plan: whatever Edsger work comes
after `v1.4.4` closes this plan's own four planned generations —
`v1.5.n` and onward, still targeting v1, numbered exactly as this
plan's own "Versioning" section describes, scope not yet decided.
Whatever eventually accumulates toward a genuinely new *language*
generation (reference §11's remaining deferred items, and type
classes if `v1.2.n` ultimately says yes to them) becomes `v2`, with its
own reference document and its own version of this plan (`v2.0.n`)
once that design work happens — not a continuation of the numbers
above, and not `v1.1`–`v1.4` (already spoken for by this plan's own
four generations, above).
