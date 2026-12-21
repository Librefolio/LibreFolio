# 🔐 Secure Backups {: #secure }

A secure backup is the archive of a clear backup, encrypted with a password you choose, in a file of LibreFolio's own: `.lfbk`. You make it from [Settings › Administration › Backup](create_app.md#settings-backup) or with `backup create --encrypt` on the [command line](create_cli.md#secure-cli); every check and restore takes it, given its password.

!!! warning "🆘 A lost password cannot be recovered"

    LibreFolio keeps no copy of it, and nothing else opens the file. Keep it in a password manager, apart from the archive.

---

## 🛡️ What It Protects {: #protects }

- 💼 **The file at rest.** Lost disk, stolen laptop, copy on a cloud or a NAS: without the password nothing can be read, neither the data nor the names of the files. A changed or truncated file is detected when opened, and refused.
- 🗝️ **The keys of the data providers travel with it**, when LibreFolio generated the instance key: the restore re-encrypts them with the key of the installation that receives it ([The Instance Key](instance_key.md#instance-key)). A key you set yourself (`LIBREFOLIO_INSTANCE_KEY`, `LIBREFOLIO_INSTANCE_KEY_FILE`) never leaves.
- ⏳ **Slow to guess.** The key of the file comes from the password through scrypt: 32 MiB of memory and about a tenth of a second per try, nothing for one backup, slow for whoever tries passwords one after another. Hence the rules: at least 12 characters, an uppercase letter, a lowercase letter, a digit and a symbol.

---

## 👁️ What It Does Not Protect {: #does-not-protect }

Whoever knows the password reads everything: the data of every user and the keys of the data providers. Give it only to whoever may restore the backup, never together with the file.

For backups made without anyone at the keyboard, with no password on the server's disk, use a [sealed backup](../backup_sealed.md#sealed): only a private key of yours opens it.

??? info "💽 The clear archive on the server, while the backup is made"

    The clear archive is written first, in the [work folder](../filesystem.md#work-folder) of the backup, outside the data directory, which only the server's user can open. It is removed as soon as the `.lfbk` is written, and when the backup fails.

    After an abrupt interruption (power cut, `kill -9`), the next start of LibreFolio removes what was left in clear, and the backup must be made again. A check decrypts the backup the same way: [Check a Backup](check.md#check).

The design, for developers: [Secure Backups (`.lfbk`)](../../developer/architecture/security/secure-backups.md#secure-backups).

---

<nav class="lf-step-nav" markdown>
[← Overview](index.md){ .lf-step-nav__prev }
[2. Check a Backup →](check.md){ .lf-step-nav__next }
</nav>
