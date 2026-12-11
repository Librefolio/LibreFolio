# 🗑️ Delete an Account {: #delete }

A deletion removes the account and the brokers only it owns, with their transactions. Before you confirm, the dialog
shows what would go and offers to deactivate the account instead.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-delete-dialog" alt="The Delete dialog of an account: the brokers that would be deleted and those that stay, with Deactivate instead"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🗑️ Delete It {: #delete-steps }

**Where:** the account's row, **Delete** button. For an administrator, **Remove administrator** first; not for the initial administrator [waiting for its setup link](waiting.md#cancel-setup), which you delete directly. The command line does not delete accounts.

The deletion follows the same rule as deleting one's own account ([Profile](../../user/settings/profile/index.md)):

1. For an active account, the dialog first offers **Deactivate** as an alternative.

    It keeps every broker and transaction and can be undone; the account just no longer signs in.

2. The dialog shows what the deletion would take:

    - **Deleted, with all their transactions and files**: the brokers the account is the only owner of, each with its number of transactions. They are deleted for the users it shared them with too. If there are none: *No broker is deleted*;
    - **Shared brokers that stay (only the access goes)**: the other brokers the account can open, with its role on each;
    - a warning when transactions on other brokers are halves of transfers with the deleted brokers: they stay, without the other half.

      A received transfer becomes an adjustment at its cost; a transfer sent to one of those brokers an adjustment that takes the assets out of the broker that sent them, without a value: their cost counts as a realized loss on that broker ([Edit or delete a broker](../../user/brokers/index.md)).

3. Type the account's username, then click **Delete Permanently**.

    The account, its settings and the brokers listed are removed at once.

!!! danger "Deleting an account cannot be undone"

    Whoever is signed in with that account is signed out at the next request. If the deletion fails for a technical reason, nothing is deleted. If the dialog cannot load what the deletion would take, it does not let you delete: close it and try again.

How the rule works: [Deleting an Account](../../developer/architecture/access_control/account_deletion.md#admin-account-deletion), for developers.
