# 🧩 Plugin Diagnostics

A plugin that fails to load at startup is not registered, and simply missing from the rest of the app. The
**Plugin diagnostics** collapsible of the [About](index.md) tab tells you why.

<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="about-plugin-diagnostics" alt="Plugin diagnostics collapsible in the About tab">
</div>

It reports the health of each plugin registry: **Asset** (price providers), **Enrichers**, **FX** (rate providers),
**BRIM** (broker importers), **Signals** (indicators) and **Risk** (risk analytics), then the **Tools**. Each registry
is marked **All loaded** (green), or lists the **plugins that failed to import** (red), with the file name and the
error.

---

## 🧰 Tools and Tool diagnostics {: #tool-diagnostics }

Below the registries, the **Tools** panel lists the catalogue of [Tools](../../tools/index.md). It is read-only: it
runs no calculation, probe or repair. It loads when you open **Plugin diagnostics**; **Reload** reads it again.

For each tool: its name and description, a **Documentation** link, its code and `Version: <contract_version>`, and
whether the frontend you are running includes a compatible interface. The `Backend/API · UI` version pair is not
here: it shows on the cards of the Tools page and in the header of an open tool.

Open **Tool diagnostics** to load a snapshot of the server process that answered:

- the **Snapshot scope** and the **API process identifier**;
- the **Execution pool snapshot**: whether the pool is available, the active, queued, pending,
  completed, and failed jobs, and the degraded lanes;
- the **Tools loaded in this API process**, each with its name, code, and contract version, and, in a collapsible **Operations**, each operation: whether it is deterministic, its engine time limit and its memory limit, in the units of the platform limits; and
  any **Discovery failures**;
- the **Effective platform limits**, in a collapsible of their own.

The snapshot describes one server process, not the whole instance, and does not update by itself:
reload it to read it again.

<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="about-tool-diagnostics" alt="Tools panel in Plugin diagnostics, with the PAC allocator and Tool diagnostics open">
</div>

---

## 🔗 Related

- ℹ️ **[About](index.md)** — Version, license and system information
- 🧰 **[Tools](../../tools/index.md)** — The tools themselves
