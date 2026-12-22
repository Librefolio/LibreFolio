# 📝 Broker Forms

Form and input components for broker creation and editing.

---

## 📝 BrokerForm {: #brokerform }

The create/edit form for a broker (`BrokerForm.svelte`), used inside
[BrokerModal](modals.md#brokermodal). It calls `onsubmit` with the trimmed values, and `oncancel`;
the modal makes the API calls.

<div class="screenshot-container" style="max-width: 500px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="edit-modal" alt="Broker Edit Form" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📋 Fields

| Field | Component | Required | Description |
|-------|-----------|----------|-------------|
| **Name** | Text input (max 100) | ✅ | Broker display name; unique among all brokers of the instance |
| **Description** | Textarea (max 500) | ❌ | Optional description |
| **Default Import Plugin** | [ImportPluginSelect](../../core-ui/select/domain-selects.md#importpluginselect) | ❌ | BRIM parser proposed for this broker's files |
| **Portal URL** | URL input | ❌ | Broker website; the icon of its site is an icon fallback |
| **Icon** | [ImagePickerWrapper](../../core-ui/file-upload.md) (`preset="broker-icon"`) | ❌ | Custom broker icon, previewed with [BrokerIcon](#brokericon) |
| **Opened at** | [SingleDatePicker](../../core-ui/datePickers.md#singledatepicker) | ❌ | Account opening date, never in the future (`allowFuture={false}`); today for a new broker |
| **Active** | Toggle | ❌ | `is_active`, on by default |
| **Allow Overdraft** | Checkbox | ❌ | Allow a negative cash balance |
| **Allow Shorting** | Checkbox | ❌ | Allow a negative asset quantity |
| **Initial Balances** | Amount + [CurrencySearchSelect](../../core-ui/select/domain-selects.md#currencysearchselect) rows | ❌ | Create mode only: opening cash per currency; the first row uses the user's base currency |
| **Operating profile** | `BrokerOperatingProfileBox` panel | ❌ | Edit mode only: the broker's operating profile, read by `BrokerModal` with `GET /brokers/{id}` and passed as `operatingProfile` with its `operatingProfileState` (`idle`, `loading`, `ready`, `failed`) |

In edit mode a cleared optional text field is sent as `''`, which clears it on the server; in
create mode it is left out.

The operating profile travels as `operating_profile` only when the panel is ready and its draft
differs from the profile read (`profileField()`): an untouched or failed panel never overwrites the
stored profile.

### ✅ Validation

Client side, the submit button stays disabled while a save is running or while:

- **Name** is empty after trimming, or longer than 100 characters (`isValid`);
- **Initial balances** repeat a currency (`hasDuplicateCurrencies`, with a warning under the rows);
- the **operating profile** has a field the backend would refuse (`profileBlocked`, from
  `profileProblems()`; edit mode, panel ready), and the panel says why.

Balance rows whose amount is zero or negative are dropped on submit. The form has no base-currency
field: currencies appear only in the initial balance rows.

On the server, `BrokerService.create_bulk()` turns each remaining balance row into a `DEPOSIT`
dated **today** (`today_date()`, not `opened_at`), written through
`execute_batch(creates_raw=…)`. A deposit refused by validation adds its issue to the broker's
create errors.

- The raw row carries the amount in its short form, `str(v)`, never expanded with
  `format(v, "f")`: the batch refuses a value past its column's limits, while the fixed point of a
  huge exponent would be billions of digits built on the event loop.
- An amount whose exponent is outside ±100 never gets that far: the `Currency` of
  `initial_balances` refuses it, and `POST /brokers` answers 422 on `initial_balances.<n>.amount`
  and creates nothing (see
  [Decimal Columns](../../../../architecture/database/column_types.md#decimal-columns)).

#### Duplicate names {: #duplicate-broker-names }

Broker names are unique across the instance (`Broker.name` is a unique column), so the server
rejects a create whose name is taken. `BrokerModal` turns the backend's English message into a
localized one (`localizeDuplicateName`), chosen by who owns the existing broker, and appends the
recovery guidance:

| Backend message | Key (`frontend/src/lib/features/brokers/i18n/en.json`) | English text |
|---|---|---|
| `You already have a broker named '<name>'` | `brokers.duplicateNameOwn` | You already have a broker named "{name}". |
| `Broker '<name>' already exists (owned by '<owner>')` | `brokers.duplicateNameOwned` | Broker "{name}" already exists (owned by "{owner}"). |
| `Broker with name '<name>' already exists`, or the 409 `A broker with that name already exists` | `brokers.duplicateNameExists` | A broker named "{name}" already exists. |
| appended to each of the above | `brokers.duplicateNameRecovery` | To resolve this, rename the existing broker or choose a different name for the broker you are adding. |

The message fills the dialog's error banner. The 409 comes from a creation that lost a race on
the unique name.

- **Create mode**: every message that `localizeDuplicateName` recognises (the three duplicate-name
  messages, read through `extractErrorMessage`) also raises an error toast.
- **Edit mode**: a duplicate name comes back as `success: false` in `results[0].error`; it is
  localized the same way, with no toast.
- Any other error is shown as received.
- The error is reset whenever a new dialog opens, so it never carries over into the next create or
  edit.

### 🔔 Feedback {: #broker-feedback }

- **Create** — a success toast, *Broker "{name}" created.* (`brokers.created`), from `BrokerModal`
  once the new broker is merged into `brokerStore`.
- **Delete** — a success toast, *Broker "{name}" deleted.* or *Broker "{name}" and {count}
  transactions deleted.* (`brokers.deleted`, `brokers.deletedWithTransactions`), from the broker
  list page once `DELETE /brokers` succeeds — see [DeleteBrokerDialog](modals.md#deletebrokerdialog).
- **Edit** — the dialog closes without a toast.

---

## 🖼️ BrokerIcon {: #brokericon }

A smart icon component with a **5-candidate fallback chain**. It is a shared display component, not
a broker-feature one: `frontend/src/lib/components/ui/display/BrokerIcon.svelte`, next to
`BrokerBadge`.

The chain lives in `lib/utils/broker/brokerIconChain.svelte.ts`: it lists the candidate URLs in
order and moves to the next one when an image fails to load. An icon kept on another site is an address of the instance
(`/api/v1/icons/…`, see [Icons Served by the Instance](../../../../architecture/security/icons.md)): the page never builds
one from the portal's address. The one exception is the preview of a portal typed and not saved yet
(`typedPortalIconUrl`), which asks that site's `/favicon.ico`.

```mermaid
graph LR
    A["1. icon_url<br/><small>Custom uploaded</small>"] -->|not set or fails| B["2. Plugin icon<br/><small>plugin made for a broker</small>"]
    B -->|not set or fails| C["3. portal_icon_url<br/><small>icon of the portal's site</small>"]
    C -->|not set or fails| D["4. Plugin icon<br/><small>generic fallback plugin (generic CSV)</small>"]
    D -->|not set or fails| E["5. Briefcase<br/><small>Lucide icon</small>"]

    style A fill:#e8f5e9,color:#1b1b1b,stroke:#2e7d32
    style B fill:#fff3e0,color:#1b1b1b,stroke:#e65100
    style C fill:#e3f2fd,color:#1b1b1b,stroke:#1565c0
    style D fill:#fff3e0,color:#1b1b1b,stroke:#e65100
    style E fill:#f3e5f5,color:#1b1b1b,stroke:#7b1fa2
```

When a `brokerId` is given but none of the three fields is, the icon asks `brokerStore` for them
(`ensureBrokerIconFieldsLoaded`, `lib/stores/reference/brokerStore.ts`). It waits for the broker
list, never `GET /brokers/{id}`, once per broker until the cache is refreshed or the broker
invalidated: see [Reference State](../../../state/reference-state.md#broker-icon-hydration).

### 📏 Sizes

| Size | Dimensions | Used in |
|------|-----------|---------|
| `sm` | 24×24 px | Select options (`BrokerSearchSelect`, `ImportPluginSelect`), inline badges, the transaction form |
| `md` | 40×40 px | `BrokerCard`, `BrokerDiscoveryCard`, `ImportBrokerMismatchModal` |
| `lg` | 64×64 px | Broker detail page header, `BrokerForm` icon preview |
| a number | that many px | Custom size; the briefcase takes 60% of it (at least 12 px) |

### 📋 Key Props

| Prop | Type | Description |
|------|------|-------------|
| `brokerId` | `number \| null` | Lets the icon fetch missing icon fields from `brokerStore` |
| `iconUrl` | `string \| null` | Custom icon URL (step 1) |
| `portalIconUrl` | `string \| null` | The icon of the portal's site, the broker's `portal_icon_url` (step 3) |
| `pluginCode` | `string \| null` | BRIM plugin code for icon (step 2, or step 4 for a generic fallback plugin) |
| `size` | `'sm' \| 'md' \| 'lg' \| number` | Icon size (default `md`) |
| `altText` | `string` | Accessible alt text |

**Used by**: [BrokerCard and BrokerDiscoveryCard](cards.md), `BrokerBadge`,
[BrokerSearchSelect](../../core-ui/select/domain-selects.md#brokersearchselect), the broker detail page, the import wizard, the
transaction form, the PAC planner.
