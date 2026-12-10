# 🧪 Designer Lab

The Designer Lab is a hidden page, `/designer-lab`, that exists only in **debug builds**. A designer opens it in one
browser tab and changes the app's colours; the app, open in other tabs of the same address, repaints at once, charts
included. The designer can also **point at an element** in an app tab: the Lab shows what sets each of its colours in
the code, and can change one of them for that component alone.

At the end of a round the Lab **exports** the changes,
with the file and line of every occurrence, so that an agent can apply them to the code.

- **Designers** edit colours while looking at the real app: no code, no install.
- **Developers** start the server for them and receive the export.
- **Agents** verify the export and apply it with the skill `designer-lab-apply`.

!!! info "Developer tooling, not a feature"

    The Lab never reaches a release build, calls no backend API and stores nothing on the server. It has no entry in
    the user changelog, and its texts stay outside the app's translation catalogue.

---

## 🏗️ How It Fits Together

The **catalogue**, built from the sources at build time, gives completeness and provenance: every colour of every
file, with file and line, even in components the page has not loaded. The **runtime engines** give the live preview,
acting on what the browser has really loaded. The export joins the two: what changes, and where.

The **element picker** starts from the other end: from an element on screen, it proves which declaration sets each of
its colours, and the Lab finds that declaration in the catalogue.

```mermaid
---
config:
  layout: elk
---
flowchart LR
    subgraph BUILD["🛠️ Build time: debug builds and vite dev"]
        SRC["frontend/src<br/>+ app.html, offline.html, manifest.json"] --> SCAN["scan-colors.mjs"]
        SCAN --> CAT["virtual:lf-color-catalog<br/>lf-color-catalog/1, built on first import"]
        SCAN --> IDX["virtual:lf-testid-index<br/>the test ids only"]
    end
    subgraph LAB["🧪 Lab tab: /designer-lab"]
        UI["DesignerLab.svelte<br/>editor, element, contrast, export"]
    end
    subgraph TABS["🖥️ Every tab of the same origin"]
        CLIENT["client.ts<br/>started by the root layout"]
        ENGINE["engine/ — lazy chunk<br/>L1 variables · L2 stylesheets · L3 charts<br/>categories · specialisations · colour vision"]
        PICKER["picker/ — lazy chunk<br/>veil · describe · anchor"]
    end
    CAT -->|"Lab page only"| UI
    IDX -->|"picker only"| PICKER
    UI -->|"writeState()"| STORE[("localStorage<br/>lf-designer-lab/v1")]
    STORE -->|"storage event"| CLIENT
    UI -.->|"applyNow() in its own tab"| CLIENT
    CLIENT -->|"first state with an effect"| ENGINE
    UI -->|"start · cancel"| PICK[("localStorage<br/>lf-designer-lab/pick")]
    PICK -->|"storage event"| CLIENT
    CLIENT -->|"pending start or Alt+Shift+D"| PICKER
    PICKER -->|"result · cancel"| PICK
    PICK -->|"storage event"| UI
    UI -->|"Export"| EXPORT["designer-lab-changes.json + .md"]
    EXPORT --> VERIFY["verify-export.mjs"] --> AGENT["🤖 Agent: skill designer-lab-apply"]
```

---

## 📚 Pages

| Page | What it covers |
|:--|:--|
| [Availability](availability.md) | The build switch, the idle client in tests and gallery, the release guard, starting the Lab for a designer, rebuilds |
| [Live Preview Engines](engines.md) | The client, the shared state, the engines L1 (variables), L2 (stylesheets), L3 (charts), specialisations, colour vision, the debug hook |
| [Chart Categories](chart-categories.md) | The fixed colours of asset types and sectors: the contract with `chartCategories.ts`, the `category` engine, the redraw signal |
| [Change Layers and Limits](layers-and-limits.md) | The six change layers, and every known limit of the preview, the categories and the picker |
| [The Colour Catalogue](catalogue.md) | The scanner, schema `lf-color-catalog/1`, colour roles, parity with the Python inventory, the Vite plugin, the test-id index |
| [The Lab Page](lab-page.md) | Header, tabs, the colour editor, the contrast table |
| [The Element Picker](element-picker.md) | The two-tab flow, picking mode, how the picker proves what sets a colour |
| [The Element Tab](element-tab.md) | The specialisation selector, source kinds, where to bind a specialisation |
| [Export for Agents](export.md) | The downloads, schema `lf-designer-lab/1`, the anchor, import, `verify-export.mjs`, the skill |
| [Developer Notes](developer-notes.md) | File map, the Lab's own colours, language, tests and gates |

!!! note "Related pages"

    [Styling & Design System](../styling.md) for the variables and the dark mode the Lab edits, and
    [Charts & Animations](../components/charts/index.md) for how the charts build their ECharts options.
