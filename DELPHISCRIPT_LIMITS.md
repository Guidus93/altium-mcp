# DelphiScript limits that matter when writing for this server

Altium runs two kinds of script here, and the limits differ:

- **Sandbox scripts** (`run_altium_script`): your text is wrapped by the server, run, and snapshotted.
- **Production units** (`server/AltiumScript/*.pas`): compiled as one project; reloaded only after Altium is closed and reopened.

Status tags: **[code]** = enforced or stated in this repo's code (`main.py` docstring, linter); **[reported]** = reported from earlier work, not retested for this document. Treat a **[reported]** line as a lead to confirm before relying on it.

## Declarations

- Variables go in the leading `var` block, not inside loops or after statements. The block is global. **[code]**
- Sandbox names (`S1..S9`, `I1..I9`, `B1..B3`, `F1..F4`, `Obj1..Obj9`, `List1..List3`, `IntMan`, `DbDoc`, `MM`, ...) cannot be declared again; this is refused before Altium is called. **[code]**
- Reserved words and directives are refused as names: `Label, Object, Unit, File, Type, Out, Property, Index, Read, Write, Default, ...`. `skip_lint=True` skips this check. **[code]**
- Do not assign to a `for` loop variable inside its loop (compile error). **[code]**
- Functions and procedures go after the `var` block and before the statements. **[code]**
- `List1..List3` are created by the sandbox: `.Clear` them, never `Free`. **[code]**

## Operators and statements

- `and` / `or` bind tighter than `=`: write `(A = 1) and (B = 2)` and `not (A = B)`. `not A = B` silently gives the wrong answer. The linter refuses these. **[code]**
- `Exit` in the statements ends the script; the result is still returned. **[code]**
- `Continue`: **[reported]** not available in the production units' dialect; use an `if` around the loop body. Not retested here.
- `ReplaceAll` as a string-replace flag: **[code]** the sandbox provides `REPLACEALL`; the production units are **not** the sandbox, so helpers and constants differ. **[reported]** that StringReplace-with-flags failed in a production unit; confirm before use.

## Strings

- A single quote inside a string is written twice: `'it''s'`. **[reported]**, standard Pascal.
- Non-ASCII in the **sandbox** works inside quoted strings (the tool passes it through a UTF-8 file as `SbxText(n)`); it cannot be a `const`, and `Chr()` keeps 8 bits. A non-ASCII character outside a string is refused. **[code]**
- Non-ASCII in a **production unit** (`.pas` on disk): **[reported]** it comes out as `?` in exported files, because Altium reads the file in the Windows code page. The exports in this repo avoid the problem by reading names from Altium at run time (the Chinese text in `export_project_data` came through intact).
- `FloatToStr`, `FormatFloat`, `StrToFloat` follow the Windows decimal separator (may be a comma). Use `FmtNum`, `FmtMM`, `ParseNum`, `ParseMM`. **[code]**

## Results

- Return findings in `ResultText`. It may already hold text: use a separate flag to know whether the script set it. **[code, and seen in use]**
- Call `SandboxLog('...')` before each risky statement; the last logged line identifies what failed. **[code]**
- Errors in the script come back as "script error" with Altium's message and the last step. **[code]**

## Things that crash or damage Altium (refused before the call)

- `GetState_DescriptionString`, and reading `.Corner` or `.BoundingRectangle` through an `IDispatch` variable. **[code]**
- `PreProcess` without `PostProcess`: the undo history is broken until Altium restarts. **[code]**
- A dialog raised by the script is closed after a few seconds and can discard unsaved edits ("save changes?"). Save first or set `Modified := False`. **[code]**
- Open `while` / `repeat` loops are guarded near the timeout; `for` loops are not. A loop that never ends freezes Altium. **[code]**

## Wrong paths

- A wrong document path can open a blank free document instead of failing. **[reported]** Use `list_open_documents` afterwards; the `reload_document` tool opens by exact path. A fail-loud guard is not built yet.

## Memory

- Every property read in Altium's script engine keeps memory until Altium is restarted: about 30 MB for a full read of ~1,100 parts. Prefer the one-pass exports (`export_project_data`, `export_pcb_data`) and the offline readers, and watch `get_server_status.altium_memory`. **[measured, this repo]**
