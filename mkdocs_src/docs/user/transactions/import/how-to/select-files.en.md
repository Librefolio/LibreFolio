# 🗂️ Step 2: Select Files

Each broker's panel lists its stored reports, with the files you have just uploaded already ticked.
Tick the files to read and click **Parse (N)**.

The importer of each file is detected for you: change it in the **Plugin** column if it is wrong,
and for a CSV you built yourself choose **[Generic CSV](../generic-csv.md)**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step2" alt="Wizard Step 2: Parser Configuration" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Report sets** are one card, ticked as a whole. **Read as**, in its header, changes how the set is
read, and each file's **⋮** menu can take it out of the set (**Read alone with ‹plugin›**,
**Remove from the set**) — [details](../danske-bank/index.md#how-the-set-is-read).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-read-as" alt="Report set card in Select Files with the Read as list open: Danske Bank (detected) and Read the files one by one" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-file-menu" alt="A cash file's ⋮ menu in a report set: Preview, Remove from the set and Delete" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Parse is disabled?** A ticked file has no plugin, or a ticked set is incomplete or only partly
ticked (a dash in its checkbox): choose the plugin, use **Upload the missing file**, or tick or
untick the whole set.

<nav class="lf-step-nav" markdown>
[← Step 1: Upload](upload.md){ .lf-step-nav__prev }
[Step 3: Parse →](parse.md){ .lf-step-nav__next }
</nav>
