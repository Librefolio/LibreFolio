# 🗑️ Delete Account

The **Delete Account** button of the [Profile](index.md) tab removes your account and its settings, for good.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="delete-account-modal"
         alt="The Delete Account dialog over the Profile tab: the list of brokers deleted with all their transactions and files, each with its number of transactions, the list of shared brokers that stay with your role on each, the field to type your username, and the Cancel and Delete Permanently buttons">
</div>

1. Click **Delete Account**. The dialog shows what your deletion takes with it.
2. Type your **username**.
3. Click **Delete Permanently**: it acts at once, and you are signed out to the sign-in page.

!!! warning "Irreversible"

    Deleting your account cannot be undone. If you are the **only active administrator** of the instance, the
    deletion is refused: first make another account an administrator, from the [Users](../../../admin/users/index.md)
    tab.

---

## 🏦 What Happens to Your Brokers {: #brokers }

Your brokers follow the same rule as [leaving a shared broker](../../brokers/sharing.md). The dialog lists them before
you confirm:

- **Deleted, with all their transactions and files**: the brokers you are the **only Owner** of, each with its number
  of transactions. Their imported reports go too, and they disappear for the users you shared them with. Without
  any, the dialog says *No broker is deleted.*
- **Shared brokers that stay (only the access goes)**: every other broker you can open, with your role on it.
- **A warning** when transactions on other brokers are halves of transfers with the brokers that go: they stay,
  without their other half.

??? info "A transfer that loses its other half"

    A received transfer becomes an adjustment at its cost. A transfer sent to a deleted broker becomes an adjustment
    that takes the assets out of the broker that sent them, without a value: their cost counts as a realized loss
    there (see [Edit or delete a broker](../../brokers/index.md)).

If the dialog cannot load that list, it does not let you delete: close it and try again. If the deletion fails for a
technical reason, nothing is deleted.

---

## 🔗 Related

- 🤝 **[Broker Sharing](../../brokers/sharing.md)** — Owners, roles, and leaving a shared broker
