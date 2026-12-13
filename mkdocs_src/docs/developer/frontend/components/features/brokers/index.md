# 🏦 Broker Components

Components in `lib/features/brokers/` that power the broker management UI. `BrokerIcon` is the one exception: it is a
shared UI component in `lib/components/ui/display/`, which the cards and the form import.

## 📖 Overview

```mermaid
graph LR
    Cards["🃏 <b>Cards</b><br/><small>BrokerCard<br/>BrokerDiscoveryCard</small>"]
    Forms["📝 <b>Forms</b><br/><small>BrokerForm</small>"]
    Icon["🖼️ <b>BrokerIcon</b><br/><small>ui/display (shared)</small>"]
    Modals["🪟 <b>Modals</b><br/><small>BrokerModal · SharingModal · SharingPanel<br/>ImportFiles · Delete</small>"]
    Lots["🔬 <b>Lots</b><br/><small>lots/ · LotsAnalysisPanel</small>"]

    Modals -->|wraps| Forms
    Cards -->|uses| Icon
    Forms -->|uses| Icon

    style Cards fill:#e3f2fd,color:#1b1b1b,stroke:#1565c0
    style Forms fill:#e8f5e9,color:#1b1b1b,stroke:#2e7d32
    style Icon fill:#fffde7,color:#1b1b1b,stroke:#f9a825
    style Modals fill:#fff3e0,color:#1b1b1b,stroke:#e65100
    style Lots fill:#f3e5f5,color:#1b1b1b,stroke:#7b1fa2
```

Each sub-section has its own detailed composition diagram. See the pages below.

## 📑 Sub-sections

| Section | Components | Description |
|---------|-----------|-------------|
| **[Cards](cards.md)** | BrokerCard, BrokerDiscoveryCard | The cards of the `/brokers` list page |
| **[Forms](forms.md)** | BrokerForm, BrokerIcon | Create/edit form, and the shared smart icon (`ui/display/BrokerIcon.svelte`) with fallback |
| **[Modals](modals.md)** | BrokerModal, BrokerSharingModal, BrokerSharingPanel, BrokerImportFilesModal, DeleteBrokerDialog | The broker dialogs, and the sharing panel that the Info tab embeds |
| **[Lots Analysis](../lots-analysis/index.md)** | `lots/` (LotsAnalysisPanel, UnifiedLotsTable, …) | The FIFO lots panel of the Positions views |

The dialogs are built on [ModalBase](../../core-ui/modals.md) from the Core UI components.
BrokerSharingPanel is a plain panel — wrapped by BrokerSharingModal, or embedded in the broker's
Info tab — whose add-user and edit-user dialogs are ModalBase too.
