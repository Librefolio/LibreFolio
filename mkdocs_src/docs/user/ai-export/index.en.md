# 🧠 AI Export

AI Export copies your LibreFolio data as ready-to-paste text, with a focused question if you want
one, so you can ask the AI assistant of your choice about your portfolio, a broker, an asset or a
currency pair. LibreFolio itself never contacts an AI service.

---

## 🎯 What It Is For

- **Review with real figures**: a broker, a position, a currency pair and your exposure to it.
- **Plan**: recurring investments, a rebalancing, or how expiring tax losses might offset gains.
- **Manage risk**: whether protecting your portfolio makes sense now, and which course of risk
  management fits the market of the moment.
- **Explain**: what drove your performance, with dated sources.
- **Keep a snapshot**: just the facts, ready for your own question.

What you copy is factual context, not investment advice.

---

## 🚀 Open It

Select **AI Export** (:material-brain:) in the toolbar of one of these pages:

| Page | What the export covers | Guide |
| :--- | :--- | :--- |
| **Dashboard** | Your portfolio, as the Dashboard shows it | [Portfolio](portfolio.md) |
| A **Broker** detail page | That broker only | [Broker](broker.md) |
| An **Asset** detail page | That asset and, if you hold it, your position | [Asset](asset.md) |
| An **FX** detail page | That currency pair and your direct exposure to it | [FX](fx.md) |

The export is dated on the **last day of the page's date range**: move that date to export an
earlier moment.

---

## 🧭 Choose What to Export

The panel opens on a ready-to-use choice: change only what you need.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="ai-export" data-name="dialog-dataset" alt="AI Export panel"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📤 Step 1: Choose the export type

Under **Export type**:

- **Export Data** copies only the facts, to keep as a snapshot or to ask your own question.
  Paste them alone and the AI only confirms it has received them, in your interface language,
  perhaps listing the main topics; ask a question in the same message and it answers that
  question.
- **Request Analysis** adds a focused task, rules for the AI, and how to shape the answer.

### 🗂️ Step 2: Pick a dataset or an analysis

Open **Dataset or analysis**: each entry has a one-line description. Every page offers a general
data export, a detailed market history, and two to six analyses, listed in the guides above.

### 🔍 Step 3: Set the detail level

Choose **Compact**, **Standard** (the default) or **Full**. All three cover the same assets and the
same period; they differ in how many points the history tables keep and in which indicators they
carry:

- **Compact** groups prices in steps of up to 30 days (up to 84 days for the slowest indicators)
  and carries only the main technical indicators;
- **Standard** groups prices in steps of up to 14 days (28 for the slowest indicators) and carries
  every indicator;
- **Full** groups prices in steps of up to 7 days (14 for the slowest indicators) and carries every
  indicator. It can be very long.

### 📅 Step 4: Set the AI period

Choose **3M** (the default), **6M**, **1Y** or **Custom** (days, weeks, months or years), ending
on the export date. If LibreFolio holds less history, the export flags it as partial: it never
invents prices or uses future ones.

### ❓ Step 5: Ask your question (analyses only)

With **Request Analysis**, the **Your question** field is optional. Ask your own question ("why did
my portfolio fall in March?"), or add context the AI should know: a monthly budget, a target
allocation, what worries you. The prompt tells the AI that your question directs and narrows its
task, and that it cannot change the rules the prompt sets. Leave it empty and the analysis answers
its own default questions.

The field is not shown with **Export Data**: there, type your question in the chat when you paste.

### 📋 Step 6: Copy

Select **Copy AI Export**. While **Preparing export…**, a progress bar follows three steps:
*Computing the data on the server…*, *Writing the text…* and *Copying to the clipboard…*. A
message then confirms the copy with its estimated size.

The server prepares one export at a time: when several are asked together, yours waits for its turn. After
about 15 seconds the panel says that it is taking longer than usual; the page waits up to 90 seconds.
Closing the panel gives your place up.

??? warning "📏 Large prompt — when the text is long"

    The panel first shows the **Final prompt size** with a warning. Choose **Use Compact** for a
    shorter text (not shown on Compact), or **Copy Anyway**: the same settings then copy without
    asking for a while.

??? note "📋 Copy the ready text — when the browser did not copy"

    If the LibreFolio window was not active when the text was ready, the browser refuses to copy
    it and a message says so. Select **Copy the ready text** in the panel: it copies the text
    already prepared, without preparing it again.

LibreFolio remembers your last choices on each page for a few minutes; logging out resets them.

### ⚠️ The acceptance notice {: #acceptance-notice }

Some analyses ask the AI for financial suggestions: today, **Market Regime and Risk Management** on
the Dashboard. Before LibreFolio prepares one of them, a **Warning** asks you to accept. It says
that the prompt will ask the AI of your choice for financial suggestions and will give it your
portfolio's data, that LibreFolio is not a financial adviser and cannot check what the AI suggests,
and that you use the prompt at your own discretion.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="ai-export" data-name="acceptance-notice" alt="AI Export acceptance notice"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **I accept, copy the AI Export** prepares the export and copies it.
- **Cancel** (or Escape) prepares nothing and leaves the panel open.
- Your acceptance is not remembered: the notice comes back at every press of **Copy AI Export**.
  What follows the same press while the panel stays open (**Use Compact**, **Copy Anyway**,
  **Copy the ready text**) does not ask again.

---

## 🤖 Paste It Into Your AI Assistant

You copy plain text: a short header (what was exported, the date, period, currency and detail
level) and your data in compact tables. **Request Analysis** adds the task and how to answer around
them. The instructions for the AI are in English, except the LibreFolio paths and labels it may
point you to, written in your interface language; the answer comes in your language. Every export
carries LibreFolio's [legal notice](../settings/about/index.md#legal-notice) near the end, also in
English and without its links. Only a short closing follows it: with **Export Data**, how to reply;
with **Request Analysis**, the line that asks the AI to answer in your LibreFolio interface
language and, in the analyses with short answers, your question just before it.

1. Open a new chat in an AI assistant you trust with financial data.
2. Paste the text and send it. With **Request Analysis**, the task is already in it; with
   **Export Data**, add your question to the same message, or send the data alone and ask once
   the AI confirms it has it.
3. Answer the AI's questions: it is told to ask only for what changes the result (a budget, a
   goal, your tax situation) and never to guess it.

### 💬 Short answers, then follow-up questions {: #short-answers }

Most analyses ask for a short answer: the six Dashboard analyses and, on a broker,
**Broker Performance & Market Drivers** and **Capital-Loss Offset Strategies**. The prompt asks the
AI to:

- answer in the first two to four sentences, then explain why in connected prose, around what
  drives the answer rather than table by table;
- keep the reply to about 700 words at most (about a page), with at most one table, only to
  compare options;
- when the task asks for a decision, state its conclusion and name the two most reasonable
  alternatives in one line each;
- ask you up to three questions, only those whose answer would change the conclusion
  (**Recurring Investment Plan** and **Capital-Loss Offset Strategies** may ask up to five);
- end with three to five follow-up questions you can ask next, one line each, picked from what it
  left out; after a conclusion on a decision, one line says that it is an AI, not a financial
  adviser, and that the decision is yours.

To go deeper, ask one of those follow-up questions in the same chat. **Broker Review** and the
Asset and FX analyses keep a longer answer in fixed sections.

### 📌 Good to know

- The AI is told that you have already seen the figures in LibreFolio: it should not repeat them,
  and quote one only as the evidence behind a conclusion.
- With **Export Data** and the analyses that answer in fixed sections, when your data is not
  enough, the AI is asked to also search the web for the latest news and to say which conclusions
  rely on it. The analyses with short answers ask for the web searches their task needs: dated
  news, a market's volatility level, your country's tax rules.
- The **Performance & Market Drivers**, **Protection Strategies** and **Market Regime and Risk
  Management** analyses need an assistant that can search the web; without it, the answer is asked
  to say so instead of inventing sources.
- Different AI assistants may reach different conclusions from the same export. The figures are
  LibreFolio's and stay the same; the reasoning and the sources it finds are the assistant's.
- Assets, brokers, currency pairs and lots appear as short codes (A1, B1, F1, L1) explained in
  the text; the AI is asked to answer with the real names.
- An analysis may suggest one more export under **Additional LibreFolio Data**, with where to
  find it. If the AI asks for it, copy that export too and paste it into the same chat.
- Some Dashboard analyses carry a **Calculate it in LibreFolio** section: where to find the LibreFolio
  tool that turns the plan into orders, or the analysis to run next. See the
  [Portfolio guide](portfolio.md#calculate-it-in-librefolio).

---

## 🔒 Privacy {: #privacy }

- LibreFolio sends the export nowhere: it only writes it to your clipboard.
- The text holds your **real figures** and the names of your brokers and assets, even while
  privacy mode is on.
- Each page exports only its own scope:
    - **Dashboard**: the brokers you own with a share above 0%, each at your share, narrowed by
      the broker filter;
    - **Broker**: that broker only, counted whole, as the broker page shows it;
    - **Asset** and **FX**: the brokers you own with a share above 0%, each at your share; brokers
      only shared with you are left out.
- **With a broker filter** on the Dashboard, the export carries the data of the selected brokers
  only. The prompt still opens by naming every broker you own, those included and those left out,
  and tells the AI that its totals refer to the included ones only: the filter narrows the data,
  it does not hide a name.
- An assistant that can search the web may search for the names of your instruments and your
  brokers, and for the region it infers from your currency. In the analyses with short answers,
  the prompt asks it not to put your quantities, amounts, cash or results, or any account or
  personal detail, your question's included, in those searches.
- Review the text before pasting it anywhere; a reminder appears after every copy.

---

## 🛠️ When Something Goes Wrong

- **AI Export is greyed out**: the page is still loading or, on the Dashboard, you own no broker
  with a share above 0%.
- *This selection is not applicable to the current data.*: pick another analysis.
  **Position Review** needs a position in the asset; **FX Exposure Impact** needs cash or a
  position linked to the pair.
- *This export would read too many days of prices. Choose a shorter period.*: shorten the AI
  period (Step 4).
- *You own no broker: this selection reads your positions and cash, and those in brokers shared
  with you are not included.*: on an Asset or FX page, pick an export that reads market data only,
  such as the market history.
- *The export took too long: other exports may be running. Try again in a minute.*: the answer did not
  arrive in time. If it happens on every export, a proxy in front of LibreFolio may close the connection
  too soon: see [Your Proxy, Step by Step](../../admin/connection_proxy/per_proxy.md).
- A message ending in *Refresh and try again.*: reload the page.
- *Clipboard access is unavailable. Check browser permissions.*: allow clipboard access for
  LibreFolio in your browser.
- *The text is ready, but the browser did not copy it…*: select **Copy the ready text**.

---

## 🔗 Related

- 🛠️ **[How AI Export works](../../developer/architecture/patterns/ai_export_snapshot.md)** — for developers
