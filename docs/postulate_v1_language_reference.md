# The Postulate Programming Language — v1 Reference Manual

## About this document

This is the **language reference** for Postulate v1: lexical structure,
types, expressions, statements, declarations, verification and program
structure. It is written for people who want to **write** Postulate
programs, not for people building the compiler. It is self-contained —
you do not need the v0 reference to read it.

**It describes the v1 design, which is ahead of the compiler.** Edsger,
the self-hosted v1 compiler, implements a substantial part of the
syntax described here, but not all of it, and the static verifier does
not exist yet. Where the compiler and this document disagree, the
document states what the language is meant to be. Points the design has
not settled yet are listed in §11.1.

Postulate has two founding goals, in this order: **mathematically
precise correctness proofs** (Hoare logic, in the relational-model
tradition of Ákos Fóthi's *Introduction to Programming*), and
**systems programming** (no garbage collector, no hidden runtime cost,
explicit memory management). Where a feature does cost something at run
time, this document says so where the feature is described.

Section 11 lists what is **deliberately not part of v1**.

---

## 1. Lexical structure

### 1.1 Source text

Source files use the `.ptl` extension. Source text is **UTF-8**.
Identifiers and keywords are ASCII-only; multi-byte characters are
meaningful only inside comments and inside character and string
literals. Whitespace separates tokens and is otherwise insignificant:
there is no significant indentation, and every statement and simple
declaration ends with an explicit `;`.

### 1.2 Comments

```postulate
// a line comment, runs to the end of the line

/* a block comment,
   /* which may contain another block comment, */
   spanning multiple lines */
```

**Block comments nest.** Each `/*` needs its own `*/`, so a region that
already contains comments can be commented out as a whole. A `*/` with
no open comment is a lexical error.

### 1.3 Identifiers

```ebnf
identifier ::= ("a".."z" | "A".."Z") ("a".."z" | "A".."Z" | "0".."9" | "_")*
```

An identifier starts with a letter; hyphens are not allowed.

Structs, enums, functions and `extern function`s share **one name space
per `namespace`** (§6.2): a namespace cannot declare both a `struct
Point` and a `function Point`. Different namespaces may reuse a name
freely. Parameters and local variables share one **per-function** name
space. There is no global namespace.

**Naming convention** (not enforced): names provided by the standard
library are lowercase; user-defined type names start with an uppercase
letter.

### 1.4 Keywords

**Reserved** — never usable as identifiers:

```
namespace use verified unverified
function struct enum extern asm mut const pure ref keep own resource free
operator typeclass implements exchange
if else elseif while for do foreach in return break continue
as sizeof lengthof
true false null
int8 int16 int int32 int64 uint8 uint16 uint uint32 uint64 uintptr
bool void char rune float32 float64 float ufloat32 ufloat64 ufloat
```

`string` is **not** a keyword and not a builtin type (§2.13).
`ordered` is reserved by name for a future layout modifier (§11) but has
no meaning in v1. The directives `@autoload`, `@shadow`, `@std`,
`@allow_extern` and `@allow_syscall` are not words: `@` cannot start an
identifier, so `autoload` or `std` remain ordinary names.

**Contextual keywords** — special only in the position listed, ordinary
identifiers everywhere else. The verification vocabulary never takes a
name away from your program: `function old(...)` and `mut result :
int32;` are legal.

| Word | Special only... |
|---|---|
| `requires` | as a clause keyword in a contract block (§7.1); or, bare, as an expression atom inside that function's `ensures` or one of its loop invariants (§7.8) |
| `ensures` | as a clause keyword in a contract block |
| `decreases` | as a clause keyword in a contract block or a loop's clause block |
| `invariant` | as a clause keyword in a loop's clause block |
| `terminal` | as a clause keyword in a contract block (§7.5) |
| `endless` | as a clause keyword in a contract block, or bare (`endless;`) in a loop's clause block (§7.5) |
| `old` | as `old(param)` inside `ensures` or a loop invariant (§7.7) |
| `result` | inside `ensures` (§7.7) |
| `last` | as `last(expr)` inside a loop invariant or a `decreases` clause (§7.9) |
| `derived` | in an operator declaration, after `=` (§5.8) |
| `out`, `clobber` | inside the body of an `asm` function (§5.6) |

### 1.5 Literals

#### Integer literals

```ebnf
integer_literal ::= decimal_form | based_form
decimal_form    ::= digit+
based_form      ::= digit+ "n" value_digit+
```

`based_form` is `BASEnVALUE`: the base in decimal, the letter `n`, then
the value in that base. Only bases 2, 8, 10 and 16 are accepted, and
every value digit must be valid in the base. There is no `0x`/`0b`
prefix.

| Example | Base | Value |
|---|---|---|
| `16n1F` | 16 | 31 |
| `8n17` | 8 | 15 |
| `2n101` | 2 | 5 |
| `10n42` | 10 | 42 |

#### Floating-point literals

```ebnf
float_literal  ::= decimal_float | based_float
decimal_float  ::= digit+ "." digit+ exponent?
based_float    ::= digit+ "n" value_digit+ "." value_digit+ exponent?
exponent       ::= exp_marker ("+" | "-")? digit+
exp_marker     ::= "e" | "E"      /* for base 16: "p" | "P" */
```

- A decimal point with at least one digit on **both** sides is
  mandatory, in every base: `5.`, `.5` and `16nFp3` are not float
  literals.
- The exponent is optional. Its digits are always plain decimal and may
  be negative. It multiplies by a power of **the literal's own base**.
- Base 16 uses `p`/`P` as the exponent marker, because `e` is a
  hexadecimal digit. All other bases use `e`/`E`.

| Example | Value |
|---|---|
| `3.14` | 3.14 |
| `1.5e10` | 1.5 × 10¹⁰ |
| `2n101.001` | 5.125 |
| `2n1.0e-2` | 0.25 |
| `16nf.0p3` | 61440.0 (15 × 16³) |

#### Character and string literals

```ebnf
char_literal   ::= "'" (char_body | escape_seq) "'"
string_literal ::= '"' (char_body | escape_seq)* '"'
escape_seq     ::= "\" ("n" | "t" | "r" | "0" | "\" | "'" | '"')
```

`char_body` is one UTF-8 encoded character.

- A character literal that is **one byte** (ASCII or an escape) has type
  `char`.
- A character literal that is **more than one byte**, such as `'é'`, can
  only be a `rune` (§2.3); using it where no `rune` is expected is an
  error.
- A string literal has **no type of its own**. It takes the shape its
  context asks for, either `char[N]` or `rune[N]` (§2.13). With no such
  context it is a compile error.

The operands of `@autoload` and `@shadow` are a different, **raw** form:

```ebnf
pure_string_literal ::= '"' raw_char* '"'
raw_char            ::= any byte except '"' and a newline
```

No escapes are processed there, so namespace paths are written with
single backslashes: `"\Vendor\Math\"`.

#### Other literals

`true`, `false`, and the null pointer `null`.

### 1.6 Operators and punctuation

```
:=  :+  :-  :*  :/  :&  :|  :^  :&&  :||  :^^
==  !=  <  >  <=  >=
&&  ||  ^^  !  &  |  ^  <<  >>
+  -  *  /  %  **  _/  ++  --  as
(  )  {  }  [  ]  :  ::  ;  ,  .  ->  \  @
```

Some of these characters mean different things in different positions
(`*`, `:` followed by `*` or `&`, `--`, `->`). The position always
decides, never the spacing — see §4.2.

---

## 2. Types

### 2.1 Integer types

| Type | Size | Signed | Range |
|---|---|---|---|
| `int8` | 1 byte | yes | −128 .. 127 |
| `uint8` | 1 byte | no | 0 .. 255 |
| `int16` | 2 bytes | yes | −32768 .. 32767 |
| `uint16` | 2 bytes | no | 0 .. 65535 |
| `int32` | 4 bytes | yes | −2³¹ .. 2³¹−1 |
| `uint32` | 4 bytes | no | 0 .. 2³²−1 |
| `int64` | 8 bytes | yes | −2⁶³ .. 2⁶³−1 |
| `uint64` | 8 bytes | no | 0 .. 2⁶⁴−1 |

`int` is another spelling of `int32`, and `uint` of `uint32`.

`uintptr` is the unsigned integer type exactly as wide as a pointer on
the target platform. It is the same type as whichever fixed-width
unsigned type has that width (`uint64` on x86_64).

### 2.2 `bool`

1 byte, exactly `true` or `false`. A `bool` is never implicitly an
integer: `if (1)` is a type error. Convert explicitly with `as` (§3.9).

### 2.3 `char` and `rune`

**`char`** is one byte of text, unsigned (0–255). It is a **distinct
type** from `uint8`: same size, but neither converts to the other
implicitly.

**`rune`** is one Unicode code point, a 4-byte signed scalar, distinct
from `int32`. An integer literal can take the type `rune`
(`mut r : rune := 65;`), and so can any character literal.

Neither type has arithmetic of its own — `'a' + 1` is a type error.
Cast to an integer type, compute, and cast back:

```postulate
function next_letter(c : char) : char [
  requires: true;
  ensures: true;
] {
  mut code : uint8;
  code := c as uint8;
  code := code + 1;
  return code as char;
}
```

A `char` is one **byte** of UTF-8, not necessarily one character: ASCII
characters take one `char`, everything else takes several. Use `rune`
when you need to work with whole code points. Writing runes to a file
or console requires encoding them back to UTF-8, which is standard
library work.

### 2.4 Floating-point types

`float32` (IEEE-754 binary32) and `float64` (binary64). `float` is
another spelling of `float64`, the **wider** type, because precision
loss in floating-point arithmetic accumulates quickly.

- Arithmetic: `+ - * / ** _/` and unary `-`. There is no `%`, and no
  bitwise or shift operators.
- Both operands of a binary operator must have the same float type.
- No implicit conversion between widths, to or from integers, or to or
  from the `ufloat` types.

**NaN.** A float may be NaN. NaN arises from `0.0 / 0.0`, from `inf -
inf` and similar, from `**`/`_/` with a negative base and a non-integer
exponent, from reinterpreting raw memory, and by propagating from
another NaN. NaN compares as *unordered*: `!=` is `true`, every other
comparison is `false`, including `x == x`. A contract such as `ensures:
result >= 0.0;` therefore also claims that the result is not NaN.

The verifier treats the conditions that avoid NaN (divisor `!= 0.0`;
base `>= 0.0` unless the exponent is a whole number) as **domain
obligations**. If it can prove one, the fact is usable afterwards. If it
cannot, a plain `float` program is still legal: NaN simply propagates,
at no run-time cost. NaN created by reinterpreting memory is outside
what the verifier tracks.

### 2.5 `ufloat32`, `ufloat64`, `ufloat`

Floating-point types with the invariant **`x >= 0.0`** (IEEE
comparison: `+0.0`, `-0.0` and `+inf` are allowed; negative values and
NaN are not). `ufloat` is another spelling of `ufloat64`. The bit
layout is that of the signed type; the difference is a **verified
guarantee**:

- unary `-` on a `ufloat` is a type error;
- subtracting `a - b` requires proof that `a >= b`;
- converting a `float` to `ufloat` requires proof that `x >= 0.0`;
- the domain obligations of §2.4 are **mandatory** for `ufloat`
  operands.

An obligation that cannot be proven is a compile error. None of this
adds run-time code.

### 2.6 Pointers

`*T` holds the address of a `T`. A pointer has the platform's address
width; use `sizeof` rather than assuming 8.

`&x` takes the address of an lvalue, `*p` dereferences. `null` points
nowhere.

#### Pointer arithmetic

For `p : *T` (`T` not `void`) and an integer `n`:

| Expression | Result | Meaning |
|---|---|---|
| `p + n` | `*T` | `n * sizeof(T)` bytes forward |
| `p - n` | `*T` | `n * sizeof(T)` bytes backward |
| `p1 - p2` | `int64` | number of `T` elements between them; same `T` required |
| `p[i]` | `T` | the same as `*(p + i)` |

The pointer is always the **left** operand: `n + p` and `i[p]` are type
errors, as is `p1 + p2`.

There is no run-time bounds checking. An out-of-range access is
undefined behavior (see §2.11 for the opt-in checked build).

**Prefer pointer arithmetic over integer round trips.** Computing an
address by converting a pointer to `uintptr`, adding to the integer and
converting back hides from the optimizer which object the result points
into. Go through `uintptr` only for addresses that are opaque or come
from outside the program.

#### Comparing pointers

`== != < > <= >=` work between **any** two pointer types, not only two
`*T`. This is the single exception to the same-type rule.

#### `*const T`

`const` in a type means the **pointee** is read-only; `const` before a
name means the **binding** cannot be reassigned.

| Declaration | Can reassign `p`? | Can write `*p`? |
|---|---|---|
| `mut p : *T` | yes | yes |
| `const p : *T` | no | yes |
| `mut p : *const T` | yes | no |
| `const p : *const T` | no | no |

**`*T` converts to `*const T` implicitly** — when passed to a function,
assigned, used as an initializer or returned. Nothing is written at the
call site; the conversion only removes a right. This is the only
implicit conversion in the language.

```postulate
function print_all(data : *const int32, n : uint64) : void [
  requires: true;
  ensures: true;
] { ... }

mut buf : *int32;
...
print_all(buf, count);      // buf is converted to *const int32 implicitly
```

**`*const T` never converts back to `*T`**, neither with `as` nor with
`reinterpret`. (One trusted assumption remains, §7.11.) Taking the
address of a `const` binding, or of any field or element inside it,
yields a `*const T`.

#### Member access through a pointer

`.`, `->` and `[]` all dereference one level automatically, so
`p->field`, `p.field` and `(*p).field` mean the same thing.

#### `*void`

`*void` is a pointer with no pointee type, used for type-erased memory
(such as a fresh allocation).

- `void` may appear only after `*`, or as a function's return type.
  Nothing else can be declared `void`.
- `*p` on a `*void` is a type error, and so is arithmetic. Obtain a
  concrete pointer type first, with `reinterpret` (§3.10):
  `*reinterpret::<*int32>(p)`.
- `*void` compares with any pointer and with `null`.

### 2.7 Owning pointers: `own *T`

A plain `*T` only **borrows**: holding one gives no right and no duty to
release the memory. An `own *T` **owns** it: the holder must release it
exactly once. Ownership is checked entirely at compile time and costs
nothing at run time.

`own *T` values come only from the standard library's allocating
functions, and are released with `free`. `&local` is never owning. An
`own *T` may be `null`, which owns nothing.

**The rules:**

1. An owning value is **consumed exactly once** on every path: freed,
   returned as `own`, passed to an `own` parameter, or stored into an
   owning field. Forgetting it, or overwriting it before consuming it,
   is an error. At the end of its scope it must be consumed or proven
   `null`.
2. **Owning values are never copied — they move.** This applies to
   `own *T` and to every struct or array that contains one. Every
   by-value use moves the value, and only a whole variable (a local or
   a by-value parameter) can be moved. A moved-from variable counts as
   unassigned (§4.1).
3. To take an owned value out of a field, an array element, a place
   behind a pointer, or a `ref` parameter, use the builtin
   **`exchange(ref place, new_value)`**: it stores `new_value` and
   returns the old value.
4. Dereferencing requires proof that the pointer is still valid.
   `free(p)` requires `p != null`, and **every owning part of the object
   being freed must be proven `null`**.
5. **Plain pointer parameters never take ownership**, and may not be
   retained unless declared `keep` (§2.8).

```postulate
struct Page   { bytes : uint8[4096]; }
struct Buffer { page : own *Page; used : uint32; }

function reset(b : Buffer) : Buffer [
  requires: true;
  ensures: true;
] {
  mut c : Buffer;
  c := b;              // moves b into c; b is now unassigned
  c.used := 0;
  return c;
}

function detach(ref b : Buffer) : own *Page [
  requires: true;
  ensures: true;
] {
  return exchange(ref b.page, null);
}
```

**Borrowing.** To let someone look at or modify owned memory without
taking it over, pass `&*h` (or `&h[i]`), which is a plain pointer.
`as` and `reinterpret` never accept an owning type.

**Owning structures are trees.** An owning field or element can be
written (assigned or `exchange`d) only along its owner's path
(`n->next`, `t[k]`) or through a `ref` parameter, never through a
borrowed `*T`, and a value cannot be moved into itself. So ownership
cycles cannot be built. Reading through a borrowed pointer, and writing
non-owning fields through it, are allowed. Iteratively changing the
middle of an owning list with a borrowed cursor is therefore impossible:
recurse on `ref n->next`, rebuild the list, or use non-owning links.

**Cyclic structures** (general graphs) are owned by one container, an
arena; their edges do not own. Edges can be indices, or `*Node` with
`keep`. A dereference of a `*Node` loaded from such a structure cannot
yet be proven, because stating that all stored pointers are valid needs
quantifiers (§11); index edges work without it.

```postulate
struct Node  { value : int32; edges : uint32[4]; degree : uint8; }
struct Graph { nodes : Node[1024]; used : uint32; }
```

**Arrays of owning values** are declared unassigned or filled with
`null`; they can be moved as a whole, observed through `t[k].f` or
`&t[k]`, updated with `exchange(ref t[k], v)`, passed `ref`/`ref
const`, and iterated by reference with `foreach` (§4.6). Reading an
element by value, filling with a non-null value, copying the array from
anything but a whole variable, and by-value `foreach` are errors.
Proving after a loop that **every** element is `null` needs quantifiers;
until then only elements handled one by one with literal indices can be
proven empty.

`own *const T` combines both qualifiers. Plain pointers and `ref`
parameters have no aliasing rules; if a function needs two of them to be
distinct, say so in its contract (`requires: from != to;`).

### 2.8 `keep`: pointers that outlive the call

A function may not **retain** a plain pointer parameter unless the
parameter is declared `keep`.

```postulate
function find_space(keep s : *char, n : uint64) : *char [
  requires: true;
  ensures: true;
] {
  mut p : *char := s;
  mut end : *char;
  end := s + n;
  while (p < end && *p != ' ') [ invariant: p >= s && p <= end; decreases: end - p; ] {
    p++;
  }
  return p;
}
```

- **Retaining** means that the parameter, or a pointer **computed from
  it** (`p + n`, `&p->f`, its `uintptr`), is still reachable after the
  call: through the return value, through memory written via a `ref` or
  pointer parameter, or in the heap. The address of a `ref` parameter is
  covered by the same rule.
- `keep` is written in the declaration **and at every call site**, like
  `ref`. It is part of a function type.
- **At the caller**, every result of the call, and the memory behind
  every `ref` or pointer argument, is assumed to hold a `keep` argument.
  The address of a local variable must not leave its function this way.
- **Data holding a local address is tracked at the caller.** If an
  argument, or what it points to, contains one, the results of the call
  are assumed to contain it too. Pointers merely *read through* a
  parameter therefore need no `keep`.
- `keep` is only about escaping. Use after free is caught by the validity
  check at dereference.
- The rule is conservative: there are no lifetime names, so it can reject
  a safe program.

```postulate
function bad() : *char [
  requires: true;
  ensures: true;
] {
  mut buf : char[16] := ' ';
  mut p : *char;
  p := find_space(keep &buf[0], 16);
  return p;          // error: p may point into buf
}
```

### 2.9 Resource types

Files, sockets, locks and other things that must be released exactly once
are **resource types**, declared with `resource`:

```postulate
resource struct File { fd : int64; }

free(f : resource File) : bool [
  requires: f != null;
  ensures: true;
] {
  return sys_close(f.fd) == 0;
}
```

- A resource value follows the ownership rules of §2.7: it is moved,
  never copied, and released exactly once. A resource that is never
  released is a compile error; there are no destructors and no hidden
  flush at exit.
- The keyword is written **wherever the type is used**:
  `mut f : resource File;`, `ref f : resource File`.
- A value may be `null`, which holds nothing (for example after a failed
  `open`).
- Only the declaring namespace can construct a value or access its
  fields.

**Release.** Every resource type **must declare `free`**, a declaration
form of its own, one per type. It receives the value itself (no heap
allocation is involved), and the value counts as consumed when the body
ends. It may return `void`, or a status because releasing can fail;
discarding a status gives a warning. It is called like releasing memory:
`free(f);`.

**Using without consuming:**

| Passed as | Callee can read / write | Callee can release |
|---|---|---|
| `ref const` | read only | no |
| `ref` | yes | only through `exchange`, leaving `null` |
| `*resource File` (`&f`) | yes | no |
| by value | yes | yes, and must |

Moving or releasing a resource **invalidates the pointers borrowed to
it**.

```postulate
mut f : resource File;
f := open("data.txt");
if (f != null) {
  read_line(ref f);      // f is still yours
  free(f);               // without this: compile error
}
```

In v2 a class can be marked `resource` in the same way.

### 2.10 Arrays

`T[N]` is a contiguous array of exactly `N` elements. `N` is an integer
literal, at least 1 — zero-length arrays are errors everywhere.

```postulate
mut grid : int32[3][4];   // 3 elements, each an int32[4]; use grid[i][j]
```

Arrays are **values**: assigning or passing one copies every element.
There is no run-time length stored with it.

`*` binds the first matching way:

```postulate
mut a : *Node[3];     // array of 3 pointers to Node
mut b : *(Node[3]);   // pointer to an array of 3 Nodes
```

### 2.11 Sizes, lengths and bounds checking

```ebnf
sizeof_expr   ::= "sizeof" "(" (type | expr) ")"
lengthof_expr ::= "lengthof" "(" (type | expr) ")"
```

Both are evaluated **at compile time** from the argument's type; an
expression argument is never executed.

- `sizeof` is the size in bytes.
- `lengthof` is the element count of an array; it is an error for
  anything else, including pointers.

The result is an untyped integer constant whose default type is
`uintptr`. If the context asks for a narrower type and the value does
not fit, that is a compile error.

**Bounds checking.** A normally compiled program performs no bounds
checks. A literal index out of range is rejected at compile time.
Separately, an opt-in **bounds-checking build** checks every `T[N]`
index against `lengthof` and stops with a diagnostic. It cannot check
pointer indexing, because a pointer carries no length. This build mode
stays optional even once verification is mandatory.

### 2.12 Structs

```postulate
struct Point {
  x : int32;
  y : int32;
}
```

- At least one field. A struct cannot contain itself by value; use a
  pointer (`next : *Node;`).
- A struct value is created only by a struct literal naming **every**
  field, or by copying another value.
- Assigning or passing a struct makes a **full, independent copy** at
  every level (except owning types, which move, §2.7). Sharing happens
  only when you write a pointer.

**Layout.** Fields are aligned naturally, and **the compiler reorders
them** to reduce padding: by descending alignment, then descending
size, then declaration order. The order is deterministic and part of the
language, but it means **declaration order is not memory order**.

Padding bytes are unspecified and may hold old data: writing a struct's
raw bytes to a file or socket can leak them. Struct comparison is never
a byte-by-byte comparison. (A layout-preserving `ordered struct` is
deferred, §11.)

### 2.13 Strings

The language has **no string type**. A string literal is a compile-time
constant that becomes an array:

| Context expects | Result | `N` must equal |
|---|---|---|
| `char[N]` | the UTF-8 bytes | the number of bytes |
| `rune[N]` | the code points | the number of code points |

```postulate
mut greeting : char[5] := "hello";
mut word : rune[4] := "café";      // 4 code points, 5 bytes as char[5]
```

No NUL terminator is added; write `\0` if you need one. A string
literal with no `char[N]`/`rune[N]` context is an error; `"hi" as
rune[2]` supplies one.

A growable or length-carrying `string` type is a **standard library
struct** (a heap pointer plus a length), built from the features above.

### 2.14 Enums

```postulate
enum Color : uint8 { Red, Green, Blue }

enum Flag : uint8 { ReadF := 1, WriteF := 2, ExecF := 4 }
```

- The backing integer type is **mandatory**.
- Either **every** variant has an explicit value or **none** does (then
  0, 1, 2, ...). Values must be unique and fit the backing type.
- Variants are always written qualified: `Color::Red`. A variant cannot
  be imported on its own; importing the enum type is enough.
- `== != < > <= >=` work between values of the **same** enum type,
  ordering by backing value.
- Size, alignment and representation are those of the backing type. At
  least 65,536 variants are supported.

**Conversions.** Enum to its backing type, or to a wider integer type, is
`as`. Integer to enum can fail, so it is `narrow` (§3.10): a constant
that matches no variant is a compile error, and a run-time value needs
proof that it matches one.

Bit operations are defined on integers only, so flag sets are integers:

```postulate
mut perms : uint8 := 0;
...
perms :| Flag::WriteF as uint8;
```

### 2.15 Function types

A function type describes a reference to a **named, top-level
function**:

```postulate
(a : int32, b : int32) -> int32
pure (a : int32) -> int32
```

```postulate
function add(a : int32, b : int32) : int32 [
  requires: true;
  ensures: true;
] {
  return a + b;
}

function apply(op : (a : int32, b : int32) -> int32) : int32 [
  requires: true;
  ensures: true;
] {
  return op(2, 3);
}
```

- Usable anywhere a type is. Parameter names are written but do not
  matter for type equality; types, number, order, `ref` and `keep` do.
- There are no anonymous functions or closures.
- A function value is never `null`.
- **No conversion involves function types**, directly or through a
  pointer: you cannot reinterpret memory that is, or contains, a function
  value, in either direction, including through `uintptr`. Storing
  function values in heap memory goes through typed standard library
  functions.

### 2.16 Generic types and functions

Functions and structs may take **type parameters**:

```postulate
struct Pair<T> {
  first : T;
  second : T;
}

function identity<T>(x : T) : T [
  requires: true;
  ensures: true;
] {
  return x;
}
```

- A generic struct is used with its arguments: `Pair<int32>`.
- Type arguments of a call are inferred from the arguments. A parameter
  that appears **only in the return type** cannot be inferred and must
  be written at every call: `make::<int32>()`.
- Generics are compiled by producing one copy per distinct set of type
  arguments, so they add no run-time cost (they do add code size).
- A generic body may use **only what its constraints promise** (§2.17).
  It is checked, and verified, once at its definition.
- **An unconstrained `T` may only be moved** (returned, stored, passed
  on), because it might be a resource. Copying or discarding it needs
  `T : Copyable`.
- Only types can be parameters. The compiler limits the depth of
  recursive instantiation.

```postulate
function first_of<T : Copyable>(p : Pair<T>) : T [
  requires: true;
  ensures: true;
] {
  return p.first;            // p.second is discarded: needs Copyable
}
```

### 2.17 Type classes

A **type class** names what a type must be able to do. The class says
which operations are required; a type says, **in its own declaration**,
which classes it belongs to.

```postulate
typeclass Hashable<T> {                 // built in; shown for the shape
  pure function hash(ref const x : T) : uint64;
}

struct Point implements Equal, Hashable {
  x : int32;
  y : int32;
}

pure operator ==(ref const a : Point, ref const b : Point) : bool [
  ensures: result == (a.x == b.x && a.y == b.y);
] {
  return a.x == b.x && a.y == b.y;
}

pure operator !=(ref const a : Point, ref const b : Point) : bool = derived;

pure function hash(ref const p : Point) : uint64 [
  requires: true;
  ensures: true;
] {
  ...
}
```

- `implements` is written on a `struct` or `enum` declaration. A missing
  member is a compile error at that declaration.
- **There is no implicit membership**: declaring `==` without
  `implements Equal` makes `==` work for the type, but does not make the
  type a member.
- The members are ordinary top-level declarations in the type's
  namespace.
- **The same function name may be defined for several types only when it
  is a member of a type class.** There is no general overloading.
- A parameter may have several constraints: `T : Ordered + Copyable`.
- A class may require another class.
- A generic type may belong to a class conditionally (`Pair<T>` is
  ordered if `T` is).
- Laws (for example "`<` is an order") will come with quantifiers.

**Only the type's own declaration can add it to a class.** A primitive
type, an array, a pointer or a type from another library cannot be added
to your class; wrap it:

```postulate
struct Id implements Hashable { value : int32; }
```

The wrapper costs nothing at run time. A separate `implement` block for
such cases is a possible future enhancement (§11.2).

There are no default bodies, associated types, classes with several or
higher-kinded parameters, or dynamic dispatch. Type classes cost nothing
at run time.

#### Built-in type classes

| Type class | Allows | Built-in types that belong | Your own types |
|---|---|---|---|
| `Copyable` | copying, discarding | everything without `own` and `resource` | automatic |
| `Equal` | `==` `!=` | integers, `bool`, `char`, `rune`, enums, pointers, `ufloat` | `implements` |
| `Ordered : Equal` | `<` `>` `<=` `>=` | the same without `bool` | `implements` |
| `Integer : Ordered + Copyable` | `+ - * / %`, bit operations, integer literals | all integer types | not possible |
| `Signed : Integer` | unary `-` | signed integers | not possible |
| `Float : Copyable` | `+ - * / ** _/`, comparison, float literals | the four float types | not possible |
| `Hashable : Equal` | `hash` | integers, `bool`, `char`, `rune`, enums | `implements` |
| `Display` | text form, for output | to be designed with formatted output | `implements` |

`Copyable` is never written: whether a type has it follows from its
declaration. `float32` and `float64` satisfy **neither** `Equal` nor
`Ordered`, because NaN breaks a total order. `Unsigned` and `Numeric` are
left out on purpose and can be added later.

```postulate
function max<T : Ordered + Copyable>(a : T, b : T) : T [
  requires: true;
  ensures: true;
] {
  if (a < b) {
    return b;
  }
  return a;
}
```

### 2.18 Type equality and conversion

**There is no implicit conversion**, with one exception: `*T` to `*const
T` (§2.6). Every operation on two values requires them to have exactly
the same type; this covers operators, assignment, arguments, return
values and literal fields. Untyped literals (§3.8) take the type of
their context, and any two pointer types may be compared.

Struct and enum types are equal by name; array types by element type and
count; generic types by name and arguments. Alternative spellings
(`int`/`int32`, `float`/`float64`, `uintptr` and its fixed-width
equivalent) are the same type. `char` is not `uint8`, `rune` is not
`int32`, `ufloat64` is not `float64`.

### 2.19 Values with invariants, and raw memory

Some types allow only certain bit patterns: `bool` (0 or 1), enums,
`ufloat`, function values, `own *T`, and any struct or array containing
one of them. The verifier tracks whether memory read as such a type is
**known to hold a valid value**:

- writing through a correctly typed lvalue makes it known;
- any other write to the same memory (through a differently typed
  pointer, or raw input read into a buffer) makes it unknown;
- fresh memory is unknown;
- **reading requires proof**; an unprovable read is a compile error.

This is checked at compile time and adds no run-time code. Validate raw
data as an integer first, then convert:

```postulate
enum Kind : uint8 { Ping := 1, Data := 2 }

function handle(buf : *uint8) : void [
  requires: true;
  ensures: true;
] {
  mut raw : uint8;
  mut k : Kind;
  mut kp : *Kind;
  raw := *buf;
  if (raw == 1 || raw == 2) {
    k := narrow::<Kind>(raw);            // provably a variant
    if (k == Kind::Ping) { ... }
  }
  kp := reinterpret::<*Kind>(buf);       // allowed
  if (*kp == Kind::Data) { ... }         // error: validity not proven
}
```

Integers, `char`, `float32`/`float64` and plain pointers accept any bit
pattern and need no proof.

## 3. Expressions

### 3.1 Precedence and associativity

From loosest to tightest:

| Level | Operators | Associativity |
|---|---|---|
| `logic_or` | `\|\|` | left |
| `logic_xor` | `^^` | left |
| `logic_and` | `&&` | left |
| `comparison` | `==` `!=` `<` `>` `<=` `>=` | **not chainable** |
| `bit_or` | `\|` | left |
| `bit_xor` | `^` | left |
| `bit_and` | `&` | left |
| `shift` | `<<` `>>` | left |
| `additive` | `+` `-` | left |
| `multiplicative` | `*` `/` `%` | left |
| `exponent` | `**` `_/` | **right** |
| `unary` | `!` `-` `*` `&` | right (prefix) |
| `postfix` | `[]` `.` `->` `()` | left |

Note that the bitwise operators bind **tighter** than comparisons:
`x & mask == 0` means `(x & mask) == 0`. The cast operator `as` is not a
level of its own; it attaches to a single operand (§3.9).

### 3.2 Arithmetic (`+ - * / %`)

Both operands must have the same type, and the result has that type.
`+ - * /` work on integers and floats; `%` on integers only. `+` and `-`
also do pointer arithmetic (§2.6). Unary `-` requires a **signed**
integer or a signed float: negating an unsigned value is a type error.

**Overflow wraps.** Integer arithmetic is two's complement and silently
wraps; this is permanent, defined behavior, and `-INT_MIN == INT_MIN`.
The verifier additionally tries to prove that each operation does not
overflow; when it succeeds, the compiler may optimize on that knowledge.
When it cannot, the operation simply keeps wrapping semantics. (Widening
the result is stricter, §3.9.)

**Division by zero is a compile error.** For integer `/` and `%`, the
divisor being non-zero is a proof obligation. There is no run-time trap.

```postulate
function average(total : int32, count : int32) : int32 [
  requires: count > 0;       // without this the division is an error
  ensures: true;
] {
  return total / count;
}
```

*Transitional, until the verifier exists:* a constant zero divisor is a
compile error, and other divisors get a run-time check that stops the
program.

Signed `INT_MIN / -1` and `INT_MIN % -1` are defined to yield
`INT_MIN`. **Cost:** where the verifier cannot rule that case out, the
compiler inserts a run-time guard — **two comparisons and a branch on
every such signed division**. (The current compiler does not yet insert
it.) Float division follows §2.4 and §2.5.

### 3.3 Exponentiation and roots (`**`, `_/`)

`x ** y` raises `x` to the power `y`. Both operands have the same type,
and it is right-associative: `2 ** 3 ** 2` is `2 ** 9`.

| Operands | Result |
|---|---|
| float family | the same float type |
| integers, unsigned exponent type | the same integer type, computed by repeated multiplication (wraps like `*`; the compiler warns) |
| integers, signed exponent type | `float64`, since the exponent may be negative |

Unary operators bind **tighter** than `**`, so `-2 ** 2` is
`(-2) ** 2` = `4`, not `-4`.

`n _/ x` is the *n*-th root of `x`, for float operands of the same type.
It is exactly `x ** (1.0 / n)`. To take the root of an integer, convert
it to a float first.

A negative base with a non-integer exponent gives NaN (§2.4).

### 3.4 Bitwise and shift (`& | ^ << >>`)

Integer operands only, both of the same type.

### 3.5 Comparison (`== != < > <= >=`)

Both operands must have the same type (except pointers, which may
differ, §2.6); the result is `bool`. Built-in comparison covers
integers, floats (with the NaN rules of §2.4), `char`, `rune`, pointers
and enums (within one enum type), and `==`/`!=` on `bool`. Structs and
arrays have **no built-in comparison**; define one with operator
overloading (§5.8). Comparisons do not chain: `a < b < c` is an error.

### 3.6 Logical operators (`&& || ^^ !`)

`bool` operands only. `&&` and `||` **short-circuit**: the right operand
is evaluated only if needed. `^^` (exclusive or) always evaluates both.

### 3.7 Evaluation order

Operands and function arguments are evaluated **left to right**. This is
specified behavior, not merely typical behavior.

### 3.8 Untyped constants

Integer, float, string, `true`/`false` and `null` literals have no fixed
type on their own: they take the type their context expects, or a
default.

| Literal | May become | Default with no context |
|---|---|---|
| integer | any integer type, `rune` | `int32` |
| float | any float-family type | `float64` |
| string | `char[N]`, `rune[N]` | none — error |
| multi-byte character | `rune` | none — error |
| `null` | any pointer type | — |

An integer literal never becomes a float, or the reverse:
`mut f : float32 := 5;` is an error; write `5.0`. A `sizeof`/`lengthof`
result is also untyped, with default `uintptr`. A one-byte character
literal is **not** untyped: it is a `char` (or a `rune` where a `rune`
is expected).

**Negative literals** `-N` take the expected type as a whole:
`mut x : int64 := -1;` is fine, `mut x : uint64 := -1;` is an error.

**Literals that do not fit** (`mut x : uint8 := 300;`) produce a
**warning**, and the value is truncated.

### 3.9 Explicit conversion (`as`)

```ebnf
cast_expr ::= unary "as" type
```

**`as` can never fail and never loses information.** It is allowed only
where the types alone guarantee that. Everything else is a named
conversion function (§3.10).

| From | To |
|---|---|
| integer | a type that holds every value of the source (`uint8` to `uint64`, `uint16` to `int32`) |
| `bool` | any integer |
| enum | its backing type or a wider integer |
| `char` | `uint8`, or a wider integer; and `uint8` to `char` |
| `rune` | `int32`, `int64` |
| `float32` | `float64` |
| `ufloat` | the `float` of the same width |
| integer | a float type that represents every value exactly (`int32` to `float64`) |
| a literal | the type it should have (`"hi" as rune[2]`) |
| `*T` | `*void`, `*const T`, `uintptr` |

Narrowing, signed to unsigned, integer to enum, integer to `bool` (write
`n != 0`), float to integer, `float64` to `float32` and turning an
address back into a typed pointer are **not** `as`.

`as` binds tighter than every binary operator and looser than the unary
ones:

- `-x as int64` is `(-x) as int64`.
- `a + b as int64` is `a + (b as int64)`.
- `*p as int64` is `(*p) as int64`.

A literal takes the target type, so `-1 as uint64` is an error: it does
not fit.

**Widening an arithmetic result requires proof.** If the operand is the
result of `+ - * ** <<` or unary `-` and the conversion widens it, the
verifier must prove that the operation did not overflow; otherwise it is
a compile error.

```postulate
big := (a + b) as int64;          // only if a + b provably fits in int32
big := a as int64 + b as int64;   // always fine
```

A deliberately wrapped result can be stored in a variable first and then
widened. Until the verifier exists, the compiler has to reject every such
widening.

In v2, converting to a base class will be `as`; converting to a derived
class can fail and will be a separate operation.

### 3.10 Conversion functions

```postulate
use \Std\Convert::{narrow, wrap, floor, ceil, round, reinterpret};

small := narrow::<uint8>(n);        // requires proof that n fits
low   := wrap::<uint8>(n);          // keeps the low bits, deliberately
i     := floor::<int32>(x);         // requires proof that it is in range
p     := reinterpret::<*int32>(raw);
```

| Function | Meaning |
|---|---|
| `narrow::<T>(x)` | the same value as `T`; must be proven to fit (also integer to enum) |
| `wrap::<T>(x)` | keeps the low bits of an integer |
| `floor::<T>(x)`, `ceil::<T>(x)`, `round::<T>(x)` | float to integer (in range, not NaN), or `float64` to `float32` and integer to float with rounding |
| `reinterpret::<T>(p)` | the same address as another pointer type, or a `uintptr` as a pointer; never removes `const`, never touches `own` or function types |

- They are **intrinsics**: declared in the standard library, implemented
  by the compiler. The names are not keywords.
- The target type is written with `::<T>`; the source type is inferred.
  A meaningless pair of types is a compile error.
- The verifier knows their exact meaning. `reinterpret` is also where
  correct alignment is required.
- **Cost:** no function call. `narrow`, `wrap` and `reinterpret` are at
  most one machine instruction; `floor`, `ceil` and `round` are a few,
  emitted by the compiler so that freestanding builds need no libm.

### 3.11 Struct and array literals

```postulate
Point { x := 1, y := 2 }
{1, 2, 3, 4, 5}
```

A struct literal names every field exactly once. An array literal has
exactly as many elements as the array type. They nest.

### 3.12 Function calls

The callee is a named function, or a variable of function type (§2.15).
Argument count and types must match exactly. Arguments are evaluated
left to right and passed **by value** — a full copy, or a move for
owning and resource types — unless the parameter is `ref`, `ref const`
(§5.4) or `keep` (§2.8). Then the call site says so too: `f(ref x)`,
`g(ref const box)`, `h(keep p)`. Return values are independent copies
(or moves).

### 3.13 Lvalues

An lvalue names a storage location. It is built from an identifier with
`*`, `[]`, `.` and `->`: `x`, `*p`, `arr[i]`, `p->field`,
`(*arr)[i].x`. Literals, call results and arithmetic are not lvalues, so
`f().field := 1;` is a syntax error.

A `const` binding (and anything inside it) cannot be assigned. Writing
through a pointer held in a `const` binding is allowed (`*p := 5;`),
unless the pointer type is `*const T`.

---

## 4. Statements

### 4.1 Declarations

```ebnf
decl ::= ("mut" | "const") identifier ":" type (":=" expr)? ";"
```

- **All declarations come first** in a function body, before any
  statement. Blocks of `if` and loops cannot declare anything, and there
  are no loop-scoped variables.
- `const` requires an initializer and can never be assigned again.
- `mut` may be left uninitialized.

**Definite assignment.** Reading a variable or field that is not
assigned on **every** path leading to the read is a compile error. This
is always on and costs nothing.

**Broadcast initialization.** A value of an array's element type fills
the whole array:

```postulate
mut zeros : int32[10] := 0;
mut pts : Point[4] := p;       // four independent copies of p
```

The value is evaluated once. Its type must match the element type
exactly.

### 4.2 Assignment

```ebnf
assign_stmt ::= assign_pair ("," assign_pair)* ";"
assign_pair ::= lvalue assign_op expr
assign_op   ::= ":=" | ":+" | ":-" | ":*" | ":/"
              | ":&" | ":|" | ":^" | ":&&" | ":||" | ":^^"
```

One statement may assign **several targets at once**. All right-hand
sides are evaluated against the state **before** the statement, then all
assignments happen:

```postulate
a := b, b := a;            // swaps a and b
total :+ x, x := 0;        // total gets the old x
```

The targets must be distinct.

A compound form `lvalue :OP expr` means `lvalue := lvalue OP expr` and
follows the typing rules of that operator: `:+` and `:-` also move a
pointer; `:&&`, `:||` and `:^^` take `bool`.

With `:=`, the right side may be an expression, a struct or array
literal, another value of the same composite type, or a broadcast value
for an array target (`arr := 0;`). The compound forms have no array or
struct variants: `arr :+ 1;` is an error.

**Spacing never matters.** `:*` does not clash with a pointer type
(`mut p:*int32;` declares a pointer), because the compiler knows whether
it expects a type or an assignment operator.

### 4.3 Increment and decrement

`++x;`, `x++;`, `--x;`, `x--;` are **statements**, meaning
`x := x + 1;` and `x := x - 1;`. They are never expressions, so prefix
and postfix are identical, and evaluating an expression never changes
state — something every proof rule in §7.12 relies on.

**Beware:** inside an expression, `--x` is two unary minuses.
`total := --x;` assigns `x` to `total` and leaves `x` unchanged, unlike
C. Prefer writing `-(-x)` if you mean that.

### 4.4 `if` / `elseif` / `else`

```ebnf
if_stmt ::= "if" "(" expr ")" block ("elseif" "(" expr ")" block)* ("else" block)?
```

```postulate
if (x < 0) {
  sign := -1;
} elseif (x == 0) {
  sign := 0;
} else {
  sign := 1;
}
```

Conditions are `bool`; braces are mandatory. `elseif` forms one flat,
multi-way choice whose guards are tried in order. There is no
`switch`/`match`.

### 4.5 Loops: `while`, `do`, `for`

Every loop carries a **clause block** `[ ... ]` immediately before its
body, with at least one `invariant` and at least one `decreases` (or
`endless;`, §7.5). See §7.3 and §7.4.

```ebnf
while_stmt ::= "while" "(" expr ")" loop_block block
do_stmt    ::= "do" loop_block block "while" "(" expr ")" ";"
for_stmt   ::= "for" "(" for_init? ";" expr ";" for_step? ")" loop_block block
for_init   ::= assign_pair ("," assign_pair)*
for_step   ::= assign_pair ("," assign_pair)*
             | "++" lvalue | lvalue "++" | "--" lvalue | lvalue "--"
loop_block ::= "[" loop_clause+ "]"
```

**Execution order.** The invariant is always checked **immediately
before the condition**, with nothing in between, and `decreases` is
measured at the same point.

| Step | `while` | `do` | `for` |
|---|---|---|---|
| 1 | check invariant | run body | run init (once) |
| 2 | evaluate condition; if false, the loop ends | check invariant | check invariant |
| 3 | run body, go to 1 | evaluate condition; if true, go to 1 | evaluate condition; if false, the loop ends |
| 4 | | | run body |
| 5 | | | run step, go to 2 |
| `continue` goes to | 1 | 2 | 5 |

`break` ends the loop at once: no step, no further checks. A `do` loop
checks no invariant before its body has run once.

```postulate
i := 0;
while (i < 10) [
  invariant: i >= 0 && i <= 10;
  decreases: 10 - i;
] {
  i++;
}

do [ invariant: true; decreases: n; ] {
  n :- 1;
} while (n > 0);              // needs n > 0 before the loop

for (i := 0; i < 10; i++) [ invariant: i <= 10; decreases: 10 - i; ] {
  total :+ i;
}
```

A `for` header only **assigns** variables declared at the top of the
function, so the loop variable keeps its value after the loop. Commas in
the header mean simultaneous assignment, nothing else. The condition is
mandatory.

### 4.6 `foreach`

```ebnf
foreach_stmt ::= "foreach" "(" identifier "," "ref"? identifier "in" expr ")"
                 loop_block block
```

```postulate
foreach (i, x in values) [ invariant: i <= 64; ] {
  total :+ x;
}

foreach (i, ref p in particles) [ invariant: i <= 64; ] {
  p.pos :+ p.vel * dt;
}
```

The first variable is the **index** (always required), the second the
element. Both are declared at the top of the function; the index may be
any integer type able to hold the array length. In the by-value form the
element has the element type and receives a copy; with `ref`, it is
declared `*T` or `*const T` and points to the element. Note that swapping
the two names is not detected when both types fit.

It runs as:

1. `i := 0`
2. check invariant
3. if `i < lengthof(arr)` is false, the loop ends
4. `x := arr[i]` (or `p := &arr[i]`)
5. run body
6. `i := i + 1`, go to 2 (also after `continue`, not after `break`)

Rules:

- Only arrays can be iterated. The by-value form also accepts an array
  expression that is not an lvalue (evaluated once). The `ref` form
  requires an lvalue.
- Elements are read **live**, one per iteration; the array is not
  copied up front. The by-value form copies one element each time, which
  matters for large elements.
- The body cannot modify the index or the element variable (nor pass
  them `ref`). Writing through `p` is allowed. After the loop they are
  ordinary variables again.
- `invariant` is mandatory; `decreases` and `endless;` are **not
  allowed** (termination is automatic).
- Write the invariant in terms of the **index and the array**, not the
  element variable, which is not yet assigned when the invariant is
  first checked. The verifier knows `0 <= i <= lengthof(arr)` without
  being told.
- After normal exit, `i == lengthof(arr)`, the element variable holds
  the last element (or `p == &arr[lengthof(arr) - 1]`). After `break`,
  `i` is the index where it happened, so `i < lengthof(arr)` is the
  "found it" test.
- By-value iteration over owning elements is an error; use `ref` with
  `exchange(ref *p, null)` to take one out. The element pointer is a
  plain `*T` and cannot be freed.

### 4.7 `break` and `continue`

They apply to the innermost enclosing loop of any kind and are errors
outside a loop. The invariant must still hold wherever they lead.

### 4.8 `return`

`void` functions use `return;`; others `return expr;` with exactly the
declared type. `return` may appear anywhere in a block.

Every path through a non-`void` function must end in a `return`, a
`terminal`/`endless` behavior, or a call that never returns (§7.5). Code
that can never run because it follows `return`, `break`, `continue` or
a call whose contract says `ensures: false` is a compile error.

To end the whole process rather than the current function, call the
standard library's `exit` (§10).

### 4.9 Expression statement

`expr;` — normally a call. Silently discarding a non-`void` result
(`mult(4);`) produces a warning.

---

## 5. Declarations

### 5.1 Structs and enums

```ebnf
struct_decl ::= "resource"? "struct" identifier type_params? implements?
                "{" field_decl+ "}"
field_decl  ::= identifier ":" type ";"
enum_decl   ::= "enum" identifier ":" type implements?
                "{" variant ("," variant)* "}"
variant     ::= identifier (":=" "-"? integer_literal)?
implements  ::= "implements" name ("," name)*
```

See §2.12, §2.14 and, for `implements`, §2.17.

### 5.2 Functions

```ebnf
function_decl  ::= "pure"? "function" identifier type_params? "(" params? ")"
                   ":" return_type contract_block func_block
type_params    ::= "<" type_param ("," type_param)* ">"
type_param     ::= identifier (":" name ("+" name)*)?
params         ::= param ("," param)*
param          ::= ("ref" "const"? | "keep")? identifier ":" type
contract_block ::= "[" contract_clause+ "]"
func_block     ::= "{" decl* stmt* "}"
```

```postulate
function add(a : int32, b : int32) : int32 [
  requires: true;
  ensures: result == a + b;
] {
  return a + b;
}
```

Every function has a **contract block** with at least one `requires` and
at least one `ensures` (§7.1), and a body. There are no forward
declarations: a function is written once, and functions in a namespace
may call each other in any order, recursively included.

### 5.3 `pure`

A `pure` function has no observable effects: it may not call `extern`
functions and may not write through any pointer, directly or through
anything it calls. It may read through pointers and take `ref const`
parameters, but not `ref` parameters. Since there is no mutable global
state, that is all "side-effect free" needs to mean. Only `pure`
functions may be called in contract clauses (§7.2).

### 5.4 `ref` and `ref const` parameters

```postulate
function increment(ref x : int32) : void [
  requires: true;
  ensures: x == old(x) + 1;
] {
  x :+ 1;                   // no * needed
}

function demo() : void [
  requires: true;
  ensures: true;
] {
  mut n : int32 := 5;
  increment(ref n);         // "ref" is mandatory at the call site
}
```

A `ref` parameter is an **alias** for the caller's variable: never null,
never re-pointed, no arithmetic, used like an ordinary variable. The
caller must write `ref` too, so every call that can change your
variables is visible where it is written. The argument must be an lvalue
that may be assigned.

**`ref const`** passes by reference without permission to modify — use
it to avoid copying a large value:

```postulate
area(ref const box)
```

The parameter cannot be assigned, can only be passed on as `ref const`,
and `&` on it gives `*const T`. A `const` variable can be passed only
this way. Neither form promises anything about aliasing: `f(ref const a,
ref a)` is legal.

Prefer `ref`/`ref const` over pointer parameters when they are enough.

### 5.5 `extern` functions

```ebnf
extern_decl ::= "extern" "function" identifier "(" params? ")" ":" return_type
                contract_block ";"
```

```postulate
extern function sys_read(fd : int64, buf : *uint8, count : uint64) : int64 [
  requires: buf != null;
  ensures: result <= 0 || narrow::<uint64>(result) <= count;
];
```

An `extern` function is implemented outside Postulate. Its contract is
**trusted, not proven** — a false `ensures` undermines the whole
verification.

- The contract block is **mandatory**, with at least one `requires` and
  one `ensures`.
- `terminal`, `endless` and `pure` may be written, with the same meaning.
- Memory behind non-`const` pointer and `ref` parameters counts as
  changed by the call. `keep` on an extern is trusted.
- Return values and output parameters must have types that accept any bit
  pattern (integers, `char`, floats, plain pointers). A `bool` or enum
  from foreign code is declared as an integer and converted after
  checking.

**Who may declare them.** The standard library and `\Main` always; any
other namespace only if `\Main` permits it:

```postulate
namespace \Main;

@allow_extern("\Vendor\Sqlite\");
```

Without permission, `extern` is a compile error.

**The current, transitional interface.** Until the standard library
exists, a program declares these Linux system calls itself as `extern`
functions. They are scheduled to move into the library.

| Name | Signature |
|---|---|
| `sys_read` | `(fd : int64, buf : *uint8, count : uint64) : int64` |
| `sys_write` | `(fd : int64, buf : *uint8, count : uint64) : int64` |
| `sys_openat` | `(dirfd : int64, path : *char, flags : int64, mode : int64) : int64` |
| `sys_close` | `(fd : int64) : int64` |
| `sys_mmap` | `(addr : uint64, length : uint64, prot : int64, flags : int64, fd : int64, offset : int64) : *void` |
| `sys_munmap` | `(addr : uint64, length : uint64) : int64` |
| `sys_mremap` | `(old_addr : uint64, old_length : uint64, new_length : uint64, flags : int64) : *void` |
| `sys_exit` | `(code : int64) : void` — ends the **calling thread** |
| `sys_exit_group` | `(code : int64) : void` — ends the **process** |
| `sys_clone` | `(flags : int64, stack : *void, parent_tid : *int32, child_tid : *int32, tls : uint64) : int64` |
| `sys_futex` | `(addr : *uint32, op : int64, val : uint32, timeout : *void, addr2 : *uint32, val3 : uint32) : int64` |
| `sys_gettid` | `() : int64` |

In the standard library the process-ending call is named `exit` and the
thread-ending one `exit_thread`.

### 5.6 Inline assembly (standard library only)

**Programs reach the operating system only through the standard
library.** There is no `syscall` statement and user code has no inline
assembly. On Linux the library's lowest layer is written with `asm`
functions; on Windows it uses `extern` calls into system DLLs.

```postulate
asm("x86_64") function syscall3(nr : int64, a : int64, b : int64, c : int64) : int64 [
  requires: true;
  ensures: true;
] {
  in "rax" := nr, "rdi" := a, "rsi" := b, "rdx" := c;
  out "rax" -> result;
  clobber "rcx", "r11", "memory";
  "syscall";
}
```

- The architecture is written; a different target is a compile error.
- Every input and output names a register and has a type.
- `clobber` is mandatory (`clobber none;` if empty). `"memory"` means all
  memory counts as changed.
- The contract is trusted. That the instructions touch only the listed
  registers cannot be checked (§7.11).
- There is no conditional compilation: the library keeps one directory
  per target, and the compiler picks the matching one.

### 5.7 Raw system calls

The library wraps the common system calls. For the rest, Linux programs
can use `\Std\Linux\Raw`, which offers `syscall0` to `syscall6` with
`uintptr` arguments — only in `\Main` and in namespaces that `\Main`
permits:

```postulate
namespace \Main;

@allow_syscall("\Vendor\Epoll\");
```

```postulate
namespace \Vendor\Epoll;

use \Std\Linux\Raw::{syscall1};
```

After such a call all memory counts as changed. Raw system calls exist
only on Linux; on Windows the DLL functions are the stable interface.

### 5.8 Operator overloading

Only the **six comparison operators** can be overloaded; give arithmetic
on your own types named functions.

```ebnf
operator_decl ::= "pure" "operator" op_symbol "(" param "," param ")" ":" "bool"
                  (contract_block func_block | "=" "derived" ";")
op_symbol     ::= "==" | "!=" | "<" | ">" | "<=" | ">="
```

```postulate
struct Point { x : int32; y : int32; }

pure operator ==(ref const a : Point, ref const b : Point) : bool [
  ensures: result == (a.x == b.x && a.y == b.y);
] {
  return a.x == b.x && a.y == b.y;
}

pure operator !=(ref const a : Point, ref const b : Point) : bool = derived;
```

- `pure` is **mandatory**.
- Both parameters are `ref const`, so nothing is copied or moved. The use
  site is simply `a == b`.
- The contract block holds `ensures` (at least one; `ensures: true;` if
  there is nothing to say) and, for a recursive operator, `decreases`.
  There is no `requires`, `terminal` or `endless`.
- The two operand types may differ. An overload can only fill a gap: you
  cannot redefine a comparison the language already provides, and there
  is at most one declaration per (operator, left type, right type).
- Operators express **total** orders and equalities; a partial order is a
  named function. Proving that a declared operator really is one waits
  for quantifiers.

**Derived operators are written out.** Nothing is derived silently: an
operator that is neither declared nor written `= derived` does not exist.
A derived declaration has no contract block, and is allowed where it
follows from a declared operator:

| From | `derived` may give | Applies to |
|---|---|---|
| `==` or `!=` | the other, by negation | any types |
| `<` or `>=` | the other, by negation | any types |
| `>` or `<=` | the other, by negation | any types |
| any one of `< > <= >=` | the other three, by swapping operands | same type on both sides |

Equality is never derived from ordering or the reverse.

## 6. Program structure

### 6.1 A file

```ebnf
program        ::= namespace_decl directive* use_decl* top_level_decl+
directive      ::= autoload_decl | shadow_decl
top_level_decl ::= function_decl | struct_decl | enum_decl
                 | extern_decl | operator_decl
```

### 6.2 Namespaces

```ebnf
namespace_decl ::= "namespace" fqn ";"
fqn            ::= "\" identifier ("\" identifier)*
```

```postulate
namespace \Core\Math;
```

Every file starts with a `namespace` declaration, preceded by nothing
but comments. A namespace may span several files.

Two separators keep names unambiguous: `\` joins **namespace** segments,
and `::` means **what follows is a symbol** (`\Core\Math::Vector`).

The namespace containing `main` is `\Main`.

### 6.3 Importing with `use`

**There are no hidden dependencies.** A fully qualified name appears
only in a `use` declaration, never in code, so a file's header is a
complete list of what it depends on.

```ebnf
use_decl ::= "use" fqn ("::" (identifier ("as" identifier)?
                             | "{" use_spec ("," use_spec)* "}")
                       | "as" identifier)? ";"
use_spec ::= identifier ("as" identifier)?
```

| Form | Brings into scope | Written in code as |
|---|---|---|
| `use \Core\Math::Vector;` | one symbol | `Vector` |
| `use \Core\Math::Matrix as MTX;` | one symbol, renamed | `MTX` |
| `use \Core\Math::{Matrix as MTX, Vector};` | several symbols | `MTX`, `Vector` |
| `use \Core\Math;` | the namespace | `Math::Vector` |
| `use \Core\Math as M;` | the namespace, renamed | `M::Vector` |

A namespace import gives access **only** through the prefix. The prefix
works in types as well as expressions, including enum variants
(`Math::Axis::X`).

A file has one set of local names: two imports that would bind the same
name are an error, fixed with `as` or a namespace import. Names resolve
only against the file's own namespace and what it imports.

### 6.4 Finding files, and program-wide directives

By default the **whole namespace path is a directory**: `\Core\Math` is
`Core/Math/` under the source root. The compiler reads every `.ptl` file
directly in that directory that declares exactly that namespace. File
names are free; declaring the same symbol twice in a namespace is an
error.

Directives change the defaults. They are allowed **only in `\Main`**, so
that whatever affects the whole program is decided by its owner. Their
operands are raw strings (§1.5).

| Directive | Effect |
|---|---|
| `@std("dir");` | use this standard library instead of the bundled one |
| `@autoload("prefix", "dir", flag);` | map a namespace prefix to a directory |
| `@shadow("target", "dir", flag);` | replace a symbol or sub-namespace |
| `@allow_extern("namespace");` | permit `extern` there (§5.5) |
| `@allow_syscall("namespace");` | permit raw system calls there (§5.7) |

**`@std`.** Only files under the std root may declare the `\Std`
namespace, and only there may `asm` functions and intrinsic declarations
appear. `@autoload` and `@shadow` cannot target `\Std`.

**`@autoload`** maps a namespace prefix to a directory:

```postulate
namespace \Main;

@std("kernel/std");
@autoload("\Vendor\Math\", "vendor/math/src", unverified);
@autoload("\Plugin\:module\", "plugins/:module/src");
```

Directives are tried in order and the first match wins; with no match the
default applies. A segment written `:name` matches any one namespace
segment and can be reused in the path.

**`@shadow`** replaces a symbol, or a whole sub-namespace, with your own
definition, which wins over the original:

```postulate
@shadow("\Vendor\Utils::helper_function", "patches/utils");
@shadow("\Vendor\Utils\", "patches/all_utils");
```

It does not change whether other symbols count as verified.

**`verified` / `unverified`** (default `unverified`): `verified` means
the module's contracts are **accepted as axioms** without proving its
bodies. It is a statement of trust, for a reviewed library.

### 6.5 Separate compilation

Compiling or verifying a module needs only the **interfaces** —
signatures and contracts — of what it imports, never their bodies. A
change to a body does not affect dependents; a change to a signature or
contract does. Planned: an interface file (`.pto`), a proof file
(`.proof`) and a content hash, cached under `.pst_cache/`, so that a
verified dependency can be distributed as its interface alone. (Not yet
built.)

### 6.6 `main`

```postulate
function main() : return_type [ ... ] { ... }
function main(argv : **char, argc : uint16) : return_type [ ... ] { ... }
```

`main` is declared in `\Main`, exactly once in a program, with one of
these two parameter lists. `argv` points to `argc` pointers, each to the
first byte of a NUL-terminated argument. The return type is `void` or an
atomic type (not a struct or array); a returned value becomes the exit
code, truncated to 8 bits.

### 6.7 Libraries and linking

By default a program is linked **statically**, into a self-contained
executable. A module with no `main` can instead be built as a dynamically
linked **library**; this is an explicit, separate build mode.

**What dynamic linking costs:**

- calls into another library go through an indirection table (PLT/GOT);
- access to another module's global data goes through the GOT;
- code must be position independent, which constrains code generation;
- symbols are resolved when the program loads, or on first use;
- **type-integrity markers:** one pointer-sized slot and one load-time
  relocation for each pair of (dynamically linked module, distinct
  external user-defined type it uses). Paid once at load, never per use;
- **generic functions are compiled into their caller**, so fixing one in
  a library requires **rebuilding the programs** that use it; replacing
  the library is not enough.

What these buy: libraries shared between programs and replaced without
relinking, with a check that they still agree on types. **A static or
freestanding build pays none of them** — no markers, no relocations.

**Integrity check.** Every function's signature, and the structure of
every struct and enum it mentions, is hashed, and the hash is part of the
linked symbol name. Linking against a library whose types or signatures
have changed fails instead of misbehaving. A generic struct has one
marker, made from its definition; its type arguments have their own.
Function bodies are not hashed.

## 7. Verification

Contracts state what a program assumes and promises. **Verification is
part of compiling:** every proof obligation must be discharged, and one
that fails is a compile error, exactly like a type error. The prover is
built on Why3 and SMT solvers (§7.13).

**Current status:** the verifier is not built yet. Today's compiler
checks that clauses are well formed and proves nothing.

### 7.1 Clauses

```ebnf
contract_clause  ::= requires_clause | ensures_clause | decreases_clause
                   | terminal_clause | endless_clause
loop_clause      ::= invariant_clause | decreases_clause | "endless" ";"
requires_clause  ::= "requires" ":" expr ";"
ensures_clause   ::= "ensures" ":" expr ";"
invariant_clause ::= "invariant" ":" expr ";"
decreases_clause ::= "decreases" ":" expr ";"
terminal_clause  ::= "terminal" ":" expr ";"
endless_clause   ::= "endless" ":" expr ";"
```

| Clause | On | Meaning |
|---|---|---|
| `requires` | function | must hold at every call |
| `ensures` | function | holds whenever the function returns normally |
| `invariant` | loop | holds every time before the loop condition is evaluated |
| `decreases` | loop, recursive function | a measure proving termination |
| `terminal` | function | when the function may end the thread or process (§7.5) |
| `endless` | function, loop | when it may run forever (§7.5) |

Requirements:

- every function, including `extern`, `asm` and `free`: at least one
  `requires` and one `ensures`;
- every operator declaration with a body: at least one `ensures`, and no
  `requires` (§5.8);
- every `while`, `do` and `for`: at least one `invariant`, and at least
  one `decreases` or `endless;`;
- every `foreach`: at least one `invariant`;
- every **recursive** function (directly or mutually), pure or not: a
  `decreases` clause.

`requires: true;`, `ensures: true;` and `invariant: true;` are the honest
way to say that nothing is claimed. Several clauses of one kind are
combined with `&&`. There are no function-level invariants.

### 7.2 What a clause may contain

A clause is a `bool` expression (an integer expression for `decreases`)
with no side effects: literals, variables, operators, and calls to
`pure` functions.

A function's clauses may not call that function, directly or
indirectly — a function cannot be its own specification. Write a
separate `pure` function that states the property mathematically and
refer to it, as §12 does.

### 7.3 Loop invariants

The invariant must hold every time execution reaches the loop's
condition: on entry and after each iteration, including via `continue`
(§4.5 gives the exact points). Code after a loop that ended normally can
rely on the invariant together with the negated condition.

### 7.4 `decreases` and termination

The measure is evaluated at the same points as the invariant (for a
loop), or at each recursive call. It must be **non-negative** and
**strictly smaller** than the previous time.

A scan with no known bound ("walk until you find a NUL") has no honest
measure. Make the bound explicit — a maximum length or buffer size — and
measure the distance to it, as `string_length` in §12 does.

### 7.5 Functions that do not return: `terminal` and `endless`

By default a function must return. Two clauses relax this, both **false
unless stated**:

- **`terminal: C;`** — if `C` held on entry, the function may end the
  thread or process instead of returning.
- **`endless: C;`** — if `C` held on entry, the function may run forever.

`C` uses the same vocabulary as `requires`: the parameters and their
entry values. `ensures` describes only normal return.

```postulate
function parse_digit(c : char) : uint8 [
  requires: true;
  ensures: result <= 9;
  terminal: (c as uint8) < 48 || (c as uint8) > 57;
] {
  mut code : uint8;
  code := c as uint8;
  if (code < 48 || code > 57) { panic(); }
  return code - 48;
}

function idle() : void [
  requires: true;
  ensures: false;
  endless: true;
] {
  while (true) [ invariant: true; endless; ] {
    wait_for_interrupt();
  }
}
```

- A call that may not return must either be proven unable to terminate
  here, or be covered by the caller's own `terminal`/`endless` condition.
- A loop may say `endless;` instead of `decreases`, only where the
  function's `endless` condition held on entry. Its invariant and all
  other obligations still apply.
- `pure` functions may have neither clause.
- `ensures: false;` states that the function never returns; code after
  calling it is unreachable.
- Failures that depend on the environment, such as running out of
  memory, are declared with `terminal: true;`.

The library's `panic` and `exit` have the contract `requires: true;
ensures: false; terminal: true;`.

### 7.6 Build modes

- **Normal build:** proven contracts produce **no code** and cost
  nothing at run time.
- **Contract-checking build** (opt-in, permanently): every clause is
  also checked while the program runs, and a violation stops it with the
  clause, location and context. Useful while developing, and for code
  you accept as `verified` without proof.
- **Bounds-checking build** (opt-in, permanently): §2.11.

The only run-time code verification itself can add is where a section of
this document says so, such as the division guard (§3.2).

### 7.7 `old(...)` and `result`

- **`old(param)`** is a parameter's value at function entry. The argument
  is a parameter name, or a field of one (`old(c.value)`). Allowed in
  `ensures` and loop invariants; not in `requires`, where it would be
  redundant. In a loop it still means the **function's** entry.
- **`result`** is the return value. Only in the `ensures` of a non-`void`
  function.

### 7.8 `requires` as an expression

Inside `ensures` or a loop invariant, the bare word `requires` stands for
the function's precondition, evaluated against the **current** state:

```postulate
function add(x : int32, y : int32) : int32 [
  requires: x >= 0 && y >= 0 && x <= 1000 && y <= 1000;
  ensures: requires && result >= x;
] {
  return x + y;
}
```

It asserts that the precondition *still* holds, which is informative when
the function changes state through a `ref` or pointer parameter. It takes
no arguments or field access, and cannot be used in `decreases`.

### 7.9 `last(...)`

`last(expr)`, in a loop invariant or a `decreases` clause, is the value
`expr` had at the **previous** check (previous iteration or recursive
call). At the first check it equals the current value.

```postulate
while (n < limit) [
  invariant: n >= 0 && n <= limit;
  invariant: n >= last(n);          // never goes backwards
  decreases: limit - n;
] {
  n++;
}
```

Note that `n > last(n)` would be false on entry. The argument may be any
expression, but not one containing `old`, `result`, `requires` or `last`;
write `last(p.field)`, not `last(p).field`.

### 7.10 What the verifier checks without being asked

| Obligation | If unprovable |
|---|---|
| every `requires`, `ensures`, invariant, `decreases` | error |
| definite assignment (§4.1) | error |
| ownership and resource consumption (§2.7, §2.9) | error |
| retention of pointers (§2.8) | error |
| validity of values with invariants (§2.19) | error |
| integer divisor is non-zero (§3.2) | error |
| `narrow`, `floor`, `ceil`, `round` in range (§3.10) | error |
| no overflow before widening with `as` (§3.9) | error |
| `ufloat` obligations (§2.5) | error |
| integer overflow otherwise (§3.2) | wraps; no optimization |
| signed `INT_MIN / -1` (§3.2) | run-time guard |
| NaN domain of plain floats (§2.4) | NaN propagates |

Array bounds are a **run-time** matter (§2.11).

### 7.11 Trusted assumptions

Verification reasons about your source code. Some guarantees also depend
on things it cannot check: the compiler, the LLVM optimizer, `extern` and
`asm` declarations, `verified` modules and raw system calls. Known
places to watch:

- **pointer provenance:** converting a pointer to `uintptr` and back
  relies on how LLVM tracks which object an address belongs to (§2.6);
  differential testing across optimization levels is the safety net;
- **`const` through `uintptr`:** `reinterpret` of an integer cannot know
  that the address came from a `*const T`;
- **`asm` clobbers:** that only the listed registers are changed.

### 7.12 Proof rules

The checking points above come from classical Hoare logic, in the
notation of Fóthi's *Introduction to Programming*. For a program $S$ and
predicate $R$, $lf(S, R)$ ("legyengébb feltétel", Dijkstra's weakest
precondition) is the weakest predicate from which $S$ terminates in a
state satisfying $R$.

**Sequence.** For $S = (S_1; S_2)$: if $Q \Rightarrow lf(S_1, Q')$ and
$Q' \Rightarrow lf(S_2, R)$, then $Q \Rightarrow lf(S, R)$. So a body is
checked statement by statement, with intermediate assertions.

**Selection.** For $IF = (\pi_1 : S_1, \ldots, \pi_n : S_n)$: if

1. $Q \Rightarrow \bigwedge_{i=1}^{n} (\pi_i \vee \neg \pi_i)$,
2. $Q \Rightarrow \bigvee_{i=1}^{n} \pi_i$, and
3. $\forall i \in [1..n]: Q \wedge \pi_i \Rightarrow lf(S_i, R)$,

then $Q \Rightarrow lf(IF, R)$. This is `if`/`elseif`/`else`: each branch
is proven under its own guard (and the failure of the earlier ones).

**Iteration.** For $DO = (\pi, S_0)$, invariant $P$ and measure $t : A
\to \mathbb{Z}$: if

1. $Q \Rightarrow P$,
2. $P \wedge \neg\pi \Rightarrow R$,
3. $P \Rightarrow \pi \vee \neg\pi$,
4. $P \wedge \pi \Rightarrow t > 0$, and
5. $P \wedge \pi \wedge t = t_0 \Rightarrow lf(S_0, P \wedge t < t_0)$,

then $Q \Rightarrow lf(DO, R)$. $P$ is the `invariant`, $\pi$ the loop
condition, $t$ the `decreases` measure.

### 7.13 Why3

Each module is translated to WhyML, Why3's input language; Why3 generates
the verification conditions and hands them to Z3, CVC4, Alt-Ergo or an
interactive prover.

```postulate
struct Counter { value : int32; step : int32; }

function increment(ref c : Counter) : void [
  requires: c.step > 0;
  ensures: c.value == old(c.value) + old(c.step);
] {
  c.value :+ c.step;
}
```

becomes, in essence:

```
module Counter
  use int.Int

  type counter = { mutable value : int; mutable step : int }

  let increment (c : counter) : unit
    requires { c.step > 0 }
    ensures  { c.value = (old c.value) + (old c.step) }
  =
    c.value <- c.value + c.step
end
```

When automatic solvers cannot discharge an obligation that is in fact
true, you can prove it interactively:

```bash
postulate verify counter.ptl --solver=z3
postulate verify counter.ptl --ide
```

(The command names are provisional.) Verification is modular (§6.5): a
module is proven against the contracts of what it imports, and again only
when something it depends on changes.

---

## 8. Semantic rules — summary

**Names.** One name space per namespace for types and functions; one per
function for parameters and locals; one per file for imported names. No
fully qualified names outside `use`.

**Types.** No implicit conversion except `*T` to `*const T`. `as` never
fails or loses information. Composite values are copied in full; owning
and resource values move. No partially constructed struct or array
literals. Zero-length arrays are errors. Generic bodies use only what
their constraints promise.

**Declarations and flow.** Declarations first in a function body; every
read definitely assigned; every non-`void` path returns or provably does
not return; unreachable code is an error; `break`/`continue` only in
loops.

**Contracts.** Required clauses as in §7.1; only `pure` calls; no
self-reference; `old` in `ensures`/invariants; `result` in `ensures` of
non-`void` functions; `last` in invariants and `decreases`.

**Purity.** No `extern` calls unless the `extern` is `pure`, no writes
through pointers, no `ref` parameters, no `terminal`/`endless`.

**Modules.** `namespace` first; directives and `main` only in `\Main`,
`main` exactly once; `extern` outside the std and `\Main` only with
permission; `asm` and intrinsics only in the std.

---

## 9. Complete grammar (EBNF)

```ebnf
/* --- Files --- */
program         ::= namespace_decl directive* use_decl* top_level_decl+
namespace_decl  ::= "namespace" fqn ";"
fqn             ::= "\" identifier ("\" identifier)*
directive       ::= ("@autoload" | "@shadow")
                    "(" pure_string_literal "," pure_string_literal
                    ("," ("verified" | "unverified"))? ")" ";"
                  | ("@std" | "@allow_extern" | "@allow_syscall")
                    "(" pure_string_literal ")" ";"
use_decl        ::= "use" fqn ("::" (use_spec | "{" use_spec ("," use_spec)* "}")
                              | "as" identifier)? ";"
use_spec        ::= identifier ("as" identifier)?

/* --- Declarations --- */
top_level_decl  ::= function_decl | struct_decl | enum_decl | extern_decl
                  | asm_decl | free_decl | operator_decl
                  | typeclass_decl
struct_decl     ::= "resource"? "struct" identifier type_params?
                    implements? "{" field_decl+ "}"
implements      ::= "implements" name ("," name)*
field_decl      ::= identifier ":" type ";"
enum_decl       ::= "enum" identifier ":" type implements?
                    "{" variant ("," variant)* "}"
variant         ::= identifier (":=" "-"? integer_literal)?
function_decl   ::= "pure"? "function" identifier type_params? "(" params? ")"
                    ":" return_type contract_block func_block
extern_decl     ::= "pure"? "extern" "function" identifier "(" params? ")"
                    ":" return_type contract_block ";"
asm_decl        ::= "asm" "(" pure_string_literal ")" "function" identifier
                    "(" params? ")" ":" return_type contract_block asm_body
asm_body        ::= "{" ("in" asm_in ("," asm_in)* ";")?
                    ("out" pure_string_literal "->" identifier ";")*
                    "clobber" ("none" | pure_string_literal
                               ("," pure_string_literal)*) ";"
                    (pure_string_literal ";")+ "}"
asm_in          ::= pure_string_literal ":=" expr
free_decl       ::= "free" "(" identifier ":" type ")" ":" return_type
                    contract_block func_block
operator_decl   ::= "pure" "operator" op_symbol "(" param "," param ")" ":" "bool"
                    (contract_block func_block | "=" "derived" ";")
op_symbol       ::= "==" | "!=" | "<" | ">" | "<=" | ">="
typeclass_decl  ::= "typeclass" identifier "<" identifier ">"
                    (":" name ("+" name)*)? "{" member_sig+ "}"
member_sig      ::= "pure"? ("function" identifier | "operator" op_symbol)
                    "(" params? ")" ":" return_type ";"
type_params     ::= "<" type_param ("," type_param)* ">"
type_param      ::= identifier (":" name ("+" name)*)?
params          ::= param ("," param)*
param           ::= ("ref" "const"? | "keep")? identifier ":" type
return_type     ::= type | "void"

/* --- Contracts --- */
contract_block  ::= "[" contract_clause+ "]"
loop_block      ::= "[" loop_clause+ "]"
contract_clause ::= ("requires" | "ensures" | "decreases"
                    | "terminal" | "endless") ":" expr ";"
loop_clause     ::= ("invariant" | "decreases") ":" expr ";"
                  | "endless" ";"

/* --- Statements --- */
func_block      ::= "{" decl* stmt* "}"
block           ::= "{" stmt* "}"
decl            ::= ("mut" | "const") identifier ":" type (":=" expr)? ";"
stmt            ::= assign_stmt | incdec_stmt | if_stmt | while_stmt | do_stmt
                  | for_stmt | foreach_stmt | return_stmt | break_stmt
                  | continue_stmt | expr_stmt
assign_stmt     ::= assign_pair ("," assign_pair)* ";"
assign_pair     ::= lvalue assign_op expr
assign_op       ::= ":=" | ":+" | ":-" | ":*" | ":/"
                  | ":&" | ":|" | ":^" | ":&&" | ":||" | ":^^"
incdec          ::= "++" lvalue | lvalue "++" | "--" lvalue | lvalue "--"
incdec_stmt     ::= incdec ";"
if_stmt         ::= "if" "(" expr ")" block
                    ("elseif" "(" expr ")" block)* ("else" block)?
while_stmt      ::= "while" "(" expr ")" loop_block block
do_stmt         ::= "do" loop_block block "while" "(" expr ")" ";"
for_stmt        ::= "for" "(" for_init? ";" expr ";" for_step? ")" loop_block block
for_init        ::= assign_pair ("," assign_pair)*
for_step        ::= assign_pair ("," assign_pair)* | incdec
foreach_stmt    ::= "foreach" "(" identifier "," "ref"? identifier "in" expr ")"
                    loop_block block
return_stmt     ::= "return" expr? ";"
break_stmt      ::= "break" ";"
continue_stmt   ::= "continue" ";"
expr_stmt       ::= expr ";"

/* --- Expressions --- */
expr            ::= logic_or
logic_or        ::= logic_xor ("||" logic_xor)*
logic_xor       ::= logic_and ("^^" logic_and)*
logic_and       ::= comparison ("&&" comparison)*
comparison      ::= bit_or (("==" | "!=" | "<" | ">" | "<=" | ">=") bit_or)?
bit_or          ::= bit_xor ("|" bit_xor)*
bit_xor         ::= bit_and ("^" bit_and)*
bit_and         ::= shift ("&" shift)*
shift           ::= additive (("<<" | ">>") additive)*
additive        ::= multiplicative (("+" | "-") multiplicative)*
multiplicative  ::= exponent (("*" | "/" | "%") exponent)*
exponent        ::= cast (("**" | "_/") exponent)?
cast            ::= unary ("as" type)*
unary           ::= ("!" | "-" | "&" | "*") unary | postfix
postfix         ::= primary postfix_op*
postfix_op      ::= "[" expr "]" | ("." | "->") identifier
                  | ("::" "<" type ("," type)* ">")? "(" args? ")"
primary         ::= struct_literal | array_literal | enum_variant | name
                  | literal | sizeof_expr | lengthof_expr | "(" expr ")"
name            ::= identifier ("::" identifier)?
enum_variant    ::= (identifier "::")? identifier "::" identifier
args            ::= arg ("," arg)*
arg             ::= ("ref" "const"? | "keep")? expr
struct_literal  ::= name "{" field_init ("," field_init)* "}"
field_init      ::= identifier ":=" expr
array_literal   ::= "{" expr ("," expr)* "}"
sizeof_expr     ::= "sizeof" "(" (type | expr) ")"
lengthof_expr   ::= "lengthof" "(" (type | expr) ")"
lvalue          ::= "*" lvalue
                  | (identifier | "(" lvalue ")")
                    ("[" expr "]" | ("." | "->") identifier)*

/* --- Types --- */
type            ::= "resource" name
                  | "own"? "*" "const"? base_type array_suffix
                  | "own"? "*" "const"? "void"
                  | "own"? "*" "const"? type
                  | base_type array_suffix
                  | function_type
                  | "(" type ")"
                  | base_type
array_suffix    ::= ("[" integer_literal "]")+
function_type   ::= "pure"? "(" params? ")" "->" return_type
base_type       ::= "int8" | "int16" | "int" | "int32" | "int64"
                  | "uint8" | "uint16" | "uint" | "uint32" | "uint64" | "uintptr"
                  | "bool" | "char" | "rune"
                  | "float32" | "float64" | "float"
                  | "ufloat32" | "ufloat64" | "ufloat"
                  | name ("<" type ("," type)* ">")?

/* --- Lexical --- */
identifier      ::= letter (letter | digit | "_")*
letter          ::= "a".."z" | "A".."Z"
digit           ::= "0".."9"
value_digit     ::= "0".."9" | "a".."f" | "A".."F"
literal         ::= integer_literal | float_literal | char_literal
                  | string_literal | "true" | "false" | "null"
integer_literal ::= digit+ | digit+ "n" value_digit+
float_literal   ::= digit+ "." digit+ exponent_part?
                  | digit+ "n" value_digit+ "." value_digit+ exponent_part?
exponent_part   ::= ("e" | "E" | "p" | "P") ("+" | "-")? digit+
char_literal    ::= "'" (char_body | escape_seq) "'"
string_literal  ::= '"' (char_body | escape_seq)* '"'
pure_string_literal ::= '"' raw_char* '"'
raw_char        ::= any byte except '"' and a newline
escape_seq      ::= "\" ("n" | "t" | "r" | "0" | "\" | "'" | '"')
line_comment    ::= "//" any_char_except_newline*
block_comment   ::= "/*" (block_comment | any_char)* "*/"
```

**Reading notes.**

- Alternatives are tried in the order written; the first match wins.
  This is why `*Node[3]` is an array of pointers.
- The assignment target must be an `lvalue`.
- `p` / `P` is the exponent marker only for base 16, `e` / `E` for every
  other base.
- `>>` closing two generic argument lists is read as two `>`.

---

## 10. Standard library

The library is specified separately and is largely not written yet. This
section records what the language design expects of it.

### 10.1 Strings and console I/O

A `string` type (heap pointer and length) and UTF-8 encoding of runes.
None of this is built into the language.

The standard streams belong to the runtime; a program **borrows** them:

```postulate
mut out : *const resource File;
out := stdout();
write(ref const *out, "hello\n");
```

A borrowed stream cannot be released (`free(*out)` is an error). The
standard streams are **unbuffered** — every write is a system call — so
that nothing needs flushing at exit. The library also offers `print`,
`eprint` and buffered writers, in particular for `stdout`; a buffered
writer is the program's own resource and must be released.

### 10.2 Memory and resources

Allocation functions returning `own *T` and the matching `free` (§2.7),
typed storage for function values (§2.15), resource types such as files
(§2.9), the conversion functions (§3.10), `exit`, `exit_thread` and
`panic`.

### 10.3 Threads and synchronization

Thread creation and joining, mutexes, condition variables and ready-made
concurrent types such as counters and channels. User code shares data
between threads through these.

A lock is naturally a resource, so that forgetting to unlock is a compile
error. A sketch (the interface is not designed yet):

```postulate
use \Std\Sync;

struct Queue {
  items : int32[64];
  head  : uint32;
  count : uint32;
}

function push(ref m : Sync::Mutex, ref q : Queue, x : int32) : bool [
  requires: true;
  ensures: true;
] {
  mut ok : bool := false;
  mut at : uint32;
  mut guard : resource Sync::Guard;

  guard := Sync::lock(ref m);
  if (q.count < 64) {
    at := (q.head + q.count) % 64;
    q.items[at] := x;
    q.count++;
    ok := true;
  }
  free(guard);                  // unlock
  return ok;
}
```

The language has **no data-race protection**: nothing checks that `m`
really guards `q`, and verification assumes a single thread (§11).

### 10.4 Atomic operations (inside the standard library only)

`\Std\Atomic` **can be used only inside the standard library**. User
code, `\Main` included, cannot import it, so lock-free data structures
are provided by the library rather than written by programs.

- Operations: `load`, `store`, `swap`, `add`, `sub`, `and`, `or`, `xor`
  and `cas`. `cas` returns the **old value**.
- The memory order is an explicit, compile-time constant of
  `Atomic::Order` (`relaxed`, `acquire`, `release`, `acq_rel`,
  `seq_cst`). `cas` takes a success and a failure order.
- Types are integers and plain pointers. The verifier assumes nothing
  about a loaded value.

| Operation | Allowed orders |
|---|---|
| `load` | `relaxed`, `acquire`, `seq_cst` |
| `store` | `relaxed`, `release`, `seq_cst` |
| read-modify-write | all five |
| `cas` success | all five |
| `cas` failure | `relaxed`, `acquire`, `seq_cst`, not stronger than success |

A wrong pairing is a compile error.

**Ordinary memory accesses assume a single thread.** If another thread
can change a variable, plain reads and writes are not enough: the
optimizer may, for instance, read it once and spin forever.

---

## 11. Open points and exclusions

### 11.1 Open design topics

**Queued for design:**

- error handling (something like `try`/`catch`);
- quantifiers in contracts — they must be able to state that stored
  pointers are valid and that every element of an array is `null`, and
  they enable laws for operators and type classes;
- variadic functions (aimed at a type-checked `printf`);
- a mutex that **contains** the data it protects (`Mutex<Queue>`), to be
  revisited when the standard library is designed.

**Details still open:**

- declaration syntax of conditional class membership and of a type class
  requiring another;
- the member of `Display`, to be designed with formatted output;
- whether the member signatures of a type class can carry contracts;
- the exact interface of the standard library: allocation and `free` for
  `own *T`, threads and locks.

### 11.2 Excluded or deferred

- anonymous functions and closures (excluded);
- `switch` / `match`;
- arithmetic operator overloading (excluded) and overloading `[]`;
- conversions involving function types;
- default bodies, associated types and higher-kinded type classes;
- **possible enhancement:** `implement` blocks, to add a primitive or a
  foreign type to your own type class without a wrapper;
- layout-preserving `ordered` structs and packed structs;
- inline assembly for user code;
- a zero-filled-memory debug build;
- struct field reflection;
- macros and conditional compilation;
- dynamically sized arrays and a general iteration protocol;
- verifying by signature that the standard library in use is the
  officially released one;
- guarantees about proof coverage of a whole project (a `verified`
  module is trusted without being proven);
- data-race protection.

---

## 12. Worked examples

### Greatest common divisor

`gcd_spec` states mathematically what the answer is; `lnko` computes it
by repeated subtraction, and its contract ties the two together.

```postulate
namespace \Main;

pure function gcd_spec(a : uint32, b : uint32) : uint32 [
  requires: true;
  ensures: true;
  decreases: b;
] {
  if (b == 0) {
    return a;
  }
  return gcd_spec(b, a % b);
}

function lnko(x : uint32, y : uint32) : uint32 [
  requires: x > 0 && y > 0;
  ensures: result == gcd_spec(old(x), old(y));
] {
  mut c : uint32 := x;
  mut d : uint32 := y;

  // c and d always have the same gcd as x and y
  while (c != d) [
    invariant: c > 0 && d > 0;
    invariant: gcd_spec(c, d) == gcd_spec(x, y);
    decreases: c + d;
  ] {
    if (c > d) {
      c :- d;
    } else {
      d :- c;
    }
  }
  return d;
}

function main() : uint32 [
  requires: true;
  ensures: result == gcd_spec(10, 4);
] {
  return lnko(10, 4);        // exit code 2
}
```

### Smaller examples

The `namespace` line and the `use` of the conversion functions are
omitted.

```postulate
// char, pointer arithmetic, conversion
function string_length(s : *char, max_len : uint64) : uint64 [
  requires: s != null;
  ensures: result <= max_len;
] {
  mut p : *char := s;
  mut end : *char;
  mut diff : int64;

  end := s + max_len;          // the explicit bound that makes it terminate
  while (p < end && *p != '\0') [   // bound tested before reading
    invariant: p >= s && p <= end;
    decreases: end - p;
  ] {
    p++;
  }
  diff := p - s;
  return narrow::<uint64>(diff);     // provably not negative
}

// ufloat and exponentiation
function circle_area(radius : ufloat64) : ufloat64 [
  requires: true;
  ensures: true;
] {
  const pi : ufloat64 := 3.14159265358979;
  return pi * radius ** 2.0;
}

// for, continue, break
function count_positive(arr : int32[10]) : int32 [
  requires: true;
  ensures: result >= 0 && result <= 5;
] {
  mut count : int32 := 0;
  mut i : int32;

  for (i := 0; i < 10; i++) [
    invariant: i >= 0 && i <= 10;
    invariant: count >= 0 && count <= 5;
    decreases: 10 - i;
  ] {
    if (arr[i] <= 0) {
      continue;
    }
    if (count == 5) {
      break;
    }
    count++;
  }
  return count;
}

// foreach
function sum_array(ref const arr : int32[10]) : int32 [
  requires: true;
  ensures: true;
] {
  mut total : int32 := 0;
  mut i : uintptr;
  mut x : int32;

  foreach (i, x in arr) [ invariant: i <= lengthof(arr); ] {
    total :+ x;
  }
  return total;
}

// ref parameters
function swap(ref a : int32, ref b : int32) : void [
  requires: true;
  ensures: a == old(b) && b == old(a);
] {
  a := b, b := a;
}
```
