import{S as R}from"./hMC4CioW.js";import{_ as w}from"./DNFK6zmd.js";const _=`# Changelog

All notable changes to LibreFolio will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

**LibreFolio 1.5** so far cleans up and splits much of the codebase, and brings the Crédit Agricole securities history, sales and tax estimates in the Portfolio rebalancer, coupon calendars in bond profiles and on the Dashboard, risk figures against a benchmark, compact numbers in tables, and a lighter contract with response fields no screen reads removed. Importers now leave out a row they cannot read safely and tell you, with a link to report it.

### ✨ Added

#### 📥 Broker imports

- **Generic CSV**: fees and taxes can be imported already linked to their operation, from \`fee\` and \`tax\` columns or from rows tied by \`ref\` and \`parent_ref\`. If your file already has a column named \`fee\` or \`tax\`, it is now read: check that \`amount\` does not include it.
- **Generic CSV**: a currency exchange in two rows, tags, cost basis and the asset by ISIN, symbol or name are now imported.
- Trade Republic: crypto staking rewards in the Transaction export are imported as rewards, valued at the price in the file.
- **Crédit Agricole**: the securities history before your account export is now imported (purchases, coupons, redemptions), with matching deposits and withdrawals so the cash never goes below zero; a securities export alone is accepted too. The starting balance is computed also over days no account export covers. A later import does not offer again the rows already imported with the account, and the legs of a row without account are selected together with it.
- Import wizard: when every row is dated before the broker's opening, or before the start of its history, the reason is shown beside the Import button.
- **The files list says why an import failed**: click the «Failed» badge of a broker report to read the reason, in your language. A report that failed before the update shows the plugin's message in English.

#### 🪙 Rewards in kind (staking, airdrops)

- The fee or tax of a reward is linked to it when importing: Trade Republic (tax «Staking Reward for…» to that day's reward), Coinbase (fee to the reward of its row) and Generic CSV (fee/tax columns or \`parent_ref\` to a reward), and in any import where the fee is on the reward's own row.

#### 📊 Dashboard and Allocation

- **Coupon calendar** on the «Overview» tab of the Dashboard and of a broker's page: your bonds' coupons «By month» (collected, not recorded, expected and still to be fixed, each a piece of its own, with the month's total above it where there is room) or «By bond» (each coupon a capsule with its sign, on the track that shows while the bond is yours, a flag at maturity; in a row whose coupons are too close together the capsules narrow and lose the sign, a zoom brings it back), with «Collected in the period», «Expected in the next 12 months, gross» and a bar of the two, the next coupon with its gross amount, and a table of the payment days: first which coupon it is and how it went, then your nominal, the expected gross and what was collected, with the rows of the chosen period on a tinted background. Bonds without a calendar are listed with a link to their profile. A click on a row opens the bond's profile. On a phone the table keeps its columns and scrolls sideways, and the monthly chart opens on the months that stay readable, from last month. A bond's loyalty bonus counts only the nominal you have held without a break since its issue, and the row says which nominal when it is not all of yours; without the interest start date, the coupons stay counted and the card says that the bonus is not, and that the date is missing.
- **Your transactions on the Growth chart**: small marks on the line show the days you bought, sold or received a dividend, interest or a reward, on the Dashboard and on a broker's page. Rest the mouse on a mark, or tap it, to read the list. The legend hides one type (deposits and withdrawals start hidden), and the new button beside «Abs» hides them all.

#### 📦 Assets: list, search and editing

- The asset table shows the change over the chosen date range, in absolute terms and as a percentage, like the exchange-rate table; the absolute change is written like the price, with its currency.

#### 🧬 Asset profile and enrichers

- **Coupons in a bond's profile**: the «Coupons» card shows the next coupon (its day and the days to it), the bond's rule, a chart of the rate and the coupons, and the table of the payment days per 100 of nominal, from the start of the page's period to maturity. A click on a coupon in the chart picks its row, and a click on a row picks its coupon; without enough data the card says what is missing and opens «Edit data».
- **Classification over time**: the Classification card has a «Versions over time» panel, and a «‹ data as of … ›» switcher replaces the dropdown to move between versions. In the panel, countries and sectors each have a line that takes the colour of who wrote the version in force: a source (a circle) or a hand (a diamond), grey where neither has written. The day shown stands out as a column, and a legend names the signs.
- **«True from» and «Correct» in the asset profile**: a value written by hand in «Edit data» can say the day it is true from (not after today), so the history and the portfolio read it from that day. In a data item's history, a row's menu has «Correct», which changes its value or its day; a row read from a source stays as it is, and the correction is written beside it on that day. A source that repeats a value written by hand is noted «Confirmed by …».
- **A data item’s history on a time axis**: the window the clock opens now starts with a lane, a band for each period a value was true, in the colour of who wrote it, with the value inside and, where it fits, the name of the source; a mark says a source (a circle), a hand (a diamond) or the value from before the profile (a hollow diamond). A figure that does not fit is left to the tooltip, never cut short. The page’s period is shaded. A click on a row of the table chooses that day on the lane, with its date above, a click on a mark picks its row.
- **Borsa Italiana fills more of a bond's coupons**: it now gives the interest start date and, for BTP Valore and BTP Più, the step-up coupon schedule and the loyalty bonus when the bond has one, so the coupon calendar shows their amounts.
- The guide explains an asset's profile over time: the day a value holds from, how to correct a row, and the versions by date.
- Without an interest start date, a bond's «Coupons» card lists the past coupons from the day of its first stored price, and a line says what is missing.

#### 📉 Risk Analysis

- With a benchmark chosen, the Risk tab shows how the portfolio did against it — the difference over the period, the tracking error and the information ratio — under «Compared with», and the asset lab shows the same three as columns, one value per asset. The worst fall now says the day it was recovered, and the stress scenarios say what they are about.
- **Return by year on the Risk tab**: under the «Am I being paid for this risk?» table, bars set your portfolio's return in each calendar year since it exists beside the benchmarks'; they do not follow the period chosen above. The first three benchmarks are lit and each is toggled by its badge; when the years do not all fit, drag the chart to see the earlier ones. The difference, tracking error and information ratio now sit in three boxes, each with a sentence that reads it and the period it covers. A year that is not whole is starred.
- **The risk/return chart through time**: the chart of «Am I being paid for this risk?» on the Risk tab, portfolio and brokers, can now be read on any day of your period: drag the time bar or press ▶ to watch the dots move.
  - Each dot is measured on the days that end on that date: 3 months, 6 months, 1 year, the whole period, or a length of your own from 3 months to 3 years.
  - The two error bars of a dot say how uncertain its figures are, four quadrants split the chart, and a fainter dashed line is the one of three months earlier.
  - An asset you had sold, or not yet bought, on that day has a hollow dot and its name in italics.
  - The Correlation tab of the Assets page has the same time bar, windows and error bars under «What did each of these pay for its risk?».
- **«Sync» in the yearly bars**: when a benchmark has no bar in the years on screen, a «Sync» button in the bars' box downloads its prices for those years and redraws the chart. It helps when the asset already existed then and LibreFolio lacks its prices; a younger asset keeps those years empty.

#### 🎯 Portfolio rebalancer and PAC allocator

- **Portfolio rebalancer: «Invest and sell».** The plan can also sell to get closer to the target, and estimates the fees and taxes of every sale. It can start with no money to invest.
  - **Routing** step: each route has a «Minimum sale» and a «Maximum sale»; «Allow all» and «Exclude all» act on purchases and sales.
  - **Tax**, a new step: a rate and a foreign withholding for each Asset, both with «Apply to all…», baskets where gains and losses offset, and the losses you already have.
  - **Sales in the plan:** listed by Broker, in the order to place them, with proceeds, gain or loss and estimated tax. Each sale's detail shows cost, fee, foreign withholding, net amount and why it is sold.
  - **«Taxes of the plan»:** what the Brokers withhold, what to set aside, and «Gains and losses by Asset type». Gains that no loss can offset have a row of their own. The tax to set aside stays on the Broker and in the currency of the sale that causes it.
- **Portfolio rebalancer: value, average cost and «Unrealized gain» on the Assets step.** Each position shows what it is worth and what selling it today would gain. Its «Average cost» is copied from your transactions and can be changed. Exchange rates for positions in another currency are read on this step.
- **PAC allocator: a Broker's cash can have a target**, like an ETF: «keep 10 % in cash» is now one of the plan's weights. A cash target the plan cannot fill is refused, and the step says why.
- **Keep searching, or keep the plan** (PAC allocator and Portfolio rebalancer). When the time runs out on a plan that is not proven the best, the plan is shown at once, with «Keep searching» and «This is fine». The plan you see is never lost; with no answer within 2 minutes, it stays. If the server is stopping, or the connection with it drops, the plan stays and the line above it says so.
- **The result says how good the plan is** (PAC allocator and Portfolio rebalancer). Above the badges, «How good it is» tells whether the plan is proven the best or how much better the best one could be at most, with a colour from green to yellow, and «Score» shows the score with a tooltip that explains it. While the search runs, the waiting bar counts the seconds against the search's time limit.
- **Portfolio rebalancer: the quantity field says where its value comes from.** An icon marks a quantity copied from LibreFolio; once you change it, an amber arrow brings the copied value back. The currency of the average cost is in the column's title.
- **Searches in turns:** on a server with fewer than three usable processors, the waiting panel says which turn the searches are on.
- **All the cash** (PAC allocator and Portfolio rebalancer): on the «Targets» step, «Add a cash entry» offers «All the cash»: one target, one minimum and one maximum for the cash with no row of its own, on any Broker and in any currency.

#### 📈 Charts

- Charts: click or tap a point to keep its details box in place. Click another point to move it; click the same point again, click outside the chart or press Esc to release it. While you measure between two points it follows the mouse as before.

#### ⚙️ Settings, plugins and accounts

- The broker sharing panel shows the email of everyone who has access, with a link to write to them and a button to copy it.
- Settings: the status of the price refresh job says how many runs in a row have failed, and in the scheduler log each paused item says when it will be retried («Retry at …»).
- The invitation, password reset and first setup pages say when their link expires.
- **Download my data**, in the profile: a ZIP with the transactions of every broker, the reports, the prices, the exchange rates and the files you uploaded, all of which can be imported again.
- **Turn off the check for new versions** with **Check for a new version** in Settings › Administration › Global Settings. An administrator can still check by hand from the changelog.
- Administrators see a dot on **Settings**, and in Settings › Administration, when something needs a look: a scheduled job that failed 3 times in a row, the space above 90 % of its limit, or a restore that was rolled back. The status of the scheduler now counts the failures of whichever job fails the most. A dot goes off once you open the place it points to, for you only, and comes back only for something new.
- **Sign in with your own provider**: LibreFolio can let people in through an OpenID Connect provider such as Authelia, Authentik, Keycloak, Pocket ID or Rauthy, set up with the \`LIBREFOLIO_OIDC_*\` variables.
  - New people follow the registration mode and the invitations, and you can ask for a group.
  - A session opened there lasts 24 hours at most.
  - An administrator's reset link can also link the account to the provider, and every link is announced by email.
  - When your email address changes at the provider, the address you had before is told.
  - On a blocked instance, or one over its user limit, a linked account still signs in through it.
  - In **Settings › Profile** you link or unlink your account. Without a password, your email address follows the provider, and **Synchronise** updates it at once.
  - In **Global Settings › Security**, **Password Sign-in** says who may use a password: everyone, administrators only or nobody. Before a narrower choice you see who would be left out.
  - The **Users** tab marks who has **No way in**, and gives them a link to get back in.

#### 🐳 Docker, backups and documentation

- A \`SECURITY.md\` explains how to report a vulnerability; reports are analysed as soon as possible.
- The guide has a Privacy page: no analytics and no cookies, and the list of what the guide keeps in your browser.
- For hosting providers: the hosting panel now reports the space kept by backups, the space counted against the storage limit, when data last changed, and whether the owner's recovery link was emailed.
- Backups: a sealed backup says how many people can open it («Sealed · opens for 2 people»).
- **A nearly full disk refuses what would fill it**: with a space limit or without one, an upload, a broker report, a backup started by hand or a restore is refused when it would leave less than 64 MB free on the disk; the message says how much to free.
- **A check without room says how much to free.** When the work folder lacks space to check an archive, the restore card names how much space to free there before you check it again.
- **Hosting panels see which disk lacks room.** \`GET /api/v1/panel/status\` gives \`space_needed\`: how much the data volume and the work folder must still gain for the jobs stopped for want of space, or \`null\`. The check of a restore sent by the panel also says whether the space limit or the disk stops it, and how much room is missing.
- **Reminder to back up.** After 30 days without a backup, administrators see a dot on the Backup tab, again every 30 days; the tab says how old the last backup is.
- **A damaged database**: a backup that fails because of it says so, and links the page of the guide that explains what to do.
- **A restore can delete old backups to make room for its safety backup.** When the disk is almost full, LibreFolio lists the backups that may go, so that you can download them first, and deletes only as many as it needs: first those with a damaged database, then the oldest. Without your permission, only those your clean-up limits would delete go. A restore left waiting for room says on its card what it needs now: how much to free, or which backups would have to go, with their downloads and a box to tick to allow it before the restart.
- The guide has a privacy page for whoever hosts LibreFolio: who can read the data, what the browser stores, what leaves the server and how to answer a request.

#### 🛠️ Server, API and command line

- **For hosting panels and scripts**: the line of \`backup pending --json\` also says whether a safety backup is kept and when the newest one was made (\`newest_safety_backup\`), even when the state of the restore cannot be read, and that \`--recover previous\` moves no data (\`previous_moves_data\`).
- **For hosting panels and scripts: why the owner has no account after a restore.** The line of \`backup pending --json\` and \`GET /api/v1/panel/status\` (in \`restore\`) give \`owner_refusal\`, one word such as \`email_taken\` or \`no_account\`, or \`null\`. Never a name or an address.
- **Managed instances: \`backup pending --recover new_owner\` creates an account for the owner** when nobody in the restored data can be taken for them. It shows the username and the address, and asks before it writes; a script adds \`--yes\`. The owner receives a link by email to choose a password, and every other account stays as it is.
- **For hosting panels: whether the owner confirmed their address.** \`GET /api/v1/panel/status\` gives \`owner_email_confirmed\`: \`true\` once the owner opens a link emailed to the address in \`LIBREFOLIO_ADMIN_EMAIL\`, \`false\` until then, \`null\` when nothing can be said. Never the address.

### 🔄 Changed

#### 📥 Broker imports

- **Beta importers**: a row they cannot import safely is left out with a warning that invites you to open an issue and help make the importer stable.
- eToro: an overnight fee and the UK stamp duty (SDRT) are linked to the buy of their position, and the overnight fee now belongs to that instrument; a withdrawal fee is linked to its withdrawal. Amounts do not change; rows already imported are not linked.
- **Danske Bank**: the importer's notes about what was imported, left out or still to fill in are written in English instead of Finnish, and they and their comments (rows left out, matches, deferred cash, demergers) are shown in the interface's language; in new imports the fee of a split is described in English (Fee: …).
- Avanza: a fee given back by the file is imported as interest («Fee refund»), like XTB and Trade Republic do with a tax given back.
- Revolut: the rows the import leaves out (for example crypto Send and Receive) are listed in one warning with a link to open an issue on GitHub, instead of one line per row.
- Crypto.com: transfers between your App wallet and the Exchange, and lockups, are left out without a warning. Swaps, exchanges, deposits, card top-ups and unknown rows are listed in one warning with a link to open an issue.
- CoinTracking: the rows left out are listed in one warning with a link to open an issue, instead of one line per row and a summary.
- Investimental: cancelled, rejected, expired and never executed orders are left out without a warning. An order that cannot be read is listed in one warning with a link to open an issue. The notes on imported orders are in your language.
- Intesa Sanpaolo: every import message is in your language, no longer in Italian.
- Avanza, BUX, Freetrade and Coinbase: a row with an amount and no currency is left out with a warning, instead of being read in a guessed currency.
- Generic CSV: the rows it leaves out (an empty date or type, a type it does not know, a row it cannot read) and the «no valid transactions» warning are now shown in your language; so is XTB's «no valid transactions».
- Import: the suggested split ratio is now the exact one the file implies; change it to the company's announced ratio if needed.
- Import wizard: notices from more brokers (Schwab, Cointracking, Delta, Crypto.com, Investimental, Intesa, Credit Agricole, Avanza) and the generic CSV costs are translated; amounts in them are hidden under privacy. A report set with an optional export (for example the Credit Agricole account) offers an «Add this export» button.
- Import wizard: the notices and fix-flagged rows of Crédit Agricole files name the security, and they, with the titles, columns and comments of the evidence tables the importers build, are shown in your language; amounts in them are hidden under privacy. A stored notice that lacks a detail shows the importer's own sentence instead of an unfinished template.
- Import wizard: for Crédit Agricole files imported without the account export, a row and its cash leg are ticked together, and operations on days already imported with the account are listed as already in LibreFolio and not offered again.
- Import wizard: the review and duplicate tables show quantities and amounts in the compact form (the whole value is copied); the compare window and the gap-fix details show every digit.
- **Import preview**: the implied rate of a currency conversion has the same tooltip as in the transaction form and the bulk editor: the day's market rate, asked when the tooltip opens, and the spread against it.
- Revolut: crypto coins now show their name in the **Resolve Assets** step («BTC (Crypto)»), as in Bitvavo and Crypto.com; a new asset created from the import starts with that name.
- **Uploading a large report is faster and lighter.** To tell which broker a report comes from, the app reads only its beginning: a long Excel file no longer takes many times its size in the server's memory.
- The Generic CSV import takes away the apostrophe written before a text that starts with \`=\`, \`+\`, \`-\` or \`@\`.
- **Checking a long report for duplicates is much faster.** The app reads the saved transactions of all its days together, instead of asking for them row by row: with thousands of rows you no longer wait many seconds.

#### 🧾 Transactions and linked charges

- **Quantities, amounts, prices and events keep every decimal**, up to 15 significant digits (before: 6 to 12 decimals, the rest cut off or refused). A fee of 0.02600996 is saved whole. In the transaction form and the event and data editors up to 15 significant digits are accepted; a pasted value with more digits is rounded to the 15th and counted in the status bar. In imports, a value in the file with more than 15 significant digits is rounded to the 15th digit, and a warning lists the rows concerned.
- **Tables show numbers compact**: 2 decimals, or the first 2 significant digits of a smaller number (0.026 for 0.02600996), with the whole value in «Copy cell» and «Copy rows»; the decimals of a column line up on the visible page. Details, tooltips, import notices (crypto fees too) and edit fields show every digit, never an exponent, and a scheduled event's value is saved exactly as typed. In the lots charts the unit price is compact, the split ratio exact.
- Average cost preview: the days without an exchange rate are written as ranges (3 – 5 Mar 2026) instead of one date each.
- Bulk editor: interest and maturity events show the same icons as the rest of the app.
- **The unit price reads whole**: in the transactions list and in the Bulk editor the «Unit price» column is as wide as the amount beside it, and «Movement» is wider in «Relink events». If you had resized a column of one of these two tables before, it keeps its old widths until you reset its layout.

#### 🪙 Rewards in kind (staking, airdrops)

- A reward (staking, airdrop) can now have linked taxes and fees, like a dividend: they go where the reward's income goes — the lots held the day before, or the reward's own lot when there are none; with rewards merged into the lots, the lots that took its units.

#### 📊 Dashboard and Allocation

- In the allocation by type, a family's share is now taken on the family's total, so it can differ by 0.01 from the sum of its parts (66.67% instead of 66.66%).
- The world map of the geographic allocation now moves smoothly to its new colours when the values change, instead of jumping.
- In the «Other Period Effects» table, the badge of an income or a cost is now an outline in the colour of the gain or the loss: a full badge is only for a state.
- Changing the period on the Dashboard and on a broker's page is quicker: the portfolio is no longer calculated again for each new start date.

#### 📦 Assets: list, search and editing

- Asset form, provider section: the label now reads «History updated: …», with the date and time the provider was last read.
- Choosing an asset in **Merge assets** and in the import review now uses the same picker as the rest of the app, with filters by type and currency.
- In the asset and exchange-rate tables, sorting by change puts missing values at the end, in both directions, instead of counting them as zero.
- **Sync warnings.** Before a sync, the warning about data already stored no longer sets apart what you entered by hand: where data arrives for the same date, the new one replaces the previous one, however that one got there.

#### 💱 Exchange rates

- A very small manual exchange rate (down to 1E-100) can be saved; before, anything under 1E-10 was refused. After the update, the first sync rewrites once the stored rates that had more than 10 decimals; restoring an older backup may show that the control totals changed.
- The empty exchange-rate list now uses the same sage colours as the empty assets list.
- FX pair page: the event markers of a compared asset show the flag beside the currency, as on the asset page.
- FX pair page: the «Measures» panel links to its guide page and says why «Add measurement» is off, as on the asset page.

#### 🧮 Lots analysis

- Lots analysis: the income markers read the same in the price chart and the comparison chart: one colour per type (dividend, interest, reward), the date with its year and the amount with its sign. The custody chart names a lot with its year and calls a short lot «Short», as the other charts do.
- The lot history window writes its dates like the rest of the app, with the month's short name.
- **New colours for the lots.** LONG and SHORT each have a colour of their own, used for nothing else, instead of the green of a success and the red of an error. A closed lot is now a warm grey, and a split in the lot history has the colour of a distributed lot.

#### 📉 Risk Analysis

- «Compared with» on the Risk tab, portfolio and brokers: the difference, tracking error, information ratio and return by year now cover the whole period even when you hold an asset whose first price falls inside it. Before, they started from the day all your assets had a price. Example: over January to June, with an ETF first quoted on 1 March, they now start on 1 January. The Beta and Correlation of each holding still start on that later day.
- **The portfolio is measured as you really held it**: in «Am I being paid for this risk?» its figures, its beta and correlation, and the yearly bars against a benchmark now read its real history, day by day, no longer today's holdings projected into the past. Risk contribution and «What if…?» still use the holdings you have today.
- On a wide screen, «Am I being paid for this risk?» draws the return by year beside the risk/return chart, which now has a title of its own.
- **The Risk tab on a phone, one question at a time**: on a narrow screen the tab — Dashboard, brokers, an asset — shows one question, with arrows to the next and a menu that lists them all, each with its main figures. On a wide screen every question stays on the page and a bar with their names follows the scroll.

#### 🎯 Portfolio rebalancer and PAC allocator

- **Tidier plans** (PAC allocator and Portfolio rebalancer): at the same score, a plan leaves out the transfers and currency conversions it does not need, also when the search stops at its time limit.
- In the PAC allocator and the Portfolio rebalancer, holding an arrow in most number fields now changes the value faster and faster. In the Portfolio rebalancer, the «Custom» amount of the Strategy step takes the arrows too, and each position shows its broker on one line.
- **PAC allocator**: when there is no solution, the page says how much of the selected cash the plan cannot reach, and how to use it.
- PAC allocator and Portfolio rebalancer: the total under the cash table now reads «Left available at the end of the plan, in total». In the Portfolio rebalancer, the help of «Left in cash» says that the taxes you set aside are not counted there.
- **The bars of the Targets step** (PAC allocator and Portfolio rebalancer) now stand between «Target %» and «Limits». When the table has no room for them they are hidden, so the names are no longer covered; «Columns» brings them back.

#### 🤖 AI Export

- AI Export: the broker, asset and currency analyses answer first and offer follow-up questions, like the portfolio ones.
- AI Export: lot tables show FIFO and LIFO side by side; the AI asks which one your tax rules use.
- AI Export: **Protection Strategies** and **Market Regime** give the portfolio's bad month and volatility twice, on today's holdings and on the portfolio's own history. Before, only today's holdings were measured. The AI decides on today's holdings; after a large purchase, sale or deposit the two can be far apart.
- AI Export: **Portfolio Rebalancing** and **Market Regime** know that the Portfolio rebalancer can also sell. The AI points to «Invest and sell» only if you allow sales, and leaves the units and the tax estimate to the tool; the steps it gives you include the Tax step.
- AI Export: an export is ready sooner, most of all **Protection Strategies** and **Market Regime**. The indicators of five or more assets are calculated on several processor cores at once, when the server has them to spare. For a portfolio or a broker the app also calculates the portfolio once, no longer two to four times, and reads the data of the lot tables for all your assets together.

#### 🖥️ Interface and accessibility

- The event box on a chart lists every event of the day, with the amount per N units.
- Charts and the event picker use the same event emoji as the rest of the app.
- Dashboard › Positions: pointing at a row of the table, in Portfolio or in Period, with the mouse or the keyboard, now highlights its line in the return chart and its slice in the allocation pie.
- A change, gain or return of exactly zero is now shown in a neutral colour, neither green nor red, in tables, lists and cards.
- The «Discard Changes?» questions of the image editor, the file rename, the broker window and the profile settings now look like every other confirmation, with a ✕ to close.
- The app opens faster: its first download is about a sixth of what it was. The password strength dictionaries, formulas, the changelog and the currency graph load only when needed, and chart pages fetch only the chart parts they draw; the first formula of a session may show its source text for an instant.
- Amounts are written with their currency's decimals: none for the Japanese yen, three for the Kuwaiti dinar, two for the euro and the dollar. Tables round to them too. Only the screen changes: stored figures and copies keep every digit.
- In the PAC planner, countries are coloured as on the Dashboard: an «Other» country takes the colour of the unclassified ones.
- Where an arrow shows whether a value rose or fell, the figure no longer repeats it with a + or −; screen readers say «rising» or «falling».
- A change too small to show, such as \`0.00%\`, no longer has an arrow or a gain or loss colour.
- Icons kept on other sites (brokers, assets, data sources, avatars) now come from your instance; when one cannot be had, a generic icon takes its place.
- Selected rows and options have a lighter background. A successful operation now has a green of its own, closer to teal, different from the green of a gain. In the dark theme gains have a softer green, and the red of the buttons that confirm a deletion is now the same in both themes.
- **Forms and tables use the colours of the charts**: a pair being split, a measurement and the preview line of the prices or rates you are editing all have the same violet; in the window that merges two transactions the second one is garnet; the steps of «Where the time went» have new colours. All of them are easy to read in both themes. When you link an event, dividends and interest have the colour they have in the charts.
- A name too long for its space, in a table or on a card, now ends with an ellipsis (…) instead of being cut mid-letter. It still scrolls by itself to show the whole of it, unless your system asks for reduced motion.
- The app pauses less while it calculates: it cleans up its memory less often, so the pauses are fewer and shorter, and long calculations finish sooner.

#### 📈 Charts

- Chart axes write amounts with their exact digits, in the short form of your language, and the uneven value at the very edge of an axis is no longer labelled. Price and exchange-rate axes write thousands and above with all their digits and the short suffix of your language; the volume in the candle tooltip takes the same short form, with at most two decimals.
- Range filters write the values under the slider in the short form of your language from a thousand up (12.345K), with every digit; the percentage axis of the lot comparison writes the percent sign the way your language does (12,5 % in French).
- Charts library updated (ECharts 6.1): the date axis of some charts, the lot charts among them, now labels slightly different days.
- The texts a chart writes by itself — month names on date axes, the zoom bar — follow the app language instead of the browser's.
- **New colours for the asset types, the sectors and the countries**, in charts and badges: deeper, and easier to tell apart in both themes. Liquidity is now teal, bonds and the «Utilities» sector are olive green. In the light theme the types of ETF are all lighter shades of the ETF blue. The part with no data is a quiet grey, and so is a correlation near zero.
- **New colours for chart signals**: twenty, in a light and a dark set, used in order: a new signal takes the first free one. The signals you already saved take the new colours too and follow the theme; none of the twenty is green, so the old lime turns ochre. A colour you picked yourself stays as it is.
- **One colour for one thing, in the cards and in the charts:** the net worth and a price line are slate blue, no longer the green of a gain; the purchase cost is bronze in the **Net Worth** card and in the growth chart; money paid in is blue and money taken out grey, neither a gain nor a loss: in the card's tooltip they are marked 📥 and 📤, no longer by a green and a red dot. A dividend, an interest and a reward keep their colour in the growth chart, in the lots and in the price chart's tooltip. An open lot is green, and one in transit is blue. The lines of the brokers no longer use the slate of the «held» assets, too close to the total. The axes and the grids of the charts are a little easier to see.
- **What has no data is hatched, not coloured** as if it were a category: the sectors marked «No data» in the allocation pie, in its history and in both legends, the countries with no data on the world maps, and the uncategorised part in the bars of the PAC allocator and the Rebalancer. «Other» is a real amount and stays a full colour. In the history by area, the part with no data is now called «No data»: before, it was called «Other».

#### 🗂️ Files and storage

- The Broker filter on the Files page shows each broker in the same colour as the rest of the app.
- The price table drops its adjusted close column: no source ever filled it, and nothing read it. The database is updated on its own at the first start.
- **Uploads go to the disk a piece at a time.** A large file on the Files page no longer takes its whole size in the server's memory, and an upload of a file or a broker report that fails half way leaves nothing behind.
- **Previews open sooner in the grid of the Files page**: the file you open no longer waits for the thumbnails of the whole folder.
- The preview of a table (CSV, Excel) now has the app's own colours in the light theme too.

#### ⚙️ Settings, plugins and accounts

- **Your server now checks for new versions**: the app in your browser no longer contacts GitHub.
- **Limits on attempts follow real time.** After too many failed sign-ins the wait goes on while the server is off or asleep, and a restart no longer ends it. The hourly limits on emails work the same way. With several server processes, all of them share one count.

#### 🐳 Docker, backups and documentation

- The guide no longer loads Google Fonts, and the coffee button is served by the guide itself.
- Updated front-end libraries (Axios, DOMPurify, KaTeX, Svelte and others) to clear most known security advisories.
- Backups and restore checks now work in a folder outside the data directory (\`LIBREFOLIO_WORK_DIR\`, by default in the system's temporary folder), and the PDF fonts are cached outside it (\`LIBREFOLIO_CACHE_DIR\`). The data disk holds only your data and the backups you keep.
- **A restore needs no second copy of your data on the disk.** The start that applies it first makes a safety backup of the current data, then puts the restored folders in place. If it is cut short, the next start puts your data back from that safety backup, and the safety backup goes once the restore is settled. The confirmation shows how much room it takes; without room the restore waits and says so.
- **The Docker image starts LibreFolio again in place after a restore**, without stopping the container, also with several workers.
- **Managed instances: the owner's confirmation and password links are never written to the log.** If the email does not go, \`./dev.py user owner-link\` sends a new link without a restart. \`GET /api/v1/panel/status\` gives \`owner_link\`: whether the link was sent and whether it expired, or \`null\`.
- The guide now shows the logos of banks, brokers and price services from its own copies, so opening a page no longer contacts their sites (except for a few that do not allow a copy).
- **A slow stop is no longer mistaken for a crash.** When the server does not stop within its shutdown budget, also on the restart that applies a restore, it now ends with exit status 75 instead of 1. If a script or a supervisor reads that status, update it; the guide lists them all.
- **A confirmed restore is valid for 24 hours**: if LibreFolio is not restarted by then, it is not applied and the data stays as it is.
- **An update that comes while a restore is being applied no longer touches the data.** LibreFolio does not start and says what to do: start once the version you used before, then update again.
- A backup whose copy of the database is damaged makes the copy again, up to three times, before it warns you.
- **A backup of a damaged database is no longer kept on the server**: you can download it for an hour, or until LibreFolio restarts. \`backup create\` without \`--output\` ends with exit code 1.
- A new backup that does not fit on the disk of your data first deletes the old ones your clean-up limits would delete anyway, when that makes enough room.
- When the database cannot be upgraded, the log now ends with a few plain lines: LibreFolio did not start, why, what to type when the upgrade says so, and the page of the guide. The full error stays above.
- Managed instances: before a restore, LibreFolio says that the new owner signs in with a new password, chosen from the link sent by email, and that their old password and their links to a sign-in provider stop working.
- The full Docker image is about 60 MB smaller: the guide's screenshots are compressed more, and by eye they look the same.
- The online guide is much lighter: it publishes its screenshots only as WebP. If you still run a light image of 1.2.1 or earlier, its guide shows no screenshots until you update.
- The guide's diagrams and its note, tip, example, warning and danger boxes follow the app's colours in both themes, and its charts are readable in the dark one.
- The guide's image check (**Verify the Image You Pull**) now asks for the repository, the release workflow and the version: a nightly no longer passes for a release. If a script of yours runs the check, update its command.

#### 🛠️ Server, API and command line

- The backup, restore and database commands say first what happened, then what to do, with each command alone on its line. Colours appear only on a terminal, and never when \`NO_COLOR\` is set.
- **Less memory on small machines:** the server keeps up to 10 results of the portfolio calculation, for 2 hours; before, it kept 30 for a whole day. One result now serves every period that ends on the same day.

### 🐛 Fixed

#### 📥 Broker imports

- **Trade Republic and Revolut imports**: a number written with both a comma and a dot (\`1,234.56\` or \`1.234,56\`) is read as written. Before, some files gave 1.23456 instead of 1234.56.
- **Broker imports (🧪 Beta)**: interest charged by Swissquote or Avanza is a Fee, not interest received; a BUX or Freetrade dividend withheld in full is imported with its tax; a sale that cost more than it brought in keeps the total of the file (Avanza, Swissquote, Bitvavo); a Schwab dividend with no ticker no longer brings an empty asset.
- Avanza, Swissquote, BUX and Bitvavo: a row whose amount has the wrong sign, not explained by its fees, is no longer imported; it is listed in a warning with a link to open an issue.
- Coinbase: a Convert row (one coin swapped for another) is no longer imported as a buy; it is listed in a warning with a link to open an issue.
- Saxo: a trade whose price is in a different currency from the instrument's is now left out with a warning, instead of being booked in the instrument's currency. The rows left out are listed in one warning with a link to open an issue.
- Delta: a trade of one coin for another is no longer half-imported as an adjustment of the coin bought or sold. It is left out with its fee and listed in a warning with a link to open an issue. Rows imported by an earlier version stay as they are.
- **Crédit Agricole**: account movements before the first stated balance no longer make the import fail; the starting balance is computed, with a warning to check it.
- Crédit Agricole: a purchase made just before your account export starts, or inside a gap between two account exports, and paid just after, no longer leaves your cash negative for a few days: the correction now falls on the purchase day.
- Import wizard: undoing a fix after going back and merging the files again no longer restores a row from the previous merge.
- Import wizard: the table headers and the «upload failed» and «preview failed» messages are now translated.
- The import wizard no longer keeps the space-limit notice of a refused upload after you close it and open it again.
- Import wizard: the notice about a security that has matured, in the asset form, is now in your language.
- Import wizard: the review shows a row's tags exactly as written in the file.
- **Import files window** (broker page and Dashboard): renaming a report before uploading it now works. Before, the file was uploaded under its old name.
- **Import files window** (broker page and Dashboard): closing the window after closing its upload area no longer asks whether to discard files you can no longer see. The files picked there are dropped with the area.
- **Import files window**: when an upload fails half way, the files not sent stay picked, so you can remove or rename the one at fault and send the rest again. Those already received leave the picked list and appear in the files list.
- Rabobank and Saxo: a row whose amount has the wrong sign for its type (a dividend that takes money out, a fee that brings money in) is no longer imported with the sign turned round; it is listed in a warning with a link to open an issue. For Rabobank, interest charged is a Fee, and the dividend tax (\`Dividendbelasting\`) is a Tax linked to its dividend. Rows imported by an earlier version stay as they are.
- Rabobank, Saxo, Bitvavo, Delta and CoinTracking: one broken row (a «Total» line shorter than the others, a \`NaN\` instead of an amount, a fee that is not a number, a currency that is not one, such as a Bitvavo trade paid in USDC) no longer makes the import of the whole file fail, nor is it imported without its fee. The row is listed in a warning with a link to open an issue, and the others are imported. In every other importer too, a cell that says \`NaN\` or \`Infinity\` where a number should be, or a currency code that does not exist, no longer makes the whole file fail: only its row is listed, or shown with the problem to fix.
- **Broker imports: a row whose currency is not a currency is left out**, in every importer: a name or a number instead of the code (\`EURO\`, \`978\`), or \`XXX\`, which means «no currency». It is listed in a warning; before, \`XXX\` was saved as it was. \`ALL\` is still read as the Albanian lek. One exception, the Crédit Agricole securities file: its amounts are already in euros, so a name or a number in place of the code still reads as euros.
- Saxo: a quantity such as \`1,250\` is read as 1250 when the price beside it has a decimal point (\`Buy 1,250 @ 2.00 EUR\`); before, it was read as 1.25. When the row does not say which it is, it is left out and listed in a warning.
- Revolut (investment account): a row that ends too early no longer makes the import of the whole file fail, and a row with no currency, neither in its column nor beside the amount, is no longer read in dollars. Only that row is left out and listed in a warning.
- Coinbase, Crypto.com, eToro, Swissquote and Investimental: here too, a row that ends too early no longer makes the import of the whole file fail. Only that row is left out and listed in a warning; for Investimental the whole order it belongs to, and for a Swissquote currency conversion both its rows.
- eToro: an instrument whose currency cannot be recognised (\`SYN/EURO\`) is left out and listed in a warning, no longer read in dollars. DEGIRO: when one of the two rows of a currency conversion has no currency, or one that does not exist, both are left out; before, the other one was imported alone.
- Trading 212: when no row of a file can be imported, you now see the warning that lists the rows left out. Before, the file was refused with «The file holds no valid transactions.» and nothing else.
- Deblock shows its logo again.
- Bitvavo, CoinTracking, Crypto.com and Delta: SOL is now read as Solana. It is also the code of an old Peruvian currency, so a deposit, a withdrawal, a reward or a fee in SOL was refused with an error, and CoinTracking and Crypto.com left out purchases and sales of Solana. To add those rows, import the file again and skip the ones you already have.
- Saxo: a file whose column names have a space beside them is recognised. Bitvavo: a row without a type is listed in a warning, no longer left out in silence. In 23 CSV importers, the generic one included, a warning names the right line of the file also after a blank line.
- Investimental (beta): an order with a quantity, an amount, a fee, a time or a trade number that cannot be read is no longer imported from its other lines. Before, a sale filled in several parts could be saved with only some of its shares. The whole order is listed in a warning with a link to open an issue, and the other orders are imported.
- eToro, Interactive Brokers, Parqet, Relai, Revolut, Scalable Capital and Trading 212: a row whose fee or tax cannot be read is listed in a warning with a link to open an issue, no longer imported without it. Before, your cash was off by that amount and nothing told you.
- Avanza, BUX, Coinbase, Fineco, Freetrade, Schwab, Swissquote and Scalable Capital (dividends and interest): when a fee or a tax cannot be read, the row is still imported with its right cash total, and a warning now names the row whose charge is missing. On a row whose amount does not hold the charge, such as a Fineco dividend or a Coinbase reward, the whole row is listed instead. Intesa Sanpaolo: a holding whose number of shares cannot be read is listed, no longer left out in silence.

#### 🧾 Transactions and linked charges

- Bulk editor: the FX sync button works again for rows dated within the last week.
- Bulk editor: event dates no longer show the previous day west of Greenwich, and a tag containing text such as \`&amp;\` is shown exactly as typed.
- Transaction form: a cost basis typed as a total can be saved; a transaction opened from the Bulk editor shows its own average cost; the charges badge lines up with the type icon.
- The Bulk editor's cost column now shows the same total as the cost preview of the form, including when the quantity is typed with a decimal comma.
- Syncing the missing FX rates from a transaction form now asks for each currency pair once, however the server spells it.
- New broker: the proposed opening date is your local day, also just after midnight; a broker's page no longer shows the opening date one day early west of Greenwich.
- Scheduled event picker: a date window across a daylight-saving change no longer loses a day at one end.
- Bulk editor: a long or very small paid amount keeps all its digits.
- Pressing Esc while an asset list is open now closes only the list, not the window around it (such as the transaction form).
- Pressing Esc while the linked-event list is open now closes only the list, not the transaction form or the Bulk editor around it.
- Changing the language while the transaction window is open no longer clears what you typed.
- Emptying the description or the tags of a saved transaction now works: they stay empty after saving, on both rows of a transfer or a currency exchange. Before, the old values came back.
- The linked-event field now shows the event however far its date is from the transaction's. When the asset's events cannot be loaded it says so, instead of an empty list or «no linked event», and tries again when you reopen it.
- Changing the asset of a new transaction now removes the link to the previous asset's event, also when the change comes from a linked charge, instead of keeping a link the save refused.
- The «may be a stock split» reminder now comes back when its row loses the event linked to it.

#### 🪙 Rewards in kind (staking, airdrops)

- A tax not linked to anything, on the day a reward (staking, airdrop) arrives or the day after, is a tax on that reward: it goes on the lots that earn the reward, instead of on a trade of that day or of staying without a lot.

#### 📊 Dashboard and Allocation

- The weekend profit-and-loss candles no longer depend on an asset you do not own yet.
- A period that starts on a weekend or another day without prices now opens with the same profit-and-loss candle a longer period shows for that day. Before, its first candle was flat. The closing value does not change.
- Dashboard › Your Positions › Map: the value and NAV weight of a broker or an asset type are now the portfolio's own totals — the weight is no longer a sum of rounded percentages, and a position with a negative value is counted.
- On a phone, the Allocation card's title stays on one line: the «Analyze» badge moves to a row of its own under it.
- The Allocation table can now be used from the keyboard: Tab reaches a row, Enter or Space opens a slice.
- **TWRR on a day with a deposit**: what you buy with new money no longer distorts the return of the money you already had. A deposit of 5,000 € invested at once, on an account of 50 €, could show a large gain or loss for a move of a few euros. The TWRR of some portfolios changes, on the Dashboard, in Risk Analysis, in the lots and in the AI Export.
- **The first day counts**: the TWRR and the MWRR now include the day a portfolio starts, or the day you fill an emptied one, from the price you paid. If you deposit 5,000 €, buy at once and close the day at 4,900 €, both read −2%, where that day was left out before. On a day with a deposit, a fee or a tax with no link and the cost of a currency conversion are now spread over all the money you have that day. A day that starts with the portfolio in debt counts as 0.
- **A day without a known value no longer reads −100 %**: when what you held had neither a price nor a cost for a day, and nothing else had a value, the TWRR stayed at −100 % for the rest of the period. That day now reads «—» for the TWRR and the MWRR, and the days after it show the return you really made. Money you put in or took out in between is counted. In Risk Analysis, a period that holds such a day now says its measures are not available, instead of showing a crash that never happened, and its year has no bar.
- **Cash balances:** the amount and its currency are spaced again in the Overview, on a Broker's page and on the Broker cards.
- **The TWRR of a portfolio or broker you emptied**: when you sold everything and withdrew the cash, the card showed «—» and the line stopped the day before. Both now show the return up to that day, and stay there until you deposit again. The Risk tab counts that day too, so the return of a closed year no longer changes when you deposit again.
- **The ROI of a portfolio or broker you emptied**: when you sold everything and withdrew the cash, the ROI read −100% if you left at a loss and 0% if you left at a gain, both for the period and beside the Total P&L. It is now your gain or loss on all the money you put in: 5,000 € in and 4,487 € out read −10.26%. A later deposit is added to that money, so the ROI no longer jumps.
- **The MWRR of a portfolio or broker you emptied**: when you sold everything and withdrew the cash, the MWRR and the Timing effect read "—". They now keep the return you had reached, and the days the portfolio stays empty are not counted. If you put money back, the period's MWRR leaves those empty days out too, so it can read a little differently than before; the annualized one does not change.
- **Assets sold short are now part of the portfolio's value**: with Allow Short Selling on, the money from the sale was counted and the units you still have to buy back were not, so the net worth, the gain and the returns were too high. A short position now counts as a debt at today's price: it gains when the price falls and loses when it rises. It is a row marked «SHORT», a «Short positions» line under the pies says what is owed, the allocation history draws it below zero, and the analyses on today's weights say they cannot count it.
- **Brokers**: while the figures of a broker are still loading, or cannot be read, its card shows «—» instead of «No cash positions» and zero assets.
- **Dashboard and broker page**: when the data could not be loaded, they showed zero figures and «No data available», like an empty account, with nothing to say something had gone wrong. Now they say «The data could not be loaded.», with **Retry**.
- **Dashboard and broker page, Transactions tab**: when the list could not be read, nothing said so, and after changing the period or the brokers it kept showing the previous rows. Now the tab says «The data could not be loaded.», with **Retry**.
- **Dashboard and broker page, «Refresh»**: when it failed, the message showed the technical words of the request (such as «Request failed with status code 500»). It now shows the reason the server gives, when there is one.
- **«Your Positions», Period, bars view, on a phone**: the asset names, the words «Open» and «Closed» and the title of the other effects were black in both themes, unreadable in the dark one. They now take the theme's colours, and the amounts no longer slip under «Open» and «Closed».

#### 📦 Assets: list, search and editing

- Scheduled investment plans: a rate with more than two decimals is no longer rounded at each save.
- Assets: east of Greenwich, the prices in asset windows now run up to your own day.
- The Assets list keeps its search and filters when you come back from a detail page and after a reload, even when you open an asset right after typing or while the page is still loading.
- **Asset page**: opening another asset now closes the data editor. Before, rows edited or marked for deletion and not yet saved stayed there, and saving applied them to the newly opened asset; switching to another asset while a save is running no longer writes that save's events to the new asset.
- Assets: the Transactions badge on an asset's page, the «Tx» column and the «N tx» on the cards now count only the transactions in brokers you can see, not those of other users.
- **Interest Schedule**: the «Delete Period» and «Split Period» windows keep the keyboard focus inside; Escape closes only that window, not the asset window under it, and Enter on a button presses that button instead of confirming.
- **Asset page**: after a save in the data editor widens the period, the period buttons no longer keep the preset chosen before (for example «1M») lit, as on the exchange-rate page.
- When an asset is saved but its prices cannot be updated, a warning now says so instead of only «saved».
- **Prices are up to date after the computer sleeps.** A laptop, a NAS or a virtual machine that was suspended showed the prices of before the sleep for a while after waking, because the time asleep was not counted. They are now read again at the first request.
- **Assets table.** The «Tx» filter no longer covers the «Type» title, and the type badge is shown whole. The columns you can switch on (risk figures, «Units/quote») have room for their titles too.
- **Assets and exchange rates.** Opened directly, by a reload or a saved link, their lists and pages now show the flag of each currency instead of a white one. On the Dashboard and a broker's page, an amount drawn before the list of currencies has loaded no longer stays without its symbol and flag.

#### 💱 Exchange rates

- **Exchange-rate pair page**: opening another pair shows its own providers, the «All» history and the saved view, and closes the data editor, or the open rates editor of the pair before.
- Deleting several exchange-rate pairs at once: when one of them failed, the list could drop the wrong pair until the next reload; it now drops exactly the ones that were deleted.
- The FX conversion tooltip shows «—» instead of a 0 % spread when no market rate is available.
- **The implied rate of a currency conversion keeps every digit.** In the transaction form and the bulk editor it is computed exactly from the two amounts (a rate of 0.0000412 no longer reads 0.0000), and the import preview shows the rate the import itself computed, or the rate of the new amounts once you change one.
- FX pair page: when a newly added pair is opened before its rates arrive, the comparisons now appear once the first sync ends, without «Reload».
- The CSV file of exchange rates that the app exports can be imported back as it is: its "base" and "quote" columns give the direction.
- The Central Bank of Kenya shows its logo again.

#### 🧮 Lots analysis

- The lots analysis no longer fails when an asset is bought and transferred out the same day.
- Lots analysis: for assets quoted per more than one unit (such as bonds quoted per 100 nominal), the purchase, sale and split prices in the price chart's tooltips, the opening price in the custody chart's tooltip, the lots table's opening price and the lot detail's opening and closing prices now read on the same scale as the market price. In privacy mode the custody chart shows a lot's opening price, as the other lot views do; value and cost stay hidden.
- **Lots analysis, «Lot life & custody», dark theme**: the text on the bar of a lot you still hold can now be read whatever the broker's colour: it was white even on yellow or light green.
- Lots: a dividend or interest paid after you sold the whole position goes to the lots you held on the last day, instead of staying unallocated with a warning, when it is paid within 90 days of that day; the taxes and fees that belong to it follow it.
- Lots analysis: the tooltips of the WAC chart show the same quantities and unit cost as the lots table, also after transfers and splits across several brokers.
- Lots analysis: the return of the selected lots is the same in the table and in the comparison chart; an airdrop shows its gain in money, not a percentage, and a selection shows it apart from its return; a lot with an unknown cost shows no gain, and says why.
- Lots analysis: with many purchases of the same asset (a monthly plan of several years), the other pages keep answering while the analysis is computed, instead of waiting for seconds; it also needs less memory.
- **Lots analysis, price chart**: the line and the bubbles of each broker can now be told from the background: in the light theme they were almost as pale as it, in the dark one two brokers were too dim.

#### 📉 Risk Analysis

- Risk and return chart: the dashed line now takes its starting rate and its slope from the same answer as the dot it runs through. With a benchmark you do not hold, it can start at a different rate than before for a moment after you change the risk-free rate.
- Risk Analysis, «How did each one move?»: the «Gains / losses» ratio and the «Extreme days» now use the decimal and thousands separators of your language.
- **Risk Analysis, «Distribution of daily returns»**: the bars of ordinary days can now be told from the background, in both themes.
- Risk Analysis: the volatility, Sharpe ratio and drawdown of a portfolio now read its return on the days the assets you held **then** were quoted, not only those you hold today. A return of −100% or less no longer blocks the whole tab: only the figures that need it are unavailable.
- **An asset you still hold with a price of zero** no longer makes the whole risk page fail, nor the risk indicators on an asset's chart. That asset is left out of the measures on single assets, with the reason, and everything else answers; the measures of the portfolio's history still count that day. A price of zero can only come from version 1.2 or earlier: if it is a mistake, correct it on the asset's page and the asset comes back.
- **Risk measures of the portfolio's history** no longer lose the days of an asset you still hold when it is left out of the measures on single assets, for example because its latest prices have no exchange rate to your currency.
- Risk API: the portfolio optimisation gave a wrong yearly return and volatility when the assets held had changed during the period and are quoted on different days.
- Risk tab of a broker without movements, or with only assets that have no price: «Am I as diversified as I think?» now says the history is insufficient, instead of saying that the calculation failed.
- Assets page's Correlation tab on a phone: the list that adds assets no longer opens partly off the screen, with its search box and names cut.
- Risk on a phone, «What if…?»: the button that replays the period where every asset has a price now stays inside its box, on two lines when needed.
- **The end of the period in the risk measures**: when the portfolio's value moved after the last price of what you held (a sale, interest, a fee, a new exchange rate), the measures left that move out and could show a different return from the Dashboard. They now count it. If that move is a loss of the whole capital, they show «—», as they do for any such loss.
- **The comparison with a benchmark**: after you sold an asset, or with cash alone, some days were left out, so your return there could differ from the Dashboard, and a sale could change the beta and correlation of the months before it. Those days now count, with the benchmark at its last price. A benchmark in another currency starts from the exchange rate of the period's first day.
- Risk Analysis, table of «Am I being paid for this risk?»: the rows of the portfolio and of the benchmark now light up under the pointer, like the others.
- Correlation tab of the Assets page, «How much did each of these hurt?» and «How did each one move?»: the small line under a figure, with its dates and its duration, wraps in its cell instead of being cut.

#### 🎯 Portfolio rebalancer and PAC allocator

- Portfolio rebalancer: copying your positions no longer raises one unexplained tax warning per position.
- **Stopping a calculation:** the button reads «Stop the calculation», and the page says that stopping ends the calculation, instead of saying that the server may finish anyway.
- **Portfolio rebalancer: a false «Proven optimal».** The plan could stop short of the closest one and still read «Proven optimal», above all with «Target first» on large amounts, but also on ordinary portfolios. It now gets closer to the target; a few plans are proven less often.
- **PAC allocator: a false «Proven optimal».** The plan could stop short of the best one and still read «Proven optimal»: with «Target first» also on ordinary PACs, and on very large orders. With «Target first» and orders by amount, from about €100 up, a «Proven optimal» is now confirmed by a second proof; when that proof finds a better plan, you see the better plan, as «Local optimum». A few plans are proven a little less often.
- **Very large scenarios:** when a scenario is too large to calculate, the steps now say so, instead of saying that the calculation is not affected.
- **When the server stops or restarts during a calculation,** the plan already shown stays, and a first calculation says that the service is not available and offers to retry. The server also stops sooner.
- **Today's figures on large portfolios:** with many assets and brokers the steps could lose today's values, weights and gains, because their calculation ran out of time. It is now much faster. A busy server no longer makes them disappear either.
- **Scenarios with many assets:** you can plan more assets, brokers and classifications at once, and a large plan no longer ends without a result because it was too big to send. With one broker and no classifications, the PAC now takes about 310 assets instead of about 210.
- When the connection is too slow to send a scenario, or a calculation runs out of memory, the message now says so and what to do.
- A plan no longer pays one extra commission when a cash goes above its target.
- **PAC allocator: cash the plan cannot move buys nothing.** It no longer buys an Asset with a 0 % target using that cash. When only that cash could meet a minimum or a maximum, the page says that there is no solution with these limits, instead of stopping with an error.
- The cash left at the end of a plan, under the cash table, also counts the money the plan cannot use: before, the total could read 0 €.
- **Plans exactly on a limit:** close to a minimum or a maximum, the plan could buy one share too few or too many and still read «Proven optimal», with an asset you can buy at several brokers or with more than €10,000 in one account.
- When the money was enough to the cent, the plan could buy one share too few and still read «Proven optimal».
- **Large amounts:** with a lot of money to invest, the calculation sometimes ended without a plan although there was one.
- **Exchange rates that do match:** the planner could refuse rates saved by LibreFolio as inconsistent with one another, above all with currencies such as the yen, the won or the rupiah. The cause was only the last decimal of a saved rate. It now accepts them.
- With money or assets in another currency, the Targets step said an exchange rate already saved was missing: it now reads it at once.
- PAC allocator and Portfolio rebalancer: a list of your Brokers that cannot be loaded is no longer read as «you own no Broker». The copy windows, the Assets and FX steps and «Calculate plan» now say that it could not be loaded.
- **Copied distribution, «Use as target»:** the plan now also asks before replacing a target you typed that is not a readable number. Before, it replaced it without a word.
- **PAC allocator and Portfolio rebalancer: they could stop answering.** In Docker, stopping a calculation or closing its page while it was looking for the best plan could leave its place on the server taken for good. After two of them, both tools said that the service was not available, to every user, until LibreFolio was restarted. The place is now free again at once.

#### 🤖 AI Export

- AI Export: the share of a total of zero is reported as not available, an aggregate return is left out when a broker is missing, and FX balances are exact.
- AI Export: a user who owns no broker sees, before the click, which choices need a broker of their own and why; those choices stay in the list, turned off.
- AI Export gives a bond's price as quoted (per 100 of nominal), like its price history.
- AI Export's income total counts the income it can convert, as the Dashboard does, and names the missing exchange rates.
- AI Export lot summaries show the fees, taxes and income recorded on an asset when no lot was open.
- A closed lot no longer shows a tiny unrealized result in the prompt.
- AI Export of a currency pair no longer fails when a linked position has no known value: it lists that position and gives the total of its currency as not known.
- AI Export of a currency pair no longer fails when an exchange rate is missing in the app: it gives the amounts in their own currency and tells the AI which rate is missing.
- **AI Export**: when the list of your brokers cannot be read, for example because the connection drops, the choices stay on. Before, they turned off and the page said that you own no broker.
- AI Export: several exports asked at the same time no longer fail together. The server prepares them one at a time, and the page waits up to 90 seconds instead of 30; when it takes longer than usual, the panel says so.

#### 🖥️ Interface and accessibility

- Links to the guide now open in the language of the interface, also when it was never chosen by hand and follows the browser's.
- «Copy cell» and «Copy row» taken while a figure is still moving now copy its final value, not a number seen on the way.
- The calendars that pick a date or a date range now always stay on the screen, on a phone too; if one is taller than the screen, it scrolls.
- Choosing a month from the list in a calendar now changes the month instead of closing the calendar, and the calendar no longer covers the list.
- **File sizes in tables.** After a language change, the unit of a size column («MB», «Mo») changes with it.
- On a phone, a wide table with no rows now shows its message: the message, and the loading indicator, stay inside the card instead of being centred out of sight.
- On a phone, an asset's profile now reads in full: figure names wrap inside their card, the names under «Asset enrichers» are no longer cut, and «Latest changes» shows its page selector only when there is more than one page, so it no longer covers the rows.
- **A broker list that cannot be loaded is now said on screen**, with **Retry**. The Dashboard and the Brokers page no longer look like an empty account, and the pages that still show data say it may be incomplete.
- **Broker page, Info tab**: the account state («Active» or «Closed») is shown in your language.
- The lighter text is now easy to read also on a selected row, on a grey badge and on a panel under the pointer, where it was too faint.

#### 📈 Charts

- Percentage view: a chart whose first value is 0 no longer shows raw values on the % axis; candles and signals leave a gap, as the price line already did.
- **Legends**: the names in use are now stronger in every chart, and one you switched off is always fainter than them. In the dark theme it was brighter in some charts.
- Asset page: when the prices of another period or currency cannot be loaded, the previous chart no longer stays on screen as if it were the new one. The page says the prices could not be loaded, and shows only what it already has of the period you chose.
- Asset page: the currency beside the price is now always the price's own, also while another currency is loading or when the exchange rate is missing.
- The buttons drawn over a chart (line or candles, absolute or percentage, candle width) were faded and hard to read, always so on a phone, which has no pointer to hover with. They are now fully opaque.
- **Dark theme**: in a long legend of a chart, the arrow you can press now stands out from the one that goes nowhere (it was the other way round), and the page number can be read. On the candles, the date and the price at the ends of the cross take the theme's colours.
- **«Your Positions», Map, dark theme**: the names of the assets and of the groups can now be read on every tile and header.
- **«Share Broker»**: a percentage of the half ring that falls on a neighbour's slice can now be read.
- **Lots analysis, on a phone**: the «Weekly» label no longer covers the first name of the legend in the price and comparison charts.
- **Signals with an axis of their own (RSI, MACD, OBV…)**: the name of the axis no longer covers the last date, and the figure of a highest or lowest value read from the data no longer hides under the buttons.
- **«Your Positions», Period, bars view**: an amount so small that it is written as zero is no longer green or red.
- **Coupons, on a phone**: the line of today no longer cuts the names of the rows and the rate.

#### 🗂️ Files and storage

- A price, event or exchange-rate file downloaded just after midnight is no longer named with the previous day's date.
- The Files page and a broker's imported files: a preview that fails now says so in your language.
- In the file preview, a zoomed image can now be moved with the arrow keys, not only by dragging it.
- When the spreadsheet preview cannot draw its grid, it now shows the plain table instead of retrying without end and freezing the page.
- **Upload areas** (Files page and «Import Files» window): after renaming or cropping a file, taking another one off the list could put «Restore original» on the wrong row, and pressing it overwrote that file with a different one. Each file now keeps its own «Restore original», and none is left once the list is cleared or sent.
- **Files page, uploading files**: when an upload failed half way, the files not sent disappeared from the upload area and those already received did not show in the list. The files not sent now stay, so «Upload» sends only them; those received leave the area and appear in the list. After a change of tab, «Close» no longer asks about files that are not listed.
- **Files page, uploading broker reports**: after an upload that failed half way, pressing «Upload» again sent once more the reports already received. A report received now leaves the window, the others keep their broker, and sending them again keeps them in the same report set. While they are being sent, the window shows it and cannot be changed or closed.
- **Files page, broker report upload errors**: an error other than the space limit was written on the page, hidden behind the window. It is now shown inside the window, with the reason the server gives when there is one, instead of the technical words of the request. A list that cannot be loaded, a file upload and a deletion that fail now show the reason the server gives too, when there is one.
- **Files page, deleting a file from its card** (**Show as cards**): one press on the bin deleted the file for good. It now asks first and names the file, as the list does.
- **Files page, the space bar**: in the dark theme the **Database** part and its dot could hardly be seen, and **Other LibreFolio files** looked like **Broker reports**. **Database** is now violet and **Other LibreFolio files** grey, in both themes, and the dot of **Free** in the list below the bar has an outline.

#### ⚙️ Settings, plugins and accounts

- The welcome page and the intro tour no longer follow a crafted return link to another site.
- When the browser refuses to store data, the theme you choose now applies and holds for the visit, and your settings no longer go back to the default ones.
- Settings, «About»: the system report now names the language you are using, also when you never chose one; it used to say English.
- The scheduler log now says when it could not be loaded, instead of looking empty or still showing the previous period.
- **A failed sign-out no longer looks like it worked**: if the server cannot be reached or refuses, you stay signed in and a message asks you to try again, instead of landing on the login and being let back in.
- When a password change failed, the app wrote the current and the new password in the browser's developer console, since 1.2.0. It no longer does. If you shared a copy of that console, change your password.
- A broker's share chart is drawn also when an owner has an avatar taken from another site.
- **The limit on wrong passwords holds for attempts sent at the same moment.** Many wrong passwords sent together could all be checked, past the limit of 10. Now each one counts before it is checked, at the sign-in, the password and email changes and «send the link again».
- On a phone, the email address and the date of an account stay inside its row in the **Users** tab, and a settings list near the bottom of the page opens upwards.
- **Preferences**: when the server refuses to save, the page says why, instead of «Request failed with status code 403».
- **Global Settings**: here too, a refusal of the server now says why, instead of a technical message such as «Request failed with status code 400».
- While you choose an icon or an avatar by its address, the site that holds the picture is no longer told which instance asks for it.

#### 🐳 Docker, backups and documentation

- A power cut during a backup or a restore check no longer leaves its progress state empty or half written.
- A server started with several workers on a new database no longer stops by itself a minute later: one worker creates the database, the others wait for it.
- A \`dev.py\` command typed as root inside the container (\`docker exec\`, \`fly ssh console\`) now runs as the owner of the data folder, so the files it creates stay writable by the app. \`LIBREFOLIO_ALLOW_ROOT=1\` keeps root on purpose; \`dev.py backup\` keeps switching by itself after reading its secret files.
- **Idle suspension on Fly.io works.** With \`LIBREFOLIO_IDLE_SUSPEND_MODE=fly\` the machine never suspended itself: the server had no permission to use the socket on which it asks Fly to do it, and the log only said \`connection\`. The image now gives the server that permission at every start. If you already use this option, update the image and restart: nothing else to change, as long as the container starts as root, the default. Where the permission is missing, the log now says \`permission_denied\`. Keep one Fly app per instance.
- The automatic clean-up of old backups also counts the hours the computer sleeps: an instance awake only for a few minutes a day no longer puts it off for weeks.
- The automatic clean-up never deletes the latest backup with a sound database.
- Confirming again a restore that already waits no longer says that its check expired.
- \`backup pending\` says which file has the wrong owner, and the command that puts it right.
- **Backups on a phone.** The kept backups' title stays readable and its buttons stay inside the card; the Files page's buttons are no longer cut off.
- The space a backup needs is no longer underestimated with many small files or long file names.
- **Kept backups.** Dates and badges are shown whole; when the table is wider than its card, it scrolls sideways inside it.
- A new installation whose very first start is interrupted while it creates the database no longer stays unusable: the next start creates it again. LibreFolio does so only when the database holds nothing but its own default settings; otherwise it leaves it as it is, and the log says what to do.
- After **Restore and restart**, a restore that is still waiting says so, instead of «The restore did not go through».
- When the state of a restore cannot be read, \`backup pending\` prints a command that restores the safety backup as it is.
- In the restore report, the two fields of **Check a password before you restore** now line up when they stand side by side.
- **A kept backup whose details cannot be read no longer blocks the others.** When the file with its details, \`state.json\`, was damaged in a certain way, the list of backups failed to load, the automatic clean-up stopped, and LibreFolio did not start while a restore was waiting. That backup is left out of the list and stays on the disk; the others work as usual.

#### 🛠️ Server, API and command line

- **\`./dev.py db\` works on the database it names**: with \`LIBREFOLIO_TEST_MODE\` on, or with \`.env\` and the shell set differently, \`db create-clean\` could delete one database and create another again.
- **\`./dev.py db\` commands and a starting server no longer change the same database together**: \`db upgrade\` waits for the server's migration to end; \`db downgrade\` and \`db create-clean\` refuse and change nothing.
- **Managed instances: \`user reassign-owner\` also reopens an instance whose restore could not give the owner an account.** The page «The owner's account is not ready» stayed after it, because the restore still held the refusal: now a restart is enough.
- **The owner's account after a restore: \`backup pending --recover owner\` takes the account that has the owner's address** when the one chosen at the restore is no longer there. Before, it tried the missing one again, for nothing. The line of \`backup pending --json\` says it with \`owner_changed\`.
- **Managed instances: a second restore no longer reopens an instance that waits for its owner.** Confirmed over a restore whose owner has no account yet, then dropped or undone, it left the instance open, and nobody gave the owner an account. Now LibreFolio stays closed, and \`backup pending\` says again what the owner needs. Until the second restore ends, \`user reassign-owner\` is refused.

### ⚠️ Breaking changes

#### 📥 Broker imports

- **Bitvavo, Coinbase and Charles Schwab imports (🧪 Beta)**: the amount of an operation no longer includes its fee, which was also imported as a separate Fee row and counted twice; the fee is now linked to its operation. If you imported one of these files before, delete those transactions and import the file again.
- **Avanza, Swissquote, BUX and Freetrade imports (🧪 Beta)**: a courtage, a cost or a dividend tax shown by the file is now a Fee or Tax row of its own, linked to its operation, and the amount of the operation no longer includes it (Avanza rows in SEK; Swissquote buys, sells, deposits and withdrawals; BUX and Freetrade dividends). Your cash was right. To get the new rows for files you already imported, delete those transactions and import the files again: importing them again without deleting adds those operations a second time.
- **Swissquote and Avanza (🧪 Beta)**: charged interest saved as interest received, and a sale that cost more than it brought in, stay as they are; importing the file again adds the right rows beside them. Delete those transactions first, then import again.
- **Freetrade**: in new imports, the Stamp Duty and FX Fee of a buy or sell become a TAX and a FEE linked to the trade, and the trade amount no longer includes them. Transactions imported before are not changed.
- **Crédit Agricole 2.2.0**: to get the history before your account export, delete the broker's Crédit Agricole transactions and import again.
- **Rabobank and Saxo (🧪 Beta)**: an amount imported with its sign turned round stays as it is: for example a reversed dividend saved as a dividend received, a credit saved as a Fee or, for Rabobank, interest charged saved as interest received and a dividend tax saved as a dividend. Delete those transactions first, then import the file again: Rabobank's interest and dividend tax come in right; every other such row, of either broker, is listed in a warning, for you to add by hand.
- **Saxo (🧪 Beta)**: a quantity such as \`1,250\` imported as 1.25 stays as it is, and importing the file again adds the right row beside it. Delete that transaction first, then import again.

#### ⚙️ Settings, plugins and accounts

- **Other pages can no longer show LibreFolio in a frame**, such as a Home Assistant dashboard. To keep doing it, add that page's address to \`LIBREFOLIO_FRAME_ANCESTORS\`.

#### 🛠️ Server, API and command line

- Every on/off setting now reads the same values as on: \`1\`, \`true\`, \`on\` or \`yes\`, in any case, spaces around ignored. \`LIBREFOLIO_TEST_MODE\`, \`LIBREFOLIO_DISABLE_DONATION_POPUP\` and \`LIBREFOLIO_DISABLE_WHATS_NEW\` set to \`on\`, or with spaces around, are now on; a scheduler switch stored as \`1\`, \`yes\` or \`on\` now turns the scheduler on.
- Transactions API: the validation code \`decimalPlacesExceeded\` is gone (no value is refused for its decimal places any more), and an event's refusal details lose \`max_decimal_places\`.
- \`GET /api/v1/transactions/types\` no longer carries \`validation_codes\`, nor the \`split_into\` and \`pair_field_constraints\` of each type.
- Cost-preview answers (\`wac_results\` and the preview) no longer carry \`asset_price\`, \`asset_price_stale\`, \`asset_price_missing\`.
- \`POST /api/v1/risk/query\` no longer returns fields no screen reads: in \`RiskContributionItem\`, \`marginal_contribution\` and \`component_contribution\`; in \`RiskStressOutput\`, \`replay_range\`; in \`RiskStressImpact\`, \`return_source_asset_id\` and \`metadata_fallback\`; in \`RiskStressBucketAudit\`, \`candidate_bucket_ids\`, \`bucket_shock\` and \`shock_contribution\`; in \`RiskStressConfiguredBucketImpact\`, \`applied_asset_count\` and \`asset_exposure_total\`; in \`RiskComparisonOutput\`, \`series\`; \`horizon_days\` in \`RiskVarCvarOutput\`, \`RiskAssetSetVarCvarOutput\` (and \`horizon_observations\`) and \`RiskSimulationOutput\` (and \`terminal_volatility\`); in \`RiskAssetSetDrawdownOutput\`, \`available_start\`, \`available_end\` and \`calculation_basis\`; in \`RiskWarning\`, \`degrades_result\`; in \`metadata.historical_replay_audit\`, \`proxy_count\`, \`excluded_count\`, \`missing_history_policy\` and \`proxy_series_usage\`. The calculation is unchanged.
- \`GET /api/v1/risk/scenario-catalog\` no longer returns \`status\`; entries and warnings lose \`source_file\`; scenarios lose \`schema_version\`, \`tags\`, \`editable\` and \`limits\` (a shock also \`allowed_dimensions\`) and the replay default \`missing_history_policy\`; geographic groups lose \`members\` and \`schema_version\`.
- \`GET /api/v1/risk/catalog\` no longer returns \`name_i18n_key\`, \`description_i18n_key\`, \`output_kind\`, \`parameters_schema\`, \`min_observations\` and \`algorithm_version\`.
- \`DataQualityReport\` (portfolio report): \`missing_price_assets\`, \`missing_fx_pairs\`, \`stale_prices\`, \`incomplete_nav_ranges\`, \`incomplete_book_value_ranges\`, \`incomplete_allocation_ranges\`, \`incomplete_valuation_ranges\`, \`carried_forward_price_asset_ids\`, \`carried_forward_fx_pairs\`, \`unresolved_fx_pairs\`, \`unusable_assets\`, \`in_transit_cost_basis_warnings\`, \`share_mismatch_warnings\` and \`warnings\` are gone; the problems stay in \`issues\`, and the status in \`data_quality_status\`.
- \`PortfolioSummary\` (portfolio report): \`broker_nav_value\`, \`in_transit_market_value\`, \`in_transit_book_value\`, \`book_value\`, \`period_unrealized_gain_loss_start\`, \`period_unrealized_gain_loss_end\`, \`mwrr_period_days\`, \`missing_fx_pairs\` and \`missing_price_assets\` are gone.
- \`PortfolioHolding\` (portfolio report): \`valuation_reference_date\`, \`valuation_reference_unit_price\`, \`valuation_split_adjusted\`, \`missing_fx_pair\` and \`price_change_1d\` are gone.
- \`PortfolioReportMetadata\` (portfolio report): \`requested_date_from\`, \`requested_date_to\`, \`allocation_dimensions\`, \`group_by\` and \`included_features\` are gone.
- Yield on Cost provenance (portfolio report): \`YieldOnCostProvenance.gross_income_transaction_count\`, \`YieldOnCostProvenance.net_zero\` and \`YieldOnCostFxProvenance.requested_date\` are gone.
- \`GET /api/v1/ai-export/catalog\` no longer returns \`applicability_code\` in its dataset and analysis entries.
- \`POST /api/v1/ai-export/snapshot\` no longer returns \`stats\` (\`dataset_count\`, \`section_count\`, \`serialized_characters\`, \`serialized_bytes\`, \`estimated_tokens\`, \`token_estimation_method\`), nor \`meta.warmup_policy\` and \`meta.earliest_calculation_date\`.
- \`POST /api/v1/portfolio/lots/analysis\` refuses \`CUSTODY_HISTORY\`, \`PRICE_HISTORY\` and \`PERFORMANCE_HISTORY\` with a 422, and its answer no longer has \`custody_history\`, \`price_history\` or \`performance_history\`. \`EVENT_HISTORY\` gives every custody row in \`lot_events\`; \`MARKET_PRICE_HISTORY\` gives the asset's price line.
- Assets API: fields no screen reads are gone: \`FAEnricherInfo.terms\`; in \`FAProfileChange\`, \`previous_user_id\` and \`user_id\`; \`FAProfileForgetResult.deleted_count\`; in \`FAProviderInfo\`, \`supports_meaningful_volume\` and \`volume_kind\`; \`FAProviderRemovalResult.deleted_count\`; \`FAProviderImpactSplit.event_id\`; \`FAProviderSearchResponse.total_results\` (the SSE \`done\` event keeps it); in \`FAPricePoint\`, \`original_open\`, \`original_high\` and \`original_low\`; in \`FAAssetMergeResponse\`, \`source_asset_id\` and \`target_asset_id\`.
- Admin, settings and system answers no longer carry 27 fields no screen reads: \`required\` of the owner choice; \`backup_origin\`, \`backup_revision\`, \`head_revision\`, \`foreign_key_violations_before\` and \`foreign_key_violations_after\` of a restore check; \`confirmed_via\` of the admin's restore status (the hosting panel still shows these); \`completed_at\` and \`skipped_at\` of onboarding; \`updated_by\` of the global settings; \`last_duration_s\`, \`last_items_ok\`, \`last_items_err\` and \`last_items_deferred\` of a scheduler job's state, and \`asset_id\` of its log items; \`available\` of \`email\` in \`GET /api/v1/system/instance\` (\`links\` stays); \`reason\`, \`job\`, \`since\` and \`last_finished_at\` of \`GET /api/v1/system/price-refresh\` (\`state\` and \`last_refreshed\` stay); \`csv_delimiter\` of a file preview; \`language\` of the currency list.
- The PAC allocator and Portfolio rebalancer Tools now serve contract \`2.1.0\`: a request that names \`2.0.0\` is refused; its parameters stay valid, except \`exposures\`: they are now grouped by dimension and source, and category names go in \`exposure_labels\`. Their results no longer carry fields no screen reads: \`deployment\`, with the code \`allocation.deployment_omitted\`; \`solution_id\` and \`solution_kind\`; \`message_key\` of an issue; \`buffer\` of a buy; \`rounded_postings\` and \`valuation_amount\` of a rounding top-up; \`shortfall\`, \`physical_reserves\`, \`economic_losses\`, \`rounding_bound\`, \`identity_delta\` and \`trapped_loss\` of \`accounting\`; \`uninvested\` of \`plan_accounts\`; \`target_distance\` of the Portfolio rebalancer's \`score\`; \`sense\`, \`tolerances\` and \`ordered_keys\` of the stages. In \`POST /api/v1/portfolio/allocation-source\`, \`requested_sections\` and \`source_revision\` of the answer's \`snapshot\`, \`allow_cash_overdraft\` and \`allow_asset_shorting\` of a broker, \`wac_id\` and \`fx_evidence\` of an average cost, and \`message_key\` of an issue are gone too.
- \`POST /transactions/commit\` and \`/validate\`: in \`updates\`, a \`description\` or \`tags\` sent as \`null\` or empty now clears the saved value; before, it was ignored. To keep a value, leave the field out. On a linked pair, clear both rows in the same request.
- Tools API: the issue code \`pac_allocator.cash_weight_unsupported\` is gone; \`pac_allocator.cash_weight_trapped\` and \`pac_allocator.cash_weight_unreachable\` say which cash target the PAC refuses. In a PAC result, a \`cash_rows\` entry with a weight has the Portfolio rebalancer's form.
- Risk API: with \`asset_ids\` on a portfolio in \`historical\` mode, the KPIs, VaR, drawdown and comparison are now measured on what those assets were really worth day by day, the ones sold since included, instead of on today's weights (\`return_basis\` is \`twrr\`). When the value of those assets is not known on some day, these four answer \`undefined_metric\` with \`first_unknown_day\`. \`slice_assets_not_held\` and \`sliced_asset_ids\` can differ from one measure to another.
- Risk API: \`asset_risk_return\` also answers in \`historical\` mode; for a portfolio it returns only the portfolio's point, with no asset points.
- \`POST /api/v1/ai-export/snapshot\`: the components \`portfolio.risk_concentration\`, \`portfolio.tail_risk\` and \`portfolio.recent_volatility\` go to version 2. \`portfolio.tail_risk\` now has \`rows\`, one per \`measured_on\` (\`portfolio_history\`, \`todays_holdings\`), which hold the figures, the status and the measured window; \`mode\` is gone. In \`portfolio.risk_concentration\`, \`portfolio_volatility_ratio\` is now \`todays_holdings_volatility_ratio\`. In \`portfolio.recent_volatility\`, the four \`portfolio_*\` figures moved into \`portfolio_rows\`, \`windows\` has six entries, not four, and \`measure\` (\`portfolio\`, \`holdings\`) is now \`measured_on\` (\`portfolio_history\`, \`todays_holdings\`, \`each_holding\`), and \`status\` and \`mode\` are gone.
- \`GET /api/v1/users/account-links\` no longer returns \`user_id\`, \`created_by_user_id\` and \`used_by_user_id\` (the usernames stay); the account deletion preview no longer returns \`user_id\`; \`GET /api/v1/users/over-limit\` no longer returns \`waiting_accounts\`; the results of \`DELETE /api/v1/brokers\` no longer return \`deleted_count\`.
- FX API: the answers of \`DELETE /api/v1/fx/currencies/rate\` no longer carry \`existing_count\`, and those of \`POST /api/v1/fx/providers/routes\` no longer carry \`error_count\`.
- Broker import API: file answers no longer carry \`parsed_plugin_version\`; \`GET /api/v1/brokers/import/plugins\` no longer returns a plugin's \`plugin_version\` and \`supported_extensions\`, nor a report role's \`multiple\` and \`must_cover\`; the role status of a set preview loses \`multiple\`; an asset notice of a parse loses \`transaction_indexes\`; a duplicate match loses \`tx_date\`, \`tx_quantity\`, \`tx_cash_amount\` and \`tx_cash_currency\`, and its candidate \`tx_parsed\`.
- The server exits with status 78 when a restore made by 1.3 or 1.4 was left half way, and touches nothing: start once the version you used before.
- \`./dev.py backup pending --recover previous\` sets the unreadable state aside and moves no data.
- In \`./dev.py backup pending --json\`, \`safety_copy\` is about the safety backup of that restore, no longer about \`.restore/previous/\`.
- **\`dev.py backup restore\` restarts LibreFolio at once**, also with \`--yes\` in a script: everybody is stopped while the restore is applied. The command waits for the outcome, five minutes at most. Exit code 0 means that the restore was applied, or that LibreFolio is stopped or blocked and the restore waits for its next start; 1, that it was not applied; 6, that it is confirmed but not applied yet, and needs a look. \`--yes\` alone never allows deleting backups: when the safety backup may need their room, nothing is restored unless you add \`--allow-removing-backups\`. Before, the restore waited until you restarted LibreFolio yourself: remove that restart from your scripts, and schedule them for a moment when nobody is working. With LibreFolio stopped, the restore still waits for its next start, 24 hours at most.

## [1.4.0] - 2026-12-14

**LibreFolio 1.4 «Navigator»** is the release about what you own: what is inside each asset, how your portfolio is spread, and how to bring it back where you want it.

- 🧬 **Asset profiles**: a new Profile tab on every asset, with its key figures, identifiers, countries and sectors, read by enrichers (ESMA, Borsa Italiana, CoinGecko) and kept with the history of each data item.
- 📊 **Allocation**: a new tab on the Dashboard and on every broker's page, to look at your portfolio by Sector, Area, Type or Asset, on just the part you choose.
- 🎯 **Portfolio rebalancer**: a new tool that brings a portfolio you already hold back towards its target weights, using how your broker takes orders, with minimum and maximum limits (in the PAC allocator too).
- 🪙 **Crypto**: CoinGecko prices, a «Reward» type for staking and airdrops, and new Revolut X and Deblock imports.
- 💱 **Exchange rates from 20 more central banks**, from Banca d'Italia and the Bank of Canada to the Reserve Bank of India and Banco de México.
- 📉 **Risk**: your own risk-free rate, a rates-up-or-down test for bonds, *How does it move?* and risk columns in the asset list.
- 🤖 **AI Export**: two new Dashboard analyses, Protection Strategies and Market Regime.

### ✨ Added

#### 📥 Broker imports

- **Revolut X** statements import with the Revolut importer: buys and sells with their fee, staking rewards as rewards (their value is asked, and «Fill from price history» proposes the day's close), and Stake/Unstake rows left out with a note, since the coins stay yours. Revolut X's day-first 24-hour dates are read, and rows close to midnight are listed, because the file does not say its time zone.
- **Deblock** (alpha): a new importer reads Deblock's monthly crypto transactions CSV. Crypto bought with euros is imported with its processing and gas fees linked to the buy, and incoming crypto transfers as coins received. Any other row (withdrawals, sales, staking, metals) is listed with a link to open an issue, so a real file can teach the importer.
- Trade Republic: imports the new «Transaction export» CSV (profile › Account statements › Transaction export), also when re-saved by Excel: buys and sells of funds, stocks and crypto with their fee and tax, interest with its withholding tax, stamp duty, tax refunds as interest, dividends and transfers. The importer is no longer in beta, and its guide shows how to download the file. Rows of another account, such as a child's account, are left out with a note: export that account from its own login. Thanks to [valeriomicacchi-cpu](https://github.com/valeriomicacchi-cpu) for the real export behind it.
- **XTB: History report import (Excel).** The XTB plugin reads the \`.xlsx\` report XTB generates today on desktop and in the app (History → Export → New report), as it is: purchases, sales, deposits and the other cash operations of the *Cash Operations* sheet, booked in the account currency named in *Open Positions*. The transfers between the *My Trades* and *Investment Plans* sub-accounts are left out, and a note tells you when the report starts too late to hold your open positions. The guide shows how to export it, on desktop and on mobile. Each amount keeps the sign XTB writes: a positive *Withholding tax* is tax given back, imported as Interest «Tax refund» so it counts in your gains, and a row whose sign does not fit its type is left out and listed in the warning. (#86)

#### 🧾 Transactions and linked charges

- Transactions API (issue #25): a FEE or a TAX can be linked to the transaction it belongs to (a Buy, Sell, Dividend, Interest, Deposit or Withdrawal of the same broker and asset). \`POST /api/v1/transactions/validate\` and \`/commit\` take \`ref\`, \`parent_ref\` and \`parent_transaction_id\` on creates, and \`parent_transaction_id\` (0 to unlink) or \`parent_ref\` on updates; \`GET /api/v1/transactions\` returns \`parent_transaction_id\` and \`charges_count\` and takes the filters \`parent_ids\` and \`without_parent\`; \`GET /api/v1/transactions/types\` gives each type its \`charge_role\`. A transaction with linked charges is deleted only together with them, or with them unlinked, in the same batch.
- **Linked charges** ([#25](https://github.com/Librefolio/LibreFolio/issues/25)): a Fee or a Tax can be linked to the transaction it was paid for — a Buy, Sell, Dividend, Interest, Deposit or Withdrawal of the same broker and asset — and stays a transaction of its own.
  - **In the form**: a parent has a «Linked charges» section to add a new charge, link an existing one («Link an existing charge…»), unlink it or delete it; its total becomes «Total charged» or «Net received» with the charges counted in, one figure per currency. A charge shows the transaction it belongs to under «Linked to», with «Link to a transaction…» and «Unlink». «Open» moves between a parent and its charges in the same window; in the bulk editor it also reaches rows not saved yet, and «Unlink» works on them from both forms. When a change of type ends a link, the window shows the type before and the new one with their logos, the whole group (the transaction and all its charges) and what each button does. When a change of broker or asset leaves a saved transaction behind, the window shows the field before and the new one, the whole group, and who leaves and who follows the change.
  - **In the Transactions table**: charges fold under their parent, behind an «N charges» badge; the 🔗 of a charge goes to its parent. Select a transaction and some free charges and «Link» them, on the Transactions page and on a broker's Transactions tab; a disabled «Link» says why, also on a phone tap or from the keyboard. «Unlink the charges» on the same bar takes the linked ones among the selected rows and asks before saving. The «Link the charges» window shows the rows «Before» and the group they make «After», with the charges the transaction already has. The «Unlink the charges» window shows each whole group: the transaction, the charges you are unlinking and those that stay linked.
  - **Deleting a parent with charges asks first**, on the Transactions page and on a broker's Transactions tab: «Keep the charges» (they stay, no longer linked) or «Delete all». In the bulk editor the same choice comes from «Mark for deletion» on a row or «Delete selected», and «Restore» on the parent brings its charges back. The window shows «The group» as a list, the type's logo, the type and the amount on each row, that fits a phone without scrolling sideways; in the bulk editor it marks the rows «already saved».
  - **In the bulk editor**: charges sit under their parent and are saved with it in the same batch; «Link» joins a selected transaction and its charges, also rows not saved yet; «Open» in a form brings the parent or the charge into the batch. Each charge under its parent has its own checkbox, as in the Transactions table, and «Unlink the charges» on the selection bar unlinks the ticked ones at once, saved with «Save all». A saved charge you unlink says «was under #id» and leads back to its parent: the parent's row says «loses N charges», or, when the parent is not in the batch, it appears as a grey row above the charge, for reading only and never saved.
  - **«Clone» keeps the structure**: cloning a transaction with linked charges also copies its charges, linked to the copy, each on its own date; cloning a charge on its own gives a free copy, not linked to anything, and its transaction is not cloned. In the bulk editor «Clone row» is back on a charge under its parent, with the same free copy. Removing the copy of a transaction from the batch also removes the copies of its charges you have not changed.
  - **The charges picker of a form sees the batch**: in the bulk editor, «Link an existing charge…» also offers the charges not saved yet and those unlinked there, by row number, and leaves out those marked for deletion or linked to another transaction there; picking one moves that row under the transaction.
  - **The transaction picker of a charge sees the batch too**: in the bulk editor, «Link to a transaction…» in the form of a fee or a tax also offers the transactions not saved yet, by row number, and leaves out those marked for deletion, paired or changed there; once linked, the charge and that new transaction move together, as a new group does.
  - **Broker and asset move together in a new group**: in the bulk editor, while a transaction and its linked charges are all new (copies from «Clone», charges added in its form, rows typed or imported), changing the broker or the asset of one of them changes the others too; so correcting the asset of a cloned buy brings its charges along, each keeping its own date. The form of a row of a new group says so under the broker. A row already saved cannot change broker or asset, so it does not follow: when a new transaction has charges already saved linked to it, or a new charge a saved transaction, changing its broker or asset first opens a window that names the saved transactions it would unlink, says why, and how to keep them together (clone them with the new values and delete the originals); «Cancel» leaves the old value.
  - **A change of type that ends a link asks first**: in the bulk editor, when a new Fee or Tax linked to a transaction becomes a type that is not a charge, or a new transaction with linked charges becomes a type that cannot have them (a pair type included), a window names the rows at the other end. «Unlink» changes the type and leaves them as transactions of their own (a new charge keeps the broker, asset and date it had); «Delete…», offered only when everything at the other end is new, removes that transaction or those charges from the batch; «Cancel» keeps the old type. The window for a change of broker or asset proceeds with «Unlink» too.
  - **A new charge whose group cannot follow it asks first**: in the bulk editor, changing the broker or the asset of a new charge whose new transaction also has saved charges now opens the window that names them; «Unlink» takes them out of the group and the transaction and its new charges take the new value. Giving an asset to a new charge of a new Deposit or Withdrawal opens the window of a change of type, with the same answers. A new Buy that becomes a Deposit or a Withdrawal takes the asset away from its new charges too.
  - **In the lots analysis**: a fee or a tax linked to a buy or a sell is charged to the lots that trade opened or closed, whatever its date, instead of being shared among the trades of its day; a tax booked days after a sale now lands on the lots that sale closed, where before it fell on the lots still open or stayed an orphan cost; a charge whose trade falls after the end of the analysis stays an orphan cost, with its own notice, until the analysis reaches that trade; a fee or a tax linked to a dividend or an interest is shared among the lots that earned it, and stays an orphan cost when no lot did. Only the net figures of the lots change; cost, average price and gross P&L stay as they are.
  - **In the import wizard**: when you split a Danske Bank or Crédit Agricole trade into the trade and its fee or tax, the fee and tax now arrive in the bulk editor linked to the trade, folded under it («N charges»), and stay linked once saved. A charge whose trade you leave out, or that is skipped as a duplicate, arrives as a row of its own; reimporting a file never links rows saved before.
  - **The import's last table shows the links**: in the import wizard's **Review**, a linked charge has **↳** before its type and sits right under the row it belongs to, which shows the «N charges» chip, as in the Transactions table; pointing at or tapping the charge's type names that row. The marks show what the import will keep: untick a row and its charges lose their **↳**, because they will arrive as rows of their own. Sorting a column lists the rows flat, and the **↳** stays.
  - **Open or close every charge of the page at once**: the head of the Transactions table's **Type** column has a button that opens every transaction of the page in view, or closes them when they are all open; on the Transactions page, on a broker's Transactions tab and on the Dashboard. Open charges no longer take room on the page: a page of 10 rows shows 10 transactions however many charges are open under them, so opening one never moves a transaction to the next page, and the item count counts the transactions.
  - **From the broker imports**: Fineco, Scalable Capital (also the overnight account) and Trade Republic (Transaction export) link each fee and tax to the trade, dividend or interest of its own row. Degiro links the costs of an order to its trade and the tax withheld on a dividend to that dividend; Crédit Agricole links the tax withheld on a coupon and the coupon detach fee to that coupon, and the capital gain tax to the sale of its day. A charge with more than one possible parent stays a row of its own. Danske Bank splits the commission out of a trade when quantity × price explains its amount, as a fee linked to the trade (a note lists those trades), and links the tax of a withdrawal to it. Directa links each commission, Tobin tax and capital gain withholding to the trade of its order reference, and any other withholding to the one dividend or coupon of its day and security. Interactive Brokers, Parqet, Trading 212, Revolut, CoinTracking, Delta and Relai, still in beta, link the fee and tax of a row to the operation of that row; the fee of a crypto deposit, withdrawal or reward stays a row of its own. Account fees, tax refunds and Trade Republic's tax optimisation stay rows of their own. A file you imported before is still recognised as already imported, as before, and the rows already saved are not linked.

#### 🪙 Rewards in kind (staking, airdrops)

- **Token rewards (staking, airdrops) as a transaction type.** A new type, «Reward», records units received as income in kind: it opens a lot at their value on receipt, and that value counts as income, as a dividend reinvested the same day would — no cash moves and no capital is added. Lots, average cost, income, Yield on Cost and the period's P&L read it. In the transaction form a Reward takes its «Value on receipt», prefilled from the asset's price history and always editable. The Dashboard's income view shows rewards as a series of their own, in magenta, and the lots charts mark them. In a broker's lots analysis, the selector «Where the rewards go» shows each reward as a lot of its own («Rewards apart», the default) or spreads it over the lots already open («Rewards in lots»); it appears only when there is at least one reward. In the Lots table, the lots opened by rewards at a broker gather in one row, «N rewards», with their sums; open it to see them one by one. A new Financial Theory page explains the Reward: what it records, why its value is income, and the two lots views. AI Export counts rewards in the dated income evidence, at their value on receipt with the units received, so its total matches the period's income. (#90)
  - The suggested value on receipt follows the date while you leave it as it is; if you change it, the link **Use the close of …** brings the close of that day back.
  - In the Lots table, a lot opened by a reward shows a **Reward** tag beside its date, and the number of lots is beside the title. In «Rewards in lots», a lot that took in rewards says how many, and opens on the list: the day, the **Reward** tag and the units the lot took.
- **Fill reward values from price history**: in the Bulk workspace, rewards imported without a value (Bitvavo and CoinTracking staking, the Generic CSV) can be filled in one click with «Fill from price history»: the asset's close of that very day, per unit, in the price's currency. Days with no stored price are left for you, and a count says how many were filled.

#### 📊 Dashboard and Allocation

- **A new «Allocation» tab** on the Dashboard and on every broker's page, between Positions and Risk ([#89](https://github.com/Librefolio/LibreFolio/issues/89)): look at only a part of your portfolio. Keep some classes (an ETF of stocks counts as Stocks), take the unclassified or «Other» part out of the 100%, or leave single assets out, and every percentage is computed again on that base — by Sector, Area (the world map coloured on your selection), Type or Asset. Three boxes show the base, what the filter leaves out and what is excluded, and add up to your net worth; the table gives each slice's share of the selection and of the whole portfolio, and a click opens the assets behind it; the History of the selection and a Class × dimension matrix of the whole portfolio (Class × Area, Class × Sector…), with your selection framed, come with it. The filters are remembered for each page, and the Dashboard's Allocation card has an «Analyze →» link to the tab. A broker's guided tour gains a step for it.
  - The filters have two levels: a class with its total opens on its asset types, each with its amount and its switch; a class kept in part shows a mixed switch, and the title of every panel has a switch for everything in it. **Unclassified** is all on at first, with **No data** and **Other** to switch off.
- Dashboard › Your Positions: «Global» or «Broker». With two brokers or more, a switch shows an asset held at several brokers as one row, in the Portfolio and Period views, their maps and the return chart (one line per asset); the Broker column shows the icons of every broker that holds it. Quantities, values, P&L and income are summed; percentages, average price and Yield on Cost are worked out from the sums, never averaged, and a sale keeps the cost of the broker that sold. The choice is remembered on each device. Thanks to Daneltones8 ([#80](https://github.com/Librefolio/LibreFolio/issues/80)).
- **Dashboard › Transactions works like a broker's tab**: **Uploaded Reports**, **View in Transactions**, the columns, **Import** and **Add Transaction**, the row actions, the selection bar and the pencil in the transaction view. With one broker in the filter, **Import** and **Add Transaction** start on it; with several you pick the broker. **Uploaded Reports** shows one section per broker of the filter. A row paired with a broker you only view has no checkbox.

#### 📦 Assets: list, search and editing

- In the asset search, a result shows its asset's icon when the provider gives one: CoinGecko's coins appear with their logo.
- Edit several assets at once: select them in the Assets table and use «Edit selected» to change the type, benchmark, active state, units per single price, icon or personal URL of all of them. «Validate now» shows what blocks the save (an asset with transactions cannot become an Index) and what deserves a look (a type moving to another family, such as crowdfunding → ETF), and a summary shows every change before the save, which is all or nothing.
- Bulk edit of assets: «Remove icon» and «Remove URL» clear the icon or the personal URL of the selected assets that have one; the others are left as they are.
- Assets table: each row has an «Edit» action that opens the asset editor in place, without going to the detail page.

#### 🧬 Asset profile and enrichers

- **ESMA enricher**: every asset traded on a European market can read official facts from ESMA's FIRDS register — the issuer's LEI and the legal form; for a bond its maturity, the coupon type, a fixed coupon and a State guarantee; for a fund whether it accumulates or distributes. It comes after the other sources, filling what they leave empty.
- **Borsa Italiana: the company profile of Milan shares.** The Borsa Italiana enricher also reads a share's company profile page, so the asset's profile gets the company's description, country and website (a link), and the revenue and net income of its last fiscal year, with that year beside them («(fiscal year 2025)»).
- **Borsa Italiana: the market capitalisation of Milan shares.** The Borsa Italiana enricher now fills a share's market capitalisation in its profile, read from the instrument's «complete data» page, in the share's trading currency and updated with the weekly read.
- **CoinGecko fills the profile of a cryptocurrency.** It is also an enricher, for crypto only: the description, the website, the launch day (many tokens have none), the market capitalisation in the currency you choose (EUR by default, updated with the weekly read) and the source's own categories. A coin priced by CoinGecko is recognised when you open «Asset enrichers»; any other is found by name or symbol in «Search online». It uses the same API key as the prices, and its reads, recognitions, searches and tests count in the same calls and limits. CoinGecko is meant for self-hosted instances: whoever turns it on for a paid service answers for its terms.
- **«The coin» in the Profile tab**: a cryptocurrency shows its launch day, website and categories beside its identity, instead of the fund, company and bond details.
- The asset page has a new **Profile** tab: the asset's key figure, its details and identifiers, and its countries and sectors, each with the day the data refer to («data as of …» from the source, or «since …»; values carried over from 1.3 say so). A dot on **Overview** or **Profile** shows when the asset has no price source or no enricher. The old metadata panel is gone, and the asset page guide now points at the tab (shown again once).
- The asset window opens **«Asset enrichers»**, the sources that read the asset's profile, saved together with the asset; a new asset given a whole ISIN fills its profile from them before it is created.
- **«Asset enrichers» find the sources by themselves.** Opening the enrichers of an asset you already have proposes the sources that know it, and «+» comes filled in, without typing the identifier. Recognition also uses how the asset is priced: Borsa Italiana finds a fund by its fund code, Yahoo Finance uses the symbol of the right exchange (\`SWDA.MI\`), and the window shows the asset's price source. Yahoo Finance can also be searched by name. **«Search online»** at the top of the window: type a name, an ISIN or a ticker (or touch one of the asset's own) and add the right enricher with «+», one per source; ESMA is asked with the ISIN.
- A figure that changes at every read (fund size, market cap, yields, duration, accrued interest) says **«Confirmed on …, not up to date»** in the Profile tab when no source has confirmed it for more than 30 days; a source that gives the same figure every week keeps it up to date. The rates scenario of the Risk tab and AI Export receive the same signal.
- **«Latest changes» on an asset's Profile tab**: a folded panel lists the latest changes of the asset's data, «Before» and «After» side by side with a short note («Corrected by hand», «Back to the value of justETF…») and «Who» wrote it, a source with its icon. «Forget» takes one change, or the ones you choose, out of the history as if it had never been written, after a confirmation.
- **«Realign the profiles» in «Sync All»** on the Assets page: under the prices, a «Profile» section reads the enrichers of every asset that has some, also without a price provider, and lists what came of each. It goes on if you close the window.
- **History of a data item**: the clock on a key figure card, beside the countries, the sectors and the description, or on a row of the details, opens its history: for a number, a chart of the value from its first day, each step coloured by who gave it; for every item, its changes with the same «Forget».
- **«Refresh»** beside «Edit data» on the Profile tab reads the asset's enrichers again now (the prices are not touched), and its tooltip says when they last read. An asset without enrichers says nothing keeps its data up to date, and «Configure» opens the asset window with the enrichers window on top. If none of the asset's enrichers is active, «Refresh» says so and that nothing was read.
- At the foot of an asset's **Profile** tab, a list of its enrichers by priority, each with a link to the source's own page for that asset (for example the Borsa Italiana page of a bond).

#### 🔌 Price sources

- **CoinGecko**, a new price source for crypto: the current price, many assets in one request, and the daily history, in any of 45 currencies. It needs a CoinGecko API key (the free Demo plan or a paid one), set by the administrator in Settings › Plugins; with the Demo plan the history covers the last year, and the sync outcome says from which day, so earlier days can be loaded with «Import CSV» in the asset's price editor. CoinGecko shows with its own icon, on its shared settings card too. Search finds coins by name or symbol, and their CoinGecko id is stored as a new identifier type, «CoinGecko ID». CoinGecko is credited with «Powered by CoinGecko», linked to its site, as its terms ask: on its card in Settings › Plugins and on its page of the user guide; a CoinGecko asset shows CoinGecko's icon and links to the coin on coingecko.com. A new user page explains the provider, and another how to get the key.
- A price or exchange-rate provider that still needs a setting (an API key) can no longer be chosen by mistake: in the asset search, the provider choice and the FX routes it is shown switched off, with a settings icon, and touching it explains what is missing — an administrator can configure it on the spot, other users are told whom to ask. Assets and pairs that already use it keep it, marked with a warning triangle.
- Administrators can keep only some price and exchange-rate providers active on an instance (\`LIBREFOLIO_ASSET_PROVIDERS_ENABLED\`, \`LIBREFOLIO_FX_PROVIDERS_ENABLED\`): the others disappear from lists, search, assignments and settings; existing assignments keep their saved prices. MANUAL is always active.
- Asset search: looking up a cryptocurrency on Yahoo Finance also offers its euro ticker (for example BTC-EUR beside BTC-USD), so it can be priced directly in euros.

#### 💱 Exchange rates

- **Seven more central banks for exchange rates**: Banco de México (BANXICO: the official US dollar FIX from 1991, and EUR, JPY, GBP, CNY and the SDR from 2018; it needs a free API token from the bank, set by an administrator in the plugin settings), the Czech National Bank (CNB: 30 currencies against the koruna from 1991), the South African Reserve Bank (SARB: 25 currencies against the rand from 2010, the Russian rouble among them), the Banco Central de Reserva del Perú (BCRP: the US dollar against the sol from 1997), Colombia's official dollar rate (TRM, from 1991, a value for every day), the Central Bank of the Republic of China (Taiwan) (CBC: the US dollar against the Taiwan dollar from 2008) and the Central Bank of Nigeria (CBN: 12 currencies against the naira from 2001).
- **Eight more central banks for exchange rates**: the Central Bank of Kenya (CBK: 21 currencies against the shilling from 2004), the Reserve Bank of India (RBI: the FBIL reference rate of 7 currencies against the rupee from 1998), the Bank of Ghana (BOG: 17 currencies against the cedi from 2020), the Banco Central de la República Argentina (BCRA: 33 currencies against the peso from 2002), the National Bank of Romania (BNR: 39 currencies against the leu from 2005), the Bank of Israel (BOI: 13 currencies against the shekel from 1986), Narodowy Bank Polski (NBP: 148 currencies against the zloty from 2002, 116 of them weekly) and the Bank of Korea (BOK: 43 currencies against the won, the US dollar from 1964; it needs a free API key from the bank, set by an administrator in the plugin settings).
- FED exchange rates now also cover the Malaysian ringgit (MYR), the Sri Lankan rupee (LKR) and the Venezuelan bolívar (VES, from 4 October 2021, the last redenomination).
- Routes that use FED show an ℹ️ note: FED rates are daily, one per US business day, but the Federal Reserve publishes them once a week, on Mondays, so the latest FED rate can be up to about 10 days old. Provider notes now come in two levels in the route picker: ℹ️ for a fact worth knowing, ⚠️ for a data limit such as the SNB's monthly averages.
- New exchange-rate providers from five more central banks, all free and without an API key: Banca d'Italia (BDI) and Banco Central do Brasil (BCB) cover almost every currency in the world, in one step to the euro and to the US dollar; Norges Bank (NORGES), the National Bank of Ukraine (NBU) and the Bank of Canada (BOC) add the official rates of their countries and second sources for many others. BCB data: Banco Central do Brasil, PTAX, ODbL.

#### 🧮 Lots analysis

- Lots analysis in FIFO and LIFO: the lots panel computes both methods in one request and switches between them with a selector in its header (FIFO first, not saved). The lots you picked stay picked; which lot a sale closes, and the figures that follow from it, change with the method. The theory pages explain the Italian rule (LIFO in the self-declared regime, average cost in the managed one) and the limits of the calculation.
- The lots panel's data-quality banner offers «Add FX pair» and «Sync rates» on a missing or old exchange rate, as the Dashboard banner does.

#### 📉 Risk Analysis

- **Your risk-free rate, one for every risk page**: a «Risk-free rate» field under the period line of the Risk tab (Dashboard, brokers, an asset) and of the Correlation tab sets the rate Sharpe and Sortino are measured above, and from which gains against losses and the semi-deviation count; 0 % until you set it. The risk signals of the charts (Rolling Sharpe, Semi-deviation, Omega) use the same rate, and every figure names the rate its answer used. In the comparison-asset parameter of the chart's signals, the chart's own asset can no longer be chosen. New theory pages explain Omega and the shape of the days.
- When you change your risk-free rate, the signals that read it — **Rolling Sharpe Ratio**, **Rolling Semi-deviation** and **Rolling Gains / Losses (Omega)** — are recalculated at once with the new rate: on the asset chart when you change it in the asset's Risk tab, on the asset list's cards when you change it in the lab.
- **Rates rising or falling**: on a security whose Profile holds a modified duration, *What if…?* on the asset's Risk tab gains a new tool — rates up or down by half a point, one point or two, and the approximate move of the price (first order: −duration × the move), with the source and the day of the duration; a security without one says so and links to «Open the Profile».
- **Risk columns in the asset list**: in the table view, a **Max drawdown** column for every asset over the page's period and currency, with **Volatility**, **Annual return**, **Sharpe**, **Sortino**, **Worst day**, **Best day** and **Largest rally** in the column menu. Each row is measured on its own asset, the same figure as its Risk tab with the same settings; a figure that cannot be measured says why.
- The Risk tab has a new block, *How does it move?*, on the Dashboard, on a broker's page and on an asset's page: the best day, the best 30 days, the largest rally, and what the days were like (gains against losses, positive days, semi-deviation beside the swing over the period, how far below the peak on average, extreme days) — the positive twins of *How much can it hurt?*. In the distribution of daily returns, the best days' tail is now green, with where it starts. In *Am I being paid for this risk?* the Portfolio row now says it measures today's holdings.
- A new table in the Correlation tab's laboratory, *How did each one move?*, the positive twin of *How much did each of these hurt?*: for each selected asset its best day, its best 30 days, its largest rally with how long it lasted, its gains against its losses, its share of positive days and its semi-deviation; more measures are a click away in the column toggle. A blank says why.
- Risk: when the analysis starts later than the chosen period, because there are no prices before its start, the level says from which day, and names the assets whose history begins inside the period.
- Risk: the period and the currency the figures are measured on are written under the title, and above the lab's sections.
- Hypothetical shock: the asset classes a scenario leaves out, shocked by zero, are named under the total.
- **Risk › Simulation, the period the days are drawn from**: «Days drawn from» offers «All the common history» (the default) or «A period I choose», inside the holdings' common history, for a calmer or rougher stretch. A start before the common history moves to its first day, with a warning.

#### 🎯 Portfolio rebalancer and PAC allocator

- **Portfolio rebalancer**, a new tool on the Tools page: it brings a portfolio you already hold back towards its target weights. It places no orders.
  - **Where it starts:** the positions LibreFolio records at each Broker. You can change a quantity to simulate another portfolio; LibreFolio is not changed. On an account shared with others, the Broker shows your share as a badge with your role, as on the broker page.
  - **Brokers:** a Broker where you hold positions but do not trade counts as «positions only», and «Add to the plan» lets the plan trade there too.
  - **Targets:** in percent of the whole portfolio, cash included. A Broker's cash in one currency can be a row of its own («Add a cash entry»); the rest has no row: the plan counts it, and the result shows it as «Cash with no target». The «Now» column shows each row's weight today.
  - **Strategy:** «Invest only» uses the cash to buy what is below target and sells nothing; «Invest and sell» is shown as coming soon.
  - **Target fidelity:** «Cost-aware», «Balanced», «Faithful to the target», «Target first» or «Custom». It sets how much you accept to spend in fees to put money back on target, and the «Maximum acceptable cost» table shows that amount for each sum of money in the wrong place: round sums on the scale of your total (with 47 000 €: 200, 500, 1 000 and 2 000 €).
  - **Result:**
    - the plan in the order to carry it out: deposits, transfers between Brokers and currency exchanges first, then the purchases at each Broker;
    - the «Allocation per entry» table: today, target and after the plan, with your limits;
    - the key figures: «Worth today», «Worth after», «Left in cash» (all the cash at the end, with one line per currency: at the start → at the end), «Costs and fees», and the «Largest gap from target» with the entry it belongs to;
    - the exposures by asset type, sector and country — today, after the plan and your target — on the whole portfolio, cash included; the countries also on two world maps, your target and after the plan.
  - **How sure the plan is:** the search runs three times, and a plan is proven the best only when a second search confirms it. A plan not proven shows its margin when the searches give one: «Local optimum (within …)», and the best possible plan should be at most that much better.
  - **Each search has its own 30 s.** On a server with three or more usable CPUs the three searches run at once. With one or two, they run in turns, each with its whole 30 s, so the calculation can take up to about 1 minute 45 s on one CPU and 1 minute 10 s on two; the waiting panel shows that longer limit (135 s on one CPU, 100 s on two). The calculation reports each step, so its connection never stays silent for long; behind Nginx, the administrator's page on reverse proxies now also suggests \`proxy_read_timeout 150s;\` as a margin.
- **A broker's operating profile**, in the broker window. It holds how the broker takes orders (by number of units or by amount, with its increment) and its purchase and sale fees (minimum, percentage, maximum, fixed part), currency by currency, plus how it converts currency («The Broker converts when you buy» by default, or «You convert before buying») and its tax regime («Administered» or «Declarative»).
  - The tools copy it into a plan, where you can still change it.
  - «Save to the broker», in the planner's Broker editor, writes your changes back to the broker after a confirmation that lists them.
  - API: reading and updating a broker carry \`operating_profile\`.
- **Limits on the targets**, in the PAC allocator and the Portfolio rebalancer. Each entry can have a minimum and a maximum of its value at the end of the plan, as an amount (500) or a percentage of the total (35%).
  - A Broker's cash in one currency can have limits too, with «Add a cash entry»; in the PAC it has limits only, no target.
  - The Review and the summary count the entries with a limit.
  - A minimum above its maximum, minimums above 100% in all or above the money the plan has, or a maximum below what you already hold are flagged in the Targets step, before the calculation.
  - When the limits leave no plan, the result says «No solution with these limits» and lists them.
  - When the search ends without a plan within the limits, the result says so, and that this is not a proof that no plan exists.
  - When the limits leave no room for rounding, the plan is found counting the rounding in its favour: it respects the limits once the extra money the result asks for, if any, is added, and it is not proven the best. A cash limit missed only because every amount is rounded to the cent gets a note with the amount.
- **Today's figures while you edit the plan**: the Targets step shows the total the plan splits (in the Portfolio rebalancer also each row's weight today), updated a moment after each change.
- **The calculation shows its phase** while you wait: «Checking the data», «Building the model», «Searching for the plan», «Verifying the figures», «Preparing the result», with its position («2 of 5»).
- **When a Broker converts currency at each purchase, the plan says so.** It counts one conversion per currency pair; the broker may round each order separately, so a few cents per order may differ.
- When a calculation of the PAC allocator or of the Portfolio rebalancer fails, **Copy the request** copies the data it sent, to attach to a report. Nothing is kept on the server.

#### 🤖 AI Export

- **AI Export shows what it is doing** while it prepares: the server's computation, the text, the copy.
- **AI Export: Protection Strategies**, a new Dashboard analysis: it says whether protecting your portfolio makes sense now and, only if it does, how. It reads LibreFolio's own risk measures: each holding's share of the portfolio's risk next to its weight, the loss of a bad month, and the holdings that move together, measured on today's holdings over the 12 months up to the end of the selected period.
- **AI Export: a filtered export says which brokers it covers**: when the Dashboard is filtered, the prompt opens by listing the included brokers and the ones left out.
- **AI Export: each asset's daily volatility in the Portfolio and Broker data, and the cash of each broker**, at your share for a broker you co-own, with the cash moving between brokers on its own line.
- **AI Export: «Market Regime and Risk Management»**, a new Dashboard analysis. It says which phase the most exposed part of your portfolio is in (from euphoria to an advanced sell-off, or mixed) and which of four courses makes most sense now: do nothing, rebalance or set weight bands, hold cash in stages, or hedge, with the plan for that course and the levels that would make it change. It reads LibreFolio's risk measures and, for the portfolio and each holding, the volatility of the last 60 days beside that of the last 12 months; when it points to a tool, it says where to find the Portfolio rebalancer, the PAC allocator or «Protection Strategies».
- **A notice before that analysis is copied.** It asks an AI for financial suggestions, so «Copy AI Export» first opens a warning: the suggestions are the AI's, and LibreFolio cannot check them. Nothing is prepared until you press «I accept, copy the AI Export», and it asks again every time you press the button.

#### 🖥️ Interface and accessibility

- **The selection bar sits above the table on Transactions, the broker's Transactions tab and FX**, and its actions move into the bar at the bottom when you scroll. Each action says how many rows it acts on (Edit and Delete count only the rows you may edit, Sync only the pairs or assets with a provider).
- A documentation icon on the right of more panels (Dashboard charts and positions, lots analysis, assets list and lab, asset detail, brokers, FX, files and backups, settings, transactions) opens the matching page of the manual, with a short explanation of the panel in its tooltip.
- **Copy ▾** in the selection bar copies all the ticked rows, on every page, with or without the column headers, as tab-separated text with the values as the screen shows them (privacy mode included).

#### 🗂️ Files and storage

- **Download several files at once** on the Files page.
- **A selection bar above the list of Static Resources** on the Files page: **Delete** says how many files it will delete (only those you may delete); when you scroll the list, it moves into the bar at the bottom, above the pages. The other tables follow.

#### ⚙️ Settings, plugins and accounts

- **Calls of each source** in Settings › Plugins: every price or exchange-rate source that calls an outside service has a card with its calls this minute, hour, day, week and month. An administrator can cap each window (a full window says when calls resume, and the limits set on the server are shown with their variable); CoinGecko's calls count on its shared account. The same block is in «Configure» of the asset dialog. On an instance managed by a hosting provider, a source stopped by a setting the provider locked says so: «… is not available on this instance: its configuration is managed by the service provider. Contact support.»
- **Settings › Plugins has a menu**, like Global Settings: All, To configure and each family (Prices, FX rates, Imports, Tools, Asset profile, Shared), each with how many plugins it holds and a dot where one needs setting up; on a phone, the Category list. The **Calls** boxes follow the width of their card: five in a row on a wide screen, three and two beside the menu, one per line on a phone, with the count beside the window's name. The broker import plugins show the Transactions icon.
- In Settings › Plugins, **Search plugins or settings** keeps the cards that hold every word you type: the plugin's name, its description, the names and descriptions of its settings, in the page's language (*swiss* finds the Swiss National Bank, *gecko daily limit* the CoinGecko account). The menu's numbers follow the search. The page's address keeps the choice and the search, so a link opens it filtered and Back returns; the *to configure* window opens it on its plugin.
- Pending email change in Profile: the address waiting for confirmation, written in full, when its link expires, «Send again» and «Cancel the request».
- Administrators see pending email changes: an «Email change pending» badge on the account, and the link in «Account links» can be revoked.

#### 🛠️ Server, API and command line

- API: \`POST /portfolio/report\` accepts \`group_by\` (\`broker\`, the default, or \`asset\`); its rows carry \`broker_ids\`.

### 🔄 Changed

#### 📥 Broker imports

- **The importers' labels say where their data comes from**: 🔬 Alpha marks a first version built with a user who shares real exports, 🧪 Beta one built from samples found online. **XTB** and **Intesa Sanpaolo** are now alpha, **Danske Bank** and **Revolut** have no label. Intesa's movements list also lists the rows the importer does not recognise or cannot read, in your language, with a link to open an issue.
- Scalable Capital: a tax given back (a negative tax on a sale, or a positive Taxes row) is now imported as Interest «Tax refund» instead of a Deposit: it is money returned from your investment's gain, so it counts in your returns. Transactions imported before keep their type.
- The figures inside the import notices are written like the rest of the app: an amount with its currency's symbol, flag and code, the separators of your language, a price as a price, a quantity without trailing zeros. «Hide amounts» masks the amounts there too. In the Bulk editor, a refused transfer pair and a row that may be a stock split write their quantities and amounts the same way.

#### 🧾 Transactions and linked charges

- **Bulk editor**: the actions on the ticked rows (**Reset selected**, **Link the charges**, **Delete selected**, **Promote pair**) are in the selection bar at the top of the table, which follows you to the bottom when you scroll; each one shows how many rows it acts on. In the import, a file still being read says so in its menu, and a failed one offers only to read it again.
- **Relink events** groups the transactions by what is missing (an event found, none, several), with **Link all** and **Create all** per group, one selection bar with the numbers, the row's action always at hand, and a window to choose the event when there are several that day.
- **Relink events**: «Create event» now creates the missing event and links the transaction to it in one step.
- **Transaction types** are listed in a new order everywhere: Deposit and Withdrawal first, then Buy, Sell, Dividend, Interest, **Reward**, Fee, Tax and the others.
- **Bulk editor**, a row's form: **Open** on a linked row, with changes not applied yet, now offers **Apply and go** beside **Discard**: the changes go to the table (nothing is saved until you save the editor), then the form shows the other row. If the form still has errors it stays open on them.
- **Bulk editor**: after **Delete…** in the window of a link that cannot stay, the rows that will leave show at once in the table behind as deleted; they leave on **Apply**, and come back if you close the form without applying.
- **Back on Transactions without waiting**: when you come back to the page the list is there at once, instead of being downloaded at every visit. It is read again after your own changes, after «Refresh» on the Dashboard or on the broker pages, and when it was read more than ten minutes ago: the list you had stays in view, its rows are locked, and they can be used again once the new one has arrived. If the new one cannot be read, a notice above the table says so for as long as the old list is shown. «Refresh from server» always reads it again. A change made by someone else shows up then, or when you reload the page in the browser.
- **Transactions tab of the Dashboard and of a broker's page without waiting**: coming back to the page, or to a period or a choice of brokers you have already seen, the rows are there at once instead of being downloaded again. They are read again after your own changes, after «Refresh» and when they were read more than ten minutes ago: until the new ones arrive the old rows stay in view, locked, and then change all at once. If the new ones cannot be read, a notice above the table says so. A change made by someone else shows up then, or when you reload the page in the browser.

#### 🪙 Rewards in kind (staking, airdrops)

- **Rewards in kind from imports**: Coinbase (staking, rewards, learning income), Crypto.com (crypto rewards, earn interest, card cashback), Freetrade (free shares), Bitvavo and CoinTracking (staking) now import them as Rewards: the units received with no cash. A Freetrade free share no longer takes cash from the account, and a Crypto.com reward with no crypto amount is no longer cash interest: a warning names it. The Generic CSV reads \`REWARD\` rows (also \`staking\`, \`airdrop\`…) and asks for their value. A file imported before marks each reward as a likely duplicate of the old row. The Reward form suggests only the close of the reward's own day.

#### 📊 Dashboard and Allocation

- Dashboard › Your Positions: «See all» is now a small badge, and on a phone the three view switches (Portfolio/Period, Global/Broker, table/map) sit on their own row under the title.
- **Dashboard**: the row «Dividends & interest» of the Period P&L card is now **Income**, and its tooltip gives dividends, interest and rewards, one per line. The rows of the three cards start on one line. In the menu of a position, **Analyze Lots** comes before **View Asset**.
- **Allocation**: the **Asset Allocation** card of the **Positions** tab has the **Analyze** badge too, and opens the **Allocation** tab on the **Asset** dimension. In the table of the Allocation tab you can resize columns, and hide or reorder them with the eye button (the layout is the same on every page); amounts and percentages line up on the right under their headings, long names scroll, and an asset's row has **View Asset** in its menu.
- Animated figures stand still when your system asks for reduced motion.
- **Dashboard**: after a refresh no figure of the summary cards jumps any more: the percentages in brackets, the net deposited capital, the cash balances and the amounts of the allocation list also move to their new value, as the main figures already did.
- **Dashboard and broker page, Allocation tab**: after a refresh the figures of the base tiles, the base in the middle of the pie and the base with its share under the map move to their new value instead of jumping; opening the tab shows them at once.
- **Dashboard and broker page, Allocation card**: the **Analyze** badge moves to the right. On a wide card it ends the row of the tabs; otherwise it sits before the view buttons.
- **Dashboard and broker page, position and allocation tables**: after a refresh, the figures in the cells move to their new value instead of jumping. In a table with more than 50 rows in view they change at once.
- **Allocation**: the filters panel no longer ends with the «Remembered for this page» note (the filters are still remembered), and the first load shows the loading wheel of the other Dashboard tabs.
- **Allocation**: the dimensions carry an icon each (Type, Sector, Area, Asset), with the same names in the Allocation tab and on the Dashboard card; their names hide behind the icons only when they do not fit, and the phone uses the same buttons instead of a drop-down.
- **Allocation tab**: when the results have room for both (a large screen, or a tablet held upright), «Now» and «History» are drawn side by side, without the buttons that chose between them.
- **Dashboard, Allocation and broker page, buttons**: the view switches (growth chart, **Portfolio**/**Period**, table/map, «Now»/«History» and the others) are the standard button groups, the chosen one filled. **Remove filters** reads as a link, the ✕ of a filter chip takes the chip's colour and «Retry» in the red notice is a button of that notice. Names and explanations also show on a long press and with the keyboard, the amount of a cell of the **Class × Area** matrix included.
- **Dashboard and broker page, positions chart**: the lines already drawn are remembered. Ticking the same positions again after coming back to the page, or going back to a period, a currency or a rolling window already seen, draws them at once and asks the server less; after a refresh they stay on screen while they are read again.
- **Allocation tab**: an answer you have already had is shown at once, without asking the server again — going back to a dimension, a filter or «History» is immediate. After a change to your data, new prices included, or **Refresh**, the earlier figures show while the new ones arrive.
- **Allocation tab**: while new figures are on their way the history chart stays on screen — it no longer turns into a grey placeholder, and after choosing another dimension the previous one stays until the new one arrives — then moves to them. The pie charts, here and on the Dashboard card, now glide to new figures too instead of jumping.
- **Allocation tab, chart and table**: double-click (or double-tap) a country on the map or a slice of the pie to find its row in the table — it opens on its assets and flashes. With the mouse on a row, its country is highlighted on the map, or its slice in the pie with its details.
- **World map** of the Dashboard, the Allocation tab, the asset page and the PAC and Rebalancer results: its data (about 1 MB) is now loaded once per visit, not every time the map appears.
- **Class × Area** and **Class × Sector** matrix: scrolled sideways, the column of the classes now stays whole — the cells pass under it instead of showing through the gaps — with a thin line on its edge while you scroll.
- **Dashboard and broker page, live prices**: a page left open no longer marks its figures old every minute while the prices it follows stay the same (a weekend, a closed market). Coming back to the **Allocation** tab, or to the risk and lots analyses, shows them at once without asking the server again. Your own changes, **Refresh** and a price catch-up still mark them old; the live prices do so only when a price, or its date, really changes.

#### 📦 Assets: list, search and editing

- **Asset list: Reload refreshes the selected assets only**, not the whole list.
- The comparison asset of the backend signals (Rolling Beta) and the asset field of the transaction form now use the same asset panel as the benchmark picker: search by name and codes, type and currency filters, groups by who holds the asset. The form keeps **New asset**.
- Assets and FX lists, Rolling Return view: the cards now compare across types, as the detail pages do. An asset card can chart FX pairs and an FX card can chart assets, set from the card's «Chart Settings».
- Asset detail header: Transactions is now a badge with an icon and the number of transactions, so it reads as a link; the provider badge itself opens the asset's web page (the one you set, or else the provider's) in a new tab, and its tooltip says where it goes. The separate ↗ icon is gone.
- Asset detail header on tablet and phone: below 1024 px the badges get a row of their own under the name; on a phone ← and ‹ n/N › share the top row, the name has the full width, and the badges follow in two groups (type and currency; Transactions and provider).
- An asset that has transactions can no longer become an Index from the asset editor: the editor says how many transactions it has, and nothing is saved.
- Bulk edit of assets: after a save the window stays open on the summary with a green «Saved» check, and the selection stays, so you can keep working on the same assets. The summary shows the new icon as a thumbnail; the fields sit on one grid, with the current value under each field and its reset button on the same row, and the window has no inner scrollbar.

#### 🧬 Asset profile and enrichers

- **An asset's description, sectors and countries now live in its profile.** In the asset window the Description field shows the profile's value and saves it there; sectors and countries are edited in the «Profile data» window (the row under the details), and «Edit data» on the Profile tab opens the same window and saves at once. The asset window says when the asset's enrichers are reading its data. «Ask Provider» and the «Provider Data Comparison» no longer offer the description or the sector and country split: they compare the identifiers and the asset's details only. An emptied sector or country table now clears the breakdown when you save, instead of being refused. The import wizard no longer writes the names found in the files into a new asset's description: they stay among its generic identifiers.
- **«Ask Provider» no longer returns an asset's description, sectors or countries.** The price providers (justETF, Yahoo Finance, Borsa Italiana) give the asset's type, currency, name and identifiers only; the description and the sector and country breakdown come from the asset's enrichers, in its profile. Yahoo Finance makes four fewer calls for each fund.
- **Asset profile**: a value that was there before the profile existed now reads «System» in the latest changes, and an asset's free identifiers appear as one row of chips under «Other identifiers».
- **Profile data window**: the countries and the sectors are one below the other; a new row chooses its data item with a search, outlined in red until you do; the «Profile data» row of the asset window sits right under the description.
- Each data item of an asset's profile has **its own icon**, the same in the cards, the details, the «Profile data» window, «Latest changes» and the history.
- The **Profile data** window works like the Bulk editor: tick several rows and the selection bar offers to **Ask**, **Leave empty** or **Remove from the list** them together; each kind of row (new, from the source, from the file, left empty) has its colour and its count under the title; the countries and the sectors stay folded until they change. A coin's items are offered only on a crypto asset.
- The history of the countries and the sectors draws the change: **Bars** show only the entries that moved, the largest first, with the difference in points (ten, then **Show N more**); **Area** stacks the whole history and shades the period of the change. The choice is remembered. Click a row to see another change. **Before** and **After** list only the entries that moved, the first three and how many more. In **Latest changes**, **Show the chart** opens the same chart under the row. A country has the same colour in both charts.
- On the **Profile** tab, the toolbar shows **Realign** in place of **Sync**: it runs the asset's enrichers and saves what changed, and its tooltip says the last read. Without enrichers it is greyed out and crossed out, with the reason. The tab's own **Refresh** is gone, and **Reload** now reads the profile again too.
- After you save an asset's enrichers on its page, **Realign** runs by itself: while the read the save starts is still running it waits for it instead of asking the source again, and a notice says *Profile read from the enrichers*, or which sources did not answer.
- **Realign** no longer says *nothing changed* when a source was read moments ago by another read (a save, or another Realign): it says *Profile read from the enrichers*, without a count. The profile read now tells when a read joined one already running (\`joined\`).
- **Realign the profiles** (the **Sync All** window) no longer says *nothing changed* for an asset whose sources were read moments ago by another read: its line says *read*, and the final notice says *Profiles of N assets read*, without a count.
- On the **Assets** page, a sync reads the prices and the **enrichers** together: **Sync All** and the **Sync** of the selected rows have an **Enrichers** section under the prices, started by the same **Start Sync** (also for assets without a price provider), and the **Sync** of a card or a row reads that asset's enrichers too. Saving enrichers from the Assets page reads them at once, as from the asset's page. **Realign** on the **Profile** tab opens a small window with the same section, which reads at once. The **Sync** of an asset's **Overview** still syncs the prices only.
- A read of the enrichers stays in the cache for **one hour** (was 30 minutes): a second **Realign** or a sync soon after asks no source again.
- On an asset's page, **Realign** opens a window that lists the asset's enrichers, marking those not active on this instance or still to configure, has the **Timeout** field of the sync window (how long to wait for the answer), and reads when you press **Start**.

#### 🔌 Price sources

- Live prices with fewer requests: providers that can price many assets at once are now asked once per provider instead of once per asset; Yahoo Finance does so through its quote list. With 20 Yahoo assets an hour of the scheduler and open pages costs a few dozen requests instead of hundreds, so «too many requests» pauses become rare. A price sync takes today's value from the same read, at most one request per provider; when that read is refused, the history of that round waits for the next one.
- A provider can keep its live prices fresh for longer than two minutes (for sources with a call budget); the default stays two minutes.

#### 💱 Exchange rates

- The IMF's special drawing right (XDR) is now served by every FX provider whose bank publishes it: Banca d'Italia, the National Bank of Ukraine, Norges Bank, the Swiss National Bank (monthly averages), the National Bank of Romania, Narodowy Bank Polski, the BCRA and the Central Bank of Nigeria join the BCB, Banxico and the CNB. Metals and indices stay out.
- **The route window of a currency pair** offers the shortest routes and the next length after them (for example direct routes and 2-step chains), up to 4 steps, instead of every chain up to 4 steps: with the new central banks a pair could have hundreds of thousands. The search runs in the background, so the page never freezes.
- An exchange rate more than a week old is now flagged wherever a value depends on it: the lots analysis shows the same «out-of-date rate» notice as the Dashboard, and the Yield on Cost tooltip marks the old rate it used. No figure changes, only the warning.
- Currency pairs are written the same way everywhere, with symbols and flags: \`$ 🇺🇸 USD / EUR 🇪🇺 €\` for a pair, \`$ 🇺🇸 USD → EUR 🇪🇺 €\` for a conversion, in its direction.
- The route window of a currency pair opens faster, and a large group of chain routes shows its first 200, with «Show more (n hidden)» for the others; the search still looks through all of them. With the new central banks a single pair can have tens of thousands of chains.
- In the dialog of an FX pair, a click on a provider of the legend shows or hides its description; a double click opens its guide.
- The FX Rates pages remember the period changes, and the signals and rolling returns on the cards: going back to the list or to a pair asks the server less.

#### 🧮 Lots analysis

- Lots analysis: within one day, purchases and incoming adjustments now come before sales and outgoing adjustments. A sale recorded before the purchase of the same day no longer makes the analysis fail; on a broker that allows short selling, a short opened and covered within one day now shows as a long lot, with the same realized gain.
- Lots analysis: the warnings write their figures like the rest of the app. An income or a charge left unallocated shows «5.00 € 🇪🇺 EUR», no longer «5.000000 EUR», with its currency named once; the quantity a sale removes beyond what the broker held loses its trailing zeros. «Hide amounts» masks both in place.

#### 📉 Risk Analysis

- The simulation is estimated on all the history your holdings share, up to today, and no longer on the period chosen on the page: the result says how long that history is and from when to when, and changing the period leaves the simulation on screen. A history longer than the calculation can carry keeps its most recent observations, and says so. A holding listed more recently than the horizon stays out of the estimate — its weight counts as cash — and the page names it (\`shorter_than_horizon\` in the result's exclusions).
- A simulation too large for the requested number of paths runs with fewer — the largest power of two that fits, at least 1 024 — and says how many, instead of refusing: at the defaults this lifts the old limit of 66 holdings.
- The Risk tab of an asset is now an x-ray of that asset, drawn with the same blocks as the Dashboard: how much it can hurt, how it compares with a reference you choose, and what if… (a historical replay, a shock by sector or region, a simulation). When you own the asset, the amounts are on your position today. Assets priced from a plan (scheduled loans, crowdfunding, held-by-hand assets) say so. The one-number summary, the risk-free rate field and the shock by type are gone.
- The correlation matrix offers the same five orders everywhere — by similarity, type, sector, region and name — on the Dashboard, the broker page and the Correlation tab. An order your assets have no data for stays on screen, greyed out, and says why. A new row of badges above the matrix shows the selection's asset types, beside the sectors and regions.
- Risk analysis: when an asset is left out because an exchange rate is missing, the message now names the currency pair and says from which date a rate is stored, or that none is.
- Risk, correlation: the minimum-coverage threshold now judges how much of the period the assets' common window covers, so its warning can fire; the heatmap tooltip shows that real coverage instead of always 100 %.
- Risk: the worst and the current fall in money now say they are the same fall measured on today's value.
- Risk analytics publish new measures beside the existing ones: the best day and the best 30 days, the largest rally, the share of positive days, gains against losses (Omega), the semi-deviation, the average depth below the peak, extreme days, the average up and down day and the longest positive streak. VaR, CVaR and every figure already published do not move. A series that never gained, or never lost, is no longer marked as partial for its missing best or worst day.
- The effective number of positions on the Risk tab is measured on the holdings with a price alone: cash and holdings without prices no longer inflate it, so it never exceeds the positions measured.
- **Risk**: the «Risk-free rate» now sits beside «Compared with», in the block «Am I being paid for this risk?» on the Dashboard, on a broker's page and in the asset-set laboratory. On a single asset the block «Compared with a reference» is gone, with its table: the comparison stays on the Dashboard, on a broker's page and in the laboratory.
- **Dashboard › Risk follows the broker filter**, like the other tabs: with a filter on, the risk is the one of the brokers it keeps, at your share, and the panel says it reads a subset. Before, it always covered every broker you own.
- The Risk views remember what they have read: going back to the asset laboratory or to an asset's Risk tab asks the server less.

#### 🎯 Portfolio rebalancer and PAC allocator

- In the **Targets** step of the PAC allocator and of the Portfolio rebalancer the selection bar sits in the step's head, like the other tables: **Balance the selected rows to 100%** shows how many rows it takes, is not offered when the total is already 100%, and says why when it is off.
- The PAC and the allocation exposures count an asset's sectors even when part of its split is not a known sector: that part shows as Other, instead of the whole asset going to Uncategorised.
- **A plan that is not proven the best is now marked «Local optimum»**, instead of «Optimality not proven».
- **The «Required purchase» of a route is gone.** To oblige a purchase, set a minimum on the Asset's target. The route's own minimum applies only if the plan buys on that route.
- **The scenario's Broker editor uses the operating profile's panel**: purchase and sale fees with minimum, percentage, maximum and fixed part, currency by currency.
- **When the solver stops on a numerical error** after finding a plan, the result now says so in a note: the plan is valid and can be carried out, and a better one may exist.
- On the Tools page, a tool's title wraps between words, and the documentation link stays beside it, as an icon.
- **PAC allocator, the result**: «Costs» is now «Costs and fees»; the exposures are laid out as in the Rebalancer, types and sectors side by side, then the countries with their two maps first; «Operational plan (N)» counts the numbered steps (deposits, transfers, exchanges) as well as the orders.
- **Portfolio rebalancer**: the **?** of **Costs and fees** (fees, currency exchange spreads, price margins, taxes and rounding) is also in the proof, beside its part of the score and in the step of «Target first».
- **The PAC works like the portfolio rebalancer, on the same engine.** Its **Strategy** step is the rebalancer's: **Proportional**, and the fidelity to the targets (three levels, **Target first**, **Custom**) with the table of the maximum cost you accept.
- **The PAC's result reads like the rebalancer's.** The cash tile is **Left in cash**, all the cash at the end of the plan, currency by currency; **Costs and fees** shows what the plan costs; the header and the **Proof** show the score, with the tie-breaks under it; the allocation table has the cash rows, the **Free cash** and the base's costs, and its shares add up to 100 %.
- In the planners' result the part of the score once called «Distance/F» is now **Distance in money**, and the priority's help says it only decides between plans with the same score; in Italian and Spanish the cash has one name everywhere.
- In the PAC's **Strategy** step, the table of the maximum cost says which amount its figures refer to: the base of the targets, no longer «your total».
- **Copy current distribution**, when it is off, now says why in its tooltip: choose the valuation currency first, or first copy Assets from LibreFolio.

#### 🤖 AI Export

- **AI Export: the «Portfolio Performance & Market Drivers» and «Broker Performance & Market Drivers» analyses answer first**: the prompt now asks for a direct answer of about a page, ending with the follow-up questions worth asking, instead of a long report in fixed sections.
- **AI Export: the legal notice of the prompt is in English**, like the rest of the prompt; the answer stays in your language.
- **AI Export at Compact: the history tables carry only the main technical indicators** (10 of 20 for assets, 7 of 12 for FX pairs), and the text says which ones it leaves out and where to find them; Standard and Full are unchanged. A Compact history prompt is about a third shorter for a portfolio, a broker or an asset, a quarter shorter for an FX pair.
- **AI Export: «Notes for the AI» becomes «Your question».** What you write there is the question the AI answers first, in every analysis.
- **AI Export counts only the brokers you own.** Asset and currency exports, and an export with no broker filter, read the brokers you own, each at your share, as the Dashboard does; brokers shared with you are left out. The broker comparison measures a broker against your own brokers. If you own no broker, the analyses that read positions or exposure say so, and the market-only ones stay available.
- **AI Export: the PAC and rebalancing prompts end with «Calculate it in LibreFolio».** They say where to find the PAC allocator and the Portfolio rebalancer and what to enter at each step, with the labels you see in the app (for the rebalancer also which «Target fidelity» suits the plan), so the AI hands you the values and the tool calculates units and orders.
- **AI Export: «Capital-Loss Offset Strategies» asks first, then compares.** Without your tax losses it shows what your lots hold and asks up to five questions; with them, it looks up your country's rules and compares the ways forward. On a broker export it warns that transfers between brokers look like trades.

#### 🖥️ Interface and accessibility

- The import's file list, the broker's import files window and the profile's **Latest changes** use the same selection bar as the other tables: each action shows how many rows it takes, the broker's files can be downloaded together, and the profile's pages move to the bar below the table.
- The asset's **Identifiers**, the profile's sectors and countries, the **Interest Schedule** and the editor of prices, events and rates use the same selection bar as the other tables: each action shows how many rows it takes, and **Merge** explains why it is off on periods that are not consecutive. In a narrow section the bar turns to icons with their numbers, which name themselves on hover and on keyboard focus; on a phone the pages of a table no longer show the words «per page».
- **Row menus** (assets, FX, lots, the PAC targets, relink events): an action that does not apply to the row is no longer shown; one that applies but is blocked stays, greyed with an ⓘ, and says why on hover, on a tap or with the keyboard. The menu works from the keyboard: arrows, Home and End, Enter, and Escape back to ⋮.
- **Read-only views have no row checkboxes**: the dashboard's Transactions tab, and a broker you can only view.
- **Edit and Delete skip the rows you may not edit**, and say so with their number before the click, instead of a warning after it.
- The selection bar of the tables (assets, transactions, FX, a broker's transactions) now floats at the bottom of the screen while rows are selected, and stays there after a save; Esc clears the selection when the focus is in it.
- **Tables**: a right click on a row opens the same menu as its ⋮ (inside a text field the browser's own menu stays, for Paste), and the selection bar sits on the table's right edge. In Files, deleting or downloading several files at once now asks for confirmation first.
- **Buttons**: dialogs, the header, the date picker, the guide icons, the image editor, the file pickers and the pickers (FX routes, assets, signals, filters) use one standard button. An icon's name shows on a long press, a mouse rest or the keyboard; the date picker's month arrows, the list arrows and the search's clear buttons now have a name in your language; while an image is still being prepared, its tools say why they are off at the first tap. The sidebar, the banners, the period presets, the tags and the data chips use it too, and the sidebar keeps its green look. The bubble of a button repeats its label only when the label is not in view, and a screen reader reads a button's explanation as its description.
- **Tables on a phone**: the row menu opens to the left of the finger and above it, instead of under the thumb; a long press on a row no longer selects its text, and the menu ends with «Copy cell» and «Copy row» (tab-separated, ready for a spreadsheet; masked values stay masked in privacy mode).
- On a phone, pressing and holding a row of any table opens its menu: the row's actions, **Select**, **Copy cell** and **Copy row**. It no longer ticks the row or opens it. A right click opens the same menu (with text selected in the row, the browser's menu, so the text can be copied); the guide of a transaction's type is an item of that menu, and read-only transaction lists offer **View** there too. The selection bar no longer shows «Select one or more rows…» before anything is ticked.
- **A column's explanation lives on its title**: hover the title, or on a phone press and hold it; the ⓘ icon beside the title is gone. A title that links to a guide ends its explanation with **Guide ↗** (with the keyboard, Shift+Enter on the title opens it), and a title that cannot be sorted explains itself with a click or a tap.
- **Labels explain themselves**: in settings, transactions, import, scheduled investments, sync results, brokers, signal charts, the asset window and the risk lab, the label itself opens its explanation (rest the mouse, click or tap) instead of a separate ⓘ icon; a long press opens the guide where there is one.
- The chart's type and Abs/% switches, the axis scale and the line shape now name themselves in your language (rest the mouse or long-press them), like every other button.
- Settings, sign-in, backups, e-mail, brokers, FX, files, the risk laboratory, AI Export, the asset pages, imports, transactions, the tables and the **Sync** window now use the standard buttons. A long press, a resting mouse or Tab shows each button's name; a save in progress shows a spinner and accepts one click, not two; a choice that is not available says why, also from the keyboard.
- PAC allocator and Portfolio rebalancer: every button of the planner — its steps, its dialogs and the result — and the Reload and Retry of the Tools pages is now the app's standard button, and a title or label that explains itself opens its explanation on click or tap, in place of the ⓘ beside it.
- The categories of Settings are announced as tabs to screen readers, and the choices in filter menus as selectable options.
- **Less waiting on the asset pages**: the asset list is read once and used again as you move between the assets, their pages and the exchange-rate pages, instead of being downloaded at every page. It is read again after your own changes, with «Reload», or when you reload the page in the browser; an asset someone else added or changed shows up then. «Edit» still reads the asset from the server.
- **Transactions**: in the head of the **Type** column, **Open all charges** / **Close all charges** now has an icon of its own instead of the sort arrows beside it, and sits at the right edge of the head, after the filter.
- **Less waiting in Settings, Files, imports and exchange rates**: the lists of plugins and enrichers, of the configured exchange-rate routes and of the users are read once and used again, instead of being downloaded at every page or window. They are read again after your changes (plugin settings, exchange rates, your profile), with «Refresh» on the Dashboard or on the broker pages, or when you reload the page in the browser; a change made by someone else shows up then. «Reload All» on the asset and exchange-rate lists, and «Reload» on the page of an asset or of a currency pair, read the configured exchange-rate routes again too. Editing a currency pair and the system report in «About» are still read from the server.
- **Confirmation windows with three buttons**: when the buttons do not fit on one line, they go in a column, each as wide as the window: «Cancel» first, the one that deletes last.

#### ⚙️ Settings, plugins and accounts

- Changing your email waits for confirmation when email works: with email set up and \`LIBREFOLIO_PUBLIC_URL\` set, a new address in Profile is not used until you click the link sent to it (valid for 24 hours) while signed in to your account. Already signed in, one click is enough; otherwise the page asks you to sign in first and brings you back. Your old address is told at once. You stay signed in on the browser you confirm from, and your other devices are signed out. The page tells you as soon as it opens whether you need to sign in, whether the link belongs to another account (with «Sign out and sign in with the right account») or no longer works; the page and the emails put one idea per line, with the important words in bold. Without email nothing changes: the new address applies straight away.
- Settings › Plugins: **All** now lists each plugin once, under its family; the shared settings cards (such as the CoinGecko account) are under **Shared** and are reached from the plugin that reads them. A search that finds only a shared card offers «n results in Shared».
- Settings: the filter menu (Plugins, Preferences, Global settings) stays in view while you scroll; choosing a filter brings you back to the top of the list.
- Email change: the confirmation page shows the address you are about to confirm, and its messages are shorter.
- API: \`POST /email/email-change/check\` also answers \`new_email\` when the link is \`ready\`.

#### 🐳 Docker, backups and documentation

- **Linked charges have their own guide**: what they are and why to link them, the form, the list and the workspace, and what happens when a change would break a link.
- The admin guide now opens the backup chapter with a quick start for making a backup from the app, with screenshots: the command line is no longer the first thing you see.
- **The Docker image is about 22 MB lighter**: the 30 default avatars are WebP in the image (2.6 MB instead of 24.7 MB), and so are the copies a new instance seeds into its data folder. Instances already started keep the avatars they have.
- **The documentation site is much lighter**: its pages no longer carry the theme's indentation; the developer manual, English only, is no longer copied into Italian, French and Spanish (the old addresses lead to the English page, and the language selector says the manual is in English); each page no longer carries the whole menu, which it reads once per language from one file. The site's HTML goes from 387 MB to about 55 MB; the pages look and work the same, and the menu file is downloaded once per release.
- The Docker image is lighter: the tools that build the guide, and two libraries no code used, are no longer in it.
- **The manual matches the app again**: every user, administrator and financial-theory page was checked against the code of this release, and some 450 statements that no longer held (labels, defaults, limits, formulas) were corrected.
- **The documentation home shows the download numbers**: the *Stay updated?* box reads the Docker image downloads (total, last 30 days, a small daily chart) and the Watch and Star counts when GitHub answers; without an answer the box stays as before, with no numbers.
- **Shorter guide pages**: the longest user pages (positions, asset creation, PAC allocator, relinking, the bulk workspace, Danske Bank, Crédit Agricole) are split into sub-pages, without changing their addresses; the developer manual is rewritten in short pages, each one checked against the code.
- **A developer manual in short pages**: its long pages (security, architecture, plugins, frontend, backend core, FX, API and tests) are now folders of short pages, one topic each, with every link updated.
- A backup asked for by the hosting panel is no longer kept among the backups on the server: the panel downloads it and deletes it, and one it did not delete is removed about an hour after it ended. It never shows in the list of backups on the server and never pushes your own backups out in the automatic clean-up; until it is removed it counts in the space used. Hosting panel backups kept by an earlier version stay until you delete them or the clean-up removes them.

### 🐛 Fixed

#### 📥 Broker imports

- Bitvavo: staking rewards (status «Distributed») were skipped and never imported; they are now imported as Rewards.
- Investimental (beta): an order filled in several parts is imported with its whole executed quantity and amount; before, only its last part came in (an order selling 210 shares was imported as 64). If you imported such an order before, delete that trade once and import the file again: the corrected trade arrives as a new one. A file that starts with an order already under way cannot give its whole quantity: that order is left out, and a warning shows what the file has, for you to enter it by hand.
- Investimental (beta): each executed order now brings its commission, as a fee linked to its trade; before, the commission was lost. It is read from the order log, so it may differ slightly from your statement, and a warning asks you to check it. Orders you imported before keep their trade: importing the file again brings their fees as free rows, which you link to their trade from the selection.
- The import wizard's «Corrections» step shows the ticker and quantity of a possible stock split instead of raw placeholders.
- Importing a report no longer shows a success message when the change of an asset's identifiers was not saved.

#### 🧾 Transactions and linked charges

- On a phone, the transaction window no longer scrolls sideways when the asset has a long name: the fields shrink to the screen again, in view and in edit. The defect was already in 1.3.0.
- On a phone, the date of the transaction window is shown whole: the date and the type now sit one under the other, as the quantity and the amount already did.
- A transaction opened read-only from a broker's Transactions tab showed its amount with a minus sign and a red border (the first one opened there, before the app had loaded the transaction types): it now shows it as edit does. A read-only transaction no longer shows the hints for typing its quantity and amount, nor an error on a field you cannot change, such as a quantity imported with more than 10 decimals.
- A transaction opened read-only from a broker's Transactions tab now offers the edit pencil, as on the Transactions page, to who can edit that broker.
- «Relink events» (Transactions) shows «Link selected» only when a selected row has one event that day, and «Create events» only when one has none; each acts on its own rows.
- Transactions editor: «Reset row», «Reset selected» and «Reset All» now also undo a merge into a transfer or an exchange that was not saved yet. Before, the merge stayed queued without showing, and «Save All» sent it anyway; a new transaction in such a merge could be left out of the save.
- Transactions editor: «Reset row» and «Reset selected» on a half of a saved pair split and not saved yet now undo the split too. Before, the pair came back as one row but the split stayed queued, and «Save All» split it anyway.
- Transactions editor: after «Split pair» on a saved transfer, editing the withdrawal half twice no longer turns it into a deposit with a positive amount, which made «Save All» fail.
- Transactions editor: after «Split pair» on a saved transfer, a half whose type you swap in its form (a deposit made a withdrawal, or the other way) is now saved with that type: until now «Save All» failed.
- **In the grouped transaction list, the selection bar's actions take every selected row**, those on other pages too, as its counter says: «Delete» and the other actions used to take only the rows of the page in view.

#### 📊 Dashboard and Allocation

- After an asset's type was changed, the «By type» allocation kept showing the old type for up to 24 hours.
- While the Dashboard waits to reload after a change of the broker filter, it shows that it is busy instead of silently keeping the old totals.
- A dividend or interest paid and spent on a purchase the same day (for example a broker's automatic reinvestment) now counts as reinvested returns, not as new capital, in the Growth chart's purchases and in the split of your cash between money you deposited and money the portfolio generated. Net worth, P&L and income do not change.
- Dashboard and broker tabs no longer run past their bar at medium widths: the words shrink to fit, then give way to the icons.

#### 📦 Assets: list, search and editing

- Switching tabs on an asset's page keeps the date range you chose.
- Borsa Italiana bonds: the maturity in the description is now right on English pages and for maturities after 2068. An asset already saved with a wrong date is fixed at the next read of its enrichers.
- Assets: the «n selected» chip always clears the whole selection, and the column menu and column resizing act on both asset tables (yours and the others'); before, one of the two could be left out.
- The «Schedule Configuration» window scrolls inside when it is taller than the screen, so «Save» is never cut off on a small window.
- Assets table: the last-price and Δ columns are wide enough for their figures, so a long price or a French «+423,30 %» no longer runs into the next column.
- Assets list: a card's change over the period (the Δ under its price) no longer disappears for a minute when the period's full figures arrive after the live quote.

#### 🧬 Asset profile and enrichers

- An asset's **Profile** tab no longer shows an old profile after the profile was written elsewhere — by the weekly read, by the read after a save of the enrichers, by a merge or in another browser tab: opening the asset reads it again, and a merge refreshes both assets.
- An asset's profile keeps **one datum per day for a source**: reading it again the same day, or with the same date of the source (**Realign** twice, a sync soon after), updates that day's value instead of adding a version, and the **Classification** menu lists each «data as of» date once.
- Every currency field of an asset's profile and of the plugins is the searchable currency field, with the flags — by code, name, symbol or country — instead of a list of every currency that could not be filtered: in **Edit data**, the currency of **Fund size** (and of every amount) and **Fund currency**; CoinGecko's **Market capitalisation currency** (enricher), **Price currency** (price source) and **Preferred currency** in the plugin settings, which offer only the currencies CoinGecko supports, and justETF's **Price currency**.
- **Edit data** of an asset's profile: **Domicile** and **Issuer's country** are chosen with the searchable country field, with the flags — by name or code — instead of a list of every country that could not be filtered.

#### 🔌 Price sources

- A past day's close is never overwritten by a live quote: a quote read before midnight only fills a day that is missing. Outside market hours an asset's last trading day also keeps its full candle (open, high, low) instead of a close-only point.

#### 💱 Exchange rates

- FX page: after one comparison load failed, the comparison no longer stops updating; the next loads still run.
- The Banca d'Italia icon now shows in the route window, in the plugin settings and in the user guide: the bank's site does not let other sites show its icon, so LibreFolio serves a copy.
- FX page, period «All»: a pair added meanwhile no longer sends every pair back to download its whole history; the pairs already known start from their first day.
- FED exchange rates for 16 currencies were stored upside down (JPY, CAD, CHF, SEK, DKK, NOK, CNY, INR, BRL, MXN, ZAR, SGD, HKD, KRW, TWD, THB): 1 JPY showed as 158 USD instead of 0.0063. Rates already stored are not changed. To correct them, open the FX page, choose the «All» period and use «Sync All»: every pair whose route uses FED, also as one step of a chain (for example INR → USD → EUR), is fetched again and overwritten.
- The Bank of England (BOE) provider downloaded nothing, because the Bank's database changed its download address; it works again. Its euro rate also came from the wrong series (euro against the US dollar instead of against sterling): every pair whose route uses BOE for the euro stays wrong until you sync it again the same way («All» period, «Sync All»).
- Exchange rates: when a pair has several routes, each route now saves the rates of its own provider. Before, a pair could save another route's rate under the first route's provider name; a new sync of the period rewrites the rows.
- FX › «Add Pair»: the «Providers» legend now shows each provider's icon, as the routes below it do.
- FX: a pair can no longer be synced twice at once. While a pair syncs, its **Sync** buttons are off and say so, **Sync All** counts for every pair it covers, and the server refuses a second request for the same pair (409) instead of starting it. The weekly sync leaves a pair you are syncing to your sync.
- API: \`POST /fx/currencies/sync\` answers **409** \`fx_sync_in_progress\` (with the busy pairs and when their sync began) when a pair of the request is already syncing.
- A click on a provider badge or a note inside an FX route now adds the route, and a click on the warning or the badge of an asset in the asset pickers now chooses it: the small tooltip on those parts used to swallow the click.
- FX page: when the configured pairs cannot be read again after «Add Pair», the pairs on screen stay and a message says so, instead of giving way to an error box. The same holds for «Reload All».
- FX page: when the rates cannot be read again after «Reload All», a sync or the reload of a card, the cards keep the rates they showed and a message says so, instead of going blank. While the rates are read again, the previous chart stays on screen.

#### 🧮 Lots analysis

- In the lot comparison chart, the dashed legend mark of «estimated at cost» has the same colour as its line.
- «Analyze Lots» now scrolls all the way to the lots panel on slower machines.

#### 📉 Risk Analysis

- Risk lab: after a sync, the lab asks again which assets can be analysed over the period, so an asset whose prices the sync brought in becomes selectable without reloading the page.
- Risk lab: each section asks once when the lab opens about the assets it can analyse, instead of twice.
- Risk › «What if…?» on a phone: the «Simulation» parameter fields now all have the same width.
- **Risk › What if…? on a phone**: the period of the simulation and of the replay no longer push their box out of the screen.
- **Risk › «Am I being paid for this risk?»: changing the risk-free rate no longer empties the table.** The benchmark's row, beta and correlation stay, and the figures the rate changes move to their new value when it arrives; the «What if…?» results of an asset are kept too.
- **Risk on a phone: «Compared with» and the «Risk-free rate» put their label on the left and their field on the right**, as the simulator's controls do, on the Dashboard, a broker, the lab and an asset.

#### 🎯 Portfolio rebalancer and PAC allocator

- In the PAC result, the exposure bars draw every sector in its own colour: sectors with a space in their name (Health Care, Real Estate, Consumer Discretionary…) were drawn in the grey of «Uncategorised».
- PAC allocator: on a busy server, a calculation that had finished could be shown as failed, «The calculation process stopped unexpectedly.». Its result is now read.
- **Portfolio rebalancer and PAC allocator: a plan proven optimal says so.** It reads «Proven optimal» and «Completed» instead of a false «time limit reached», also when a tie-break was set aside by the exact check.
- **Portfolio rebalancer and PAC: cash that no buy can reach no longer stops the plan.** The plan is published instead of stopping or saying the minimums exceed the base; that cash pays only its own conversion.
- PAC allocator and Portfolio rebalancer: the proof section no longer promises the same plan for the same data: it says that no plan beats the score of a «Proven optimal» plan, within the solver's small calculation margin.

#### 🤖 AI Export

- Pressing Escape inside the AI Export menu closes only the menu, not the panel under it.
- **AI Export: the portfolio drawdown follows the brokers of the export**: it counted every broker you can see, including brokers only shared with you and those left out by the Dashboard's filter.
- AI Export: the FX volatility is one figure: the FX summary, the conversion timing context and the history of returns all use the sample deviation, as the Risk page does (they used two definitions).
- **AI Export: a copy the browser refuses is not lost.** When the window was not active, the export stays ready and «Copy the ready text» copies it without computing it again; the message says why.
- AI Export: the technical overview no longer lists as «unavailable» the indicators it does not report (Portfolio, Broker, Asset and FX), and the asset's own export gains its daily volatility.
- AI Export: no rounding tails in the returns of the technical overview («-8.000000000000007%» → «-8%»).
- **AI Export: the FIFO lots count your share of a shared broker.** On a broker you own only in part, the lots of a portfolio or asset export now count your share, as the positions already did; before, they counted the whole account. The export of a single broker page still counts that broker whole, and the lots page is unchanged.

#### 📈 Charts

- **PPO uses exponential averages, as it is defined**: it computed them as simple averages, so its two lines and its histogram — on the charts and in AI Export — now show different values.

#### 🖥️ Interface and accessibility

- The FX, Files and Assets lists no longer blank out to a spinner after a refresh or an edit: they stay on screen while the new data arrives.
- After Escape or a choice in a two-level list (such as the asset type), the keyboard focus goes back to the field.
- Confirmation dialogs with many items write their count in your language.
- The scheduler's buttons that remove a time have a translated name for screen readers.
- Tables: in a table sorted on a column, typing in an editable cell (for example the weight of an asset's countries and sectors) no longer moves the row away from the cursor; the order updates when you leave the field or press Enter.
- Brokers: the footer of a broker card now sits at the bottom of the card, with no empty band under it, when a neighbouring card is taller.
- The notes on a currency route, the warning of an asset in the picker and the hint of a suggested asset can be read without a mouse: press and hold, or move to the row with Tab; a screen reader reads them too.
- The formula in the «Δ%/year» column head of the measures is drawn as a formula, not as raw text.
- In the sync results, Enter on the retry button works, and «Retry» has a name; in the asset distribution editor, the «Ask the source» button says why it is off.
- A busy or disabled chip inside a banner no longer lights up on hover, and a row-menu item with a hint no longer shows two tooltips at once.
- In the file uploader, Enter on a file's edit, rename or remove button no longer also opens the file dialog; in a tree picker (the chart signals), Enter on the search's clear button empties the search instead of choosing the highlighted item.
- Clicking a sortable column title sorts the table without leaving its explanation stuck open.
- Help icons and status signs have a short name for screen readers, and their explanation is read as the description, instead of an unnamed button or the whole text as its name.
- Escape closes an open explanation; inside a dialog, an explanation opened with a click or Enter closes first, and a second Escape closes the dialog.
- Screen readers read a formula in a help text as words, not as its LaTeX source.
- A click elsewhere in a dialog now closes a pinned tooltip.
- The style choices of a chart signal (markers, line type, width) are now named in your language, also for screen readers, instead of English codes such as «arrow» or «width 2».
- On a phone, a long press on a column title that explains itself opens its help and no longer selects the title's text.
- The asset picker's list is wider on a large screen, so the names stay readable beside their type and currency.
- Broker icons no longer ask the server about brokers one by one: no more «404» lines in the browser console for other users' or deleted brokers.
- On a phone, a long press on a tab, a list option or a row of the asset picker no longer selects its text or opens the browser's menu: it shows the control's name, as on every button.
- A failed load of brokers or assets no longer writes the whole request to the browser console.
- A tooltip no longer flashes in the top-left corner before taking its place, and a pointer passing there no longer keeps it open.
- The tooltip of the Sine Wave benchmark's amplitude said «peak-to-peak»; it now says what the value is: how far the wave rises above and falls below its centre line.
- The side menu no longer shows a vertical scrollbar when its pages do not fit (a strong zoom, a phone): it still scrolls with the wheel, a swipe or the keyboard.
- Asset calendar window presets: the help shows «days» instead of a translation key; lot comparison chart: the «return not definable» note is now translated.
- Many texts that stayed in English in every language are now translated: the asset interest schedule, the price and event CSV help, the provider check results, sync and delete errors on asset pages, file upload errors, the FX route list and the scheduler's server clock. Switches and broker icons are named in your language for screen readers, and the Italian broker card says «Utile/Perdita».
- The parameter names of the currency pair and asset comparison signals, the volume line of the candlestick tooltip, and the preview lines of the asset data editor and the welcome page now appear in your language.
- The promote and merge dialog, a new transaction pair, the delta days filter and two import error messages are now translated. The import wizard now explains correctly which file is used when two exports overlap, and the Italian, French and Spanish bulk editor marks context rows as read-only.
- The tags and description rows of the transaction action dialog are now translated.

#### 🗂️ Files and storage

- The page numbers of the Files list stay at the bottom of the window while you scroll, as on the other pages, and the selection bar at the bottom of a page no longer covers a table's page numbers.
- Uploading a \`.json\` file no longer loses its contents, and files with an unusual or very long extension are stored safely.
- **Image previews keep the format of the file**: the thumbnails of uploaded JPEG, WebP and GIF files were always sent as PNG, several times heavier for a photo; they now come in their own format.

#### ⚙️ Settings, plugins and accounts

- Signing out while a page is still loading now always returns to the plain sign-in page, instead of offering to come back to that page.
- In Profile, the username and email fields are as wide as the password field, so a long address is no longer cut.
- Settings › About now also lists the Risk and Tools plugins that fail to load.
- Settings › Plugins: typing an API key or a token no longer makes the browser offer to save a password (the key fields are masked text fields, not password fields).
- Choosing several preferences quickly (for example two line shapes in a row) no longer saves an earlier choice: the preferences are saved one at a time, and the last one wins.
- Preferences changed at the same time from two tabs or two devices — one the theme, the other the line shape — are both kept; before, the later save could drop the other one. The defect was already in 1.3.0.
- **Settings › Plugins** no longer jumps once it has loaded: CoinGecko's card is drawn whole from the start, with its «Powered by CoinGecko» line and a one-line **Preferred currency** field, so scrolling back up no longer hides the header again.
- Someone who knows a user's username or email can no longer lock that user out: ten failed sign-ins now block that username only from the address they came from, and the user still signs in from anywhere else. The 50 failures per address stay as they are; behind a reverse proxy LibreFolio does not trust, the block still applies to everyone behind it.

#### 🐳 Docker, backups and documentation

- The backup command reads \`--password-file\` and \`--instance-key-file\` with a single open: a file swapped after the check can no longer be read in its place.
- On an instance blocked by its hosting provider, the administrator also sees the «Backups already kept» and can download them, not only make a new one.
- Documentation site: the language alternates of each page (\`hreflang\`) point to the right page inside the site; before, they lost the site's folder.
- **User guide: country flags show as flags on Windows too** (they printed two letters), drawn by the same self-hosted flag font as the app; the guide no longer loads the emoji font from Google Fonts.
- **Emoji look the same in the app and in the user guide on Windows, Linux and Android**: LibreFolio ships its own emoji font (Noto, only the emoji it uses, about 300 KB, loaded once). Apple devices keep their own emoji.
- \`./dev.py backup pending --recover\` with no restore waiting now says that there is no restore state, instead of a message that also spoke of a state it can read.

### ⚠️ Breaking changes

#### 📥 Broker imports

- Directa: a withholding row whose label also names the income («Rit.provento etf», the withholding on an ETF income) was imported as a dividend with a positive amount; every «Rit.…» row is now a tax. If you imported a Directa file with such rows, delete those dividends once and import the file again.
- Danske Bank: a trade is now imported without its commission, which becomes a fee of its own, so the trades of a file imported before no longer match it. To import such a file again, delete the Danske Bank transactions you imported from it once, then import the files again; deposits, withdrawals, dividends and taxes are recognised as before. The cost and average price of a Danske Bank purchase no longer include its commission, which now counts among the lot's charges, so these figures (and the gross P&L) change for Danske Bank.
- **XTB: the old CSV export is no longer read; export the Excel report.** XTB no longer offers the *Cash Operations* CSV of xStation 5. Transactions already imported from a CSV stay as they are.

#### 🧬 Asset profile and enrichers

- An asset's description, countries and sectors are voices of its profile only. \`POST\` and \`PATCH /api/v1/assets\` no longer take \`classification_params\` (a request that sends it is refused with 422): send them as \`profile\` (\`{"description": …, "geography": {…}, "sector": {…}}\`). \`GET /api/v1/assets\` no longer returns \`classification_params\`, \`GET /api/v1/assets/query\` no longer returns \`has_metadata\`, and the provider probe (\`metadata\`) gives an asset's type, currency, name and identifiers only. Read them with \`POST /api/v1/assets/profile/query\`.
- The upgrade to 1.4 moves each asset's description, countries and sectors into its profile, then removes the old \`classification_params\` column. A value LibreFolio could not read in 1.3 (a broken entry, weights that do not add up to 100 %) is reported in the upgrade log and not kept.

#### 🎯 Portfolio rebalancer and PAC allocator

- The PAC allocator's Tool contract is now 2.0.0: a route no longer takes a required purchase (set a minimum on the target entry instead), the request names its \`operation\` (\`plan\` or \`preview\`), and the solution carries \`plan_accounts\`.

#### 🤖 AI Export

- AI Export: the \`asset.identity\` component moves to version 2 and no longer carries the asset's classification (countries and sectors); a new component, \`asset.profile\`, carries the asset's profile data with the date of each value, wherever \`asset.identity\` is exported. A prompt or tool that read the classification from \`asset.identity\` now reads it from \`asset.profile\`. The countries and sectors you set in 1.3 count from the asset's first day in LibreFolio (its creation, first price or first transaction), so an export of a past period still carries them.
- AI Export API: a snapshot request without \`broker_ids\` reads the brokers you own (before: every broker you can access); \`asset.position_scope\` v2 says \`OWNED_BROKERS\` / \`REQUESTED_BROKERS\` (before \`WHOLE_ACCESSIBLE_PORTFOLIO\` / \`SCOPED_BROKERS\`); \`broker.concentration_comparison\` v3 says \`owned_brokers_whole\` and is unavailable (\`broker_not_owned\`) on a broker you do not own; a new 422 reason, \`no_owned_brokers\`.

#### 🐳 Docker, backups and documentation

- Backups: the origin \`pre-restore\` is gone from the API (\`origin\` in \`GET /api/v1/backup/instance/jobs\`, \`backup_origin\` in the check of an archive before a restore) and from the «Made from» filter of the backups list. No LibreFolio ever made a backup of that origin: the copy a restore keeps to go back is not a backup, and it goes at the first successful start.

#### 🛠️ Server, API and command line

- Missing exchange rates are no longer reported as text in \`errors\` by the price query, event query and conversion endpoints: they come in a new \`fx_issues\` list of \`{code, from_currency, to_currency, first_date, last_date, count}\`, in the direction of the conversion.
- Transactions API: only an Asset Transfer, a Currency Exchange and a Cash Transfer are pairs. Two other rows sent under one \`link_uuid\` (two fees, two buys) are now refused with \`pairTypeNotLinkable\`; pairs already stored are not touched.
- \`PATCH /api/v1/assets\` is all or nothing: if any item has an issue, nothing is saved. The response gains \`committed\`, \`issues\` and \`warnings\` (codes \`assetNotFound\`, \`indexWithTransactions\`, \`assetNameTaken\`, \`patchFailed\`; warning \`assetFamilyChange\`). A name already used by another asset is reported as \`assetNameTaken\` instead of a generic failure. The new \`POST /api/v1/assets/validate\` runs the same checks and never saves.
- \`POST /api/v1/portfolio/lots/analysis\` answers in a new shape: the parts no matching method changes (\`asset_id\`, \`target_currency\`, \`quote_base_quantity\`, \`range\`, \`calculation_metadata\`, \`market_price_history\`, \`broker_wac_history\`, \`cumulative_wac_history\`) stay at the top; everything read from the lot replay (\`calculation_status\`, \`data_quality\`, \`lots\`, \`gantt_segments\`, \`custody_history\`, \`lot_events\`, the value, return, price and performance histories, \`income_events\`, \`economic_allocation_groups\`, the orphans) moves under \`methods.FIFO\` / \`methods.LIFO\`. The request takes \`matching_methods\` (default \`["FIFO"]\`).

## [1.3.0] - 2026-11-10

**LibreFolio 1.3 «Keyholder»** is the release for whoever runs the instance: it gives the administrator what is needed to open LibreFolio to family and friends, and to keep it safe.

- 👥 **Users and access**: a Users tab to manage accounts, invitation links, registration Open, By invitation or Closed, password-reset links, and one table with every account link still open.
- ✉️ **Email, optional, through your own SMTP server**: verification at sign-up, *Forgot password* by email, invitations sent by email, and a notice when an account's address changes.
- 💾 **Backup and restore of the whole instance**: from Settings or the command line, in clear or encrypted with a password (\`.lfbk\`); a restore is checked on a copy first. A bar in the Files page shows the space the instance takes.
- 🔐 **Security**: a Security tab with the configuration checks, an instance key for the stored secrets, secrets read from files, a limit on failed sign-ins.
- 🎨 **A new palette**, «Stone and Sage» in light and «Slate and Sage» in dark, and theme and line shape saved in your account.
- 📊 **Every day**: the broker page works like the Dashboard, prices follow the market every minute, a Rolling Return view in the charts, unit price in the transactions, Fineco out of beta, Crédit Agricole on report sets.

### ✨ Added

#### 📥 Imports and transaction editing

- **Generic CSV: choose how your dates are written** (Settings › Plugins). Day first or month first, with a four-digit or a two-digit year (\`dd/mm/yy\`, \`mm/dd/yy\`, \`yy/mm/dd\`) or \`yyyy-mm-dd\`; each option shows a complete example (\`dd/mm/yy\`: \`03/04/26\` = 3 April 2026). \`03/04/2025\` becomes 4 March with «month first»; \`25/12/2025\` stays 25 December either way. Files parsed before a change of the setting say they need parsing again. A row whose date cannot be read is left out and reported, row by row, with where to fix it (the file, or the date format in Settings › Plugins, then Re-parse all).
- **A read-only «Unit price» column** in the transactions table and in the bulk editor, next to the amount: the price per unit a trade implies (the amount divided by the quantity, the same calculation as the form's Total / Unit price toggle). Hide it from the column menu if you do not need it; it is empty for a row without a quantity and an amount, and for the legs of a pair.
- **Buy or sell: type the total amount or the unit price, and the other is computed at once**, with exact decimals rounded half-even. A saved transaction shows both.
- **A date before 1900 asks for a confirmation once**, in the transaction form, the bulk editor and the import review: such a date is usually a typo.
- A currency exchange explains its two dates, in the form and in the guide: they usually match, and differ when the broker credits the new currency on another day.
- **Japanese, Chinese and Korean statements preview under the strict content policy.** The CJK fonts are served by LibreFolio, downloaded once from a pinned version and checked against fixed hashes; the browser never loads them from outside.
- **Import wizard: a date the Generic CSV cannot read is reported**, with the row, the value and the format, and where to change it (Settings › Plugins › Broker imports › Generic CSV › «Date format», then «Re-parse all»).

#### 📊 Dashboard, lots and portfolio

- The portfolio's data-quality report lists the exchange rates it values your holdings with that are more than 7 days old (\`stale_fx_pairs\`), like the stale prices, and a banner warns about them.
- **Dashboard: a transfer between two brokers you own at different shares now shows an info note**: each side counts at its own share, and the difference counts as a gain or loss.
- **Start Value and End Value explained.** The positions table's two headers have a tooltip, and the positions guide's sentence on them is now in Italian, French and Spanish too.
- **Dashboard positions chart: a third view, Rolling**, next to Abs and %: how much each asset's price moved over a window that rolls along the period, to compare assets with each other.
- Positions contribution: a row closed in the period says how it closed (a sale, a transfer, with the receiving broker when you can see it, or an adjustment).
- **The Dashboard and the broker page follow the current prices**: every minute while you use them, amounts, KPIs and positions update by themselves; they stop when the tab is hidden or after two minutes without input («Updates paused») and resume at your next action.
- **Data-quality warnings on the broker page:** old prices, missing or old exchange rates and their sync buttons appear there too, for every role.
- **Positions chart: choose the window of the Rolling view.** One week, one month, three months, one year or a custom window; it starts from the automatic one.
- The allocation pie by asset shows the asset's icon in its tooltip too, as the pie by type does.
- Asset allocation pies: the By Asset and By Type tooltips show the asset type as a badge next to the icon; the Liquidity slice shows a Liquidity badge, in the colour of the cash bar.

#### 📈 Charts

- **Assets and FX lists: a third chart view, Rolling Return**, next to Abs and %. The toolbar switch applies it to every card and remembers it (the FX list still opens on Abs); each card's button cycles % → Rolling Return → Abs and keeps its own choice. The asset detail page opens in its card's view, and a view or a Rolling Return window chosen there becomes the card's. The calendar Rolling Return is now available on FX pairs too.
- **Chart Settings: the preview opens in the saved view**, with a Rolling Return preview and its window: automatic until you choose one, the largest preset that fits the period shown, as on the cards and on the asset detail page.
- **Lots: every marker on the Lot Life chart explains itself.** Hover, tap or focus a marker (▲ purchase, ▼ sale, ◆ transfer, + / × adjustment, │ split) on the Lot Life & Custody chart to see what happened, when, how many units (hidden in privacy mode) and at which broker: From and To for a transfer between your brokers. When several events fall on the same day, the tooltip lists them all.
- **Compare an asset with an exchange rate, and back.** A comparison chosen in a card's or a chart's signals now draws on the Assets and FX list cards and on both detail pages, also when the page is opened fresh.
- **Choose the shape of your chart lines** in your settings: segments (the default), steps or a smooth spline, for every chart. An administrator sets the default for everyone in Global Settings (**Default Chart Line Shape**).
- **Preferences says where the theme and the line shape come from**: a **Global** badge when they follow the administrator's default, a button to follow it again, and an **Auto** badge when the theme is left to your browser. Like the language and the currency, a change to the theme or the line shape, the way back to the default included, applies only when you **Save**.
- **Chart tooltips show the day of the week** after the date, and the pointer stops on days, never between two.

#### 📉 Risk Analysis

- **Risk: the correlation matrix can be ordered by type, sector and area**, and the bars of the return histogram show the app's tooltip.
- **Risk tables show five rows per page** (5, 10, 25 or all), in the risk lab and in the risk levels; a click on a point of the risk/return chart opens the page of its row without moving the view.
- **Risk: the partial-results notice counts the excluded assets** and shows each one as a badge; the return histogram's bars show their days and share.
- **The simulation horizon takes years, months and days**, such as \`2y3m5d\` or \`24m66d\`, as well as a plain number of days: a year counts 365 days and a month 30, and the total shows under the field.
- **The loss cards say which loss it was**: the worst fall shows from which peak to which low, and the bad month shows the worst stretch of a month actually seen, with its first and last day.

#### 🔌 Price and exchange-rate sources

- **Plugin settings, the foundation**: an asset or exchange-rate provider plugin can declare the settings it needs (an API key, a region, a limit). Administrators set the instance-wide ones and each user their own, through \`GET /api/v1/settings/plugins\` and \`PATCH /api/v1/settings/plugins/bulk\` (all or nothing). Secrets are write-only and stored encrypted with a key derived from the instance key. An instance-wide field can also come from \`LIBREFOLIO_PLUGIN_<FAMILY>_<CODE>_<FIELD>\` or its \`_FILE\` form, which locks it. justETF and Borsa Italiana declare a search preference, and **Settings › Plugins** shows every plugin's settings.
- Test configuration shows until when a provider is paused after too many requests. API: live prices, asset refresh and FX sync results carry \`error_code="RATE_LIMITED"\` and \`retry_after\`.
- **Settings › Plugins**: price and exchange-rate sources can ask for settings. Personal ones are yours; instance-wide ones (an API key, for example) are set by an administrator, and a saved secret is never shown again, not even in a source's error message or in the address of an asset's page. A server variable can set the instance-wide ones and lock them. Each family and each plugin is shown with its icon.
- **Asset search**: justETF and Borsa Italiana can show only your preferred currency or language; a provider that still needs settings says so, with a «Configure» button, also in the provider panel of an asset; a legend explains the 👑.
- **The sync window warns before you start** when the period already holds stored prices or rates: it says how many of the assets or pairs have data there, which the sync replaces with the provider's values, manual edits included. On the Assets and FX pages, and on the detail pages of an asset or a pair.
- **Test configuration says what it read**: only the last few days of prices, while a new asset gets its whole price history when it is created.
- **Premium sources first in the asset search**: an instance can mark price sources as premium (\`LIBREFOLIO_ASSET_PROVIDERS_PREMIUM\`) and set their order (\`LIBREFOLIO_ASSET_PROVIDERS_ORDER\`). When a premium source takes part in a search, its results come first under a «Premium» badge, and the others wait in a closed «Non-premium sources (community)» section that, once opened, warns that LibreFolio does not vouch for them. Without a premium source the list looks as before.
- **«Can't find it? Let us know»** after every asset search: a report of the search — the text, the sources asked and what each answered, the currency, type and identifiers already in the form, the version — sent from your own device. \`LIBREFOLIO_SUPPORT_URL\` says where: an email address (\`mailto:\` and one address), or a support page that opens with the report in its address (\`title\` and \`body\`, as for a GitHub issue, so a support form can fill itself in) and copied for you; without it, on a self-hosted instance, a GitHub issue you review before sending; on an instance run by a hosting provider the link appears only once the provider sets an address. Nothing about you or your portfolio goes in it.
- **Units per single price, proposed by the provider.** Picking a **Search Online** result sets it like the name: Yahoo Finance's 100 for a London line quoted in pence (\`GBp\`), otherwise 100 for a bond and 1 for any other type, with a note under the field. **Ask Provider** proposes it as a ticked row when it differs. Nothing changes until you save.
- **Yahoo Finance fund details.** For an ETF or a mutual fund, the sector distribution, the fund description when the summary is missing, and «TER: x%» with the issuer at the end of the description.

#### 🗓️ Asset events and the data editor

- \`POST /api/v1/assets/events\` accepts \`mode: "create"\` for an event that must be new. One on a day and type the asset already has, manual or from a provider, is refused with 409 \`EVENT_EXISTS\` listing the events already there, instead of overwriting them. Each result also gives the \`event_ids\` it wrote, in request order.
- \`POST /api/v1/assets/events\` accepts \`delete_ids\`: events of the asset deleted first, in the same transaction. An id that is not an event of the asset is a 400 \`EVENT_NOT_DELETABLE\`, an event linked to transactions a 409 \`EVENT_IN_USE\`. Each result lists the \`deleted_ids\`.
- **«Relink events» creates what is missing:** event names are translated, with their emoji; you can create the missing event on the asset for one row or in bulk, and filter the table by asset and broker.
- **An «Export» button next to «Import CSV»**, in the edit panel of an asset's prices and of an FX pair's rates.

#### 💱 Currency codes

- \`./dev.py db currencies\` lists stored currency codes that are not ISO codes (names or numbers saved by earlier versions), and the server warns about them at every start.
- **Currency fields show what a non-ISO stored code stands for.** A currency saved as \`978\` or \`EURO\` by an earlier version stays visible in the picker, next to the ISO code it stands for (\`EUR\`), so you can pick the right one. Restoring a backup also warns about such codes before you confirm.
- The Dashboard's data-quality banner names a stored currency code that is not an ISO code (\`978\`, \`EURO\`) with the code it stands for, instead of asking for an FX pair that cannot exist.

#### 🗂️ Files and storage

- \`GET /api/v1/brokers/import/files\`: each file carries \`can_delete\`, true when the caller may delete it.
- **Files page: a Visibility column** shows whether each file is shared with every user or personal. From the row menu or a grid card you can share a file with everyone or make it personal again, with a confirmation, since the others lose it.
- **A bar in the Files page shows administrators the space the instance takes** (database, uploaded files, broker reports, backups), against the disk or against a limit they can set; a hosting provider can fix the limit with \`LIBREFOLIO_STORAGE_LIMIT_MB\`.
- **The space bar and its legend light up together** when you point at either of them.
- The space limit is also in **Settings › Administration › Global Settings**, category Memory, read-only when whoever hosts the instance sets it. *Open the settings*, on a refusal of the limit, leads there with the limit's row highlighted.

#### 💾 Backup and restore

- On a blocked instance, administrators can still back up the whole instance from the block page: the backup card of Settings › Backup.
- **Instance backup**: an administrator downloads a zip of the whole instance from **Settings › Backup**, or writes one with \`./dev.py backup create\` (and checks it with \`./dev.py backup inspect\`); it also works when the hosting provider has blocked the instance. Documented in Admin › Command-Line Tools.
- **Restore an instance backup**, from **Settings › Backup** or with \`./dev.py backup restore ARCHIVE\`. The archive is first checked on a copy — unpacked, brought to this version's schema and verified — and the report says what the restore would do: the backup's administrators, the migrations applied, the rows, and whether the ledger's totals still match. Nothing changes until you confirm. In the app you type a word shown in your language (pasting is refused); LibreFolio then restarts, and its next start applies the restore: the data swaps places with the checked copy in an instant, and if that start does not complete, the next one puts the data of before back. Success leads to the sign-in page; a failure shows on the same screen, with the reason. \`--dry-run\` still checks without restoring, and hosting providers can cap the upload with \`LIBREFOLIO_BACKUP_MAX_UPLOAD_MB\` (500 MB by default in the managed profile).
- **The old instance key at a restore** — \`./dev.py backup restore ARCHIVE --instance-key-file FILE\` takes the instance key of the installation that made a clear backup (a copy of its \`secrets/instance.key\`, or its old \`LIBREFOLIO_INSTANCE_KEY\` in a file). The check re-encrypts the saved provider keys with this installation's key instead of leaving them to be entered again. Command line only, with or without \`--dry-run\`; the key is never printed.
- **Secure backups** — in Settings › Backup, choose a *clear* backup (a plain \`.zip\`, as before) or a *secure* one: an \`.lfbk\` file encrypted with a password you choose, with the same rules and strength meter as account passwords and at least 12 characters. Only that password opens it, and a lost password cannot be recovered. A secure backup also carries the instance key that protects your saved provider keys, so restoring it on another installation keeps them.
- **Restoring a secure backup** — pick the \`.lfbk\` and type its password: a wrong password asks again, without sending the file again. The report says how many saved provider keys are re-encrypted with this installation's key, and how many must be entered again.
- **From the command line** — \`dev.py backup create --encrypt\` (or \`--password-file\`, \`--password-stdin\`: a password is never an argument), \`inspect\` and \`restore\` of an \`.lfbk\`, and \`dev.py backup decrypt FILE.lfbk -o FILE.zip\` to move an installation by hand.
- \`./dev.py backup pending\` shows the restore waiting for the next start, or how the last one ended; \`--cancel\` drops it together with its checked copy. A restore found waiting can also be restarted or cancelled from **Settings › Backup**.
- A restore never takes a database back to an older version: an archive made by a newer LibreFolio is refused (update first), and an older one is migrated on the copy. The archive must hold an active administrator. The instance key (\`secrets/\`) is never in it, so the restored instance keeps its own key: plugin secrets saved with another key must be entered again, and until then every start logs how many.
- Backups record the ledger's totals (cash per broker and currency, quantity per broker and asset): checking an archive compares them on the copy and warns when they differ.
- API: \`POST /api/v1/backup/restore/restart\` answers with a one-time \`outcome_ticket\`. For an hour, \`GET /api/v1/backup/restore/outcome\` with that ticket in the \`X-Restore-Ticket\` header, and no session, tells whether the restore was applied, rolled back (and why) or is still waiting — so the page knows the outcome even when the restart signed everyone out, as it does without \`JWT_SECRET\`. \`DELETE /api/v1/backup/restore/pending\` now drops the checked copy too.
- **Sealed nightly backups.** With \`LIBREFOLIO_BACKUP_RECIPIENTS\` (one or two \`age1…\` public keys), a backup is a \`.tar\` holding the encrypted archive, its random password encrypted with age for those keys, and a plain manifest: the instance itself cannot open it again. \`./dev.py backup keygen\` makes a key pair; the guide shows how to open a sealed backup by hand with \`age\`.
- **An interrupted restore no longer serves data it cannot vouch for.** When the state of a restore cannot be read, the instance shows a page that asks for the administrator (with a link to the instance's support when one is set), keeps every checked copy, and \`./dev.py backup pending --recover\` lets the administrator choose between the data of before and a new restore.
- Backup jobs report the archive's SHA-256; a restore report says that the accounts and credentials come from the backup, and warns when the confirming administrator is not in it. The guide explains nightly copies with restic or Backrest.
- **Backups stay on the server:** made from the app, the command line or a hosting panel, they are listed in a table (Settings › Backup and the new Files › Backups tab) with origin, type, size and SHA-256, ready to download or delete. Administrators can set an automatic clean-up by total size and by age; the latest backup is always kept.
- **Restore a backup the server keeps**: *Restore* on a kept backup's row (Settings › Backup, Files › Backups) checks it straight from the server, with no download and no upload; a secure backup asks for its password.
- **Check a password before you restore**: in the restore report, choose an administrator of the backup and type a password to know whether you will sign in with it afterwards. The password is never stored, logged or sent back.
- **A restore can wait**: *Decide later* keeps a checked archive, and Settings › Backup offers to resume or discard it from any tab or device. The report shows the backup's administrators with their pictures and a bar of what it holds; a restore that cannot go on asks for no confirmation, and one refused by the space limit gives its room back at once.
- *Refresh* on the list of kept backups, for the backups made from the command line.
- **Restore from the list**: *Restore* on a kept backup opens its report in a window, right where the list is. Every restore, an archive from your computer too, goes on in a window; closing it keeps the check for later, to resume or discard from the restore card.
- The list of kept backups has a **Once restored** column: the space the backup's contents take once restored, with the database, uploaded files and broker reports in its tooltip («—» for backups made before this version).

#### 👥 Accounts, sign-up and administrators

- **Every account link in Settings › Administration › Users.** Invitations, password-reset links, email verifications, the setup link of the first administrator and the owner's email change are all listed, each with its type, whom it is for, who created it, its dates and its state. Open links are in one table; used, expired and revoked ones are in a folded **Closed links** panel. Both tables sort, filter, hide columns and page through long lists. Password-reset and email-verification links can now be revoked too.
- **Managed instances: \`./dev.py user reassign-owner <username>\`** gives the administrator account back to the owner's address after a wrong confirmation: a new password link, the old password and the sessions revoked. \`user set-email\` also cancels an address-change link still waiting.
- **More users than the plan allows** (a smaller plan, or a restored backup): at the first sign-in the administrator chooses who keeps access, before any other page, and can download the full backup first. The others are deactivated, never deleted, and wait with a clear message. A restore says so in its report instead of refusing.
- \`./dev.py user create … --role user\` creates a regular account; without \`--role\`, the command still creates an administrator.
- **Who can sign up**: in Settings › Admin, «Registration» is Open, By invitation or Closed. \`LIBREFOLIO_REGISTRATION\` can set it from the server; the field then shows the mode in force, read-only.
- **Invitation links**: an administrator creates single-use links, valid 7 days, with \`./dev.py user invite [--admin] [--email …]\` or the admin API. The link opens the registration form with the role and, if given, the suggested address, which can be changed.
- **Password-reset links**: \`./dev.py user reset-link <username>\`, or the admin API, creates a single-use link valid 30 minutes. The user chooses a new password there, and every session of the account ends.
- **Initial administrator for hosting providers and scripted installs**: with \`LIBREFOLIO_ADMIN_EMAIL\` (and \`LIBREFOLIO_ADMIN_USERNAME\`, \`admin\` by default, and optionally \`LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN\` or its \`_FILE\`), the first start of an instance without accounts creates that administrator, not yet active, sets registration to invitations, and issues a single-use setup link valid 72 hours, written once in the log and emailed when email works, or the hosting panel's own link when it gives the token. On an instance with accounts the variables are ignored; a value that cannot be used stops the server, naming the variable. \`./dev.py user setup-link\` prints a new link. API: \`POST /api/v1/auth/setup\` sets the password with the setup link and signs in; \`POST /auth/tokens/inspect\` accepts \`admin_setup\`.
- **Initial administrator: the setup page.** The link \`https://<instance>/setup#token=…\` opens a page where the administrator chooses the password and is signed in. A link that no longer works says to ask the hosting provider or run \`dev.py user setup-link\`. On a blocked instance the page says the setup waits for the unblock.
- **Users tab: the administrator waiting for setup.** It shows the «Waiting for setup» badge and has no Reactivate; the API refuses to activate it (\`409 PENDING_SETUP\`).
- **Users tab: accounts waiting for their email verification.** An account that signed up and has not opened its verification link yet shows «Waiting for verification» instead of «Deactivated», even once the link has expired; hover over the badge, or open the row, for what to do.
- **Open registration, reachable from outside: a warning.** An administrator who reaches an instance with open registration through a non-local address sees a warning, with a link to Settings › Admin. When \`LIBREFOLIO_REGISTRATION\` pins the mode, the warning names the variable instead.
- \`LIBREFOLIO_MAX_USERS\` caps the number of accounts (unset: no cap). \`LIBREFOLIO_PUBLIC_URL\` prints full links instead of bare paths. \`LIBREFOLIO_BILLING_URL\` is for hosting providers.
- Admin API under \`/api/v1/users\`: list accounts, activate and deactivate, promote and demote, sign out of every device, restart the guides, reset links, invitations.
- \`./dev.py user reset-onboarding <username> [--flow …]\` restarts an account's guides.
- **Users tab for administrators** (Settings → Users): see every account and the open invitations with the places taken; deactivate, reactivate, promote, demote, sign out everywhere, send a password-reset link, restart the guides, and delete an account after a preview of what goes (deactivation offered first); invite with a single-use link whose server address can be edited and is checked from the browser. Deleting your own account now shows the same preview first.
- **Cancel an administrator's setup link**: Settings › Administration › Users offers «Cancel setup link» on the administrator still waiting for its setup. The handed-over link stops working, the account keeps waiting, and \`./dev.py user setup-link\` gives a new one; the waiting administrator can also be deleted directly, while «Remove administrator» stays off for it.
- \`./dev.py user set-email <username> <address>\` changes an account's email address from the command line (sessions ended and verification reset on a real change, as from the Profile).
- **Settings › Administration › Users shows each account's avatar**, or the first letter of its name, next to the name.
- Administrators choose who can sign up (Open, By invitation, Closed) from the **Users** tab too, and every row of the **Security** checks has a **Guide** button opening its documentation page.
- In the Users list, an info icon next to «Waiting for verification» explains what it means.

#### ✉️ Email

- **When an account's email address changes, the new address gets a short confirmation** that it is now the account's address, in the account's language, alongside the notice to the old address, which still shows nothing of the new one. The limits are 3 changes an hour per account and 3 emails an hour per mailbox.
- **Email, optional**: LibreFolio can send emails through your own SMTP server, named only by the \`LIBREFOLIO_SMTP_*\` variables, the password also from a file (\`LIBREFOLIO_SMTP_PASSWORD_FILE\`). Nothing of it is stored, shown in the app or put in a backup, and without a server nothing changes. **Settings › Administration › Email**, for administrators, says whether email works, which variable to fix when it does not, and sends a test email to your own address in your language. \`LIBREFOLIO_SMTP_MAX_PER_HOUR\` caps the emails of the instance (50 an hour by default); the startup checks report an unusable configuration and a server reached without encryption. Documented in the new admin page "Email".
- **Email links**: every link an email carries is built from \`LIBREFOLIO_PUBLIC_URL\` alone. While email works, the start log and Settings › Administration › Email say when that variable is missing or cannot be used, and \`GET /api/v1/system/instance\` tells whether emails with a link can go out.
- Settings › Administration › Email checks, from the administrator's browser, that \`LIBREFOLIO_PUBLIC_URL\` reaches this very instance, and warns, for this device only, when another server answers there or nothing does; the startup warning about \`LIBREFOLIO_PUBLIC_URL\` now lists every rule the address must follow.
- **Email verification at sign-up**: with **Require Email Verification** on in Settings › Admin, a new account, except the instance's first, waits for a link emailed to its address, valid 24 hours, and signs in once its owner clicks **Confirm my email address** on the page the link opens: opening the link alone confirms nothing, so mail filters that open links to check them cannot activate the account; the sign-in page offers to send a new one. The switch turns on only while emails with a link can go out (SMTP and \`LIBREFOLIO_PUBLIC_URL\`); turning it off always works and leaves the waiting accounts waiting. Verification emails go to the same mailbox at most 3 times an hour, and past 10 sign-ups an hour from the same network the accounts are created without their email, and the sign-up page says so: their owners ask for the link again from the sign-in page. API: \`POST /auth/register\` answers \`verification_required\` and \`verification_email\` (\`sending\`, or \`held\` when the email was held), or 409 \`EMAIL_VERIFICATION_UNAVAILABLE\` when no email with a link can go out; \`POST /auth/login\` answers 403 \`EMAIL_NOT_VERIFIED\` to a waiting account; \`POST /api/v1/email/verification/confirm\` and \`/resend\`.
- **Forgot password by email**: when email works and \`LIBREFOLIO_PUBLIC_URL\` is set, *Forgot Password?* on the login page asks for your username or email and sends a single-use reset link, valid 30 minutes, to the account's address. The answer is the same whether an account matches or not, and requests are limited per client, per name typed and per mailbox. The server commands stay, in a panel closed by default; without email the card shows them as before. API: \`POST /api/v1/email/password-reset\` (202).
- **Send by email**: the invitation and password-reset link dialogs of Settings › Users can email the link, a reset link in the language of its account and an invitation in the language chosen in the dialog, the instance's by default, with the outcome naming the language used, when email works and \`LIBREFOLIO_PUBLIC_URL\` is set. API: \`POST /api/v1/email/links\`.
- **Notice of an email change**: when email works and someone changes the email address of an account, LibreFolio writes to the address it had before, showing nothing of the new one, so its owner learns of a change they did not make. At most 3 such notices go out an hour per account and per old address; past that the change still goes through, without the notice.
- **Activation and password-reset emails share one limit per network**, \`LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS\` (20 an hour), beside the instance's hourly budget; wrong passwords never spend it. When an email is held, the page says how many minutes to wait, in a yellow box.
- **The LibreFolio logo in every email**: the green header shows it, attached inside the message, so it appears without loading anything from the web. The notice for a missing \`LIBREFOLIO_PUBLIC_URL\` gives an example made from the address you are using, with a Guide button.

#### 🔐 Security and secrets

- Secrets can be read from files: \`JWT_SECRET_FILE\`, \`LIBREFOLIO_INSTANCE_KEY_FILE\` and \`LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE\`, as Docker and Kubernetes secrets mount them.
- **Instance key**: one secret per installation, generated on first use in the \`secrets/\` folder of the data directory, or given through the environment. LibreFolio derives its encryption keys from it: back up \`secrets/\` together with the data.
- At startup the log warns about settings that leave the instance weaker: a short session key, a secret set twice, loose permissions on the instance key, \`SESSION_COOKIE_SECURE=never\`, a verbose log level.
- At startup, the log reports how many stored instance-wide plugin secrets the instance key can no longer read — after a lost key file, or data restored without \`secrets/\` — with what to do.
- \`LIBREFOLIO_CLIENT_IP_HEADER\`: behind a reverse proxy that passes the visitor's address in a header of its own (\`Fly-Client-IP\` on Fly.io, \`X-Real-IP\` from Nginx), the per-address limits of the emails (sign-up, «send the link again», forgotten password) count each visitor on their own instead of all visitors together. Unset by default; set it only when every request crosses that proxy. Without it, behind a proxy LibreFolio does not trust on a local address (a proxy container in front of the Docker image), these limits leave its requests out instead of counting every visitor together; the other limits still apply, and the log and the security checks say so.
- **A limit on failed sign-ins**: after 10 wrong passwords in 15 minutes for one username or email address, or 50 from one address, sign-ins wait (the login page says so). Wrong current passwords when changing the password or the email address, and **Send the link again**, count too. On by default; \`LIBREFOLIO_LOGIN_LIMIT=off\` turns it off for test instances, with a warning at every start. Behind a reverse proxy on a local address that LibreFolio does not trust, only the per-name limit applies, and the server logs a warning; trust the proxy with \`FORWARDED_ALLOW_IPS\` or \`LIBREFOLIO_CLIENT_IP_HEADER\`.
- **Settings: an «Administration» group and a «Security» tab** — the administrator's tabs (Users, Email, Backup, Scheduler…) sit under one group, and the new Security tab shows the instance's configuration checks, with a badge on the group when one needs attention. The tab bars never leave the selected tab under their edge fade.
- API: \`GET /api/v1/security/checks\` (administrators) evaluates the instance's configuration checks on demand.
- **Administrators see the security warnings from every page.** When Settings › Security has warnings or errors, a dot appears on the connection line of the sidebar (and on the menu button on a phone); its details link to the list.
- **The Security tab warns when this browser blocked a script LibreFolio did not send** (see the Content-Security-Policy under Breaking changes).
- **Help that fits the problem:** a check the administrator can solve links the guide; one that only the host can solve offers «Contact support», with an email already written.

#### 🏢 Hosting providers and managed instances

- **Hosting panel: \`instance_key: ok|mismatch\`** in the panel status. With a wrong instance key the panel's backup jobs stop (409 \`backup_instance_key_mismatch\`) and resume by themselves once the right key is back; \`LIBREFOLIO_INSTANCE_KEY_ACCEPT=1\` accepts a wanted key change for one start. The instance stays open.
- \`LIBREFOLIO_PROFILE\`: \`selfhosted\` (the default, nothing changes) or \`managed\`, for whoever hosts LibreFolio for others. In the managed profile a \`JWT_SECRET\` shorter than 32 characters stops the server at startup; elsewhere it stays a warning in the log. Documented in the new admin page "Hosting for Others".
- **Instance block, for hosting providers**: with \`LIBREFOLIO_BLOCKED=1\` the data stays, and whoever signs in sees a page saying the instance is blocked, with the deletion date when \`LIBREFOLIO_DELETION_DATE\` is set. To a signed-in user the API answers \`423 instance_blocked\` to everything except signing in and out, following a password-reset link already sent, deleting their own account, the block page, the public configuration and the health, readiness and version probes. A malformed value of either variable stops the server at startup, naming the variable.
- On a blocked instance, administrators see **Manage subscription** on the block page, linking to the hosting provider's billing page set in \`LIBREFOLIO_BILLING_URL\`.
- \`GET /api/v1/system/block\`: the block state behind that page, for signed-in users.
- Hosting panels can download backups of the whole instance with a token: set \`LIBREFOLIO_BACKUP_DOWNLOAD_TOKEN\` (or its \`_FILE\`) and call \`/api/v1/backup/panel/jobs\` with \`Authorization: Bearer\`, also on a blocked instance. Off by default.
- **Scheduled wake-up**: \`POST /api/v1/system/wake-sync\` runs the price and exchange-rate updates that are due, for a hosting panel or a cron; off until \`LIBREFOLIO_WAKE_TOKEN\` is set. Documented in the new admin page "Sleep and Wake".
- **Idle suspension on Fly.io**: with \`LIBREFOLIO_IDLE_SUSPEND_MODE=fly\` the machine asks Fly to suspend it after \`LIBREFOLIO_IDLE_SUSPEND_MINUTES\` (5) without a user and with no work in progress; Fly resumes it at the next request. Off by default; documented in the admin page "Sleep and Wake".
- The start log names an unusable hosting-panel backup token (\`LIBREFOLIO_BACKUP_DOWNLOAD_TOKEN\`) or restore upload limit (\`LIBREFOLIO_BACKUP_MAX_UPLOAD_MB\`) right away, not at the first call.
- **Hosting-panel setup status**: \`GET /api/v1/panel/status\` tells a hosting panel whether its customer has activated the instance (\`none\`, \`pending\` until a given time, \`done\` or \`expired\`) and nothing else; off until \`LIBREFOLIO_PANEL_STATUS_TOKEN\` is set, and it answers on a blocked instance too.
- **Hosting-panel routes share one guard**: the backup, wake-up and status routes appear under one «Hosting panel» tag, and an address that sends 20 wrong panel credentials in 10 minutes gets \`429\` with \`Retry-After\`. The start log names an unusable panel token.
- **Signed tickets for hosting panels**: besides its tokens, a panel can call the backup, wake-up and status routes with a short-lived Ed25519 ticket (\`LIBREFOLIO_PANEL_PUBLIC_KEYS\`, \`LIBREFOLIO_PANEL_CLOCK_SKEW_SECONDS\`). Each ticket works once, refusals carry their own \`panel_ticket_*\` codes, the panel's limit on refused credentials no longer counts tickets with a valid signature, and the hosting guide has test vectors.
- **Hosting providers can restore a nightly backup onto a new machine.** With \`LIBREFOLIO_AWAIT_RESTORE\` a new instance waits for its data instead of offering a fresh setup; the panel uploads the backup with a signed ticket of scope \`backup:restore\`, checks it, confirms and restarts; the customer sees a waiting page on the login background, in four languages.
- Hosting panel: a \`metrics\` access with \`GET /api/v1/panel/metrics\` (storage, database size, price refresh health, counts).

#### 🛠️ Server, API and command line

- \`GET /api/v1/transactions\` accepts \`asset_event_id\` and lists the transactions linked to that asset event, within the brokers you can see.
- \`.env.example\` lists every option LibreFolio reads, grouped by function.
- \`GET /api/v1/system/instance\`: the public configuration of the instance, read by the app at startup.
- \`GET /api/v1/system/ready\`: 200 when the database answers and its schema is at the latest migration, 503 otherwise, one code per check — for Docker health checks, Uptime Kuma and hosting panels.
- \`GET /api/v1/brokers/{id}/summary\` accepts \`as_of\`, the day to read the summary for; the broker page sends your today.
- **Faster first broker import, optional**: \`LIBREFOLIO_BRIM_PREWARM=true\` prepares the broker-import processes at startup, with their plugins loaded, so the first import after a start is about 4 s faster, at the cost of about 80 MB of memory and 1.4 s of CPU at every server start. Off by default.
- **Errors you can trace.** Every answer of the server carries an \`X-Request-Id\`, and every log line of that request carries the same \`request_id\`. A server error (5xx) answers with that id and the type of its cause, never its message, and its cause reaches the log once, as one JSON line with its traceback. Where the app shows a generic error for a server failure, it adds that code, for example «(code: 3f9a…)», so an administrator can find it in the log.
- **Failed API calls in the browser console.** The web app writes one line per unexpected API failure: status, path, request id, never the data of the request. With \`LOG_LEVEL\` at \`DEBUG\` or \`TRACE\` it writes the 4xx answers too (\`client_log_level\` in \`GET /api/v1/system/instance\`).
- **Self-hosting: \`LIBREFOLIO_DEFAULT_CURRENCY\` and \`LIBREFOLIO_DEFAULT_TIMEZONE\`** set the default currency and the timezone at the first start, until an administrator saves the setting; an invalid value stops the start and names the variable.
- \`./dev.py db check --integrity\` checks the database without changing it: integrity, broken references, text that is not UTF-8 and the schema revision.
- In the Docker image, **Tab completes \`./dev.py\`** in an interactive shell (the Portainer console, \`docker exec -it … bash\`), as root or as LibreFolio's user.

#### 🖥️ The app and its notices

- After an update, each user sees once what changed since their last version: the new changelog chapters, in their language where translated. New accounts never see it, and it never opens over a guide or another window. Same on self-hosted and managed instances.
- **A legal notice**: a short disclaimer under every sign-in page, at the foot of the sidebar, in Settings › About, on the welcome page and at the end of every AI Export (before the answer-language line), in your language. An instance can link its own terms of service and privacy policy with \`LIBREFOLIO_TOS_URL\` and \`LIBREFOLIO_PRIVACY_URL\`.
- While the server catches up on prices — at startup, on the first visit after a pause, or at a scheduled wake-up — the app shows "Updating prices…" above the pages.
- **Every Settings tab has its own address**, such as \`/settings/preferences\` or, for administrators, \`/settings/admin/backup\`: a link opens the tab, choosing a tab updates the address, and Back returns to the tab before. Old \`/settings?tab=…\` links still work.

#### 📚 Documentation

- New admin guide, **Backup, Restore and Moving Your Instance**: what a backup holds; making, checking and restoring one; and moving LibreFolio between a hosted instance and your own server, both ways.
- **A guide for the Tools page**, in the guides you can replay from Settings.
- **Diagrams in the documentation open full screen**, with zoom and pan by wheel, pinch, drag and keyboard; texts in the page's language.

### 🔄 Changed

#### 🧾 Transactions and adjustments

- **A broker without the overdraft option can never have a negative cash balance, the starting one included.** The check of a batch (save, import, delete) now also looks at the balance before the first changed day when no transaction follows it: cash at −100 since 10/10, with the only later transaction deleted, is refused instead of passing. With the option on, nothing changes. Turning the option off on a broker whose cash is already negative is still refused, and the broker keeps the option.
- **An Adjustment that takes units out no longer has a value.** The units only leave the quantity: their cost counts as a realized loss, the same on the Dashboard and in the lots, with no capital flow (so the day's return shows the loss). To record a sale, use a Sell. The value field appears only for units coming in.
- When a broker is deleted, or a transfer pair is split, the giving leg becomes an Adjustment without a value: it no longer needs an exchange rate to be converted.
- **Linking two Adjustments as a pair is refused**, with a message in your language pointing to an Asset Transfer. Saved data is not changed.

#### 📥 Broker imports

- **The Fineco importer brings in only settled operations.** An operation whose value date is still ahead (usually the last one or two working days) waits for your next export, commission included; a blue note says how many. A row missing a quantity or an amount is imported as before, with a note that lists it and links to a new GitHub issue.
- **The Fineco importer is no longer beta**, and its guide is rewritten with the real path in six screenshots (Portafoglio → Reports → Ordini e contabili → filter → Cerca → Esporta excel), a note on commissions and a «Known limitations» section. Screenshots courtesy of [@Xgialippo](https://github.com/Xgialippo) ([#49](https://github.com/Librefolio/LibreFolio/discussions/49)).
- **Import notices now tell you which rows were left out.** When an importer leaves out a row it does not recognise or cannot read, the warning lists the rows and gives a link to open an issue on GitHub. DEGIRO, Crédit Agricole, Scalable and Directa follow the rule; orders that are pending, cancelled, expired or rejected in a Scalable export are left out quietly.
- **Danske Bank**: trades settled after the cash statement's last day are a blue note instead of a warning; they arrive with the next import.
- Import wizard: when a broker's default plugin, DEGIRO or the Generic CSV, cannot read an uploaded file, the wrong-broker prompt gives the reason in your language.
- **Fineco and Danske Bank imports record each trade on the day you made it**, not the day the money moved; the value date only decides whether a trade has settled. Files imported with an earlier version: delete those transactions once (for Danske, the opening and gap corrections too) and import them again.
- **Danske Bank**: a set whose cash statement starts after the securities export now starts on the day before the securities export, and the trades of those first days are imported on their own day; the balance comparisons count the trades made but not yet paid.
- **Import: a row that brings units in without a cost starts in Auto.** An Adjustment that adds units, or the receiving side of an Asset Transfer, that the report leaves without a cost is now saved at the average cost of the units already held, instead of staying without a mode. A cost written in the report, 0 included, stays in Manual. The rows the importer flags (Align with the bank, a Danske Bank demerger line, a Generic CSV adjustment without a cost) open in Manual with the cost empty, and stay listed until a cost is typed, even 0.
- **A refused Auto cost says what to do, and the import grid takes you there.** When there is nothing to average, the message asks you to choose Manual and type what the units cost you (0 for a gift). After the rows arrive, after ⚡ Validate now and after a refused Save All, the grid turns to the oldest refused row.
- The Fineco importer reports the rows it skips (unreadable, or an operation it does not know), like the other plugins out of beta.

#### 📊 Dashboard, lots and portfolio

- **Lots with a broken history**: when an asset's lots cannot be rebuilt (for example a sale of more units than were held), the lots panel no longer draws lots it cannot trust. It says why, lists each transaction to fix (day, broker, a link) and keeps only the average-cost lines; AI Export lists the asset as failed instead of adding wrong figures to the totals.
- After the server has caught up on prices, an open Dashboard or broker page shows the new figures by itself, in the background, with no need to press Refresh.
- **An adjustment is no longer a price.** An asset's value comes from its market quotes and from the prices of its buys and sells only; an adjustment (an opening position, a succession, a transfer from a broker LibreFolio does not track) sets the cost and nothing else. A position with no price at all — no quote, no buy or sale, not even an old one — is valued at its book cost and marked «valued at cost»: an estimate, with no unrealized gain or loss, until its first price. An asset with a price provider that still has no price two weeks after it was acquired is listed in a «valued at cost» warning. The PAC planner weighs such a holding at its cost, labelled «valued at cost · no price», and the AI Export declares it the same way, with no unit price.
- **Dashboard: the lot detail opens below the positions**, as on the broker page, and the positions chart stays.
- **An asset that arrived only by a transfer is valued at the transfer's cost** as an estimated price, following each day's exchange rate, until its first quote or any other movement; a quoted security moved between brokers keeps its quote.
- **The broker page shows the broker's whole amounts**, no longer your share of it, risk included; for the figures reduced by your share use the Dashboard filtered on that broker.
- **A broker's page is now the Dashboard with that broker already chosen:** the same controls, the currency with «Create forex», cash and amounts of the chosen period, the lots detail that closes with Back, the «Updates paused» badge, and the transactions of the chosen period (it used to be the whole history).
- **Lots: a transfer with a broker outside the panel now reads as a transfer.** In a lot's History, on Lot Life & Custody and on the Avg. Cost / Market Price markers, units moved to or from a broker the panel doesn't include were shown as adjustments. They now show as transfers (TRANSFER+ / TRANSFER- in the History, Transfer In / Transfer Out on the markers), without naming the other broker. No figure changes.
- **«Updates paused» shows on the Refresh button** on the Dashboard and the broker page: its label stays, only its icon and tone change, and its tooltip says so. A click starts the updates again; they still restart on their own when you come back.
- **Positions chart**: the badges show the asset's name, which scrolls when it is long, and the view selector uses the icons of the Assets list.
- **An asset keeps one colour** in the lines of the positions chart, the allocation pie and its history, whatever you tick and in whatever order. The same asset at two brokers gets a different line pattern, and long names scroll in the chart's tooltip too.
- **The asset allocation pie shows each asset's icon** in its slice, or its type's when it has none or it cannot be loaded, and has no legend: the name shows when you point at the slice.
- **The day's change under the P&L reads as an amount and a share of yesterday's portfolio value** («−1,141 € (−1.95%)»), the figure to compare with the markets; the share of the total P&L, which blew up near zero, is gone, and the Returns card no longer repeats it.

#### 📈 Charts

- **The chart settings preview looks like the detail chart**: taller, line only, zoom with the mouse wheel.
- **Asset cards colour their line from where the period starts**, green above and red below, as the detail chart already did.
- **The Assets list loads lighter charts**: each card asks only for the points it can draw (for five years about 200 instead of about 1 800), and its percent base starts from the first day of the period.
- **One change over the range, from the server.** The change over the selected range on the Assets cards, in the FX table and cards, on an FX pair's page and on an asset's page is now computed by the server, so the same figure appears everywhere; beside a live price it is the change up to that price. A price written down to 0 shows −100 %, and a change that cannot be computed in the display currency is left out instead of mixing currencies.
- Charts: one Rolling Return, measured in calendar days. A saved Rolling Return of N observations becomes N days: on exchanges a 30-observation window (about 42 days) becomes 30 days.
- Charts: Rolling Volatility, Sharpe and Beta now say their window counts observations (quote days with a return), not days.
- Signals: in the comparison-asset selector a long asset name now scrolls, in the field and in the list, instead of being cut off.
- **Asset and FX detail pages: indicators come back instantly.** Going back to a chart mode, Rolling Return window, period or currency you already viewed redraws technical indicators and rolling returns from the browser cache — no new request, no loading spinner. Refresh, a sync or a background price update still fetch them again.
- API: \`POST /api/v1/fx/currencies/convert\` can sample a conversion for compact charts (\`max_points\`, \`sample_like\`, \`sample_bounds\`), with its technical signals reduced on the same dates, as \`POST /assets/prices/query\` already does.
- Detail pages: going back to a period already seen shows the comparison series at once, without asking the server again; Refresh and Sync still reload them.
- **«All» starts at the first stored price or rate, before 2000 too**, in the Asset and FX detail pages and lists. A comparison older than the main series is drawn from its own first day, the main line empty before its own.
- **Asset and FX chart cards and the Chart Settings preview now draw their saved signals from one shared renderer**, so a card and its preview always show the same signals: a comparison named after its target, FX pairs turned the same way, and no comparison of an asset with itself.
- **\`POST /assets/prices/query\` now accepts technical signals on an item asked weekly or monthly** (\`max_points\`, \`resolution\`, \`sample_like\`): the signals are computed on the daily series, then the price series and each signal series are reduced to the same dates, one point per week or month. Annotations and events are still refused with these fields.

#### 📉 Risk Analysis

- API: Risk Analysis drawdown results (\`drawdown_summary\`, \`asset_set_drawdown\`) carry the gain needed to climb back from the worst fall to the peak before it, \`maximum_drawdown_trough_to_peak_ratio\` (a 50 % fall needs +100 %); \`remaining_to_peak_ratio\` is null for a total loss, with a warning that says why, where the analysis used to fail.
- **Risk: add a missing exchange-rate pair without leaving the analysis.** In the Risk tab of the Dashboard, of a broker and of an asset, and in the risk lab on the Assets page, the button of a pair with no exchange-rate route opens the **Add New Currency Pair** window already filled in with that pair (EUR/USD, for example), instead of taking you to the FX page. Once the pair is saved, and again when its rates are downloaded, the analysis refreshes by itself.
- **The daily returns histogram is a real chart**: its axis shows the return thresholds, a dashed line marks the VaR threshold, and pointing at a bar tells how many days fell there and where that band stands against the threshold.
- **The four loss cards of «How much can it hurt?» share one shape**: shorter titles, a subtitle, dated detail rows, and dates in your language. The histogram's tooltip is lighter, sits beside the pointer and writes its interval as \`[a; b)\`.
- **Risk:** the returns histogram zooms (with a slider when the bars are many); the Ulcer index is a row of the worst-fall card; the diversification texts say what the effective number of positions means, that its excess comes from cash and unpriced positions, and give the scale of the diversification ratio with an example.

#### 🤖 AI Export

- AI Export: when a value is unavailable in every row of a table, the prompt now names that column right after the table instead of leaving it out silently (unless a null there only means "none", such as an open lot's closing date or a single asset's portfolio weight), so the AI can tell missing data from data that isn't part of the export.
- **AI Export: pasted prompts no longer make the AI restate your figures.** An analysis answers its question from them; Export Data ends with the AI confirming it has the data, in your language, or answering the question you add with it. When the data is not enough, the AI is asked to look for recent news.
- **AI Export: missing prices are shown, not hidden.** A held asset whose prices all predate the period is listed with its last stored price instead of counting as covered, and runs of missing prices or exchange rates on market days are shown as merged gaps with the last value stored before them.
- **AI Export from a broker page gives the broker's full amounts**, like the page, with a note on your role and ownership stake; the broker-versus-portfolio comparison says it counts every broker whole. Converted prices may differ by one unit of the sixth decimal.
- **AI Export: the exchange result on foreign cash appears on its own, broker by broker**, in the portfolio export, recognised by a fixed code instead of its English label.
- AI Export: a concentration or allocation share that cannot be computed (a total of zero or less) is reported as not available instead of a reversed number.
- **AI Export from a broker page** tells the AI that amounts are the broker's whole figures, not your share, and where your role and ownership stake are in the export.
- The *Prepare* button of the AI Export panel spins while the export is prepared.

#### 🔌 Price and exchange-rate sources

- Testing a provider's settings is limited to 30 times a minute per user (\`LIBREFOLIO_PROBE_RATE_LIMIT\`, \`0\` turns it off); a scheduled investment holds at most 10,000 manual events.
- The list of exchange-rate providers no longer waits for the ECB and the SNB every time it opens: each provider's currency list is kept for a day, and a slow or unreachable provider is given up after 5 seconds, showing the last list it gave.
- **Live prices pause while you are away.** On the Assets page (every minute) and on an asset's page (every 30 seconds), live prices stop refreshing while the tab is in the background or after two minutes without using the page, with a small «Updates paused» label, and start again by themselves as soon as you come back. An asset's page now sends one request per refresh instead of two, and none at all on a date range that ends in the past.
- **Yahoo Finance no longer retries a "too many requests" refusal three times**: like every price and exchange-rate provider, it pauses. During a pause the last stored price stays on screen.
- **Scheduled syncs catch up.** When the server comes back after being stopped or suspended, the scheduler runs at once the history sync of a configured day it missed in the last 7 days, instead of waiting for the next slot. On an instance blocked by the hosting provider no scheduled job runs, so prices stop updating until it is unblocked; the first round after that catches up.
- **Scheduled price and exchange-rate updates respect a provider's pause** after "too many requests": the paused items are retried when the pause ends instead of counting as failures, and a job that fails waits 1, 2, 4… minutes before trying again instead of retrying every minute.
- Settings → scheduler panel: prices deferred by a provider's pause are marked ⏸ "Deferred: provider paused" instead of counting as failures, and the panel shows when they will be retried.
- Live prices on the Assets pages: after a failed refresh the next one waits longer, up to 10 minutes, and while every provider asked about is paused after too many requests, the page waits for the pause to end instead of asking every 30–60 s. Administrators find how provider pauses work in Admin › Sleep and Wake › Provider Pauses.
- API: \`POST /api/v1/assets/prices\` names each date it leaves out in \`results[].rejected\` (date and reason), and \`POST /api/v1/fx/currencies/rate\` in \`rejected\` (index, date and reason). When every rate is refused, the 400's \`detail\` is an object (\`code: fx_rates_refused\`, the same \`message\`, \`rejected\`) instead of a string.
- When a sync of old exchange rates finds no newer rate, the notice says so instead of reporting a success.
- **Syncing from an asset card asks for a confirmation** when it would write over stored prices.

#### 🗓️ Asset events and the data editor

- **Saving the asset events editor is all or nothing.** The Events tab saves deletions, edits and new rows in one step: if anything is refused, none of them is kept, and the message, in your language, names the event at fault. An event linked to transactions can no longer be deleted together with other changes: the save stops and says which event and how many transactions use it, so remove the link first. Until now the other changes were saved and that deletion was skipped with a warning. Deleting an event and giving its date and type to another in the same save now works.
- **«+ New event» never overwrites an event.** On a date and type the asset already has, entered by hand or from a data provider, nothing is saved: the form shows the event already there, to use it or, if entered by hand, to edit it. Until now the new event replaced the manual one of that day and type, or added a manual copy next to a provider's.

#### 🗂️ Files and storage

- **Uploaded files have a scope.** Common files (images: icons, logos, asset photos, avatars) are visible to every signed-in user; personal files (every other type) only to their uploader and the administrators. Files uploaded before this version follow the same rule.
- API: \`POST /api/v1/uploads\` accepts \`scope\`; \`PATCH /api/v1/uploads/{id}\` changes it; file info carries \`scope\` and \`can_delete\`. Another user's personal file answers 404, as a missing one.
- A file uploaded from the Files page is personal; images uploaded through an image picker (asset icon, broker icon, avatar) are shared. Picking one of your personal images in a picker shares it, with a notice.
- On the Files page and in a broker's report files, Delete appears only on the files you may delete; a bulk delete leaves the others in place, with a notice.
- **System files**: the icons created at installation show «system» as their uploader, instead of a user number.
- **Files, for administrators**: the space limit sits in a closed Advanced panel and is called LibreFolio total space; it now applies: a new file, a broker report, a backup started by hand or a restore that would pass it is refused, and the message says what to raise it to. Transactions, prices, the database and the backups of a hosting panel or the command line are never stopped. Automatic clean-up is a closed panel too, and says its rules apply within the hour. Saving either shows a green confirmation, and the same-disk reminder is now a plain note.
- **A refusal of the space limit is said where you are** (an upload, an import, the backup card), with *Open the settings* for administrators and how much to free for users. Over the limit the space bar keeps every part, with a tick at the limit and stripes past it; a restore under way is a part of its own.

#### 💱 Currency codes

- A user's base currency is saved only as an ISO 4217 code, and a refused currency now names the ISO code it stands for (\`'840'\`: USD).
- Requests that save a currency accept only ISO 4217 alphabetic codes; names such as "Euro" or numeric codes such as "978" are refused (422). Stored data is read as before.

#### ⚡ Performance

- **Leaner database indexes.** The upgrade to 1.3 removes 13 database indexes no query used: copies of the indexes unique constraints already have, and shorter versions of other indexes. Every new price now updates one index fewer, and price history takes about a fifth less space with its indexes. An existing database file keeps its size: the freed space is reused as new data arrives. Backups are written compact.
- The same portfolio report requested twice at once (two tabs, a refresh during a slow load) is computed once.
- On very large instances the asset and FX lists load their prices in several requests, each within the server's limits, instead of one oversized request.
- **Faster portfolio reports on long histories.** The exchange rates a report needs are now read only on the days they change, not one day at a time: on a history that starts in 1900, a one-month report takes about 1.4 s instead of 3–6 s, with the same numbers.
- **Faster lots analysis on long histories.** The FIFO lots panel now reads the exchange rates it needs only on the days they change, as the portfolio reports already do: on a history that starts in 1900, a one-month analysis in another currency takes about 40 % less time, with the same numbers.

#### 🎨 A new colour palette

- **A new colour palette, in light and in dark**, chosen with a designer: «Stone and Sage» in light, «Slate and Sage» in dark. It now covers most of the app; the screens still on the old colours move over the next updates. Every text and control of the palette meets the WCAG contrast minimum (4.5:1 for text, 3:1 for controls) in both themes.
- **Green sidebar, neutral header.** The sidebar takes the brand green in both themes, with the page you are on marked by a bar on its left; the header sits on a neutral band, a shade darker than the page in light and lighter in dark. The control you reach with the keyboard shows a clear focus ring. The title bar of the installed app takes the sidebar's green.
- **Softer red and green in the dark theme**, easier on the eyes, for errors, success marks, the password-strength bar, the connection status and the gains and losses on the Dashboard.
- **States, signs and messages on the palette:** gains and losses in the asset and FX lists, the live price flash, the broker cards and the lot details; toasts (solid, with the close button and the countdown in the same colour), badges and notices, the data-quality banner, the import badges and the risk panels.
- **Tooltips on an inverted surface:** dark in the light theme and light in the dark theme, with warnings, errors and info inside them readable on both.
- **One frame for every dialog**, with a thin border and a darker backdrop. Selects, date pickers, tabs, toolbars, the distribution editor and tags follow the palette too.
- **Numeric fields** keep their red border while invalid, also when focused.
- **On the new palette:** the welcome page and the guided tour, the PAC planner, the chart settings, the sync dialogs, the changelog and the server-unreachable page.
- **PAC result:** the real exposure bars take their category colour, the ideal ones a neutral grey. **Growth chart:** each broker line takes the colour of an asset type.
- **Sign-in pages, new look:** icons in the fields, a highlighted border under the pointer and in focus, the password requirements in a box of their own, no subtitle under the logo, and the recovery commands in a dark terminal box.
- **Charts: every asset type and sector keeps one colour everywhere:** the same in the allocation pie and in its history, in every portfolio, broker and period. Liquidity has a colour of its own, subtypes are shades of their family, and the maps, the sharing semi-donut and the correlation matrix follow the light and dark theme.
- **More of the app follows the light and dark colour roles**: brokers, settings, the PAC tools, the transactions, the asset and exchange-rate detail pages, switches, badges and status chips, and every chart series. Charts change colour at once when you switch theme, without a reload. Asset-type colours come from one source: the charts read the same colour roles as the badges. Deleted rows in tables no longer let scrolled content show through their fixed columns.

#### 🖥️ Interface and accessibility

- **The theme and the chart line shape are kept with your account** and follow you to every browser and device; the administrator's defaults now apply to every user who has not chosen their own, not only to new users. Existing themes are kept as each user's own choice. The sun and moon button in the header still changes the theme in that browser only.
- **Date ranges always span two different days.** In every date-range picker the day clicked first shows the not-allowed cursor and a second click on it is ignored; a typed date equal to the other end turns red; the arrow keys skip it. A date typed while the other end is empty leaves that end open: in a table's date filter, **From** alone keeps the rows from that day on (it used to keep that day only). Ranges of one day saved earlier still work.
- Notifications are announced by screen readers (errors at once, the others politely), and their close button is named in your language.
- **A back arrow on Brokers, Transactions, Assets and FX** when you reach them from a link in the app: it brings you back with your filters and period. It does not appear from the sidebar or a typed address.

#### 👥 Accounts and sign-in

- Users › Send by email: the «Sent to …» message now reminds you that the recipient should check the spam folder too if the email does not arrive.
- **«Forgot password?» answers with a short message**, the same whether an account matches or not, and its button counts down 5 minutes before the next request (the server's own interval), across a page reload. When the instance can email a reset link, the card no longer shows the server's reset commands: the administrator's guide keeps them.
- **Settings › Administration is now for administrators only.** Other users no longer see a read-only copy of Global Settings; an old link to it opens their Profile.
- After a cancelled setup link, the startup log says the link was withdrawn, not that it expired.
- \`./dev.py user deactivate\` on the administrator still waiting for its setup cancels its setup link; \`./dev.py user demote\` refuses it.
- Changing your password or your email signs out every other device; the one you changed it from stays signed in.
- **Changing your email asks for your current password** in Settings › Profile.
- A password reset from the command line, a deactivation or a demotion signs the account out of every device; reactivating an account does not bring its old sessions back.
- «Enable registration» becomes «Registration»: the upgrade keeps an open instance open and a closed one closed. The login page offers «Register here» only when registration is open, or while the instance has no account yet.
- \`./dev.py user create\`, \`invite\` and \`activate\` warn, then go ahead, when the instance has reached \`LIBREFOLIO_MAX_USERS\`.
- \`LIBREFOLIO_MAX_USERS\` also counts the accounts waiting for their email verification, while their link is live: reactivating one of them, from Settings › Users (\`holds_place\` in \`GET /api/v1/users\`) or \`./dev.py user activate\`, takes no new place even on a full instance. Activating or deactivating an account, through the admin API or the command line, revokes its verification link.
- API: refusals of \`POST /auth/register\` carry an error code (\`REGISTRATION_DISABLED\`, \`INVITE_REQUIRED\`, \`INVITE_INVALID\`, \`USER_LIMIT_REACHED\`). \`GET /system/instance\` carries \`accounts\`, with \`first_account_open\` true while the instance has no account.
- **One set of password rules for the app, the API and the command line**: at least 8 characters, an uppercase and a lowercase letter, a digit and a symbol. Letters and digits of any alphabet count (\`É\`, \`é\`), and a symbol is any character that is not a letter, a number or a space, so the sign-up form, the password change and \`./dev.py user create\`/\`reset\` now accept the same passwords. Passwords already saved keep working.
- API: \`GET /system/instance\` carries \`accounts.password_rules\`, the rules every new password must meet.
- Signing in and «Forgot password» with your email address work whatever capitals you type.
- Rewriting your own address with other capitals is not an address change: no device is signed out and the address stays verified.
- API: \`PUT /api/v1/auth/profile\` with your own address in other capitals needs no \`current_password\`.
- Settings › Profile no longer asks for your password when you only change the capitals of your email address: it is the same address, saved as you typed it.
- A new username that differs from an existing one only by capitals is refused.

#### 🔐 Security and secrets

- An empty or blank secret counts as not set, as if the variable were absent.
- \`GET /api/v1/system/info\` without a session answers only the app version; signed-in users still get the full report.
- **Security checks**: «Check again» sits on the title line, and the session key check says the key is random and how to stay signed in across restarts.

#### 🏢 Hosting providers and managed instances

- On a managed instance (\`LIBREFOLIO_PROFILE=managed\`) the app no longer invites users to donate (no coffee links, no popup) and never checks for updates (no «Check for updates» in the changelog). «Forgot password?» asks users to contact their administrator instead of showing server commands. None of this shows before the server has said which kind of instance it is.
- **The managed profile changes three defaults**: idle risk workers stop after 60 seconds instead of 600, and frame protection and the report-only policy are on. A self-hosted install keeps every default, and a value you set always wins.
- On a managed instance nobody else can register with, or move their profile to, the administrator's address.

#### 🛠️ Server, API and command line

- Docker: the image exposes only port 6040, and both compose files set \`PORT=6040\` inside the container; \`PORT\` in \`.env\` still chooses the host port. The unused 6041 mapping is gone.
- Logs: the startup and shutdown lines are written by the logger \`backend.app.services.platform.app_lifespan\` (before: \`backend.app.main\`).
- \`LIBREFOLIO_WEB_LINK_FINDER_TIMEOUT\` and \`_MAX\` below 1, or not a finite number, take their default. A timeout under a second used to mean no timeout, and \`0\` still returned one link. A fractional timeout is now honoured, rounded up to whole seconds.
- **The server stops within 8 seconds.** After a \`docker stop\`, a restart or Ctrl+C, requests still running after 3 seconds are cancelled and what they had not saved is rolled back; the server's own work (scheduled syncs, workers, caches) gets the rest of the time, and worker processes still alive are ended, so none is left behind. If something still holds the server when the time is up, it ends anyway and its log says what was still running. \`LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS\` changes the budget (\`0\`: no limit, as before). Docker waits 10 seconds by default: if you raise the budget, give the container more time too (\`stop_grace_period\`).
- \`dev.py backup create\` without \`--output\` keeps the backup in its own folder inside \`backups/\` and prints its SHA-256.
- **Several server processes (\`--workers\`): any of them runs the scheduled jobs**, one at a time through a lock file in the data directory: a scheduled wake-up and a user's return no longer depend on the leader process (Windows keeps the leader).

#### 📚 Documentation

- **The documentation screenshots are WebP**, about a third of the weight of the PNGs, so the full image is lighter. The public site keeps both formats, so documentation already released keeps working.
- The documentation site draws its diagrams with its own copy of Mermaid, with no request to a third party; the ELK layout is no longer available.
- **The documentation site uses the same colours as the app**, in the light and the dark theme.
- **The documentation no longer describes running LibreFolio for others:** the pages on hosting providers, the hosting panel and scheduled wake-up are gone, and the home page says «Self-hosted».
- **The documentation header keeps the theme switch beside the language selector**, as in the app; the 🚀 link to the app, shown when LibreFolio is running, takes the place the theme switch had.
- The email guide says where the variables go in \`.env\` and how to write a Gmail app password (without spaces), and every page gives one restart sentence.

#### 🎯 PAC Allocator

- **PAC allocator:** the Asset search is the Risk page's picker and leaves indices out; Brokers are chosen as tiles with icon and name; a bar fills while the plan is calculated; «after the plan» reads «at the end of the plan» (columns «Final»), with wider amount columns; a funding step of the operational plan reads as a sentence with the amount in a badge; on a phone the review has no Action column (right click or long press opens the menu) and the solver proof shows fewer columns.

### 🐛 Fixed

#### 🧾 Transactions and the bulk editor

- **The cost preview names a stock split as «Split adjustment»**, no longer as «Dilution».
- **Emptying the manual cost of a transfer is refused at once in the form**, no longer only at «Save all»; the help text and the page on adjustments no longer say «leave empty = Auto».
- **«Link as pair» no longer opens an empty merge dialog** when the two rows differ only in date or cost: it goes straight to the confirmation.
- **The bulk editor's Auto cost shows «…» while it is being calculated**, no longer a «💡 0.00» that looked final.
- **The 💡 of the bulk editor counts only the suggestions it can show** in the picker.
- A date typed with a one- or two-digit year (\`0024-03-01\`) is no longer moved a century or refused: date fields, the calendar, the import preview, the charts, the lots, the risk levels and the AI Export read it as written.
- **The asset and the broker of a saved transaction can no longer be changed in the editor**: the change looked accepted but could not be saved ([#58](https://github.com/Librefolio/LibreFolio/issues/58)). To change them, delete the transaction and create it again.
- **Changing language with the transaction editor open no longer loses unsaved edits.**
- **Clicking in and out of an amount no longer asks «discard changes?»**, and an identical amount is not rewritten.
- **Quantities and amounts with more than 15 significant digits are refused at once in the form**, as the server does, instead of failing at validation.
- **The bulk editor names a broker you can only view, and flags the row it refuses.** Copying a transfer whose receiving broker is shared with you as a viewer showed that side as "—" and reported the refusal on the sending row as "Broker #N". The grid and the message now name the broker, and the refusal sits on the row that caused it; refused edits, deletions and splits are flagged on their own rows too.
- The transaction form lists a cash or quantity shortfall under its own heading, as the bulk editor does, instead of among the field problems.
- **The transaction form's event picker shows an event's new values** right after it is edited from the form.
- Editing only the notes, tags or date of a received transfer, or of an incoming adjustment, saved without a cost basis is no longer refused by the API; changing its type, quantity, cost or linked event still needs one.
- API: when a transaction breaks two or more rules at once, each message of the validation and import responses names the transaction type ("BUY requires asset_id") instead of a literal \`{type}\`.
- A refused **Split pair** or **Promote pair** on the Transactions page now says why in an error message, and the confirmation stays open: until now nothing was shown.
- API: a **Currency Exchange** whose two legs are on different brokers is refused (\`pairBrokerMismatch\`): the app always writes both legs on one broker, but the API accepted such a pair.
- **Emptying a manual cost basis is no longer silently ignored**: when you edit a received transfer or an incoming adjustment and clear its manual cost, the save is refused with "cost basis required" instead of keeping the old cost without a word. API: an explicit \`cost_basis_override: null\` in an update removes the manual cost where the type and side take one, and is ignored elsewhere and in Auto mode.
- **Editing a transfer, a currency exchange or a cash transfer can no longer break its type's rules**: an update that adds cash to an asset transfer, sets its quantity to zero, gives a currency exchange a quantity, or sets an exchange's or a cash transfer's amount to zero is refused, as creating one already was; a withdrawal and a deposit of zero can no longer be promoted into one. Rows saved before stay editable as long as that field doesn't change.
- **Crypto quantities and prices keep their decimals** ([#43](https://github.com/Librefolio/LibreFolio/issues/43)): a quantity keeps up to 10 decimal places, a price and a per-unit cost basis up to 12, instead of coming back rounded to 6 or being cut to 6 when saved. A value with more digits, sent to the API or read from a broker file, is refused at Save All with the maximum in the message, never rounded in silence; balances are summed exactly. The transaction form takes those 10 decimal places too, and a field with more decimals than it keeps says so under it instead of cutting a pasted number; a new event's amount is no longer rounded.
- **An automatic (Auto) cost with nothing to average is refused instead of saved as 0.** An incoming adjustment in Auto at a broker that held none of the asset that day (never, or not any more), or held only units of unknown cost, was saved at cost 0: a free acquisition, so its whole value showed as gain. It now asks for the cost; type 0 by hand for units that really came free. In imports, settling a first «Receive» or «Transfer in» with Auto now asks for the cost instead of saving 0.
- The transaction form takes a quantity with up to 15 digits before the decimal point, as the server does (it stopped at 12), and the number fields no longer count zeros that do not change a value: \`0.10000000000\` has one decimal place, and \`5.0\` is a whole number, as in the PAC Allocator's priority fields.
- In the bulk editor, applying the transaction form without changing anything no longer shows a sale's quantity with a minus sign, nor asks to discard changes when you close the editor.
- Freezing an automatic average cost into a manual one no longer fails on a value with too many decimals.
- Merging two transactions whose descriptions together pass the 500 characters a description keeps no longer fails at save: the merge dialog counts the characters and keeps Confirm off until the description fits, and «Merge all» leaves such a pair for you to merge by hand. A description that is too long is now reported in your language.
- A transaction or report dated at the very edge of the calendar no longer breaks the promote and event suggestions or a broker-report import's checks.
- An Auto cost basis is no longer computed over transactions whose stored numbers cannot be read: the broker deletion and the repair of old transfer legs refuse instead of saving a wrong cost, and saving an Automatic cost in the transaction editor says so instead of failing with a server error.
- A broker whose history holds a transaction with a value that is not a number is no longer checked against wrong balances: saving or comparing with the bank now says so.
- A cost basis on a transaction that takes none (a purchase, a cash movement, a currency-conversion leg, a merged cash pair) is now refused with a translated message, instead of being saved where nothing reads it. The message for a cost-basis mode on such a transaction is translated too.
- Several transactions in Auto cost mode saved in one go now each get the right average cost. Before, with two of them for the same asset, broker and day, one could be saved without a cost or overwrite a manual one, and the result depended on the order of the rows.
- **Bulk editor: the merge banner shows an exchange the right way round.** A withdrawal paired with a deposit in another currency is listed first again, and the implied rate reads from the currency paid to the one received (1000 EUR paid for 1100 USD: EUR → USD @ 1.1000, no longer USD → EUR @ 0.9091), with the market rate it is compared with taken for that same pair. The **Merge** dialog lists the two rows in the banner's order, and **Merge all → All left** keeps the notes of the row listed first, the paying one.
- **Bulk editor: a merge with a saved transaction shows the pair the right way round, and «Split pair» undoes it.** After merging a saved withdrawal with a deposit, or a saved deposit with a new withdrawal, the merged row could show the deposit as its *From* side and both amounts as positive until saved. Splitting such a merge again before saving swapped the two transactions' types, and the save was refused: the split now gives each transaction back as it was.
- **Transactions: a cost basis can no longer be negative.** A cost basis typed by hand below 0, on a new transaction, an edit, a merge, or a broker import when you save it, is now refused with a message («The cost basis can't be negative: enter 0 or more.») instead of being saved and skewing the average cost and the lots' gains. 0 stays allowed: a gift, the new shares of a split.
- A transaction opened from a link keeps its highlight after the pulse.
- **Bulk editor:** the 💡 suggestions no longer count a transaction on a broker where you are only a Viewer, which you could not merge anyway.

#### 📥 Broker imports

- **The status bar of the CSV editor is translated** («3 valid rows», «1 error», «duplicate date») in Italian, French and Spanish too, in every CSV import.
- **Broker icons of the import plugins come back after a failed first load**, without reloading the page.
- **Fineco: commissions are no longer counted twice.** Fineco's *Controvalore* already includes the commission on a purchase and already has it taken off on a sale; LibreFolio added it again as a separate fee. Now the buy or sell is recorded without the commission, plus one fee, so the two together equal the *Controvalore*. **Data already imported stays wrong**: delete the Fineco transactions created from that file and import it again. Thanks to [@Xgialippo](https://github.com/Xgialippo) for the real export and the screenshots ([#49](https://github.com/Librefolio/LibreFolio/discussions/49)).
- **Revolut, Trading 212 and eToro no longer skip silently rows that change your numbers** (stock splits, share distributions, currency conversions, overnight fees and refunds, SDRT): an amber warning lists them, and you add them by hand. Trade Republic's fee and tax columns, Swissquote's forex legs and Interactive Brokers' currency trades are listed the same way. Importing those rows for real comes after 1.3.
- The import wizard counts assets in the singular too ("1 unique asset, 1 needs resolution").
- A parse that a plugin refuses names the plugin and the file as you know them, not the plugin code and the stored file id.
- Importing two small crypto purchases made on the same day for the same amount no longer marks the second one as a duplicate of the first: quantities are now compared at the precision they are written with, both against saved transactions and, in the import wizard, between the files of one import and the transactions waiting to be saved.
- Broker import: a report with about 90 or more different securities no longer fails while matching its assets. Large FX rate deletions no longer hold up the server, and the live-price fallback is read safely under load.
- Broker import: matching a large report's assets no longer holds up the server for other users.
- The import's gap-fix refuses to compare a broker whose transactions hold currency codes that are not ISO codes, instead of proposing corrections for money already there.
- **Import: the check made when the rows arrive is no longer discarded.** On imports of more than 50 rows, refused rows appeared only after ⚡ Validate now.
- Import, step 3: an importer's blue notes are no longer counted as warnings. The results table and the summary show ⚠️ warnings and ℹ️ notes apart, the file detail lists them under two headings, and the confirmation counts only the warnings when it speaks of warnings.
- The import guide no longer points to a button that may be missing when no file was read.
- The import wizard no longer goes on without a file the server refused: it stays on the first step, says why, and sends the file again.

#### 🏦 Brokers and transfers

- **Deleting a broker also removes its leftover import folders and lock file**, which used to pile up in the broker reports storage.
- **A broker's cash, holdings and average costs stop at today.** The broker page counted every transaction, future-dated ones included; it now counts those up to today, your day, as on the Dashboard.
- **Deleting a broker no longer leaves the other half of its transfers behind.** Assets the deleted broker transferred to another broker stay there as an opening position (an adjustment) at their transfer cost; when that cost was missing, it is computed automatically, as for a transfer whose cost is on *Auto*. A cash transfer or currency exchange becomes a deposit or a withdrawal there. Until now that half stayed a transfer with no other side. The receiving broker's figures change, as the confirmation says: its gain now also counts what the asset gained before the transfer. On the Dashboard, its later purchases can move between new capital and reinvested gains, and an incoming cash transfer counts as a deposit on its day.
- **…and the half that sent securities to a deleted broker leaves at its average cost.** When the deleted broker had received securities by transfer, the sending broker's half becomes an adjustment that removes them at that broker's average cost (*Auto*), instead of a transfer with no other side: the lots of that asset stop failing, and the Dashboard takes that cost, not the securities' market value, out of the invested capital. If the cost needs an exchange rate LibreFolio does not have, the half stays a transfer. Splitting a transfer pair applies the same rule to its sending side, and refuses, with the reason, when that rate is missing. Halves left by deletions in earlier versions are converted when the server starts.
- **Deleting several brokers at once**: a broker whose deletion fails part-way now stays exactly as it was, with nothing changed on the other broker of a transfer, and the other brokers of the request are still deleted.
- A broker's **Uploaded Reports** no longer lists the reports an older version stored without a broker: they stay on the Files page.
- **Refresh on the broker list recalculates the cards**, as on the Dashboard and the broker page: before, it re-read the list but kept the cards' figures cached.

#### 📊 Dashboard, lots and portfolio

- **Positions: an asset moved to another of your brokers is no longer listed as sold** when that broker is shown: its row there holds the units. A transfer to a broker not on screen stays in italics.
- **Dashboard and broker page: a live price that has not moved no longer makes the next report recompute the whole history.** In the downloaded price history, \`fetched_at\` is now when the row last changed.
- The broker page no longer turns busy after new prices arrive, and keeps the contribution on screen while it refreshes.
- Data quality: the "valued at cost" warning counts its two weeks from the asset's last market quote, as its text says. An asset quoted the day before and bought again is no longer flagged, and a price feed that stopped long ago is flagged at once; an asset never quoted still counts from its first purchase.
- **The money-weighted return (MWRR) is checked before it is shown.** In some portfolios with large withdrawals the Dashboard showed a wrong rate, often +10.01% a year; it now shows the true one, or "—" when there is none.
- **Portfolio: on a day when only an exchange rate moves**, foreign securities and cash in transit are revalued at that day's rate, and a new market quote replaces a purchase price even when it equals the previous close; before, the daily lines and the summary on such a day kept the previous day's value.
- With negative cash, the Dashboard allocation history no longer cuts the holdings at 100 %: the overdraft is drawn below zero and listed on its own tooltip row, and a note under the pie states it, masked in privacy mode.
- Dashboard: the money-weighted return (MWRR) now follows one rule for the card and the chart line: where the period has no net invested capital, both show "—"; and a portfolio younger than the selected range now gets its MWRR instead of "—".
- Yield on Cost: when corrections exceed the income of the last year, the holding shows "—" with the reason instead of an error.
- Dashboard: holdings handed over at a cost (an adjustment that removes units, such as a transfer to a broker LibreFolio does not track) now leave at their declared value at that day's exchange rate, and the difference from their average cost counts as realized, as in the lots; that day no longer shows a return in TWRR and MWRR.
- Holdings: when the net worth is zero or negative, the weight on net worth shows "—" instead of a meaningless percentage.
- Performance: a stock split no longer resets the holding period used for annualized returns.
- **Dashboard Performance table**: each position's start and end value now comes from the same valuation as the portfolio (trade prices, splits, holdings valued at cost, the exchange rate of each boundary day), so the "Other" line no longer absorbs valuation differences; a transfer between your brokers during the period splits the result between them; a value that cannot be computed shows "—".
- Dashboard cash breakdown: cash moved between brokers or converted between currencies keeps the returns it carried, instead of being counted as contributed capital; a gain or loss between the two legs (exchange rate, ownership share) counts as a result.
- Dashboard and broker page: the day's change under Total P&L, and its two percentages, compare with the calendar day before, even when the growth chart shows one point per week.
- Exposure treemap: a broker's or an asset type's gain/loss % no longer counts a holding with an unknown gain/loss as if its value were cost; a group without a figure shows «—».
- Performance table: a position closed in the period that also moved units to another broker now annualizes on the cost of every unit that left (sold or moved), not only the units sold; one that left only by an internal transfer now annualizes over its own holding time; one that left any other way (a transfer outside the selection, still in transit, or with an unknown value) keeps the period's general rule; a position that received units from another broker and closed now counts them, in its annualized return, from their value on arrival, as its result does; a position opened in the period by a transfer from another broker, and still held, also counts the received units from their value on arrival in its annualized return.
- A transaction dated far in the past (e.g. year 1) no longer makes every portfolio report recompute hundreds of thousands of days, nor fail: the history is built from the days something changes.
- **The P&L candles and the contribution no longer re-ask without pause after an error.** When the server cannot compute them, the Dashboard and a broker's page try again 2, 4 and 8 seconds later, then wait for a change of brokers, period or currency, or for Refresh; before, the page asked again at once, without end. On a broker's page the candles, which never tried again, now follow the same rule, and an answer for a period no longer on screen is not drawn any more.
- Dashboard: a split stored with an invalid ratio no longer breaks the portfolio report or the lots analysis; it is ignored and named in the data-quality warnings, so you can fix it in the asset's events.
- **The money-weighted return (MWRR) after near-total losses.** On portfolios that lost almost everything over many years, the card and the chart line showed "—" where a rate exists; they now show it.
- The quantities in the Performance table no longer count a transaction dated after the end of the report.
- Positions series: an asset summed over its brokers keeps its percent when units were in transit at the start of the period.
- **Transactions on the Dashboard:** the page-size selector works.
- An asset's new icon, name, type or classification shows at once in the Dashboard: the report no longer kept the old ones for up to 30 minutes.

#### 🧮 Lots

- The **Lot Life & Custody** tooltip says "1 share open out of 10" in the singular, in every language, and stays plural while amounts are hidden.
- **Lots: an adjustment that takes units away while carrying a cost now hands them over at that cost**, as the Dashboard already did, so the lots show the same gain instead of reading the units as destroyed. Units from a lot bought at another price realize the difference from that average cost: 10 units bought at 10 and handed over at an average cost of 15 realize +50. In a lot's history these rows show the value handed over at cost instead of proceeds. Lots opened by an adjustment whose cost is in another currency now convert that cost from its own currency.
- Lots in a foreign currency: realized P&L now converts the cost at the purchase rate and the proceeds at the sale rate, as the Dashboard does. A closed lot keeps no market P&L, and a lot sold in a currency other than the one it was bought in shows the right proceeds.
- Short lots: P&L now subtracts the buy-backs, and the return reads against the amount sold (a short at break-even shows 0%, not −100%).
- **Lots: a lot opened by an adjustment is measured against the asset's price on its opening day**: the market quote of that day, or else the last known price, including a buy or sale more recent than the last quote, converted at that day's rate. The lots also value a holding at its cost on the same days as the Dashboard, the days before the asset's first quote, buy or sale. The «No market price available» warning names exactly those days, and no longer appears for an asset priced by its buys and sells.
- The lots analysis no longer fails when shares moved by a transfer to or from a broker outside the view (a broker's page, a broker filter, a co-owner who sees one broker, AI Export): units received open a lot at the transfer's cost, units sent close at that day's market price.
- The lots analysis no longer fails when a transfer between your brokers is still on its way at the end of the chosen period: its units show as in transit.
- Lots performance for a position entered before the asset's first price: the days before that price are now valued at cost, as on the Dashboard. The TWRR now includes the move from cost to the first price (it used to miss it and disagree with the ROI), and a transfer on such a day no longer empties the chart.
- Yield on cost for a co-owner: units received from a broker you cannot see no longer make the yield "unavailable"; they count from their arrival, at the transfer's own cost basis.
- Lots data-quality banner: the two messages about lots opened by an adjustment now say how their Open Return is measured, and no longer quote one lot's price for several lots.
- **Lots panel: every unallocated income or cost is listed.** The data-quality banner of the lots panel shows each income or cost that no lot could take with its own amount and date, and both missing-exchange-rate notices; with several, it showed only the first.
- A dust residual (0.00001 units or fewer) left by an old sale no longer counts as an open lot: the «Oldest open lot» date in Holdings and Performance, and the window of a position's annualized return in Performance, start from the real lot, and a position holding only dust shows «—».
- On a broker you own only in part, a dust residual is judged on your share, as the position rows already did: the «Oldest open lot» date and the annualized window start from the real lot, and a position closed down to dust on your share annualizes over its holding time.
- A transaction dated in year 1 no longer breaks the lots and the yield on cost.
- **Lot detail: a sale names the broker the units left.** In a lot's history, a sale (or a transfer out of the brokers you are viewing) of units that had been moved to another broker now names the broker they left, not the one where the lot was bought.
- **Lots analysis: performance history with short positions.** An open short was counted as if it were owned and its sale was missing, so the history showed a loss on a profitable short; it now counts the short as a debt and its sale as money out, and measures returns on the gross exposure.
- **Lots analysis: a trade on a day without a value now counts.** A purchase or a sale on a day the performance history could not value (a price without an exchange rate) was left out of its ROI and TWRR, while its units were in the next day's value; it now counts on the next day that has one.
- The lot history shows a transfer that leaves and arrives on the same day as two rows, the departure then the arrival, each naming both brokers, as for transfers over several days.

#### 📈 Charts

- **The lines of one technical indicator on a sampled asset card share the same dates**, so indicators with different warm-ups (for example ADX) stay consistent.
- Measure tool: choosing the same day twice in a measure's dates left them showing a day the measure never took; a second click on the start point is ignored. In measure mode the chart shows its crosshair, which never appeared, and the not-allowed cursor over the start point.
- **The growth chart's % view comes back by itself.** With a period or a broker that has no rate-of-return data, the chart shows **Abs**, and returns to **%** as soon as the data has percentages again, unless you pick another view meanwhile. Before, only the view restored at opening fell back; otherwise **%** stayed pressed and greyed out.
- **Zoomed date axes keep their labels.** Zooming into a long period on the price charts of the asset and FX pages, or on the risk charts, left two or three dates on the axis, on phones especially: the labels are now spaced on the days you see.
- **The allocation pie and its history show the same sector emoji.**
- Flags in chart legends, labels, axes and tooltips are drawn with the app's flag font on every system; Windows showed two letters.
- Chart tooltips show names, captions, currency codes and flags as plain text, so a name with HTML in it stays text.
- Measure tool: the yearly rate (Δ%/yr) appears from 30 days, as in the rest of the app (\`—\` below); a measure that starts from 0 shows \`—\` instead of 0 % for Δ% and Δ%/yr, and a line that ends on the other side of zero has no yearly rate.
- Growth chart: in the weekly and monthly views, a broker line that stops in the middle of a week or month keeps its last value for that period instead of leaving a gap.
- Zooming or panning a price chart with arrow-ended signals (the measure tool, or a signal styled with arrows) no longer stutters: the arrows are re-aimed once the gesture pauses.
- **Chart signals leave a gap where a value is missing, instead of joining across it.** A rolling return whose reference price is missing, or a rolling Sharpe or beta window with no variance, was bridged by a straight segment; weekends and holidays, on which indicators have no point, stay joined. A signal's 📈 point count now counts all its points: for RSI, CCI, MFI and Stochastic RSI it showed only the longest stretch between two threshold crossings. A signal with more than 30 gaps (a short window on a rarely traded asset) is drawn as one line joining them, named «(gaps joined)», so the chart stays fast.
- Charts: the tooltip's change from the first point shows «—» instead of 0 % when the chart starts at zero.
- An invalid technical signal no longer breaks the chart of an asset or an exchange rate: the prices and rates stay on the chart and in the page's cache, and **All** resolves the start of the range; only the signals are reported as unavailable.
- **Income chart:** the lower edge of the axis sits just below the largest cost (−90 € for a cost of 80 €) instead of a whole step under zero.
- **Lots chart:** outside the daily view, the buy and sell triangles rest on the drawn line; the tooltip keeps the real day and price.

#### 💱 Assets, prices and exchange rates

- **«Reset all» on a pair with an unreadable side** no longer fails and no longer hides the readable half.
- **Yahoo Finance prices, dividends and splits of exchanges east of UTC (e.g. Milan, London in summer, Tokyo) were stored one day early.** New ones are dated on the exchange's own day; rows saved by earlier versions stay as they are.
- **Asset search with Yahoo Finance no longer hides a refusal for too many requests.** While LibreFolio read the currency of each result, a refusal left that result without a currency for a day, and Yahoo was never paused: now the search says Yahoo refused, and Yahoo is paused as after any other refusal. Another error while reading a currency no longer hides it for a day either: the next search asks again.
- The asset page now names the data provider (for example "Yahoo Finance") instead of its internal code when the provider list arrives after the asset.
- The asset form's comparison with the data provider shows the "Description" row in your language.
- Borsa Italiana ETCs and ETNs are now typed as commodity ETFs (an asset already saved changes type when you refresh its metadata); the justETF and CSS scraper settings show translated labels.
- After the server was off, asleep or blocked for longer than the **Lookback horizon**, the history sync now fills the whole gap: each asset and FX pair resumes from its last saved day, up to a year back.
- **An asset chart shown in another currency no longer reloads every 30 seconds.** With live updates on, the asset page compared the live price, in the asset's own currency, with the chart's converted close: they never matched, so the whole chart reloaded at every update. It now compares the two in the same currency and reloads only when the price has changed, with fewer requests to the server.
- **The green or red flash of the live price no longer stays on** when the asset page restarts its live updates in the middle of a flash, for example when you change the display currency. With reduced motion, the price stayed coloured until the next change.
- **Live prices no longer get mixed up between assets.** With two or more scheduled investments, or two assets with the same URL or ISIN on one data provider but different provider parameters (a CSS scraper's selector, a Borsa Italiana market, a justETF currency), the live price of one could be shown for another for up to two minutes, and saved as its price for the day, by the pages or by the scheduler's price refresh. The nightly history sync rewrites the closing prices of the last two weeks, so the wrong ones correct themselves; on the days hit, the day's high and low can stay wider. Changing an asset's currency now also clears the prices fetched for it just before, so the next update asks the data provider again.
- **Live prices on the asset pages follow your own calendar day.** In the evening west of Greenwich (the Americas) a period that ends today shows live prices again, and just after midnight east of it a period that ended yesterday no longer asks for them.
- **The page of an asset without a price provider no longer asks for a live price every 30 seconds.** The answer was only its stored price, and each one marked the portfolio views as changed.
- **Creating an asset from the Assets page syncs its prices once, not twice.** The asset form's full-history sync is now the only one, and the page shows its result. A scheduled investment created from the transaction form or the import wizard now gets its price history right away, instead of at the next sync.
- After the server catches up on prices (for example when an instance wakes up), the asset and currency pages ask for the new prices the next time you open them or change the period, instead of showing the ones kept from earlier in the session.
- The asset's data editor now speaks your language when it saves: «12 prices saved, 1 event deleted» and its error message were in English in every language.
- **Exchange rates the database cannot keep are refused, not saved wrong.** A manual rate with more than 14 digits before the decimal point was saved as infinite, its inverse as 0, and one below 0.0000000001 as 0; saving it now fails with a message naming the pair, the date and the limits. A provider's rate outside the limits is skipped with one warning, and the pair's other dates are still synced, instead of the whole pair failing. Conversions treat such a rate left by an older version as missing. API: \`POST /api/v1/fx/currencies/rate\` answers 422, not 500, to a rate that is not a number. A value that is not a number in an answer of the European Central Bank, the Bank of England, the Swiss National Bank or the Federal Reserve now loses only that day, instead of the whole answer.
- **Live prices show only what the database can keep.** A provider's live price that no price column can keep (absurdly large, or so small it would be saved as 0) is no longer shown as the live price nor kept for two minutes: the last stored price stands, and the refusal is logged once instead of at every refresh. A valid live price is shown as it is saved, and a price sync no longer reports as changed a day it could not save. A stored price that cannot be read (left by an older version) no longer makes the whole live-price request fail.
- The 1-day price change of an asset with a negative price now follows the direction of the move, like the 1-day change %.
- The 1D … 5Y change endpoints of the Assets and FX lists now refuse an oversized request instead of overloading the server, and a period that would start before the year 1 has no change instead of failing.
- **The Δ columns of the Assets and FX lists (1D … 5Y) are computed by the server.** The browser counted the days in local time, so across a daylight-saving change a period could start one day early (a 1M change on 15 November compared with 15 October instead of 16 October). The server counts calendar days, so the figures no longer depend on the time zone; a one-day range now shows its 1D change too.
- FX rates and prices: deleting more than a thousand separate days (or ranges) at once no longer fails; a write of more than 10,000 items is refused with a clear error; server errors no longer show internal details. The provider-probe limit (\`LIBREFOLIO_PROBE_RATE_LIMIT\`) applies without a restart.
- Prices: deleting several date ranges of an asset now reports each row once, also when ranges overlap or the asset is named twice, and an empty delete request no longer fails; large deletions count far faster.
- A manual price upload for several assets is refused as a whole when one of its prices is in a currency other than its asset's: before, the assets before it were already saved. The refusal (422 \`price_currency_mismatch\`) names every asset at fault.
- Editing a pair's conversion routes no longer loses them when the save fails, and removing every route keeps the pair as a manual one instead of deleting it. The route picker no longer fails when two providers cover the same currency direction.
- Too many provider checks in a minute (Test Configuration, Ask Provider): the asset form now says, in your language, when you can try again, instead of an English sentence or "An error occurred".
- The data editors of assets and exchange rates no longer report as saved a value the server refused: a warning names each refused date and why, such as a close outside the day's low–high, and a refused save says what was wrong, such as a date after tomorrow, instead of «Request failed with status code 422».
- Assets: deleting an asset that transactions use opens its confirmation already on the result (how many transactions, with the link to them) instead of asking first; the confirmation also says the asset's events go with it; and the search's failure message, the source title, the «Manual» badge and the count of assets to delete follow your language.
- API: converting an amount of 0 (\`POST /api/v1/fx/currencies/convert\`) answers 0 with the day's rate instead of a server error.
- A provider that delivers a day with a price of 0 or less no longer makes the whole price download of the asset fail: that day is skipped and the sync says so. A current price of 0 or less from a provider is refused like an unusable one: the last stored price stays.
- **A new FX pair right after a restart**: EUR/RON and the other pairs only ECB covers no longer report «no conversion path» when ECB is slow to answer. If a provider's list stays unreadable, the dialog asks you to try again shortly; the second yellow banner is gone.
- Removing an asset's icon now sticks: the edit modal cleared it, but the server kept the old address. The same applies to clearing the user URL, an identifier (ISIN, ticker, CUSIP, SEDOL, FIGI, UUID) or the last *other* identifier.

#### 🗓️ Asset events and Scheduled Investments

- Asset data editor: an events CSV with events of different types on the same day (a dividend and a split) imports them all, instead of leaving them out as duplicates; a new event can move to a day that holds only an event of another type.
- **An asset whose events had a type LibreFolio does not know shows its events again.** A hand-written CSV could store such a type (\`dividend\`, \`dividendo\`), and then every read of that asset's events failed. An event type is now trimmed and upper-cased when saved, and refused if still unknown. At the first start after the upgrade, the post-migration fix \`event_types\` repairs the events already stored, once: a type that differed only in case or spaces is corrected; an event whose type stays unknown, which was never shown anyway, is deleted after its transactions are unlinked. Each change is logged.
- **Saving asset events is all or nothing.** A request that saves several assets' events saves all of it or nothing, and a refusal names the asset and the event at fault. Until now, the assets before the refused one stayed saved.
- **An events CSV line in another currency is refused instead of being relabelled.** The Events tab saved it in the asset's currency, with an amount that was wrong.
- A dividend or split dated today now shows up the same day, not the next one.
- Changing the type of a split whose adjustments have no purchase cost is refused: those units would otherwise count as bought at an unknown price.
- Scheduled investments with the ACT/ACT day count: late interest across a year end no longer loses one day per year end.
- Scheduled investments: the maturity settlement no longer includes the last coupon, already paid the same day as interest; after maturity the asset is worth its principal.
- Scheduled Investment: a schedule must lie between 1900 and 2200, span at most 100 years with at most 1,200 periods; larger ones are refused as invalid instead of tying up the server, and long late-interest histories are computed in one pass.
- Scheduled Investment: the first sync of a new asset no longer fails, and an asset's late-interest value is the same in its history, its current price and its settlement.
- Asset events: changing the type of a split whose adjustments have no purchase cost is refused with a message in your language that counts those adjustments, including any at a broker you cannot see.
- **Changing an asset's currency no longer turns split adjustments into purchases of unknown cost.** The change deletes the asset's events, splits included; when a split has linked adjustments without a purchase cost, the change is now refused and names the split: give those adjustments a cost first.
- **Changing a Scheduled Investment plan no longer turns split adjustments into purchases of unknown cost.** New plan parameters, or another provider, delete the events the plan generated; when one of its splits has linked adjustments without a purchase cost, the change of plan or provider is now refused, the asset window says which split, and the plan stays as it was: give those adjustments a cost first.
- Removing an asset's provider (No Provider) no longer fails with a server error showing database text when a transaction is linked to an event the provider generated: the removal is refused, and the form names the event and how many transactions to unlink first.
- Dividends and other events that a price provider reports with more than 6 decimals are now stored as they are read back, cut to 6 decimals like prices, instead of being read back rounded differently from what was written.
- **A split with a ratio of 0 or below is refused when you save it.** Such a split was saved, and as soon as a transaction was linked to it the Dashboard failed to load. The events editor now names the split at fault; a provider's split with such a ratio is skipped.

#### 🎯 PAC Allocator

- PAC Allocator: percentages at an exact tie round half away from zero, like every other planner number (30.595 % shows 30.60 %).
- PAC Allocator: a plan no longer fails when the solver reports a bound of minus zero.
- PAC Allocator: a negative amount to use, declared liquidity or contribution, and an order step of zero or less, are reported on their own field before the request is sent.
- PAC Allocator: the help texts of "Value after the plan" and "Ideal value" describe a PAC, which starts from zero.
- PAC planner: a saved exchange rate an older version could store but not use (0, or infinite) no longer blocks the pair, nor, when infinite, breaks the planner: the previous valid rate is used, and a warning names the pair, the day skipped and the day used, to correct in the pair's rate editor.
- The PAC Targets and Review steps fit a phone screen, with no sideways scrolling.

#### 📉 Risk Analysis

- Risk: a historical replay requested beyond the allowed dates now reports the window it actually replayed (the bounded one), while its parameters keep the request; the stress analytic moves to version 3.0.1.
- The risk analysis no longer fails to open when a currency code saved before 1.3 is not a three-letter ISO code: the amount is shown followed by the code as saved.
- **Risk: the historical replay dates follow the app language**, and a geography group defined by the host shows its name in the shock table instead of its id.
- Risk: optimizing more than 100 assets reports a size limit instead of an invalid-parameter error.
- **«Am I as diversified as I think?» on narrow screens**: the rows no longer run off the screen. The name comes first, then the bar, then weight and risk contribution, and a long name scrolls.
- Risk simulation on phones: each parameter is one row, label on the left and field on the right, and the horizon's days line no longer overlaps the next field.

#### 🤖 AI Export

- AI Export: the income timeline keeps negative corrections, and both it and the broker cost evidence count the broker share as the report does (editors and viewers see the whole broker).
- AI Export FIFO summary: open value and unrealized P&L now add up the same lots — those whose value and P&L are both known — so the two totals stay comparable when a lot's cost is unknown.
- AI Export: a drawdown section no longer fails on a total loss or on one implausible price — the −100 % stays in the export with no recovery gain, and only the affected asset's row is marked as failed.
- The AI Export no longer fails with "a required data source is unavailable" when a held asset has no stored price, or prices in more than one currency: the export lists the asset without a price series and says why.
- A failed part of an AI Export is now written to the log with its cause: the 503 "source unavailable" used to leave nothing to investigate.

#### 🖥️ Interface and accessibility

- **A form or import wizard closed while it was still loading no longer reopens by itself.**
- The show/hide button of password fields can be reached with the keyboard and has a translated name.
- The data editor's counters (modified, deleted, new), its stale-rows switch and the import window's Help and Close buttons follow your language instead of English.
- Settings › About no longer breaks when the server answers with the version only (an expired session): it waits for the sign-in instead of reading that answer as the full report.
- **The header hides again when you scroll down** after clicking one of its buttons with the mouse; reaching a button with the keyboard still keeps it in view.
- **On a phone, a table's selection and actions columns scroll with it.** The «Actions» header stayed pinned at the right edge while the rows' ⋮ scrolled away, and the checkbox column covered the start of the first column; both now move with the table, and the header still stays on top when the table scrolls.
- **Resizing a column follows the pointer, and works with a finger.** On several tables (Files, the import wizard, the PAC allocator) dragging a column edge moved it by only part of the drag; it now follows the pointer, a resized column keeps its width on a narrow screen, and columns can be resized by touch.
- The image picker no longer reloads its list over and over when it has nothing to show.
- Accessibility: after prices catch up, the Dashboard updates its figures in the background without announcing itself as busy to screen readers.
- A number pasted in scientific notation, like \`1e-8\` copied from a spreadsheet, is now read exactly instead of turning into another number; one that can't be read, or that has an exponent beyond ±100, is shown in red with an explanation. Pasting a very long text into a number field no longer freezes the page.
- Very small prices, exchange rates and costs, such as a crypto token worth a fraction of a cent, are now shown with their significant digits instead of «0.00», and quantities show all 10 decimals they are stored with (in transactions, the average-cost preview, import corrections, the data editor, the lots views, the asset list, cards and detail, the FX list and cards and a transaction's exchange-rate details, the price charts and the dashboard positions; a lot of a few satoshis no longer reads «1e-7» or «0»).
- **Dialogs: Escape pressed right after a dialog opens now closes it.** It could be missed while the dialog was still loading.
- **The phone's menu button is named in your language.** Screen readers read «Toggle menu» in English in every language; the name now follows the interface language, followed as before by the connection level and the security warnings.
- **Dropdown lists inside tables are no longer hidden under the sticky table header.**
- The stale-price tooltip counts days in your language (1 day, 3 days), and «Reset layout», the share cap and the brokers refresh button are translated.
- **An address that does not exist** keeps you where you were, or takes you to the Dashboard or the sign-in page, instead of an error page.

#### 👥 Accounts and sign-in

- Profile › Email: on desktop the current-password field of an email change now sits on the right, under the email field.
- **Signing in, and opening or saving your settings, no longer fail when your account's saved theme is one this version doesn't know** (a hand-edited database, or a downgrade): the app shows the instance's default theme, or Auto.
- **When the last active administrator tries to delete their own account, the dialog now says in your language what to do first** — make another account an administrator — instead of an English server message.
- Two administrators acting on the same accounts at the same moment can no longer leave the instance without an active administrator, or one place over its user limit; an account deleted in the meantime now answers "not found" instead of a server error.
- Sign-in errors (the server does not answer, a server error, too many attempts) now appear in your language, no longer as technical English text.
- On a first visit, the language selector of the login page shows the language the page is in. With a browser in another language it showed English.
- Deleting your account: a technical failure now answers "nothing was deleted" instead of a generic server error, and a problem removing report files after the deletion no longer reports the deletion as failed.
- **Sign-in pages on a phone:** the theme, language and help buttons no longer cover the card. They scroll away with the page, and a tall card such as registration starts below them, in the app installed on an iPhone too.
- \`./dev.py user create\` now refuses a username shorter than 3 or longer than 50 characters, as registration does.
- Settings › Administration › Users: cancelling the setup link of an administrator who completed its setup in the meantime no longer deactivates it: the tab says so and nothing changes.
- \`dev.py user deactivate\`/\`demote\` run at the very moment of an administrator's setup no longer leave the instance without an active administrator.
- The sign-in page no longer flashes «Register here» on an invitation-only instance while the instance loads; the «forgot password» Docker command runs as the server's user, not root.
- Registration lists Email before Username, so password managers fill the right field; the password rules are announced to screen readers.
- The Profile tab shows the email as the server stored it, and asks for the current password when the server requires it.
- \`./dev.py user create\` stores the email address in its normalised form.
- **Users:** the list has a Reload button and refreshes when you come back to the tab, so an accepted invitation shows up without reloading the page.
- **Sign-up:** a validation or server message already on screen follows the language you pick.

#### 💾 Backup and restore

- **After a restore, the owner's reset email says the password was revoked for security** and points to «Forgot Password?» if the link expires (EN/IT/FR/ES).
- **A secure backup always restores its key** — a generated instance key longer than a restore reads (4096 bytes) is no longer put in a secure backup: the backup warns \`instance_key_unusable\` instead, as for any unusable key.
- **A restore whose restart never happens says so** — if LibreFolio does not stop after **Restore and restart**, the page no longer waits forever: after a minute it says to restart LibreFolio yourself, and offers **Back to Backup**, where the waiting restore can be restarted or cancelled.
- A restore whose cancellation fails stays on the Backup tab, ready to be cancelled again or restarted. \`backup pending --cancel\` reports that failure instead of crashing, and says when the checked copy could not be removed. A restore state LibreFolio cannot read (its permissions, a disk error) is now reported, in the tab and in the CLI, instead of being taken for "no restore".
- A full disk when uploading an archive, or at the start of a backup or of a restore check, now says there is not enough free space instead of a generic error.
- A restore that cannot be confirmed, cancelled or restarted because of a disk problem now says so on the Backup tab, with the cause in the server's log, instead of a generic error.
- \`dev.py backup decrypt\` run through \`docker compose exec\` writes a zip owned by the server's user, like the other backup commands; an archive it cannot read now says so.
- **The password of a backup** is no longer offered by the browser as your account password.
- **The browser no longer offers to save a backup password**: the password fields of a backup and of a restore are masked text, kept out of the password manager.

#### 🏢 Hosting providers and managed instances

- **A suspended instance no longer goes straight back to sleep when a request wakes it.** After a scheduled wake-up, a pending idle check could fire the moment the machine resumed and suspend it again before the request that woke it was counted, leaving that request frozen until the client gave up (30 s) and the instance asleep until the next night. The check now waits out the resume grace.
- **On a managed instance, an expired activation link says to contact support** if no new link arrived, with the instance's support link.
- On a blocked instance, the link pages no longer jump to the sign-in page on a 401 (the link was lost there), and the invitation says the instance is blocked instead of «Not authenticated».
- On an instance its hosting provider has blocked, "Send the link again" on the sign-in page now says the instance is blocked, instead of reporting a wrong username or password.
- A scheduled wake-up no longer waits indefinitely behind a scheduler run that never ends: after ten minutes it gives up, logs a warning and answers \`not_leader\`, and the next wake-up is accepted instead of refused.

#### 🛠️ Server, API and command line

- The Tools catalogue and the plugin diagnostics in Settings › About no longer fail with "Tool request deadline exceeded" when the server is busy: their request budget now covers sign-in too.
- In a source checkout the app version follows \`git describe\` again: a \`VERSION\` file left by an earlier Docker build no longer hides newer commits.
- The Docker image includes the legacy time zone names (\`tzdata-legacy\`): a scheduler time zone saved under an old name (\`Asia/Calcutta\`, \`US/Eastern\`) no longer falls back to UTC.
- \`./dev.py docker exec\` runs commands as the container's user, not as root, so the files they create keep the right owner.
- A locally built image carries one version in its tag, its \`VERSION\` file and the sidebar, even when a build step changes a tracked file.
- The server's request log masks the value of credential-like query parameters (\`token\`, \`password\`, \`api_key\`, \`code\`…).
- Files uploaded in the same instant (the default avatars) are listed in a stable order, by name.
- **Transfers left without their other half by an earlier broker deletion are repaired once, at the first start after the upgrade.** The same conversion runs on the database (post-migration fix \`orphan_pair_halves\`). An incoming transfer without a cost basis becomes an adjustment without cost, with the *missing cost basis* warning. Each converted transaction is logged, and \`python -m backend.app.db.post_migration --dry-run\`, with the server stopped, lists them first.
- **A broken link already in the database no longer blocks the database fixes run at upgrade.** Since 1.2.0, a foreign-key violation already in the database made every post-migration fix fail at every start, leaving one more backup copy each time. Now a fix fails only for a violation it adds itself, and the ones already there are reported once in the log. The command-line run, \`python -m backend.app.db.post_migration\`, now prints its log.
- \`./dev.py server\` counts only the process listening on its port: a program merely connected to it no longer stops the start, and \`--force\` no longer kills it.
- Stopping the server: a component that fails to stop no longer keeps the others from stopping (scheduler, data providers, broker-import and risk workers, caches); the failure is logged.
- **After an upgrade the browser no longer keeps the build's \`_app/env.js\` and \`_app/version.json\` for a year**: only the hashed chunks under \`_app/immutable/\` are cached long-term.
- The web app no longer serves the build's hidden bookkeeping files (such as \`/.build-debug\`), nor files hidden under \`/_app\` and \`/mkdocs\`.
- \`./dev.py server\`: Ctrl+C lets the server finish its shutdown (within the budget + 2 s) instead of killing it after 0.25 s; a SIGTERM sent to \`dev.py\` reaches the server.
- Very large cash amounts and event values (eleven digits or more before the decimal point) read back exactly, without a stray digit in the sixth decimal place.
- A portfolio, lots, risk or AI Export request with a date range reaching far into the future or the past no longer freezes the server: a range now ends no later than tomorrow and starts no earlier than your first transaction.
- A number too large for the server (\`1E+400\`) or \`NaN\` in a request body gets a validation error instead of a server error.
- Numbers with an absurd exponent and transaction dates after tomorrow (the server's date) are refused with a clear message, instead of slowing the server; the merged fields of a pair promotion are checked like a new transaction's.
- A portfolio report over a long range or many assets no longer freezes the server for other users while it is computed.
- Each logged exception is written once, at level \`ERROR\`, inside its JSON line. Before, it came a second time in plain text, at level \`EXCEPTION\`; an unexpected error is now answered in JSON.

#### 📚 Documentation

- The admin guide says what to do when LibreFolio has replaced a lost instance key: put your copy of \`secrets/instance.key\` back before anyone enters a plugin secret again.
- Backups inside Docker are documented: \`dev.py backup\` works in the image, the archives go to \`backups/\` and, like \`secrets/\`, only LibreFolio's user can read them.
- Admin guide: Tailscale Serve and Funnel in front of the Docker image — find the network's gateway, list it in \`FORWARDED_ALLOW_IPS\`, check the visitor's address in the log.

#### 🔒 Security: accounts and sign-in

- A username can no longer contain \`@\`, and an email address can no longer be another account's username. Sign-in reads an identifier with \`@\` as an email address first, so an account named after someone else's address can no longer take over their sign-in or lock them out. Existing usernames with \`@\` stay; their owners sign in with their email address.
- The initial administrator's setup link can't be replayed: no new link goes to an account set up meanwhile, and a leftover link of an account already set up is refused and retired.
- A password change and an administrator's sign-out-everywhere arriving at the same moment both end the sessions: the cookie the first issued no longer survives the second.
- The setup link of the initial administrator stops working once the account is set up another way (activated, or given a password, from the command line or with a reset link), and when its address changes.
- Emails that can be requested without being an administrator (password reset, email verification, and the notice of an email address change) now greet the reader without the account's username, and the notice no longer shows the new address. The per-mailbox email limits count the aliases of an address (\`name+tag@…\`, dots in Gmail addresses) as one mailbox.
- **Changing your email address or your password, or an administrator setting a new password with \`./dev.py user reset\`, now cancels every password-reset link still open for the account**: a link asked for before the change no longer works.
- A failed sign-in no longer writes the username or email address that was typed into the server log: the log names the account by its id when it exists, and nothing otherwise.
- Updating your profile no longer writes your email address into the server log: the log notes only whether the address changed.

#### 🔒 Security: backups and restore

- **A restore from the command line or the hosting panel picks the owner on a managed instance**: the account at \`LIBREFOLIO_ADMIN_EMAIL\`, else the only active administrator marked as owner in the backup, else none (a warning, and \`user reassign-owner\` fixes it). Its password is revoked and a reset link goes to that address, as in the app. A restore from the hosting panel keeps the owner's password and sessions when the backup marks one owner only, an active administrator at that address.
- A restore's archive cannot fill the disk: the check refuses, before unpacking anything, an archive whose files add up to more than \`LIBREFOLIO_BACKUP_MAX_RESTORE_MB\` (\`unpacked_too_large\`). There is no limit by default on your own installation; in the managed profile it is 8 times the upload limit (4000 MB). \`backup restore\` follows it too, and the Security tab reports a value that cannot be used.
- A secret file read as root cannot be a trap: \`./dev.py backup\` reads \`--password-file\` and \`--instance-key-file\` only from a regular file (a FIFO, a folder or a device is refused, never waited on), and, run as root, never through a link inside the data directory, which LibreFolio's user could have planted to point at a file only root may read.
- **Nothing left in clear after a crash** — at every start, LibreFolio removes what a backup, a restore check or \`dev.py backup inspect\` left on disk when it was stopped outright (a power cut, \`kill -9\`): a decrypted archive, even a partial one, an \`inspect\` folder older than an hour, and the database copy and clear zip of a backup that died. Nothing a running command still holds is touched, and nothing through a link. Finished backups past their hour are removed at start too, not only at the next backup.
- **Passwords never shown** — \`--password-stdin\` at a terminal now asks the password without showing it (twice for \`dev.py backup create\`), and the password fields of a secure backup in Settings › Backup are marked as new passwords, so a password manager does not fill in your account password there.
- **What a decrypted backup holds** — \`dev.py backup decrypt\` now says when the zip also holds the instance key, which opens every saved provider key.
- **The secure backup's envelope** — scrypt (32 MiB per attempt) and AES-256-GCM in authenticated chunks: a file that was changed, cut short or reordered is refused, and a crafted header cannot push the password check past about 64 MiB of memory. An \`.lfbk\` downloads as a plain binary file, never presented as a zip.
- **The instance key leaves only inside a secure backup**, and only when LibreFolio generated it: a key given by the environment or a hosting panel never leaves. A restore keeps the installation's own key.
- **Passwords and clear copies are never left behind** — a password is never stored or logged, and a malformed request to the backup routes (and to the plugin settings) no longer repeats its body in the error. The clear copy that \`inspect\` and \`restore\` decrypt into a private folder is removed at the end; one an interrupted \`inspect\` left behind is removed by the next one once it is an hour old.
- **A restore ends every session and expires every invitation and link sent before it.** Users sign in again with the accounts and passwords of the backup.
- **A restore is never applied while the hosting provider blocks the instance**: one confirmed before the block waits for the unblock. On a blocked instance every restore route answers 423, except reading the outcome of a restart with its ticket, which changes nothing.
- **The outcome ticket stays out of logs and URLs**: the server keeps only its hash, it travels in a header and expires after an hour; \`ticket\` joins the query parameters the access log masks.
- **A tampered backup cannot run code during a restore check** — a check now refuses an archive whose database holds triggers, views or virtual tables, which LibreFolio never creates, before anything of it can run (\`database_foreign_objects\`): a crafted backup can no longer keep the check busy forever or bring its own code into the server. The schema is read without running any of it, and the connections to the copy use SQLite's \`trusted_schema=OFF\`.
- The restore outcome route, which answers without signing in, no longer fills the server log: it reads the restore's state only for the ticket of the restart, and a ticket file it cannot use is logged once, not at every request.
- A restored backup's database can no longer make the server run code through its schema: every database connection turns SQLite's \`trusted_schema\` off first and reads the schema again last, so a \`CHECK\`, a \`DEFAULT\` or an index that calls a function the app registers is refused instead of run, in the server and in the restore check's upgrade.
- A restore's check now refuses, as a damaged database, an archive whose schema calls a function LibreFolio's server cannot use. Before, such an archive ended the check with a generic error (\`dev.py backup restore\` stopped with a traceback), or passed the check and broke the first start after the restore.

#### 🔒 Security: web protections and files

- The test doubles shipped in the image (\`mockprov\` for prices, \`MOCKFX\` and \`MOCKFX_FAIL\` for exchange rates) are no longer reachable outside test mode. Before, any signed-in user could assign \`mockprov\` to an asset, which is shared, and give everyone a made-up price series, or route a currency pair through \`MOCKFX\` and give every conversion a made-up rate. To check an existing instance, look for an asset whose price source is \`mockprov\` and for an exchange-rate route that names \`MOCKFX\`.
- Frame protection (\`LIBREFOLIO_FRAME_PROTECTION\`, on in the managed profile) now also enforces \`object-src 'none'\`, \`base-uri 'self'\` and \`form-action 'self'\` on HTML pages.
- Frame protection's page policy now also covers SVG and XML documents, and a 304 Not Modified response carries no policy that could replace the cached page's.
- CSV exports are safe to open in a spreadsheet: in the price, event and exchange-rate exports, a text cell that starts like a formula (\`=\`, \`+\`, \`-\`, \`@\`) gets a leading apostrophe, so Excel, LibreOffice or Google Sheets show it as text instead of running it; numbers are untouched, and importing an exported events file removes the apostrophe again, so notes come back exactly.
- A configuration check reports \`LIBREFOLIO_TEST_MODE\` turned on outside LibreFolio's own test runs as an error, in the startup log and in Settings › Administration › Security; with the managed profile the server does not start.
- The post-migration and broker-report lock files no longer follow a symbolic link planted in their place, and are created readable by the server's user only.
- In the managed profile, the startup log and the security checks report frame protection turned off (a warning) and the report-only Content-Security-Policy turned off (info).
- Validation errors (422) no longer repeat the values that were sent: no password or token comes back in an error response.
- **Broker reports uploaded by older versions are no longer open to every user.** A report stored without a broker could be listed, read, parsed and deleted by any signed-in user. Now only the user who uploaded it and an administrator can reach it, and only an administrator when no uploader was recorded.
- **Parsing a report checks the broker it imports into.** The parse compared the report with the transactions of the broker named in the request without checking that the caller could edit it. It now needs EDITOR or OWNER there too, as the duplicates check already did.
- **Report file ids are checked first.** An id that is not a file's own UUID answers 404; a very long one used to cause a server error.
- **Thumbnails of uploaded images are no longer kept by shared caches**: they are sent \`Cache-Control: private\`, so a proxy in front of the instance does not store them.
- **Every response carries \`X-Content-Type-Options: nosniff\` and \`Referrer-Policy: strict-origin-when-cross-origin\`.** Fonts and source maps are served with their own type, also without the system's MIME table.
- \`LIBREFOLIO_FRAME_PROTECTION\` and \`LIBREFOLIO_CSP_REPORT_ONLY\`, off by default: frame protection (\`X-Frame-Options: SAMEORIGIN\`, \`Content-Security-Policy: frame-ancestors 'self'\`) and a report-only Content-Security-Policy on the web app's pages, the whole policy the app aims at, which blocks nothing more and lists in the browser console what it would block; the web app's own inline scripts are allowed by their hashes, so they no longer appear there.
- Unexpected errors in the asset and exchange-rate requests (assets, their providers, events and market data; exchange-rate providers, routes and sync) no longer reveal internal details, such as database errors, in their answer: it says only which action failed, and the details go to the server log.
- **A file of the instance can no longer run as a script.** A broker report downloaded from LibreFolio always comes as a plain download, a script request for an uploaded file or a broker report is refused, and script or program files are refused at the broker report upload.

#### 🔒 Security: limits and bad input

- Price and FX queries no longer accept date ranges without a ceiling: the end stops at tomorrow and the FX start at 100 years before it; a range reaching year 9999, which previously exhausted the server and ended in an error, now answers at once.
- Price and FX queries now refuse at once, with an explicit error, a request of more than 1,000 items or one that would build more than 1 million daily points; such a request could previously hold the server for minutes.
- A risk analysis or an AI Export over a very long period with many assets no longer fails with a server error: it tells you to choose a shorter period (or fewer assets).
- A risk analysis or a historical replay over a very long or future period no longer walks every day of it: the period ends tomorrow and spans at most 100 years, and a suggested replay window stays inside it.
- Current prices: an asset requested twice is fetched once, a request over 1,000 assets is refused, conversions over many currency pairs no longer fail, and server errors no longer show internal details.
- A number that is not finite (\`NaN\`, \`Infinity\`) nested in a provider's parameters or in a risk analytic's parameters is refused (422): a provider's was saved and read back as \`null\`.
- The in-memory limits forget the visitor with the fewest attempts first: a flood of new usernames or addresses no longer resets the count of one being guessed.
- Behind a reverse proxy LibreFolio does not trust, the limits per visitor's address no longer count every visitor together: such requests are left out, and LibreFolio warns once in its log and in the security checks until \`FORWARDED_ALLOW_IPS\` or \`LIBREFOLIO_CLIENT_IP_HEADER\` is set.
- Prices and exchange rates entered by hand are now refused, with an explicit error, when dated after tomorrow, and provider data dated after tomorrow is skipped. Dates far in the past are accepted: charts and risk analyses no longer walk hundreds of thousands of days because of them.
- A price dated far in the past (e.g. year 1), stored by an older version, no longer makes an asset's full-history drawdown load hundreds of thousands of days: the history starts on 1 January 1900.

### ⚠️ Breaking changes

- **A transaction dated after tomorrow (the server's date) is refused** with \`dateOutOfRange\`, in the form, the bulk editor, the import and the API; 1.2 accepted later dates.
- **\`POST /api/v1/assets/prices\`: \`-1\` no longer empties a field.** Open, high, low and volume take a number of 0 or more, \`null\` (or no field) to leave the stored value as it is, or the string \`"clear"\` to empty it; \`-1\` is now a negative number, refused with 422 like any other. A close must be above 0.
- \`POST /api/v1/fx/currencies/rate\`: when every rate in a request is refused, the 400 answer's \`detail\` is now an object \`{code: "fx_rates_refused", message, rejected}\` instead of a plain string (the \`message\` keeps the old text). API clients that read \`detail\` as a string should read \`detail.message\`.
- The global setting \`enable_registration\` becomes \`registration_mode\` (\`open\`, \`invite\`, \`disabled\`): an API client that read the old key must read the new one.
- **\`DELETE /api/v1/assets/events\` requires \`asset_id\`.** Only that asset's events are deleted, so a wrong or crafted request can no longer delete another asset's events. A request with \`ids\` alone is refused (422), and an id of another asset answers \`not_found\`, its event untouched. A client deleting events must send their asset.
- **\`POST /api/v1/assets/events\` answers a refusal with an object.** \`detail\` is \`{error_code, message, params}\` instead of a sentence; \`params\` names the item (\`item_index\`, \`asset_id\`) and the events at fault. A missing asset is now a 400 instead of a 200 that saved nothing. A client showing \`detail\` as text must read \`detail.message\`.
- **The four placeholder backup endpoints are removed**: \`/api/v1/backup/export\`, \`/backup/restore\`, \`/backup/formats\` and \`/backup/status\` only answered "not implemented". The instance backup has its own endpoints under \`/api/v1/backup/instance\`.
- **A new instance registers by invitation.** Its first account signs up without one and becomes the administrator; every later account needs an invitation link, unless an administrator sets «Registration» to Open. An upgraded instance keeps the mode it had.
- \`GET /api/v1/settings/global\` and \`/settings/global/{key}\` need a signed-in session: an API client must sign in to read them.
- \`PUT /api/v1/auth/profile\` with a new \`email\` needs \`current_password\`: missing → 400 \`CURRENT_PASSWORD_REQUIRED\`, wrong → 400 \`CURRENT_PASSWORD_INVALID\`.
- \`POST /api/v1/auth/register\`, \`/auth/change-password\` and \`/auth/password-reset\` refuse a password that misses a rule with 400 \`PASSWORD_TOO_WEAK\` and the \`rules\` it misses, checked before anything else; until now the API asked only for 8 characters, with a 422.
- **Email addresses are unique regardless of capitals.** An address another account already uses with other capitals (A–Z) is refused like an exact duplicate: \`400 Email already registered\`, or \`ACCOUNT_EXISTS\` at registration. If two existing accounts share an address apart from capitals, the upgrade stops at that step and names them by id and username, with no account changed: give all but one of them another address with \`./dev.py user set-email <username> <address>\`, then start again. Restoring an older backup that holds two such accounts fails its check the same way (\`upgrade_failed\`): separate them on the instance that made the backup, then back it up again. No account is ever merged. Letters outside A–Z still compare as written.
- **The Content-Security-Policy is enforced in every profile.** A script that LibreFolio did not send — added by a proxy, a CDN or a browser extension — is blocked on the web app's pages, and the Security tab says so. The policy follows a frontend rebuilt while the server runs. See Configuration › The Content-Security-Policy.
- **The interactive API docs are off by default.** \`/api/v1/docs\`, \`/api/v1/redoc\` and \`/api/v1/openapi.json\` answer 404 on every instance, Docker included, unless \`LIBREFOLIO_API_DOCS\` is set (\`./dev.py server --debug\` sets it). When on, they load pinned Swagger UI and ReDoc with integrity checks.
- **Portfolio histories come as steps and start at your first transaction, whatever its year.**
  - \`POST /api/v1/portfolio/report\` (\`history\`, \`allocation_history\`, \`broker_pnl_history\`, \`pnl_candles\`), \`POST /api/v1/portfolio/lots/analysis\` (the daily lot histories: value, return, price, market price, broker and cumulative average cost, performance) and \`POST /api/v1/portfolio/positions-series\` now give one point per stretch of days during which nothing changed, from its \`date\` to its \`through\` (both included), and every response carries its \`range\`. A day's value is the point whose \`date ≤ day ≤ through\`; a day no point covers has no value (a broker not yet open, a day without a P&L candle, a price that cannot be converted).
  - The history's MWRR moves to \`mwrr_line\`: true values at the start and end of each step, and at each month end inside a step longer than 62 days. \`history[].mwrr_annualized\` and \`history[].mwrr_cumulative\` are gone.
  - The data-quality report gives date ranges instead of one date per day: \`incomplete_*_ranges\`, and \`missing_fx_pairs[].ranges\` for the days valued without a rate (\`missing_fx_pairs[].dates\` now holds only the movements' dates). The four \`incomplete_*_dates\` lists are removed.
  - There is no 1 January 1900 floor any more. A transaction dated before 1900 is accepted (the form, the bulk editor and the import ask for a confirmation first, since such a date is usually a typo), and the portfolio, the lots and the positions start from it. The \`TRANSACTIONS_BEFORE_FLOOR\` warning is removed. A history that starts in the year 1 costs as much as its changes, not as its 740 000 days. For a portfolio that already held rows dated before 1900, its «All» figures (MWRR, TWRR, ROI) now count from them.
- **\`/system/ready\` says \`behind\` or \`ahead\` instead of \`mismatch\`** for a database whose migration is not this version's (\`checks.migrations\`), and adds \`database_revision\` and \`app_version\`. \`GET /api/v1/panel/status\` adds \`instance_key\` and \`users_over_limit\`: a client that checks its exact keys must accept them.
- **Removed unused or superseded API routes, with no deprecation period:** \`POST /transactions/transfers/promote\` (use \`POST /transactions/commit\` with \`promotes[]\`), \`POST /transactions/events/suggest\` (use \`GET /transactions/event-reconciliation\`), \`DELETE /assets/events\` (use \`POST /assets/events\` with \`delete_ids\`), \`GET /assets/all\` (use \`GET /assets/query?active=true\`), \`POST /assets/provider/refresh\` (use \`POST /assets/provider/probe\`), \`POST /assets/{id}/market-data/wipe\` (the currency \`PATCH /assets\` does it), \`POST /portfolio/wac\` (use \`POST /portfolio/lots/analysis\`), \`GET /settings/global/{key}\` (use \`GET /settings/global\`), \`POST /settings/global/initialize\` (done at startup), \`GET /uploads/{file_id}\` (use \`GET /uploads\`), \`GET /brokers/import/files/{file_id}\` and \`…/last-parse\` (use \`GET /brokers/import/files\`), \`GET /utilities/currencies/normalize\` (use \`GET /utilities/currencies/suggest\`), \`GET /brokers/{id}/summary\` (read the broker with \`GET /brokers/{id}\`, its cash and positions with \`POST /portfolio/report\`).
- \`PATCH /api/v1/assets\`: an explicit \`null\` on \`icon_url\`, \`user_url\` or a single identifier (\`identifier_isin\`, \`_ticker\`, \`_cusip\`, \`_sedol\`, \`_figi\`, \`_uuid\`) now clears it, as the schema always stated, and an explicit empty list on \`identifier_other\` clears the other identifiers (\`null\` there still leaves them unchanged). Send only the fields you change: a client that sends the whole object with \`null\` or \`[]\` in untouched fields clears them.
- \`GET\` and \`PUT /api/v1/settings/user\` no longer have \`theme\`: it is \`ui_preferences.theme\`, next to \`ui_preferences.chart_line_shape\`; \`ui_preference_defaults\` gives the global defaults. A \`PUT\` merges \`ui_preferences\` key by key (\`null\` removes a key, so it follows the default again) and refuses unknown fields with 422. The login response's \`user_settings\` carries both.
- \`GET /api/v1/users/invites\` and \`DELETE /api/v1/users/invites/{invite_id}\` are removed. Use \`GET /api/v1/users/account-links\` (every account link with its state) and \`DELETE /api/v1/users/account-links/{link_id}\` (revokes an open invitation, password-reset or email-verification link). \`POST /api/v1/users/invites\` is unchanged.

---
- **\`POST /api/v1/portfolio/report\`: \`summary.pnl_change_1d_vs_total_pnl_percent\` is removed**, with no deprecation period: the day's change as a share of the total P&L blew up near zero. Use \`pnl_change_1d_vs_nav_percent\`, the share of yesterday's portfolio value.

## [1.2.1] - 2026-10-15

A security release: update every 1.2.0 installation, and any older one, as soon as you can.

### 🐛 Fixed

#### 🔒 Security

- The server keeps every file it serves inside the folder it belongs to. A crafted address could make the pages of the app and of the documentation return files from elsewhere on the server, without signing in; this was possible since v0.4.24. The plugin icons, which already had a check, now use the same stricter one.
- Uploaded files and broker reports open in the browser only as content that cannot run. The text preview of an uploaded file is always plain text, and a broker report opens in place only when it is a PDF, a PNG, JPEG, GIF, WebP or BMP picture, plain text, CSV or JSON; every other type is downloaded. Before, a signed-in user could upload a web page that ran for another user who opened its preview.
- A \`JWT_SECRET\` made only of spaces no longer signs sessions. With \`docker run --env-file\`, a line \`JWT_SECRET=   \` became the signing key, and anyone could forge a session; such a value now counts as unset, like an empty one. A real \`JWT_SECRET\` is used as before, so nobody is signed out.

---

## [1.2.0] - 2026-10-14

What 1.2 adds to 1.1:

- 🧰 **Tools**: a new section, with its first tool, the **PAC allocator**, which works out the purchases that bring your allocation closer to its target weights.
- 📉 **Risk**: the Risk tab of the Dashboard and broker pages answers four questions, and Risk Analysis leaves beta, except the simulation.
- 💰 **Purchase cost and P&L**: thanks to the report in [#32](https://github.com/Librefolio/LibreFolio/issues/32), we found a problem in how the cost of each purchase was calculated when exchange rates were involved, so metrics on the KPI cards such as the P&L were wrong. The algorithm is now fixed: each purchase is converted at its own date's rate, and the totals are right.
- 💱 **Cash in other currencies**: cash held in another currency is now valued at each day's rate, and the Period view shows how much the exchange rate made it gain or lose.
- 📊 **Dashboard**: privacy mode, the P&L view in the Growth chart, Yield on Cost and benchmarks are new, and the pie chart shows the nine new asset types grouped in their families.
- 📥 **Imports**: Scalable Capital, Danske Bank (alpha), and DEGIRO statements in any language; and if you upload a file to the wrong broker, the app now tells you right away.
- 🌍 **Languages**: numbers, dates and the changelog follow the interface language.
- 👋 **First sign-in**: new users now get a quick tour and guides that show them the interface the first time they sign in.
- ⚡ **Performance**: pages download less data, and reports no longer stall on very long exchange-rate histories.
- 🔒 **Security**: a cross-site scripting (XSS) issue is closed, some API endpoints now require signing in, and the sidebar tells you whether your connection is secure.
- 🐛 **Fixes**: many defects are fixed, some of them present since v0.9.0.

### ✨ Added

- **Settings › About** has a new *Support LibreFolio* card with the same actions as the donation popup: the **Buy Me a Coffee** link, which the popup already had, and new X, Reddit, Facebook, Instagram and TikTok buttons that share LibreFolio with a platform-specific message in the active interface language, each followed by the same five hashtags (#LibreFolio #OpenSource #SelfHosted #PortfolioTracker #PersonalFinance). **Copy and go** includes the public project link and opens a new tab, leaving the original screen open. Reddit separates title and body; platforms without text-prefill support explain how to paste the copied caption. TikTok opens its upload page rather than the feed. Clipboard and pop-up failures are reported explicitly; nothing is published automatically.
- A new **Tools** page in the sidebar, open to every signed-in user, lists the tools this server offers from a versioned catalogue and runs each calculation in its own process, apart from the rest of the server. The page says when a tool is not installed, unavailable or incompatible with this build, and then starts no calculation; a tool never writes to your portfolio. **Settings › About › Plugin diagnostics** shows the tools' read-only diagnostics below the plugin registries.
- **PAC allocator** is the first packaged tool in that catalogue. Its planner computes purchase plans — in whole units, or in amounts, which is how it buys fractions of a unit, following each broker's increment — that bring an allocation as close as possible to its target weights. It handles multiple currencies and prices quoted for any number of units (*Units per price*), and every figure the plan shows is computed again in exact arithmetic, apart from the solver (*Verified in Decimal*). Cash in another currency can pay for an order: you choose whether you convert first or the broker converts when you buy, both at the FX step's rate minus the conversion spread, and every exchange appears in the plan. Exchange rates must agree with each other: when a direct rate between two currencies, after the spread, gives more than going through the valuation currency, the plan reports it as an invalid input — align the rates or set a conversion spread — instead of planning with it. A gap small enough to come from storing rates with ten decimals is tolerated, and the conversion then uses the rate through the valuation currency. Every booked amount is rounded to the smallest unit of its currency against the plan — amounts received are rounded down, amounts paid up — so rounding never improves a plan and splitting a conversion gains nothing; the plan shows the rounding difference with the digits it needs, marked ≈ when the figure shown is rounded. Every answer says what it is worth: proven optimal, the best plan found, proven infeasible, or no plan within the calculation limits. A plan is called optimal only when the solver has closed every objective and an exact check of the plan confirms its numbers, within the solver's small calculation margin; otherwise it is the best plan found, not proven to be the best. These are never presented as the same thing, and missing or invalid inputs are reported rather than guessed. The guided interface walks through scenario, liquidity, brokers, assets, routing, targets, exchange rates (only when needed), strategy and review. Brokers and assets can be entered by hand or copied from LibreFolio, together with cash, current prices, exchange rates and the current distribution as an editable starting target. Each copy keeps its source and capture time. **Calculate plan** refreshes the copied prices, rates and balances you have not changed, and leaves typed values as they are. Results show:
  - the orders by broker and route, with their fees;
  - the cash left at each broker, in each currency;
  - target versus resulting weights;
  - exposure by country, type and sector;
  - the proof behind the outcome.

  Personal amounts follow Privacy mode. The calculation uses only the scenario it receives and reads nothing from the portfolio while it runs. It plans purchases only: it does not sell or rebalance current holdings, and it never places an order.
- Holdings tables on the Dashboard and Broker pages now show transaction-ledger **Yield on Cost** by asset and broker. The metric compares gross recorded dividend and interest income over the last year with the average purchase price, using prior-day held quantity, linked splits and portfolio FX rates; unavailable values explain the exact missing or inconsistent input.
- **Asset types**: nine new types — *Commodity*, *Real estate*, six ETF types named after what they hold (*Equity ETF*, *Bond ETF*, *Commodity ETF*, *Real estate ETF*, *Crypto ETF*, *Money market ETF*) and *Real estate crowdfunding*. The type picker is a searchable two-level menu, with ETF and Crowdfunding families; specialized ETF and crowdfunding types show their content icon overlaid on the container icon wherever the type appears.
- **Mark an asset as a benchmark.** A **Benchmark** switch in the asset dialog makes the asset a comparison benchmark for every user: benchmarks are listed first, under *Benchmarks*, in the risk pages' benchmark picker and in the comparison-asset picker of chart signals. It changes nothing about how the asset is priced or counted.
- New users now get a Welcome setup, a versioned Quick tour, and contextual guides for Transactions (the page, the Add Transaction form, the bulk workspace and the Import Wizard), Brokers, FX and Assets (each page, its Add form and its details). A completed or skipped guide can be replayed from Settings, while a newer guide version becomes due automatically. Guides only point at real controls: they never click, upload, edit or save for you — in an import, the transactions are written only when you choose **Save All**. Guides remember where you are in this browser — across tabs, reloads and logging out — resume at the step you left when you return to a page, and a guide finished in one tab closes in the others. Accounts that existed before the upgrade are not sent through the Welcome setup or the guides; they can start the guides from Settings.
- **Privacy mode** — an eye button in the page header hides how much you own: every portfolio amount (dashboard, positions, FIFO lots, brokers, risk panels, transactions) shows \`•••\` with its currency and sign still visible. Held quantities are hidden in positions and lots but stay visible in the transaction list; unit prices, WAC, percentages, FX rates, asset events and edit fields stay readable. It switches instantly both ways, belongs to this browser and survives reloads; AI Export and downloads still contain the real figures.
- **P&L view in the Growth chart.** On the Dashboard and broker pages, a third view next to Abs and % plots cumulative total P&L, never rebased to the selected range. With two or more brokers in scope, each broker also gets a dashed line with its share of the total, and money or securities you move between two of your brokers do not make these lines jump. *Line* shows the accumulated P&L; *Candles* builds synthetic candles day by day from each asset's prices with that day's quantities, ownership and FX — highs and lows are hypothetical and not simultaneous, and there is no volume; *Income* stacks dividends and interest, fees and taxes, deposits, and purchases split into new and reinvested capital. A width picker from 1D to 1Y offers only the widths that can be drawn. In Candles and Income, periods follow the calendar: a week runs Monday to Sunday, a month starts on the 1st, and 3M, 6M and 1Y are quarters, halves and years; 2W and 3D are fixed blocks that never shift. The period still running is drawn whole and, beyond a single day, its tooltip says how far it has got; a past period cut by the range is faded. Income bars keep a visible gap between periods, and the narrowest width offered follows the chart's size — two weeks at nine months on a desktop, a month on a phone. Each *Candles* and *Income* label names the start of its period — the day up to 2W, then the month, the quarter, the half-year or the year — adds the month and the year on the first label and where they change, and all labels turn 45° together when one does not fit.
- **Exchange-rate results on cash in the Period view.** Each broker holding cash in another currency gets its own *FX on cash* row among the *Other Period Effects*: what the exchange rates did to that cash over the period. The reconciliation residual no longer includes it.
- **Rolling Return in the asset chart.** A second mode next to **Prices** shows the price-only return against the last close known exactly N calendar days earlier — **1W**, **1M**, **3M** or **1Y** (7, 30, 90 or 365 days), or a custom number of weeks, months or years, a month counting 30 days. History before the selected range is loaded, so a window longer than the range still draws; the tooltip shows the reference date and the price and FX observations used, partial data is shown apart from unavailable data, comparison assets use the same window and currency, and a **?** next to the window opens the guide.
- **Step through assets from their page.** The **‹ ›** arrows in an asset page's header move to the previous or next asset without going back to the list, in the order the list showed them — search, filters and sort included; opened without a list, they follow the list's default order, which leaves inactive assets out unless the asset shown is inactive. **Back to Assets** returns to the list in one step.
- **The Growth and Allocation charts remember the view you chose.**
- **FX route metadata in the API** — route responses expose \`is_chain\` and a sorted, unique \`providers_used\` list of configured providers. Ordered \`chain_steps\` still preserves direction and repeated providers; request payloads remain unchanged, with no database migration required.
- **Danske Bank (Finland) importer, alpha: one import from two exports.** The bank splits an equity savings account (*osakesäästötili*) into a securities export (XLSX) — purchases, sales, dividends, demergers — and a cash statement (CSV); upload the two together and LibreFolio imports them as one.
  - **One card per set.** In *Select Files* the two exports form a single card: each kind of export in its own table, ordered by the period it covers, and a timeline of the files, of the days between two exports of the same kind that neither covers, and of the history LibreFolio already holds — point at a bar, or click it, for its dates and number of rows. The Files page shows which exports belong together and which file was combined from them.
  - **A missing export is announced at once.** Upload only one of the two and the wizard says which one is missing — for the cash statement, also the period it must cover — already at upload and again on the card, which reads *A file is missing* until the set is complete; upload it into the same set from there, or leave the set out of this import.
  - **The card says what is wrong with the files**, with the period concerned: exports of different accounts, two exports that disagree, a period older than the history LibreFolio already holds, days no securities export covers.
  - **Every trade paired with its cash.** The two files are combined into one; the analysis detail shows the outcome — trades paired with their cash movement, rows found in one file only, movements summarised or left for your next import, rows left out and why — and lets you preview or download the combined file. The importer's notes are in Finnish, like the bank's exports.
  - **Commissions you can separate.** The bank gives one total per trade, commission included: the cash is imported exactly as booked, and for a security priced in euro the *Corrections* step suggests the likely commission, so you can separate it from the price if you track fees.
  - **Align with the bank.** A first import summarises the older history in a starting point instead of replaying it, and a later import leaves out what precedes the history LibreFolio already holds: at review those rows are hidden and counted (*N already in LibreFolio (hidden)*), while the movements it already has after that date arrive deselected as duplicates. After the review, when there is a correction to propose or a check fails, a new step compares what LibreFolio will hold with the bank's balance and with the positions the files prove: one card per point — the starting point, and a point after each gap between exports — and one table of the proposed deposits, withdrawals and adjustments, selected by default and tagged \`gap_fix\`. An end-of-period check compares the cash with the statement's balance on the last day both exports cover and is never corrected automatically. The Import guide covers the new step.
  - **You choose how a set is read.** The card's *Read as* menu shows how the set is read — the plugin that recognised it, another set plugin that reads every file, or *Read the files one by one* — and each file's menu offers *Read alone with…* (when another plugin reads that file) and *Remove from the set*. A note says when the broker's default plugin, or another set plugin, could also read a file of the set. While the files are only uploaded your choice lasts until you close the wizard; after an analysis LibreFolio remembers how each file was read, and the Files page follows it. None of these commands ticks or unticks a file: reading the files one by one, reading one alone or taking it out of the set only changes how it is read, and a file left without a plugin waits for you to choose one. A set ticked only in part waits: **Parse** stays disabled until you tick the whole set or untick it. The set's timeline shows each export's name in full.
  - **Alpha.** Built from the exports of a single account, shared in [issue #26](https://github.com/Librefolio/LibreFolio/issues/26): if your files look different, or a row is imported in a way that looks wrong, please open a new issue and mention #26.
- **Scalable Capital importers.** Two importers read the CSV files of the [LibreFolio exporter for Scalable Capital](https://github.com/Librefolio/librefolio-exporter) (version 1.0.1 or later), each into its own LibreFolio broker: the broker account — whose importer also reads Scalable's own CSV, offered on the PRIME and PRIME+ plans — and the overnight account. Trades come in at their gross amount, with fees and taxes as separate rows, income comes with its tax, and the transaction id goes into the description; each importer refuses the other's file. Each has its own icon: Scalable's logo with a blue chart badge (broker account) or an orange piggy-bank badge (overnight account). Their notes, and the explanation under their source rows, follow the interface language.
- **A file uploaded to the wrong broker is caught.** In the import wizard, right after upload, a file that its broker's default import plugin cannot read opens a dialog that says so, with the broker and plugin icons and, when the plugin gives them, its notes, and offers to move the file to a broker whose default plugin reads it, when there is one, to keep it or to remove it.
- **Import plugin names and descriptions follow the interface language**, in the plugin picker, the import wizard and Settings › About.
- **The bulk editor merges transfers more safely.**
  - **A transfer imported in two sessions becomes one pair.** A new row is suggested as the other half of a transfer already saved.
  - **Merge all** merges every suggested pair at once, with one choice for differing descriptions and tags: the left row, the right row, or both combined.
  - **Saving asks first** when there are merge suggestions you never opened, so the two halves of a transfer are not saved by mistake as a separate deposit and withdrawal.
- **The banners after an import lead to their rows.** In the bulk editor, each entry of the banners that list the fields to complete or to verify turns the grid to its row's page and highlights the row.
- **The Risk tab of the Dashboard and broker pages answers four questions.** *How much can it hurt?* — a bad day, a bad month of 30 calendar days, the worst fall and how far you stand below the peak; *Am I as diversified as I think?* — which holdings carry more risk than their weight, and how many independent bets you really hold; *Am I being paid for this risk?*; and *What if…?* — historical replay, hypothetical shock and simulation. Card titles wrap to two lines, a share below 1% is never printed as 0%, partial results and their reasons are listed once in a notice above the first level, and a level that could not measure something says so in an amber banner at its top.
  - **"Am I being paid for this risk?" is a table.** The portfolio opens it with its volatility, average annual return, Sortino and Sharpe — and, with a benchmark, beta and correlation; the benchmark follows, as a row of its own when you do not hold it; then every holding, heaviest first, measured the same way on its own returns. A holding the calculation could not measure shows a dash that says why, never a zero. The portfolio and benchmark rows are tinted like their dots, with a circle or a diamond before the name; the columns sort, hide, resize and scroll as in the tables of the Correlation tab, and the return column reads *Ann. return*, with its full name in the tooltip.
  - **A risk/return chart under the table.** Each holding is a dot sized by its weight, shown in its tooltip; the benchmark is a diamond — a benchmark you hold is your holding's own dot. The dashed line starts at the risk-free rate and runs through the benchmark (through the portfolio when none is chosen), so a dot above it was better paid for its risk; the benchmark is measured at the same risk-free rate as the portfolio. The notes under the chart say how to read it, including that returns come from prices alone for now — coupons and dividends are not included yet — and the Benchmark Selection page explains the line. Selecting a row selects its dot, and the other way round.
  - **The historical replay comes to the Dashboard, broker pages and the Correlation tab.** Any asset without prices at both ends of the window is left out before the replay, so the others keep the whole window. What was left out comes first, above the total and the table, as badges with each asset's icon, grouped by reason and, on a portfolio, with its share of the value. A replay that leaves out more than half of the portfolio says so, and one with nothing left lists the reasons. When the window's edges leave assets out, the replay proposes the part of the window in which they are priced too: one button sets the dates and replays.
  - **The replay's period has quick ranges**, from 1W to 2Y and YTD; All is not offered, because a replay needs a period. The crisis menu starts with **No preset**: choosing it, a quick range or a date of your own sets the crisis aside. The menu and the dates share one height, and **Run replay** has its own line.
- **The Correlation tab of the Assets page becomes a workbench.**
  - **Build the selection you compare.** On the Correlation tab, a **+** opens a picker where you select several assets at once, with a search and type and currency filters, and which lists apart, with the reason, the assets the risk engine cannot analyse over the period. **Select all**, **Deselect all**, **Invert** and **My assets** — all your holdings, or one broker's, on the last day of the period — change the selection in one step, and when some selected assets lack prices at the edges of the period, the tab offers the period in which all of them have prices.
  - **A correlation matrix you can read.** Each pair appears once, and hovering a square gives both names, the coefficient with its reading in words, and the observations behind it. By default, assets that move together sit side by side; they can also be grouped by type, sector or region, or sorted by name, and two lists beside the matrix name the most alike pairs and the ones that offset.
  - **The Correlation tab has its own toolbar.** The page's date range drives every section, **Sync selection** refreshes the prices of the selected assets and the exchange rates that convert them, and **Reload All** runs every analysis again.
  - **Two comparison tables, with a chart.** *How much did each of these hurt?* gives each selected asset a row with its bad day, bad month, worst fall and how long it lasted, how far it stands below its peak and the rise it needs to get back there; *What did each of these pay for its risk?* sets what each asset risked against what it returned, in a table and a chart. Percentages only, and no verdict on the selection as a whole, which has no weights: the only line on the chart runs through the benchmark, when one is chosen. An asset that could not be measured keeps its row, and each dash says why. A new user page explains the Correlation tab and how its figures are measured.
  - **Choose the benchmark where it is used.** *Compared with* sits at the top of *What did each of these pay for its risk?*, as on the Dashboard, and sets the one benchmark every risk page shares; it may be one of the selected assets, the yardstick of the others. Its row opens the table, tinted like its diamond on the chart, and selecting either selects both; *How much did each of these hurt?* is measured without it, so choosing one never moves those figures.
  - **Comparison tables you sort, size and scroll.** Both tables sort on any column, only when you ask, and hide columns from a menu; columns resize by dragging their edge, each figure column opening exactly as wide as its title in your language, and the names scroll with their figures. Under *What did each of these pay…?*, a line states the exact period the figures were computed over.
  - **What could not be measured is said once.** A single notice says what is partial and why. A section that failed, or whose answer was discarded, says so and offers a retry, and every panel links to its page of the manual.
- **Allocation by type groups subtypes in their family**, with the same families as the type picker. As soon as you hold an asset with a subtype, the donut draws two rings: the inner one has one slice per family, and a thinner outer ring splits each family that holds a subtype into its members, in shades of the family's colour spread so a large family's members stay distinct. The allocation history draws one area per family in its base colour, with the members listed under the family's total in the tooltip.
- **Connection security in the sidebar.** A line above the version tells whether this browser talks to LibreFolio securely (HTTPS, the same computer or a Tailscale address), over a local network without encryption, or unencrypted over the Internet; a click shows the reason and a link to the new *Connection Security* guide, and the details close again by themselves after 30 seconds unless the pointer or the focus is on them; on a phone a red dot on the menu button flags an insecure connection. Administrators are told when the browser is on HTTPS but the session cookie is not marked Secure.
- **The changelog speaks your language.** The changelog that opens from the version in the sidebar shows each release in Italian, French or Spanish when the app is in that language; a release not translated yet stays in English, marked “Not translated yet”.

### 🐛 Fixed

#### 🔒 Security

- Asset names, broker names and notes that contain markup are shown as plain text in tables, chart tooltips, notifications and validation messages, instead of being interpreted as HTML. This closes a stored cross-site scripting issue present since v1.0.0, where a crafted asset name could run code in another user's browser.
- **Plugin diagnostics now require signing in.** The endpoint behind the plugin diagnostics of the About page answered anyone who could reach the server, with the import errors of the installed plugins — exception text that can include internal paths. It now requires a session, like the update check next to it. Present since v1.1.0.
- **The average purchase cost API now requires signing in.** \`POST /portfolio/wac\`, which returns a broker's average purchase cost and quantity held over time, answered anyone who could reach the server, for any broker. It now requires a session and answers only for the brokers you can see. Present since v1.0.0.
- **Deleting your account removes the brokers you alone own.** Account deletion now applies the last-owner rule to each of your brokers: a broker you are the only owner of goes with its transactions and imported reports, even if you shared it with viewers or editors, and a broker with another owner stays with them, minus your access. Before, those brokers stayed behind with no owner to manage them, and one you had shared with no one was out of everyone's reach. Present since v1.0.0.
- **A deleted record's id is never given to a new one.** A new broker, asset, transaction, user, FX route or asset event no longer takes the id of one deleted before, so a report folder, a bookmarked link or an export still pointing at the old id can no longer land on a new record.
- **The session cookie is \`Secure\` over HTTPS.** The new \`SESSION_COOKIE_SECURE\` setting (default \`auto\`) marks the sign-in cookie \`Secure\` when LibreFolio is reached over HTTPS, directly or behind a reverse proxy that sends \`X-Forwarded-Proto\`: Tailscale Serve and Funnel, Caddy and Traefik do, and Nginx needs \`proxy_set_header X-Forwarded-Proto $scheme;\`. Plain-HTTP access keeps working, and \`always\` or \`never\` force the choice. Until now the cookie was never \`Secure\`.
- **An instance always keeps an active administrator.** \`dev.py user demote\` and \`user deactivate\` refuse the last active administrator, and deleting your own account counts only the active administrators: before, the last active one could leave when the others were deactivated. \`user activate\` and \`user deactivate\` no longer crash after saving, and \`dev.py user\` commands exit with 1 when they fail. Present since v1.0.0.
- **Signing in no longer reveals which accounts exist.** A wrong password gets the same answer, in the same time, whether the account exists, is active or is disabled; only the right password learns that an account is disabled, and the sign-in page now says so. Before, the server answered *Account is disabled* before checking the password. Present since v1.0.0.
- **The PDF preview no longer contacts third-party servers.** Every time it opened, it downloaded its engine and stamps from jsDelivr and its interface font from Google Fonts, and it fetched from jsDelivr the fallback fonts a document needed, so offline it never showed a page. LibreFolio now serves the engine and the fallback fonts itself, the preview uses the app's own font and loads no stamps, and the CDN is only a fallback when the local engine does not answer; only the large Chinese, Japanese and Korean fonts are still fetched, when a document needs them. Present since v1.0.0.

#### 🤖 AI Export

- **AI Export no longer calls the lot cost an average cost.** The semantics note of the Portfolio and Broker exports counted the original cost of FIFO lots among the weighted average costs, although each lot is converted at its own opening date; it now says so. The note also describes the purchase cost and the unrealized P&L as they change in this release: the average cost is historical, each purchase converted at its own date, and the unrealized P&L includes the exchange-rate effect. Present since v1.1.0.
- **AI Export on the Dashboard waits until your own brokers are known.** An export started right after opening the page could include brokers shared with you as viewer or editor; it now covers only the brokers you own, like the rest of the Dashboard. If you own no broker, the portfolio export is not available.
- The help of the AI Export detail levels said that time buckets go up to 30, 14 and 7 days, but the slowest indicators use buckets of up to 84, 28 and 14 days; it now gives both. Present since v1.1.0.
- **AI Export values a lot at its opening date with the asset's quote base.** In the Asset export, a lot's opening market value multiplied the quoted price by the quantity without the asset's quote base, so a bond quoted per 100 of nominal came out 100 times too large. It is now computed like every other valuation. Present since v1.1.0.
- **The lot detail of the Asset export is now a compact table.** It came out as a YAML block much longer, where brokers appeared as internal numbers instead of the B1, B2… references of the directory; it is now a table like the other sections, with the same data. Present since v1.1.0.
- **AI Export names the portfolio weight consistently.** When an asset's portfolio weight was unavailable, the Asset export listed it as \`portfolio_weight_ratio\` while showing it as \`portfolio_weight_percent\`; both now use the public name. Present since v1.1.0.
- **AI Export no longer calls a reconciled period P&L unreconciled.** The Portfolio and Broker exports said the period P&L did not reconcile with its parts when they differed only by calculation rounding, next to a residual shown as 0. A difference below one billionth of a currency unit now counts as reconciled; the residual itself is unchanged. Present since v1.1.0.

#### 📥 Imports and transaction editing

- **The bulk editor no longer asks to discard changes that do not exist.** Closing it asked anyway when it was opened from a broker page and left untouched, after *Reset All* or a row reset on a saved pair, and after a new transfer was removed — marked for deletion or with **Delete selected** — because its hidden other half stayed behind, unsaved (present since v0.9.0).
- **The transaction form no longer saves a date it has refused.** A date in the future, or text that is not a date, stayed on screen in red, but the form kept the previous date without saying so: *valid* stayed, **Apply** worked, and the transaction was saved with the earlier date. Now **Apply** waits until the date is fixed, and **⚡ Validate now** takes you to it. Present since v1.1.0.
- **The transaction form no longer says *valid* next to a field it shows in red**, such as a negative quantity on a purchase. While the form shows a mistake of its own, **⚡ Validate now** checks nothing and takes you to the first field to fix. Present since v1.1.0.
- Editing an asset from the import wizard now loads its complete saved metadata. Saving unrelated fields preserves descriptions and sector/geographic distributions; explicit clears remain possible.
- Currency-change confirmations and nested asset dialogs remain reachable above the wizard. Price and linked-transaction warnings now display their counts and dates correctly.
- A currency exchange entered by hand no longer stays incomplete because its hidden receiving side had no broker, as happened when the broker was chosen before the type. Each side keeps its own date, amounts keep all their decimals, and the balance and sign checks still apply.
- Import matching refreshes the suggested assets and the asset list together, including assets created after the files were analysed. An asset is selected for you only when all matches point to that one asset; when they point to several, you choose, even if one of them matches exactly.
- A movement found in two of the files being imported that already exists in the database, or in the unsaved editor, is no longer pre-selected at review; its badge opens the comparison with the existing transaction.
- **Import checks for duplicates again after you create or pick an asset on the review step.** The rows of that asset used to skip the comparison with your database. Now, if the final check finds new or changed duplicates between your files, Import sends you back to the Duplicates step, where the groups that did not change keep your choices; if it only changes which rows are selected, Import stays on the review step; both times it says so.
- The Transactions page no longer asks the server for the same broker dozens of times a second in the background when that broker has no icon, portal URL or import plugin.
- In the bulk editor, a balance problem highlights every row that contributes to it and jumps to the first of them in the order shown. Rows are sorted by date — a pair by its earlier date — so a backdated currency exchange no longer stays at the bottom; the order shown never changes what is saved, and new rows on the same date keep the order in which you added them.
- In the Transactions table, the bulk editor and the import wizard's tables, the header of the actions column stays at the end of the table instead of covering the rightmost visible column when the table is wider than the screen.
- Page-size menus remain reachable in short, scrollable modal tables instead of clipping their first options.
- The Transactions page clears its selection after a saved bulk edit, clone, deletion, addition or import, and after linking or unlinking a pair; cancelling keeps it.
- Uploading broker reports from the Files page or from a broker's **Uploaded Reports** no longer fails with a validation error; the import wizard was not affected. Present since v0.9.0.
- Uploading several reports right after LibreFolio starts no longer fails: while the import plugins were still loading, one of the first uploads after a restart could end in an *Internal Server Error*, or record an incomplete list of the plugins able to read the file.
- Files uploaded before an update offer today's import plugins: after an update LibreFolio checks your earlier uploads against the current plugins, so each file offers the plugins that can read it now. Exports uploaded with 1.1.0 or earlier must be uploaded again, together, to form a report set; while one of them is selected, the wizard now says so and keeps **Parse** disabled.
- Previewing a damaged Excel file now says the file cannot be read, instead of failing with a server error.
- Every CSV importer now reads broker exports saved as Windows-1252 or Latin-1 (for example re-saved with Excel on Windows): accented characters and the euro sign no longer make the import fail, and semicolon-separated files are no longer split on commas.
- The Generic CSV is offered only for a CSV whose first row names a date and a type column (in any language it knows), instead of for every CSV, even those it then failed to read; if you choose it anyway for another file, the refusal names all the missing required columns at once.
- In the bulk editor, applying an imported row with Auto (WAC) cost now clears its *enter the cost* todo, even when Auto was already selected — no more switching to manual and back.
- In the bulk editor, import todos are now worded as in the import wizard: in the interface language when a translation exists, otherwise as the importer wrote them, in the language of the file. The Generic CSV's *missing inherited per-unit cost* blocker is now translated, and Crédit Agricole's todo for a matured bond with no starting position in the file is now in Italian, like its other todos.
- Rows handed over by an import are now validated once right away, whatever their number: above 50 rows the editor used to show no problems until *Validate now*.
- Cloning two separate transactions of the same type in the bulk editor no longer shows them as one linked pair, and cloning a pair together with other rows now keeps the pair linked instead of being refused.
- Resetting one row of a saved pair, or using *Reset selected*, now also resets its hidden half: an edit made through the pair's form is no longer kept on one half and saved alone.
- **An asset transfer in *Auto* keeps the cost of the shares it moves.** Moving a whole position to another broker with the cost basis in *Auto* gave the receiving broker a cost of 0, so the shares' whole value counted as gain; switching an existing transfer, or a pair made with **🔗 Promote pair**, to *Auto* averaged the receiving broker instead of the one the shares came from. The receiving side now takes the sending broker's average cost at the moment the shares left; partial transfers keep the value they had.
- **Promoting two rows into a transfer asks for the cost basis.** A promoted pair whose receiving side had no cost basis was saved anyway, without one; it is now refused with the usual message asking for a cost basis, like any other transaction.
- The analysis detail of an import shows each field to complete as readable facts — the file row, the amounts, the importer's suggestions and the source rows — instead of raw JSON.
- The import wizard's unresolved-assets badge no longer repeats its number (*1 1 assets unresolved*) and uses the singular for one asset.
- **DEGIRO statements are read correctly, in any language.** The importer reads the Account Statement by column position, so English and other-language exports are recognised. Each movement keeps its own amount and currency (amounts came from the balance, and every currency was EUR), sales and dividend taxes get their own types, numbers with a decimal comma and more than two decimals are no longer read as thousands, promotional credits become interest, and rows it cannot classify are listed in a warning instead of being dropped. Currency conversions become linked FX conversions: the review step shows each one as a single row, From/To with the rate the two amounts imply, and ticks both legs together. The Transactions export is recognised and points you to the Account Statement ([#35](https://github.com/Librefolio/LibreFolio/issues/35)).
- **An asset transfer moves one asset, and the same quantity out and in.** The bulk editor — banner and selection toolbar alike — offers to merge two rows into a transfer only when the asset is the same and the quantities cancel exactly, and saving a transfer pair with two different assets, or with quantities that do not cancel (the message gives both), is refused: crossed pairs such as −3 and +5 were suggested, and two new adjustments of −3 and +5 merged into a transfer were saved, creating 2 shares from nothing.
- **An adjustment linked to an asset event is no longer merged into a transfer.** Merging an adjustment linked to a split turned the split's shares into a transfer still tied to the split, which the average cost then read as a split; the bulk editor no longer suggests such a merge (banner, selection or 💡 suggestions), and saving one is refused.
- Opening the bulk editor no longer marks rows with a manual cost basis as modified: *Save All* was enabled at once and re-sent the unchanged rows.
- Cash transfers above about 10 million are suggested for merging only when the amounts match to the cent; a one-cent difference used to be suggested too.
- Merging two new rows into a cash transfer or a currency exchange no longer saves the outgoing side as a positive amount.
- The warning for an empty manual cost basis no longer promises a lot at zero cost: such a row is refused on save, and the warning now says so; for a gift it asks for the donor's original cost, not 0.
- The 💡 merge suggestions follow the *Max Δ days* slider: at 0 (the same day only) the search failed silently and suggested nothing, and moving the slider did not search again until a row changed.
- **The import wizard keeps Next disabled until your brokers have loaded**, so a quick click no longer opens file selection with the uploaded files hidden.

#### 🧩 Asset providers and feedback

- Provider tests and metadata requests ignore stale responses after the asset or provider configuration changes. Late metadata cannot silently overwrite manual edits.
- Equivalent distributions no longer appear different merely because their entries arrived in another order.
- Duplicate broker-name errors include localized recovery guidance and reset when a new dialog is opened. Successful broker creation and deletion receive confirmation toasts.
- Manual update checks refresh release metadata and compare against the running server version. Failed or unavailable checks no longer report “up to date”; a positive success message includes the version detected online.
- Docker image availability checks now complete GHCR's public authentication handshake through the LibreFolio backend, so a published release is no longer rejected because the registry first returns an authentication challenge. Invalid or untrusted challenges still fail closed.
- When you create an asset, the provider data comparison no longer opens on top of the question about which ISIN is the main one: it waits for your answer and never asks the same question twice.
- Borsa Italiana ETFs and ETCs take the currency they are quoted in (EUR), not the fund's denomination currency, whether they are found by search or added from their page address.
- The provider comparison shows the asset type with its icon and name in your language, instead of a raw code such as \`STOCK\`.
- The Dashboard now warns about assets whose provider has not delivered a new price for more than 7 days, with a **Sync prices** button that refreshes those assets; manual assets are never flagged. The warning existed but was never shown. Present since v1.0.0.
- The Borsa Italiana help link opens its user guide page instead of the developer page.
- Provider descriptions state their real coverage: LibreFolio's Bank of England provider serves 15 currencies, not 20+, the ECB about 30, and justETF gives a current price in USD, CHF and GBP too, not only their history.
- Delete and upload messages show their number again instead of a raw \`{n}\`: deleted or blocked asset events, the result of deleting exchange-rate pairs, uploaded and deleted broker reports with their bulk-delete confirmation, and the confirmation before deleting distribution entries.

#### 🗓️ Asset events and the data editor

- **Removing an event row you had not saved yet no longer deletes another event.** The data editor sent the row's date as an id, so saving could delete an unrelated event of any asset, the one whose id matched the year (event 2026, for example), unless a transaction was linked to it.
- **Editing an asset event linked to a transaction works.** Changing its amount, notes or type no longer ends in a server error, and the link stays. Changing an event's type now edits that event instead of adding a new one and keeping the old.
- A provider sync no longer fails when one of its automatic events, such as a dividend, is linked to a transaction.
- The events CSV of an asset's backup imports back into the data editor: its \`value\` column is read as the amount. Imported rows are matched on date and type, so a split and a dividend on the same date no longer replace each other.

#### 📈 Charts

- The amount axes of the Growth and Performance charts no longer print the same label twice (\`5.5k\` shown as \`6k\` next to a real \`6k\`, \`1.25M\` as \`1.3M\`), and an axis edge placed automatically beyond the data is no longer labelled as if it were a regular step. The Growth tooltip's total P&L now reads \`EUR -12.00\` like the other amounts, instead of \`−EUR 12.00\`.
- The lot comparison chart no longer leaves an empty strip left of its amounts, most visibly on phones.
- At weekly or monthly resolution, the week or month not over yet reads right on the asset and FX charts, the Growth chart, the allocation history and the lot comparison chart: its tooltip dates the value on its last day with data, no longer on the Sunday or the month's last day still to come. On the asset and FX charts its events no longer disappear and their markers sit on its point like the others; on the Growth chart its point stands on that day, so the line no longer reaches a date still to come. Present since v1.0.0.

#### 📉 Risk Analysis

- **The Correlation tab keeps its answers.** The Assets page restarted its live-price check every time its list refreshed, and every restart discarded the risk answers in flight; the check now restarts only when the set of assets changes.
- **A risk answer set aside is asked again.** When the data change while a risk calculation is in flight, its answer is asked for again — up to three attempts in all — instead of vanishing; if it still cannot arrive, the level says so.
- **Fewer results marked partial for no reason.** A carried price or rate degrades a series only when it is older than the 7-day staleness threshold, so weekends and holidays no longer mark risk results partial. On a whole portfolio or broker, a holding without prices of its own no longer marks the portfolio's KPI, VaR, drawdown or comparison partial, since those read the portfolio's own return.
- **Risk warnings read in your language**, with the assets, counts and days they concern, on the Correlation tab too: a warning that carried a number or a name used to show its placeholder in braces. A missing translation falls back to the engine's English sentence, never to a raw key or a placeholder. Present since v1.1.0.
- **A failure inside a risk calculation is reported as ours.** Many internal errors were answered with *The metric is undefined for these data.* — a verdict about your data — and were not logged. They now say the calculation failed and are recorded; a measure that genuinely has no defined value still says so. Present since v1.1.0.
- **A simulation too large to run says so, and what to change.** At the default settings a 67th holding read *Invalid calculation parameters*, and beyond 100 holdings *The metric is undefined for these data*. Each size limit now names its remedy: *Use fewer simulation paths or a shorter horizon*, *Choose a shorter period*, or, for a quasi-Monte Carlo simulation, *Shorten the horizon or choose Monte Carlo sampling*; beyond 100 holdings, *Simulate a broker with fewer holdings instead*. A quasi-Monte Carlo simulation reaches its limit with an ordinary portfolio: at the longest horizon, 10 years, a sixth asset is already too many.
- **The signals of the Risk group have their guide button**, which opens their theory page, like the other indicators. Present since v1.1.0.

#### 💱 Exchange rates and the Dashboard

- **An asset priced in another currency but bought in your display currency no longer shows a zero purchase cost.** With the Dashboard in euro, a US-dollar asset bought with euro counted no cost at all, so its whole value appeared as unrealized gain; the purchase cost is now exactly what you paid. Opening positions and transfers whose cost basis is in the display currency are fixed the same way, and opening positions no longer inflate the total P&L ([#32](https://github.com/Librefolio/LibreFolio/issues/32)).
- **A missing exchange rate is no longer a silent zero or an unconverted amount.** When a rate needed for a purchase cost, a sale or a cash movement is missing, the yellow banner names the pair and the dates, and **Sync rates** downloads them (for a pair without a provider, **View FX** or **Add FX pair** takes you to it); the lots panel reports them too. Until then the affected average price and P&L show "—" instead of a wrong figure.
- **The broker summary API counts sales and transfers.** \`GET /brokers/{id}/summary\` used to add up purchase amounts in mixed currencies; each holding's cost and average price now come from its purchases, sales and transfers, in the asset's currency, and are empty when part of the cost is unknown: a missing exchange rate (listed in the new \`missing_fx_pairs\`) or a transfer without a cost basis.
- **Broker cards no longer count a transfer between two of your brokers as a gain or a loss.** Moving money or securities from one broker to another showed a gain on the receiving card and the same loss on the sending one: the capital now moves with them on the day they arrive, as in the broker lines of the P&L view, and while a transfer is on its way its value stays on the sending broker's card.
- **Cash held in another currency is revalued every day.** Exchange-rate gains and losses on that cash now count in its value and in the P&L, in the charts as on the cards, and the Dashboard's total cash equals the sum of the broker cards.
- The Dashboard's **Sync rates** for missing exchange rates now downloads the missing dates. It used to download only the period on screen, so rates missing before a pair's first stored rate stayed missing and the warning never cleared; it now downloads the reported dates plus a week either side (never beyond today), reports each pair, and warns when the provider has no rates for those dates.
- A new currency pair downloads its whole rate history, whichever page it is added from, instead of only that page's period. Pairs added earlier may have a gap at the start of their history: on the FX page choose **All**, click **Sync All** and then **Start Sync**, once.
- The display-currency menus of the Dashboard and of an asset page list only the currencies you can convert to — both ends of each configured pair; the currency a chain route passes through is no longer offered unless it belongs to a configured pair. Preferences and broker settings still list every currency.
- The daily change percentage on the Dashboard and Broker KPI cards no longer shows "+-": it is the change over the absolute value of the previous day's figure, so its sign and colour follow the direction of the change, and it is hidden only when that figure is zero.
- **The Returns card no longer shows 0.00% for a return it cannot compute.** A missing TWRR or MWRR now shows "—", and so does the Timing effect when either of the two is missing: it used to show a difference that does not exist, coloured and labelled as favorable or unfavorable timing.
- **Pages open in your own Default Currency.** The Dashboard, the broker list and broker pages, the risk panel of the Assets page and the AI Export of an exchange-rate pair started from the instance's *Default currency for new users* instead of the **Default Currency** in your preferences. A currency you pick on the Dashboard still takes precedence.
- **The exchange-rate pages speak your language.** Their sync messages, card titles, rate column, rate editor messages and buttons, and CSV import errors were in English whatever the interface language; they are now translated.
- **Syncing prices or exchange rates waits as long as the Timeout you choose.** Every sync request stopped at 120 s whatever the field said, with a message blaming your value; it now waits for your timeout, at least 120 s, and the message names the limit applied.
- **Coming back to the Dashboard no longer reloads what you just saw.** With the same period, currency and broker filter, the KPIs, charts, the Positions tab's **Period** view, lots and Risk tab appear at once, also after opening an asset and returning with its back button (←), and KPI figures already known no longer count up from zero. If something changed meanwhile — a new transaction, new prices, or the live price an asset page checks — the figures stay on screen and move to the new values when the background refresh lands. A price or rate sync that brought nothing new no longer forces a reload, the currency and broker filter now stay for the session like the period, and **Refresh** reloads everything, risk and lots included.
- On the Risk tab, a failed refresh now keeps the figures on screen and tells you so, like the rest of the Dashboard; after you switch to another period or currency, the previous figures are not kept.
- **The Dashboard's *Period* view and lots panel show only the brokers you own**, also when you come back to them. Coming back to the Positions tab used to include brokers shared with you as viewer or editor.
- **The Dashboard's Risk tab now counts only the brokers you own**, like the rest of the Dashboard: brokers shared with you as viewer or editor are no longer part of its figures. It still covers every broker you own, whatever the broker filter.
- The data-quality warning for assets with no recent market price says they are valued at their last transaction price; it said they were valued at cost.
- **An inverted currency pair shows its real change.** On a pair's page, flipping the pair showed the change of the original quote with its sign reversed — −25% where the displayed rate had lost 20%. The page now measures the change on the rate it displays, like the list, the cards and the table. Present since v1.0.0.
- **Lots no longer show an amount in its own currency as if it were converted.** When the exchange rate of a lot's purchase, sale, dividend, fee or tax was missing, the lots panel used the unconverted amount — 2,500,000 dong counted as 2,500,000 euro — in the table, the lot details, the charts and their totals. Those amounts now show "—", and so does every total that includes one; the net figures say they are unavailable, and the yellow banner names the missing pair and its dates. The AI Export marks them as unavailable (\`null\`), never as zero, and each lot table says how many lots are affected. Present since v1.0.0.

#### ⚡ Faster reports

- **Reports and the Dashboard no longer stall on long currency histories.** A currency conversion now loads only the exchange rates it can use, instead of the whole history of the pair, with identical results: on a real portfolio with rates going back to 2000, a report in a currency other than the base one went from 10–27 s to under 3 s. Thanks to Martin Sova ([#30](https://github.com/Librefolio/LibreFolio/pull/30)).

#### 🪟 Dialogs and menus

- **Escape inside a dialog closes only the open menu or list**, also when the focus is on the list's button. It used to close the whole dialog as well: closing a row menu discarded the bulk transaction editor.
- **A broker change the server refuses keeps the dialog open, with the reason** — a name already in use, or turning off overdraft or shorting while a balance is negative — instead of looking saved until the next reload.
- **Dialogs cover the whole screen.** The changelog opened from the version in Settings › About left a strip at the bottom where the page underneath could still be clicked.
- **Copy buttons work over plain HTTP too**, on a local network address or a Tailscale address without HTTPS, where the browser offers no clipboard API. Copy in Settings › About, the lots table, the file preview, the provider check and the request to an administrator did nothing; it now falls back to the browser's older copy, and About, the lots table and the files table say so when the browser refuses both.
- **A PDF viewer that cannot start no longer restarts in a loop.** The preview shows the browser's own PDF view instead. Present since v1.0.0.
- A searchable list (currency, asset, type, broker…) now opens on the first click right after you choose from it: a guard against phantom taps on touch screens ignored any click within 200 ms of the list closing, mouse and keyboard included; it now applies to touch and pen only.
- In **Settings › Admin › Global Settings**, locking the page with unsaved changes asks for confirmation in the app's amber dialog instead of the browser's; **Cancel** and Escape keep the page unlocked with your changes.
- Search in select menus ranks name matches first: typing "CSV" puts "Generic CSV" at the top.

#### 📱 Sign-in, language, app icons and small screens

- **A slow server no longer signs you out.** If the server is slow or unavailable when you open or reload a page, LibreFolio stays on that page, says the server is not responding and offers **Retry**, instead of signing you out and sending you to the Dashboard. When your session has really ended, signing in again takes you back to the page you were on.
- Browsers offer saved credentials on the sign-in username field too, and registration and password change are recognised by password managers, so changing a password updates the right saved account.
- **Switching the interface language no longer rebuilds the app.** When the new language took a moment to load, the whole app was reloaded and unsaved changes on the open page were lost; now the page stays as it is while its texts change.
- Sign-in errors (wrong username or password, invalid input, a failed sign-in) appear in the interface language, and follow it when you switch.
- **The sector and geographic distributions of an asset follow your language.** In the asset editor, the weight column was headed *Weight %* in every language and the totals always used a dot as the decimal separator; both now follow the interface language (*Poids (%)* and 12,50 % in French). Spanish *Agregar país* and French *excès* get their accents.
- **Broker percentages follow your language.** The gain or loss percentage on a broker's card, your share on the broker page and the shares in its sharing panel always used a dot as the decimal separator; they now follow the interface language (12,34 % in French).
- In French and Spanish, the title of the provider data comparison gets its accents (*données*, *Comparación*).
- **More of the interface follows your language.** The date range presets use the interface's unit letters (*1S*, *1A* in Italian, French and Spanish), and the data editor's status column and badges, the chart settings' *Auto*, *Min* and *Max*, the description hint of the asset dialog, the name of a comparison line whose asset was deleted, the loading errors of an asset's page and *Other* in the bucket rules of its stress test, which were always in English, are translated.
- **Period labels follow your language.** The AI Export period buttons and the Δ columns of the Assets and FX tables were in English whatever the interface language; they now use the reader's letters, as the date picker does (Δ 1G, Δ 1S… in Italian). Present since v1.0.0 in the tables and since v1.1.0 in AI Export.
- In **Settings › Admin › Global Settings**, the scheduler switch is named in every language, and the history sync times are described as running in the scheduler's timezone, not the server's.
- The sign-in page no longer offers *Register here* once an administrator has closed registration; the refusal used to come only after the form was filled in.
- The account creation date in **Settings › Profile** follows the app's language instead of the browser's, also after a language change.
- In the Files grid, file sizes follow a language change (for example *128 o* in French) instead of keeping the units of the language the grid was first drawn in.
- **The last English dates and dotted decimals are gone.** The date range picker, the weekday in the data editor, its stale-price tooltip and the *Updated* time in **Settings › Admin › Global Settings** were in English or in the browser's language whatever the interface language, and exact quantities, rates and split ratios (the lots, the WAC preview) kept a dot as the decimal separator in every language.
- **The synthetic benchmarks and the price chart's conversion tooltip follow your language.** The Linear, Compound and Sine benchmark labels and their parameter units, the price chart's tooltip for a converted event and the provider check's count of history points were in English whatever the interface language.
- The installed app no longer shows black corners on the Android splash screen or around the iPhone home-screen icon, and Android gets a proper maskable icon.
- **Sync** on an asset page no longer looks crossed out while the page loads, and on phones the asset page tabs show an icon.
- On phones, the price chart tooltip of an asset with a long name no longer runs off the screen: the name is shortened with an ellipsis, while the value and its currency stay whole.
- The top toolbars of the Assets, asset detail, Dashboard, broker detail and FX pages no longer push buttons out of the bar at intermediate widths, in every interface language.
- With a single broker selected, a long broker name in the Dashboard's broker filter is shortened with an ellipsis instead of sticking out of the bar on narrow screens.
- Saving a preference (language, base currency or theme) no longer makes your avatar disappear from the sidebar.
- In Spanish and French, a percentage no longer wraps between the number and the % sign.
- The header theme button is labelled in every interface language.
- Country flags render as flags on Windows everywhere, dashboard currencies included, instead of letter pairs such as “EU”. Apple devices show their own flags without downloading a flag font.
- The browser tab no longer keeps the Files page's title after you leave that page: every page is titled “LibreFolio”.

#### 🐳 Docker and self-hosting

- **The published images ship the production interface again.** Since at least v1.1.0 they contained a debug build of the web app (not minified, with source maps), 58 MB instead of 21 MB. The image build now refuses a debug build, local builds included.
- **The full image includes the documentation screenshots for offline use**, as the installation guide says; until now full and light were identical. The light image, the one \`latest\` points to, still loads them from the online documentation.
- The installation guide and the release notes name the image tags that exist: \`latest\` (light), \`X.Y.Z\` (full) and \`X.Y.Z-light\`, without a leading \`v\`. \`latest-light\`, \`v1.1.0\` and \`v1.1.0-light\` never existed.
- **\`latest\` is the light image.** A release publishes \`latest\` from the light image, and the full image only as \`X.Y.Z\`; the light image is published first, so the in-app update notice appears only once \`latest\` points to the new version. A prerelease publishes only its own tags, and neither moves \`latest\` nor updates the online documentation. A prerelease is always tagged \`X.Y.Z-rc.N\` and is never promoted: the release gets a new tag of its own.
- **After an update, the browser loads the new interface.** LibreFolio's pages now always ask the server whether they changed, so a browser can no longer keep running the previous version's interface against the new server — Chromium could, for days, until a manual reload ([#26](https://github.com/Librefolio/LibreFolio/issues/26)).
- **The Tailscale guide's startup script restarts the container when Tailscale fails.** A failed \`tailscale up\` at boot used to leave the container running but unreachable; the script now exits so Docker restarts it, the compose example adds a health check, and the guide explains how to upgrade an existing container and what to check when it keeps restarting. The Tailscale compose examples of the Italian, French and Spanish guides are valid YAML again.
- **Commands inside the Docker container work again.** Since v1.1.0 every \`dev.py\` command run with \`docker compose exec\` stopped at once with *No module named 'backend.test_scripts'*, user management and database commands included, because the image leaves the test suite out. They run again; \`test\`, \`i18n\` and the documentation translation commands, which need files the image does not ship, say what is missing.
- The *Password Recovery* card, opened by *Forgot Password?*, shows reset commands that work: \`docker compose exec librefolio python dev.py user reset <username> <new_password>\` for Docker and \`./dev.py user reset\` for a manual install, instead of a \`./dev.sh\` script the image does not contain.
- The image's health check probes port 6040, where the server listens, instead of \`PORT\`: a container started with \`docker run -e PORT=…\` is no longer reported as unhealthy while the app answers.
- **Users are no longer signed out at random when the server runs several workers.** An empty \`JWT_SECRET=\` line in \`.env\` gave each \`dev.py server\` worker its own key; it now counts as unset, so the workers share one.
- **Global settings reject invalid values.** The **Settings › Admin › Global Settings** page and the settings API accepted invalid values — a negative session duration, an unknown timezone, a scheduler time such as 25:00 — which could lock every user out or stop the scheduler. Each value is now checked against its type and allowed range, and a save containing an invalid value is refused as a whole, with nothing applied.
- **\`dev.py db upgrade\`, \`current\`, \`downgrade\` and \`check\` work on the database file you name.** The first three ignored the path and worked on the configured database, \`downgrade\` included; \`db check\` called a script that does not exist and now verifies the CHECK constraints.
- On Linux, \`./dev.py server\` and \`./dev.py mkdocs gallery\` now report a port that is already in use, and \`--force\` frees it; until now the check always found the port free.

#### 📚 Documentation

- **Code examples in the Italian, French and Spanish documentation keep their indentation.** The translation step flattened them, so a compose file copied from those pages could be invalid; it no longer does, and the pages already affected are fixed.
- **The English documentation follows this release, and its user pages are simpler.** User, administrator and theory pages were checked against the code: wrong claims are fixed (the Generic CSV has no manual column mapping, the IBKR importer reads the trades of an Activity Flex Query, not the Activity Statement, and the transaction form asks for the total amount) and the new features are described. User pages keep what you see and do, with a new *Dashboard › Risk* page; technical detail moves to the developer manual, which gains Risk Engine, Risk UI, Onboarding Guides, Danske Bank Importer and Crédit Agricole Importer pages, and the screenshot gallery gains Risk Analysis, Onboarding and Security sections; the English user pages show their new screenshots, and a long panel or dialog is shot whole instead of cut at the bottom of the screen. The administrator pages give the current Tailscale commands, list nine environment variables that were missing, say that \`PORTFOLIO_BASE_CURRENCY\` has no effect and how to keep users signed in across restarts with a fixed \`JWT_SECRET\`, and document \`user deactivate\`, \`user activate\` and \`db current\`; the FAQ is corrected. DEGIRO is now marked stable, tested on real exports.
- **The Italian, French and Spanish documentation follows this release too.** About a hundred pages have a new translation, 26 of them new pages (the risk metrics, Yield on Cost, correlation, connection security, the Risk dashboard, the tools and the Danske Bank and Scalable Capital import guides), with the financial terms the app uses. Image descriptions are in the page's language, and a link to a section opens that section in every language. A final review aligned the three languages with the app: navigation labels that still showed in English are translated, buttons and menus are quoted with the app's own words, numbers follow each language's format, French pages keep a non-breaking space before : ; ? ! and %, the Spanish pages address the reader as the app does, and the provider and broker icons missing from some translated pages are back. Headings that had lost their first word and two paragraphs missing from all three languages are restored.
- **Formulas show in the documentation without internet.** Since v1.0.0, every page below the documentation's home looked for its local copy of MathJax in the wrong folder and loaded MathJax from jsDelivr instead: online, every one of those pages called a third-party server; offline, as in the full image, it showed no formulas.
- The Generic CSV pages say to use one file per broker, not one file per currency — rows in different currencies can share a file — and the developer page keeps its column reference in a single table.

### 🔄 Changed

- **Numbers and dates follow the interface language everywhere.** Amounts, percentages, quantities, dates, chart axes and tooltips are written the way the interface language writes them, for example \`14.788,01\` and \`12 ott 2026\` in Italian or \`14 788,01\` and \`12 oct. 2026\` in French, where some of them used to follow the browser. With the interface in English and a browser in another language, dates are British (\`12 Oct 2026\`, \`14:05\`); a browser set to US English keeps \`Oct 12, 2026\`. Thousands are now grouped on chart axes, quantities and counts too, and a zero has no sign (\`0.00%\`).
- **Italian, French and Spanish use the same financial terms in the app and in the documentation.** PRU in French and PMC in Spanish for the average purchase cost; *Giroconto*, *Imposte*, *Rettifica* and *Trasferimento Asset* in Italian; NAV in every language, where Spanish said *VAN* (net present value) and French *VNI*; and the maximum drawdown has one name per language across the risk pages. Italian also keeps the name *AI Export* and calls the manual cost basis *costo di carico manuale*; Spanish calls a viewer *lector* and a replay *repetición*, and more labels say *tipo de cambio*, *bróker* and *divisa*; French says *téléverser* for an upload (*télécharger* stays for downloads) and more labels say *impôts*.
- **Broker icons: the default import plugin's icon now comes before the portal's favicon.** Only a generic plugin's icon, such as Generic CSV, still comes after the favicon, and a custom icon always comes first.
- **Existing databases are converted once, at the first start after the upgrade.** So that ids are never reused, the server rebuilds six tables of an existing database: a backup copy is made first and deleted once the conversion is verified — kept, with the database left as it was, if anything fails — leftover report folders of brokers deleted earlier are removed, and the server starts either way. The first start can take a little longer on a large database. \`python -m backend.app.db.post_migration\` (\`--dry-run\` to preview) runs the same step with the server stopped.
- **Pages download less data.** The server compresses its responses (gzip): a first visit downloads about 2.8 MB instead of 7.5 MB, and a typical session about 0.9 MB instead of 5.5 MB, which helps on slow or metered connections.
- \`PORTFOLIO_BASE_CURRENCY\` is gone from \`.env.example\` and from the Docker image: it never had an effect, and a value left in an older \`.env\` is ignored.
- In the import wizard's *Select Files* step, a broker with more than five files lists them five per page, and after an upload only the brokers that received the new files open expanded.
- In the import wizard, an *Assets to create manually* note explains that each missing asset can be linked to an existing one or created by hand, and that later imports recognise it by its identifier when the match is unique; an asset created from an import row without a name starts with its ISIN or ticker as its name. A new tooltip beside an asset's currency says it is the currency its prices are stored in.
- Files show who uploaded them in a sortable column, with an avatar/name multi-select filter. Uploader filters survive switching between list and grid.
- The header hides while scrolling down and returns while scrolling up on desktop and mobile. Focus, open menus and dialogs keep it visible.
- Adding a currency pair closes the dialog at once, and its rates download in the background. The messages that confirm the pair and report its download show it with its flags, as a link to its page, with the rates fetched and changed and the provider on the same line; creating an asset on the Assets page confirms it with a link to the new asset.
- **Asset panels follow what is held now.** The Assets page sorts its assets into *Your assets* (held now in a broker you own), *Other users' assets* (held now only by others) and *Watched* (held by no one now — never bought or already sold); having once traded an asset no longer decides where it goes.
- **The PDF preview is a viewer only.** It cannot save, so it no longer offers what was lost when it closed: inserting, filling in forms, redacting, undo and redo, and the document menu's open, close, print, protect, capture and export. Full screen and copying selected text remain. A password-protected PDF still asks for its password, which stays in the browser and is forgotten when the preview closes; when the viewer is left without a document, after *Cancel* on the password prompt or *Close* on its error card, the preview closes.
- **Dividends are gold in the lot comparison chart**, as in the Growth chart's *Income* view, instead of teal.
- **Date axes read the same way on every line and price chart.** Labels follow the gap between them — the day and month when they are less than a month apart, the month otherwise, with the year when the dates span more than one — and never repeat; the price charts used to print full dates such as \`2026-07-15\`, the Growth and Allocation charts English month names, and the lot charts the same day several times over a short period.

#### 💰 Purchase cost and P&L

- **Purchase cost is what you paid, in the display currency.** Each purchase is converted at its own date's rate, so the purchase cost of an asset priced in another currency no longer moves with today's rate; sales are measured against that cost, and the average price per unit and the yield on cost follow it. In a portfolio held in a single currency, purchase cost and average price are unchanged, except for shares added without a cost basis (below).
- **Shares added without a cost basis are flagged.** A transfer or adjustment that adds shares without a cost basis now counts at zero cost in the totals, its position's average price and P&L show "—", and the yellow banner lists the asset so you can set its cost; the Dashboard used to enter it silently at the current average price. The lots panel flags it too.
- **The unrealized change includes the exchange rate, and its tooltip splits it.** For assets priced in another currency, the Dashboard's *Unrealized change* now includes the effect of the exchange rate, which used to end up in the reconciliation residual; its tooltip shows the assets' own change for each currency and the exchange-rate effect for each pair.
- **Securities that move in or out of a view count as capital, not as profit.** In a view filtered to some brokers, securities sent to or received from a broker outside the filter count as capital at their market value on the day they move, not as a gain or a loss. The same goes for the half of a transfer whose other broker was deleted, securities or cash.

#### 📉 Risk Analysis leaves beta, except the simulation and the asset page

- **Risk Analysis is no longer marked beta.** The beta notice used to sit above every risk panel, saying the whole subsystem was provisional. On the Dashboard, broker pages and the Correlation tab of the Assets page it now appears only in the **Simulation** tool of *What if…?*, where it names the reason: the outcome depends heavily on how much history is requested relative to the horizon, so a short window with a long horizon can produce implausible figures. Below it, a permanent reminder says that the simulation is a model, not a measurement. The asset page's **Risk & Scenarios** tab keeps its beta notice: it has not been rebuilt yet. The risk API, \`/api/v1/risk\`, leaves beta too: from this release it changes only with a major version, except the simulation.
- **The Dashboard and broker pages no longer show tracking error, information ratio and active return, nor a risk-free rate field**: their ratios use a rate of 0. The asset page's **Risk & Scenarios** tab keeps all three and its rate.
- **The simulation offers five modes and starts on *Reshuffled history***, your own returns reordered in blocks; *Calm market*, *Prolonged crisis* and *Shock and recovery* add a stated assumption, and *Normal curve (GBM)*, the only model before, stays as an advanced choice.
- **The Correlation tab no longer offers the hypothetical shock**: a selection has no weights to shock. Its *What if…?* section replays a past period instead.
- **One benchmark picker on every risk page.** The Dashboard, broker pages, the asset page's **Risk & Scenarios** tab and the Correlation tab share one choice: each opens on the benchmark you last chose, remembered in this browser, and it may be an asset you hold. Only what the page itself measures leaves the list, and a current choice the page measures stays shown with a warning. In a compact picker the chosen asset fits on one line.
- **The benchmark picker shows which benchmarks your period can measure.** On every risk page — the Dashboard, a broker's page, the asset page's **Risk & Scenarios** tab and the Correlation tab of the Assets page — the assets with no usable price history over the period are listed apart, read-only, with the reason. A benchmark you chose earlier that cannot be measured over the period stays chosen and shown, but nothing is compared against it — no beta or correlation, no benchmark row or line — until a period in which it can be measured. If the check cannot be made, nothing is locked.
- **Risk figures follow the markets' calendar.** A weekend or holiday row that only repeats the previous close is no longer read as a quote, so it no longer dilutes daily VaR. Weekday holidays of the main exchanges (TARGET, Borsa Italiana, Xetra, Euronext Paris, LSE, Switzerland, NYSE) are recognised.
- **The data-quality banner reaches the Correlation tab.** One banner above the notice lists what is wrong with the data for all four sections, *What if…?* included: prices outdated or missing, and exchange rates outdated, missing or without a source, each kind once for every asset or pair a section ran into. Its **Sync prices** and **Sync rates** run the tab's own **Sync selection**; the other actions open the asset's page or the FX pages.
- **What if…? opens on a tool selector.** On the Dashboard and on a broker's page, the section offers the historical replay, the hypothetical shock and the simulation as tools you add one at a time, always in that order. Nothing is open on your first visit; after that, the tools you left open come back, in this browser. Closing a tool with its × also removes its answer.
- **CVaR no longer understates the tail.** The previous estimator was biased low, so CVaR now reads a little higher at every confidence level — the prudent direction. The change is relative to the figure: at the default 95%, a few tenths of a percent of it (a 2.00% CVaR reads about 2.01%), more at 99% and on short histories. VaR almost always stays the same: it moves up by one observation only when the number of observations falls exactly on the edge of the tail — at 95%, when it is a multiple of 20.
- **Sharpe and Sortino on the asset page's Risk & Scenarios tab are no longer flattered by a risk-free rate.** The daily rate was spread over 365 days but charged against trading-day returns. At a 2% rate this added about 0.04 to the Sharpe of an asset with 16% volatility, and more on calmer assets: about 0.3 at a 5% rate and 5% volatility. The rate now follows the series' own frequency. At a rate of 0, the default, nothing changes, and the Dashboard and broker figures were never affected.

#### 🕰️ Shock scenarios and result tables

- **The hypothetical shock on the Dashboard and broker pages offers scenarios by asset class, sector or region**, where it used to apply one uniform shock to every holding, **and the replay and the shock show a table.** The replay gives each holding a row, the shock each class, sector or region of its scenario that you hold, named in your language: its weight in the portfolio, its return, its contribution and, for a holding, the amount, beside a bar you can widen; a column with nothing to show is left out, so a selection of assets shows just the return and the bar.

#### 🧠 Technical Analysis

- **Indicators count trading sessions**, as their standard definitions do: an SMA 200 spans 200 sessions, not 200 calendar days, and their period fields say so.

### ⚠️ Breaking changes

- **\`GET /brokers/{id}/summary\`: the cost fields can be empty.** Each holding's \`total_cost\` and \`average_cost_per_unit\` now come from its purchases, sales and transfers, in the asset's currency, instead of adding up purchase amounts in mixed currencies, and are \`null\` when part of the cost is unknown: an exchange rate it needs is missing — the new \`missing_fx_pairs\` lists those pairs and their dates — or shares were added by a transfer or an adjustment without a cost basis. A client reading the summary must accept \`null\` in those two fields.
- **\`POST /portfolio/lots/analysis\`: amounts can be empty.** When an exchange rate a lot needs is missing, its cost, opening price, realized P&L, proceeds, fees, taxes and income, the unit price of its timeline segments, the P&L, income, fees and taxes of its value history, the asset's unallocated fees, taxes and income, and the shares of the fee, tax and income pools assigned to lots and operations are \`null\` instead of an unconverted amount. A client reading the lots analysis must accept \`null\` in those fields.
- **Purchase cost and P&L change value for assets in another currency.** Portfolio and broker reports convert each purchase at its own date's rate and include the exchange-rate effect in the unrealized change, so figures stored or compared from 1.1.0 differ for those assets; portfolios in a single currency keep the same figures, except for shares added without a cost basis.
- **The risk API changed in two ways a client can see**, as its beta status in 1.1 allowed: a VaR's \`horizon_days\` now counts calendar days, and the result gives the number of observations it compounds in \`horizon_observations\`; a simulation too large to run answers \`resource_limit\` instead of \`invalid_parameters\`.
- **Two endpoints now require signing in.** \`GET /system/plugin-diagnostics\` and \`POST /portfolio/wac\` answer 401 without a session; \`POST /portfolio/wac\` also answers 403 when a requested broker is not shared with you.
- **\`PATCH /api/v1/settings/global/bulk\` refuses invalid values.** Every value is checked before anything is saved: an unknown key answers 404, a value outside its type or range answers 422 naming every refused key, and nothing in the request is saved. New upper limits: \`session_ttl_hours\` 8760 (one year) and \`max_file_upload_mb\` 1024; a larger value already stored stays in effect until it is changed.
- **Behind a proxy that reports HTTPS for a plain-HTTP address, signing in no longer sticks.** With the new default \`SESSION_COOKIE_SECURE=auto\`, a reverse proxy that sends \`X-Forwarded-Proto: https\` to a browser on plain HTTP makes the session cookie \`Secure\`, so the browser drops it and every sign-in ends back on the login page. Make the proxy send \`$scheme\` instead of a fixed \`https\`, or set \`SESSION_COOKIE_SECURE=never\`.

---

## [1.1.0] - 2026-09-07

The first feature release after 1.0. It introduces the **Risk Analysis** subsystem (beta), rebuilds technical analysis as a backend plugin platform, ships the first public **AI Export V1** catalog, adds 19 new broker importers, and replaces the legacy valuation cascade with a single unified price resolver. Two beta-testing waves (early August with real Crédit Agricole reports, late August on a fresh production install) reshaped the import wizard around asset identity and added an ownership-aware dashboard, broker self-service sharing, a Docker light variant and an in-app changelog on top.

### 🧪 Beta

#### 📉 Risk Analysis — new subsystem

Quantitative risk and allocation analytics, powered by [QuantLib](https://www.quantlib.org/) and [Riskfolio-Lib](https://github.com/dcajasn/Riskfolio-Lib).

> **This subsystem is beta.** Analytic parameters, result shapes and the \`/api/v1/risk\` contract may still change in a future release without a major version bump. Results are intended as decision support, not as authoritative financial figures — always read the reported data-quality status alongside the numbers.

- **9 risk analytics**, registered through a plugin registry with schema-driven parameter forms (the same pattern already used by Asset, FX and BRIM providers):
    - **Historical risk metrics** — historical volatility, drawdown, Sharpe and Sortino from the selected scope's canonical returns.
    - **Historical VaR / CVaR** — historical-simulation loss estimates at a configurable confidence level and horizon.
    - **Drawdown summary** — dated current and maximum peak-relative drawdown episodes with recovery status (\`no_drawdown\` / \`recovered\` / \`open\`).
    - **Correlation** — Pearson correlation matrix computed on target-currency returns over a joint calendar.
    - **Risk contribution** — current-composition volatility contributions broken down by asset.
    - **Stress test** — apply hypothetical shocks or replay a real historical period, from a typed and audited scenario catalog.
    - **Comparison** — performance and risk measured against a real comparison asset or benchmark.
    - **Simulation** — conditional GBM return percentiles from historical drift and covariance estimates (QuantLib).
    - **Portfolio allocation** — builds a hypothetical composition from the selected sample, strategy, estimators and constraints (Riskfolio-Lib).
- **Scope-neutral analytics** — each analytic declares the scopes it supports (\`asset\`, \`asset_set\`, \`portfolio\`) and the return mode it consumes (\`price_only\` or \`twrr\`), so the same engine serves an asset detail page and a whole portfolio.
- **Process isolation** — QuantLib and Riskfolio-Lib run inside dedicated \`spawn\` workers. A heavy, hanging or failing optimisation can never block the async event loop or take down the API. Idle workers are reaped without interrupting jobs that are still running.
- **Honest failure reporting** — a dedicated error taxonomy (\`insufficient_history\`, \`undefined_metric\`, \`invalid_covariance\`, \`optimization_infeasible\`, \`resource_limit\`, \`worker_busy\`, \`execution_timeout\`, …) plus a per-result status (\`ok\` / \`partial\` / \`unavailable\` / \`failed\`). An analysis reports *why* it could not compute instead of silently returning a misleading number.
- **Cached Risk UI** with shared Asset/FX detail controls and content-keyed result caching.
- Monte Carlo random seeds are kept separate from QMC Sobol start indexes, so runs stay reproducible and low-discrepancy sequences are not accidentally correlated.

### ✨ Added

#### 🧠 Technical Analysis — backend Signals platform
- **Indicators are now backend Python plugins**: a single validated implementation is shared by charts, the REST API and AI consumers, replacing the previous browser-side calculations.
- **22 indicator plugins**, all available for **Asset** data and **9** also compatible with **FX** — SMA, EMA, MACD, RSI, Bollinger, ADX, Aroon, ATR/NATR, CCI, Donchian, KAMA, MFI, OBV, PPO, ROC, Stochastic RSI, plus risk-oriented overlays (Drawdown, Rolling Beta, Rolling Return, Rolling Sharpe, Rolling Volatility).
- Fail-fast plugin runtime, registry, \`SignalService\`, and chart annotations with independent components, zones, warnings and styles.
- **Live preview in global chart settings** via \`POST /signals/preview\`: indicators are computed on a caller-supplied synthetic curve with no DB or I/O, so the global "asset"/"forex" settings modal renders a real overlay instead of an "unavailable" banner.
- Grouped indicator search, KaTeX formula labels, responsive cards and per-signal diagnostics.
- Incomplete OHLCV inputs render as honest partial contiguous segments instead of interpolated fiction.

#### 🤖 AI Export — rebuilt catalog
- First public **V1** export contract: **8 autonomous public datasets** and **11 task-oriented analyses**, composed from **67 components** and 40 internal dataset blocks.
- **Task-aware prompt composition** — drawdown, income, concentration, cost and FX contexts are selected per analysis, so financial prompts stay focused without weakening full technical exports.
- Snapshots render as compact, auditable tables with local entity references; weights, HHI, FIFO, numeric and missing-price semantics are stated explicitly in the prompt.
- Adaptive temporal buckets, plugin-owned signal aggregation, sampling manifests, and coverage/broker-scope/partial-history disclosure embedded in the export.
- Focused financial context, capital-loss offset prompts, and 10-minute login-bound panel memory for draft continuity.

#### 📥 Broker imports (BRIM)
- **19 new broker plugins** (30 supported importers in total): Avanza, Bitvavo, BUX, CoinTracking, Crédit Agricole, Crypto.com, Delta, Disnat, Fineco, Intesa Sanpaolo, InvestEngine, Investimental, Parqet, Rabobank, Relai, Saxo, Swissquote, Trade Republic and XTB.
- **Crédit Agricole** reads both the account-movements and the securities-dossier exports, in CSV or XLSX, auto-detecting which one was loaded — including bond maturities, automatic cash counter-entries and succession transfers as cashless in-kind adjustments.
- **Directa** exports are now accepted as XLSX as well as CSV.
- **Duplicate resolver (wizard step 3)** — a reorderable file-priority list plus one collapsible group per duplicate cluster, letting you choose exactly which leg to keep across a multi-file import.
- **N-way compare modal** — compare any number of candidate transactions side by side (previously limited to 2), with provenance-aware titles.
- **Maturity / redemption notices** — descriptions are scanned for maturity cues and the affected assets are flagged with an advisory banner, so delisted securities are not silently mispriced.
- **"Reuse existing asset" prompt** — when an imported instrument matches an asset you already have, choose to reuse it (optionally merging the import's search keys) instead of creating a duplicate.
- **Plugin diagnostics** — \`GET /api/v1/system/plugin-diagnostics\` and a new panel in *Settings → Info* report, per registry, which plugin files failed to load and why. A missing runtime dependency is now diagnosable instead of a silent skip.

#### 📊 Portfolio, valuation & FIFO
- **Unified daily price resolver** — one pure, deterministic calculator (\`MARKET\` → \`TRADE_AVG\` → \`CARRIED\`/LOCF → \`MISSING\`) is now the single source of valuation marks, so NAV, MWRR, TWRR and ROI all read from the same numbers. Staleness is reported with the project-wide backward-fill contract.
- **FIFO Engine v4** — FEE/TAX and asset income are allocated into the lot engine (deterministic pooling, D-1 eligibility, broker scope, LONG/SHORT crossing), producing **gross *and* net** P&L and returns plus a 3-level economic audit (groups → operations → lots).
- **Net annualized return (CAGR)** column across FIFO lots, holdings and period contribution — net of income and costs, with a 30-day minimum window guard so a one-week hold no longer reports an absurd annualised figure.
- **Estimated market line** on the FIFO lot chart, drawn dashed on estimated points, for positions with no recent quote.
- **Oldest open lot** column (hidden by default) on the exposure and contribution tables.
- In-kind \`ADJUSTMENT\` transfers carrying a per-unit cost basis now open real-cost FIFO lots and move the capital baseline symmetrically, so inherited or transferred-in positions are valued and annualised correctly.

#### 🔍 Asset search & providers
- **\`ddgs\` metasearch link-finder** replaces the previous DuckDuckGo HTML scraper, which had begun returning rate-limited empty results.
- **Borsa Italiana mutual funds** priced by internal fund code, with a URL→asset resolver and an opt-in provider \`resolve_url\` capability.
- **\`identifier_other\` is now a JSON list** of soft identifiers, additive across imports (Alembic migration \`002\`, data-only and idempotent).
- Search accepts ISIN and candidate-name \`hints\` to disambiguate the provider fallback, and returns structured \`error_code\` values so an expected-empty result is shown as a warning, not a hard failure.

#### 🏦 Brokers
- **User picker in the sharing panel** — a real select listing all users on open and narrowing as you type, replacing the free-text field that needed ≥2 characters and showed nothing on click.
- **"View in Transactions" deep-link** from a broker's Transactions tab, carrying the broker and the active column filters through to the full Transactions page (and registering on the navigation stack, so Back works).
- **Delete guard** — deleting a broker that still holds transactions now returns the transaction count and opens a guard dialog linking to the filtered view, instead of failing silently.
- All broker pickers list only brokers you can actually access, with sharing-level icons.

#### 🔁 Import flow & asset identity (post-beta)

- **Instrument unification inside the wizard** — a dedicated step proposes merges for instruments that already exist in your library (certain / proposed / lone), before duplicate checking, so re-imports no longer create parallel assets for the same security. Existing duplicates can be merged later from the asset page.
- **Crédit Agricole trades branch** — \`COMPRAVENDITA TITOLI/FONDI/OPZIONI\` rows are now imported as real buy/sell trades instead of falling back to generic cash movements, with a pre-alarm net validated on four real trades.
- **Wizard rework** — a 7-step conditional flow (upload → parse → corrections → unify assets → duplicates → review → done), with cross-file and database duplicate detection after your corrections, and per-row repair panels for ambiguous cash movements, bundled amounts, and instrument-less fees.

#### 🧪 Test infrastructure

- **Parallel Playwright suite** — the whole frontend E2E suite shares one backend and declares what each spec owns; waits are on published product state (\`data-busy\`, \`data-chart-ready\`), never on the clock.
- **One backend per API run**, a reachability check that keeps every registered suite inside \`all\`, and branch-accurate JS/Svelte coverage via a shared Istanbul instrumentation.
- **jsdom component harness** for fast unit tests of Svelte components alongside the E2E suite.

#### 📦 Beta feedback consolidation (second wave)

- **Ownership-aware dashboard** — the dashboard aggregates only brokers you own, scaled by your ownership share (0% is a valid share and behaves like editor/viewer); broker cards scale likewise, and share/role edits invalidate cached numbers immediately.
- **Broker self-service** — editors can demote themselves to viewer, editors and viewers can leave a broker, and the last owner leaving deletes the broker with its reports and transactions (with a destructive-action warning).
- **Assets page usage panels** — your assets / other users' assets / watched (saved but unused), with a transaction-count badge per asset in both the grid and the (stacked, layout-synchronised) tables.
- **AI Export lot detail v2** — each lot now carries the market reference price and market value at its opening date, so analyses can reason about entry conditions (e.g. recovery value), not only about cost.
- **In-app changelog** — clicking the version in the sidebar opens the bundled changelog as foldable per-release panels with foldable sub-sections and a version index.
- **Update prompt for admins** — after login, admins see a one-day-throttled prompt when a newer stable release exists on GitHub, linking the updating guide (which now documents Watchtower).
- **Docker light variant** — \`dev.py docker build --light\` / \`*-light\` tags ship the documentation without its images (they load from the online docs site on demand). The diet also removed the duplicated chown layer, the build-time pip toolchain from the runtime image, and the accidental inclusion of local databases in published images. Light is ~1.5 GB vs ~2.9 GB full.
- Mobile fixes: compact date inputs keep their intended size (the iOS zoom guard no longer inflates them), and table header tooltips open upward instead of covering the rows below.

### 🔄 Changed

- **Signal cards show a spinner while their request is in flight** — no more red "cannot be calculated" flash between asking for an indicator and its answer; genuine problems still surface once the response lands.
- **Tooltips open after a short hover rest** (500ms) instead of instantly — no more tooltip flashes while crossing the page. Click, tap and keyboard still open them immediately.
- **Duplicating a transaction preserves the original date** in every clone path (list clone, in-workspace clone, paired clone) — duplication is how a misclassified historical row gets corrected, and resetting to today destroyed exactly the field being fixed.
- **Single-row delete routes through the bulk workspace** (pre-marked for deletion), consistent with single-row edit and clone; the dedicated delete modal was removed. Deleting one side of a linked pair without its partner surfaces a localized explanation.
- **Legacy valuation engine removed** — the unified resolver is the only valuation path. The \`LIBREFOLIO_RESOLVER_VALUATION\` transition flag, the \`LAST_BUY_PRICE\` / \`LAST_SEED_COST\` fallback tiers and the duplicate per-path price maps are gone.
- **Legacy AI Export runtime removed** — the unreachable profile/assembler stack was deleted so the catalog, prompts and tests cannot drift apart. The final V1 prompt outputs were preserved during the cleanup.
- Technical analysis moved from the frontend to the backend (see Signals platform above); frontend controls, rendering, axes and batching now consume backend results.
- Asset and FX domains were folded into the existing APIs rather than kept as parallel surfaces.
- The 500-item cap on bulk import validation was removed, so large multi-file merges import in one pass.
- Borsa Italiana search now performs a single on-site fetch and emits both language rows from it, roughly halving search latency (~2.6s → ~1.2s).
- Candidate URL resolution during asset search runs concurrently instead of sequentially, and creating an asset no longer blocks the modal on the provider history sync.
- The dashboard data-quality banner is foldable and offers one "go to asset" link per affected asset, instead of a single CTA that only opened the first one.
- Documentation: the English MkDocs set was realigned with the shipped code, adding Price Resolution and Net Annualized Return pages, a duplicate-detection developer page, and user guides for the new brokers.

### 🐛 Fixed

#### 📈 Borsa Italiana — non-XMIL markets (EuroTLX) + OHLC integrity (2026-09-04)

- **EuroTLX instruments now resolve end-to-end** — instruments quoted on EuroTLX (e.g. a US T-Bond such as ISIN \`US912810TU25\`) were found by search but the generated page link landed on a dead generic URL and price/history/metadata all failed. The provider now carries the market \`mic\`/\`platform\` from the site's own search result into \`provider_params\` (never a hardcoded map), so the instrument page, current price, history and metadata all work for every market — present and future. History for FX-denominated bonds now reports the real currency (e.g. USD) instead of a hardcoded EUR.
- **Government bonds get the right classification** — Italian BTPs, US T-Bonds and other sovereign paper now get sector = Financials (100%) and the issuer's country in the geographic area (e.g. *United States of America* → USA).
- **Dead search results are never offered** — instruments the search can't route to a real market page (and non-purchasable indices) are filtered out instead of producing a result that fails on click; when a market page genuinely can't be read yet, the provider raises a clear \`UNSUPPORTED_PAGE\` error inviting you to open a GitHub issue with the ISIN.
- **Sync no longer rejected valid bond prices** — Borsa Italiana reports the official daily fixing as the close even when it falls outside the day's traded low/high range (normal for thinly-traded bonds); the upsert validator rejected those points as "impossible OHLC". A new global guard on the provider base class now widens the candle's low/high bounds to contain the open/close for **every** provider, so no real price is ever dropped — each repair is logged at debug level.
- **Provider config fields are tidier** — the per-asset provider parameters now show a short inline label with the longer explanation moved into an ⓘ tooltip, and the user manual documents how to set \`mic\`/\`platform\`/\`codice_fondo\` by hand (in all four languages).

#### 🧹 Clean audit re-check — P2/P3 + docs wave (2026-09-03/04)

- **New admin cache panel** — Global Settings now shows every named cache (size, TTL) to all signed-in users, with admin-only "Clear" per cache and "Clear all", each behind a confirmation that warns the next fetch will be as slow as a restart.
- **Trading212 broker icon never loaded** — the plugin pointed at a Cloudflare-blocked \`favicon.ico\` (403); it now uses the public PNG.
- **Settings docs area realigned** — new Profile page (it was folded into Preferences), rewritten Preferences, About page gains the changelog-modal and plugin-diagnostics guides, admin docs gain the update-notification flow and the cache panel, installation page no longer claims "Alpha".
- **Signals docs realigned** — asset/FX signal pages now link the 22/9 backend indicators documented once in Financial Theory instead of listing a stale subset, and document the spinner, per-signal diagnostics and the drawdown full-history toggle.
- **Documentation sweep** — import wizard guide rewritten for the real 7-step flow, sharing guide rewritten (multi-owner, self-leave, last-owner cascade), AI Export catalog names, SNB monthly averages, WAL-safe Docker backup, dead links/icons/backlinks fixed across the manual.
- **check-links tooling** — test fixtures no longer scanned as real links and template-literal paths are handled: the report is now all-green with zero false positives.

#### 🧹 Clean audit re-check — P1 hygiene (2026-09-03)

- **Bulk FX conversion-route operations issued one query per route** — route replacement now preloads the touched pairs in one SELECT, batches deletes, and re-reads remaining routes with a single grouped query; the WAC analytics endpoint preloads its assets the same way.
- **Error logs lost the traceback in 55 places** — \`logger.error\` inside \`except\` blocks is now \`logger.exception\`, so operational failures carry their stack trace in the server log.
- Internal hygiene with no behavior change: unreachable backend helpers and frontend orphans removed, 25 unused translations dropped from all four languages, dead barrel re-exports pruned, the impossible currency-graph invalidation machinery removed (the graph is built from startup-static provider capabilities), and the lint gate hardened (complexity \`C901\` at 10 with justified exceptions for flat data packers, \`TRY400\`, \`S110\`).

#### 🧹 Clean audit re-check — P0 fixes (2026-09-02)

- **Configured base currency was ignored everywhere** — valuation paths read a \`base_currency\` global key that was never registered, silently falling back to EUR, and the engine's fallback branch called the settings helper with inverted arguments (a guaranteed \`TypeError\` had it ever run). The effective base currency is now the per-user setting, seeded from the admin-level default at first creation, EUR as last resort.
- **Image previews blocked the API event loop** — Pillow resize in the file-serving endpoint now runs in a worker thread (\`asyncio.to_thread\`), so a large image no longer stalls every concurrent request.
- **Bulk asset PATCH issued N+1 queries** — assets are now preloaded in one SELECT and the currency-change guard uses per-asset \`GROUP BY\` aggregates: a 50-asset bulk update drops from ~50+ queries to 4.
- **Silent \`except: pass\` swallows** — a fixed one in the cache layer (\`clear()\` could not log a failed close) and a new punctual \`S110\` ruff gate so the class cannot return.

#### 🧪 Second beta wave — consolidation (2026-09-02)

- **Decimal separator erased while typing** — in the transaction form's amount field, typing \`12,\` was rewritten to \`12\` mid-keystroke (the field's own emission came back reformatted); the comparison is now numeric, so \`12,\` and trailing zeros survive until blur. The quantity field no longer starts pre-filled with \`0\`, which forced cursor gymnastics to type decimals.
- **Import wizard summary counted raw parses, not the import** — the asset/transaction totals in the analysis summary are now derived from the consolidated state (identity-grouped assets, current selection), so duplicate resolution and before-opening rows update the numbers.
- **Import wizard: transaction types in English** in the analysis summary — now translated.
- **Import wizard: rows stayed deselected** when a broker's opening date was fixed before assigning their asset — the importable-row re-selection now also runs on asset assignment.
- **Drawdown signal was window-relative** — the running peak started at the visible range. The signal now computes against the full available history by default (new \`full_history\` parameter, shown as a toggle in the signal settings), and AI Export drawdown sections always use the full history regardless of the export period.
- **Charts could freeze the whole API on assets with long FX-uncovered history** — the currency-conversion pass deduplicated its errors inside the per-point loop (quadratic), so a full-history load with thousands of distinct missing-rate days spun the worker at 100% CPU for minutes and every concurrent request timed out (the "technical signals could not be updated" banner). Errors are now deduplicated once per job and capped with a summary line.
- **Docker build shipped without the emoji font on download failure** — a failed Google Fonts fetch was logged and ignored, so the image went out with a broken font link (flags rendered as letters on Windows). The resource cache now fails the build when a resource is missing and not cached; partially downloaded fonts count as failures too.
- **Provider test errors always in English** — the "Test Configuration" probe results now carry a structured error code plus parameters, and the frontend renders a localized message for the common cases (no data, stale fund NAV, not found, fetch/timeout/parse errors…), falling back to the raw message otherwise.
- Documentation: the Net Worth KPI page now states explicitly that the figure includes cash and is not comparable to a bank statement's securities-only value (in all four languages), and the card carries a composition tooltip.

#### Earlier in this cycle

- **Inflated ROI on portfolios seeded in kind** — in-kind adjustments contributed to the capital baseline but not to the cash-only flow used as the ROI denominator, so transferred-in capital appeared as pure gain. ROI, TWRR, MWRR and the headline figures now all derive from the same flows.
- **Fully-closed positions showed "—" for annualized return** — realized net return is now annualised over the position's real flight time, dust-aware for partial redemptions.
- **False "valued at cost" warnings** — the data-quality flag was computed over the whole history, so an asset kept the flag forever once it had ever been price-less. It is now evaluated as of the valuation date.
- **Runaway asset search loop** — a zero-result query re-satisfied the auto-search condition and re-fired indefinitely, flooding the backend. Fixed with a per-query guard plus request cancellation.
- **Cost basis flat after a bond maturity** — an unidentifiable Crédit Agricole redemption was booked as a plain cash deposit, inflating paid-in capital. It is now booked as a sale at par.
- **XLSX broker plugins missing in Docker** — \`openpyxl\` was declared as a dev dependency, so the published image shipped without it and the Crédit Agricole, Intesa and Fineco plugins were silently skipped.
- **Import wizard flagged duplicates against rows marked for deletion** — pending deletions are now excluded from duplicate matching.
- **Broker detail page-size selector did nothing** — the grouped transactions table never received the page-size callback.
- **KPI card percentages moved with the selected period** — net worth now shows total P&L over invested capital, and the period card shows the last-day delta.
- **Empty error tooltips in the sync modals** — an empty error array is no longer treated as a present-but-blank message.
- Transactions "without asset" filter, dynamic default column visibility in \`DataTable\`, right-aligned Asset/FX table toolbars, cross-account cache leakage on auth changes, and a number of translation inconsistencies across EN/IT/FR/ES.

### ⚠️ Breaking changes

These affect newly introduced analytics or local UI persistence only — the stable REST API and the database schema are unchanged.

- **Signals**: \`gain_loss_change_1d_percent\` is now computed on the previous position *market value* rather than the previous unrealized P&L.
- **DataTable**: the column-visibility persistence key changed (\`columnVisibility\` → \`columnVisibilityOverrides\`). Saved show/hide preferences are not migrated and each table resets to its default once; column order and widths are preserved.

---

## [1.0.1] - 2026-07-21

First patch release after 1.0.0 — a day-one polish round from real-world use: FX selection UX, a candlestick refresh bug, a fairer current price for thinly-traded ETFs, and two CI/test-runner fixes for fresh checkouts.

### 🐛 Fixed

- **FX & positions UX** — the currency selectors only offer pairs with a configured route (with a back-to-default and a create-pair shortcut); missing-FX data-quality issues now distinguish "no route configured" (add the pair) from "provider synced but gaps" (sync it, with the date range and gap count) from "manual-only"; the displayed currency stays frozen until the backend report resolves, so labels never mismatch stale numbers; the banner's sync CTA shows progress and reports "no new data" when a sync adds nothing.
- **Candlestick charts ignored range changes** — the series was bound to a manually-cached derivation that short-circuited before reading the data, so Svelte stopped tracking it; switching the time range now redraws the candles.
- **Thinly-traded ETFs showed a stale current price** — on JustETF/Gettex these trade mostly at the opening auction, so \`last\` sat at the open all day; the current price now prefers the live \`mid\` (bid+ask)/2, with a fallback to the performance chart's latest quote for all currencies.
- **Fresh-checkout CI/test failures** — the test runner's frontend build and the CI pipeline consumed gitignored build artifacts (the generated API client) before ensuring they exist; both now generate them first.

---

## [1.0.0] - 2026-07-20

LibreFolio is a self-hosted, open-source portfolio tracker: your brokers' reports in,
a clear and honest picture of your wealth out. No cloud service in between — the whole
stack (FastAPI backend, SvelteKit frontend, SQLite database) runs in a single Docker
container on your own hardware. This first release packages the core engine, the import
wizard, and the dashboards that grew up over the project's first months.

### ✨ Added

#### 📊 Core & Dashboard Engine
- **3-Pool Cash Model Engine**: Accurate event-driven balance tracking (Known/Resolved/Working cash pools) with precise separation of transactions.
- **Advanced ROI Solvers**: High-performance implementations for Time-Weighted Rate of Return (TWRR) and Money-Weighted Rate of Return (MWRR/XIRR) with Newton-Raphson boundary caps.
- **Cost Basis Calculations**: Real-time Weighted Average Cost (WAC) calculations and First-In, First-Out (FIFO) cost basis tracking computed at runtime.
- **ECharts Dashboard**: Interactive widgets including growth chart, asset allocation pie, geography distribution map, sector weightings, and portfolio exposure treemap.
- **Responsive Layout**: Collapsible sidebar, touch-friendly UI design, and complete theme toggle (Light / Dark modes).

#### 📥 Broker Report Import Module (BRIM)
- **Import Wizard v5**: Stepper-based import flow for broker statements (Upload, Configure Parser, Analyse, Reconcile Assets & Duplicates, Bulk Review, Commit).
- **11 Supported Brokers**: Native parsers for Interactive Brokers (IBKR), Degiro, eToro, Directa SIM, Charles Schwab, Revolut, Coinbase, Freetrade, Finpension, Trading212, and a Generic CSV mapping tool.
- **On-the-fly Creation**: Prompt to create missing brokers or assets directly during the import flow without aborting.
- **Duplicate Detection**: 4-level duplicate confidence scoring (Likely/Possible with matching rules) to prevent double entry.

#### 💱 Forex & Currency Routing
- **Triangulation Graph**: Arbitrary multi-currency exchange rate conversions via direct or multi-hop path routing.
- **Official Providers**: Auto-sync from European Central Bank (ECB), Federal Reserve (FED), Bank of England (BOE), and Swiss National Bank (SNB).
- **MANUAL Override Sentinel**: Ability to manually input specific exchange rates or edit sync buffers via data grid editor.

#### 📈 Asset Providers & Scheduler
- **Price Synchronization**: Multi-source price updates from Yahoo Finance (async offload), justETF, Borsa Italiana, and custom CSS scrapers.
- **Scheduled Investments**: Automated creation of periodic purchasing/accumulation plans.
- **Scheduler Daemon**: Leader-election backend daemon (psutil/lock-file based) that synchronizes historical and current market data on a cron schedule.

#### 🧠 Technical Analysis (Signals)
- **Indicator Overlays**: Automated charts showing EMA, MACD, RSI, and Bollinger Bands.
- **FX Pair & Benchmark Comparison**: Overlap benchmark lines on any price graph to compare performance.

#### 🔒 Security, Admin & Localisation
- **Role-Based Sharing**: Multi-user permissions on broker accounts (Owner, Editor, Viewer).
- **Static Assets Uploader**: Secure management and crop tool (Cropper.js) for upload of custom broker/user icons and files.
- **PWA Support**: Installable Progressive Web App (PWA) with offline capabilities.
- **Multi-language Support**: Complete localization in English, Italian, French, and Spanish.
`,P=_,C=Object.assign({"../../../../../CHANGELOG.es.md":()=>w(()=>import("./oOhhZo7B.js"),[],import.meta.url).then(e=>e.default),"../../../../../CHANGELOG.fr.md":()=>w(()=>import("./DvJBvUfN.js"),[],import.meta.url).then(e=>e.default),"../../../../../CHANGELOG.it.md":()=>w(()=>import("./Di_2N_ym.js"),[],import.meta.url).then(e=>e.default)}),F=/^## \[([^\]]+)\](?:\s*-\s*(.+?))?\s*$/,L=/^###\s+(.+?)\s*$/,O=/^#{4,6}\s+(.+?)\s*$/;function B(e){const o=[];let n=null,t=null;for(const a of e.split(`
`)){const s=O.exec(a),r=L.exec(a);s?(n||(n={title:null,body:"",subsections:[]},o.push(n)),t={title:s[1],body:""},n.subsections.push(t)):r?(n={title:r[1],body:"",subsections:[]},o.push(n),t=null):t?t.body+=a+`
`:n?n.body+=a+`
`:a.trim().length>0&&(n={title:null,body:"",subsections:[]},o.push(n),n.body+=a+`
`)}return o.map(a=>({...a,subsections:a.subsections.filter(s=>s.body.trim().length>0)})).filter(a=>a.body.trim().length>0||a.subsections.length>0)}function I(e){const o=[];let n=null;for(const t of e.split(`
`)){const a=F.exec(t);a?(n={version:a[1],date:a[2]??"",body:""},o.push(n)):n&&(n.body+=t+`
`)}return o.filter(t=>t.body.trim().length>0||t.version.toLowerCase()==="unreleased").map(t=>({...t,sections:B(t.body)}))}const D=I(P),le="https://github.com/Librefolio/LibreFolio/blob/main/CHANGELOG.md",c="en";function T(e){return(e??"").trim().toLowerCase().split(/[-_]/)[0]||c}function m(e){return{...e,lang:c}}function N(e,o,n){if(n===c)return e.map(m);const t=new Map;for(const a of o)a.sections.length>0&&!t.has(a.version)&&t.set(a.version,a);return e.map(a=>{const s=t.get(a.version);return s?{version:a.version,date:a.date,body:s.body,sections:s.sections,lang:n}:m(a)})}const g=" ",p=" ",d="[ \\t\\r\\n]+",q=`(?=[\\s)\\]}»”"'.,;:?!…&]|$)`,U="(?=[\\s)\\]}»”\"'.,;:?!…&*_~`\\[<]|$)";function x(e){return[[new RegExp(`${d}(?=:${e})`,"gu"),g],[new RegExp(`${d}(?=[;?!]${e})`,"gu"),p],[new RegExp(`${d}(?=%)`,"gu"),p],[new RegExp(`(?<=\\p{Nd})${d}(?=[€$£¥])`,"gu"),p],[new RegExp(`(?<=«)${d}`,"gu"),g],[new RegExp(`${d}(?=»)`,"gu"),g]]}const W=x(q),M=x(U),z=new RegExp("(?<![\\p{L}\\p{N}_.,#&])\\p{Nd}{1,3}(?: \\p{Nd}{3})+(?![\\p{L}\\p{N}_]|[.,]\\p{Nd}{3})","gu");function S(e,o){for(const[n,t]of o)e=e.replace(n,t);return e.replace(z,n=>n.replaceAll(" ",p))}function ce(e){return S(e,W)}const G=/^\s*(`{3,}|~{3,})/,X=/^\s*(`{3,}|~{3,})\s*$/,j=/^\s*(?:[-*+]\s|\d+[.)]\s|#{1,6}\s|>)/,V=/ {0,3}\[[^\]\n]+\]:[ \t]*\S[^\n]*/y,H=/<!--[\s\S]*?-->/y,K=/<[A-Za-z][A-Za-z0-9+.-]{1,31}:[^\s<>]*>|<[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*>/y,Y=/<(\/?)([A-Za-z][A-Za-z0-9-]*)(?:\s[^<>]*)?>/y,J=/(?:https?:\/\/|www\.)[^\s<]*/y,Z=new Set(["code","pre","kbd","samp","var","svg","math","script","style","textarea"]);function l(e,o,n){return e.lastIndex=n,e.exec(o)}function y(e,o){let n=e.indexOf(`
`,o);for(;n!==-1;){const t=e.indexOf(`
`,n+1),a=e.slice(n+1,t===-1?e.length:t);if(!a.trim()||j.test(a))return n;n=t}return e.length}function $(e,o){let n=o;for(;e[n]==="`";)n++;const t=n-o,a=y(e,o);for(let s=n;s<a;){const r=e.indexOf("`",s);if(r===-1||r>=a)return-1;let i=r;for(;e[i]==="`";)i++;if(i-r===t)return i;s=i}return-1}function Q(e,o){const n=y(e,o);let t=0;for(let a=o;a<n;a++)if(e[a]==="\\")a++;else if(e[a]==="[")t++;else if(e[a]==="]"&&--t===0)return a+1;return-1}function f(e,o){const n=y(e,o);let t=0;for(let a=o;a<n;a++){const s=e[a];if(s==="\\")a++;else if(s==="<"&&a===o+1){const r=e.indexOf(">",a);r!==-1&&r<n&&(a=r)}else if((s==='"'||s==="'")&&/\s/.test(e[a-1])){const r=e.indexOf(s,a+1);r!==-1&&r<n&&(a=r)}else if(s==="(")t++;else if(s===")"&&--t===0)return a+1}return-1}function ee(e,o){const n=l(H,e,o)??l(K,e,o);if(n)return o+n[0].length;const t=l(Y,e,o);if(!t)return-1;let a=o+t[0].length;const s=t[2].toLowerCase();if(!t[1]&&!t[0].endsWith("/>")&&Z.has(s)){const r=new RegExp(`</${s}\\s*>`,"i").exec(e.slice(a));r&&(a+=r.index+r[0].length)}return a}function te(e){let o="",n="",t=0;const a=s=>{o+=S(n,M)+e.slice(t,s),n="",t=s};for(;t<e.length;){const s=e[t],r=t===0||e[t-1]===`
`?l(V,e,t):null;let i=-1;if(r)i=t+r[0].length;else if(s==="`")i=$(e,t);else if(s==="!"&&e[t+1]==="["){const h=Q(e,t+1);i=h!==-1&&e[h]==="("?f(e,h):-1,i===-1&&(i=t+1)}else if(s==="<")i=ee(e,t);else if((s==="h"||s==="w")&&(t===0||/[\s(*_~]/.test(e[t-1]))){const h=l(J,e,t);h&&(i=t+h[0].length)}if(i!==-1)a(i);else if(s==="]"&&e[t+1]==="("&&f(e,t+1)!==-1)n+=s,t++,a(f(e,t));else if(s==="\\"&&t+1<e.length)n+=e.slice(t,t+2),t+=2;else if(s==="`")for(;e[t]==="`";)n+=e[t++];else n+=s,t++}return a(e.length),o}function ae(e){const o=[];let n=[],t=null;const a=()=>{n.length>0&&o.push(te(n.join(`
`))),n=[]};for(const s of e.split(`
`)){if(t){o.push(s);const i=X.exec(s);i&&i[1][0]===t.char&&i[1].length>=t.length&&(t=null);continue}const r=G.exec(s);if(r&&!(r[1][0]==="`"&&s.slice(r[0].length).includes("`"))){a(),o.push(s),t={char:r[1][0],length:r[1].length};continue}n.push(s)}return a(),o.join(`
`)}const ne=new Map([["fr",ae]]),se=/(?:^|\/)CHANGELOG\.([a-z]{2})\.md$/;function oe(e){const o=new Map;for(const[n,t]of Object.entries(e)){const a=se.exec(n)?.[1];a&&a!==c&&o.set(a,t)}return o}function re(e,o){const n=e.map(m),t=new R,a=new Map;function s(i){const h=T(i);return h===c||!o.has(h)?n:t.get(h)}function r(i){const h=T(i),b=s(h);if(b)return Promise.resolve(b);let u=a.get(h);if(!u){const E=o.get(h);u=Promise.resolve().then(E).then(v=>{const k=ne.get(h),A=N(e,I(k?k(v):v),h);return t.set(h,A),A}).catch(()=>n).finally(()=>a.delete(h)),a.set(h,u)}return u}return{peek:s,load:r}}const ie=oe(C),ue=re(D,ie);export{le as CHANGELOG_REMOTE_URL,T as baseLanguage,D as changelogChapters,ie as changelogTranslationLoaders,re as createLocalizedChangelog,ue as localizedChangelog,N as mergeChapters,I as parseChangelog,B as splitSections,oe as translationLoaders,ce as typesetFrench,ae as typesetFrenchMarkdown};
