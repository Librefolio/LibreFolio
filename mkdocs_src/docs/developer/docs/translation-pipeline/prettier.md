# ✨ Prettier Compatibility {: #prettier-compatibility }

An admonition (`!!!`) or a collapsible block (`???`) needs an **empty line** between its first line and its 4-space
indented body. Without it, Prettier breaks the box.

---

## ❌ The problem {: #the-problem }

Prettier uses the **remark** parser (CommonMark). In CommonMark, `!!! info "title"` is an unknown construct:
admonitions do not exist. Prettier treats the indented body as continuation text and **strips the indentation**, which
moves the body out of the box:

```markdown
<!-- BEFORE Prettier -->
!!! note "Title"
    Content inside the box.     ← 4 spaces (INSIDE the box)

<!-- AFTER Prettier — BROKEN -->
!!! note "Title"
Content inside the box.         ← 0 spaces (OUTSIDE the box)
```

`tabWidth: 4` does not fix this: it controls the conversion of tabs to spaces, not the indentation of a paragraph.

---

## ✅ The solution {: #the-solution }

With an empty line after the directive, Prettier leaves the block untouched, and MkDocs renders it the same way:

```markdown
<!-- ✅ CORRECT — survives Prettier unchanged -->
!!! note "Title"

    Content inside the box.
    Second line.

<!-- ❌ WRONG — Prettier will strip indentation -->
!!! note "Title"
    Content inside the box.
    Second line.
```

The rule holds for `!!!` (admonitions) and `???` (collapsible details).

---

## 🛡️ Automated checks {: #automated-checks }

| Check | Where | Severity | Description |
|-------|-------|----------|-------------|
| **Pre-build warning** | `dev.py` → `_check_admonition_empty_lines()` | ⚠️ Warning | Runs before every `./dev.py mkdocs build`. Scans every `.md` file under `mkdocs_src/docs/` (fenced code skipped) and warns about any admonition without the empty line |
| **Translation validation** | `validate_translations.py` → `admonition-empty-line` | ⚠️ WARN | Checks the translated files during `./dev.py mkdocs translate-validate` |
| **Structural diff (critic)** | `translate_docs.py` → `_structural_diff()` → `ADMONITION_EMPTY_LINE` | Info to the LLM | Goes into the Critique context, so the critic can flag the issue and Refine can fix it |

The pipeline's clean-up also pads a `!!!` body indented by one space back to four
([Post-processing](aphra-customisations.md#6-post-processing-cleanup)).

---

## 🔗 Related

- 🔎 **[Validation checks](validation.md)** — every check of `translate-validate`.
