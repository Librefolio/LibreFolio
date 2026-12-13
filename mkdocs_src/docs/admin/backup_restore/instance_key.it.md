# 🗝️ Segreti salvati e la chiave dell'istanza {: #instance-key }

LibreFolio cifra i segreti che salvi nell'app, come la chiave API di un'origine dati, con la **chiave dell'istanza**. Solo quella chiave li legge: quando un backup viene ripristinato su un'installazione con un'altra chiave, ciò che conta è se la chiave ha viaggiato con i dati.

---

## 🧳 Quali backup portano con sé la chiave {: #key-travels }

| Backup | La chiave dell'istanza | Ripristinato su un'installazione con un'altra chiave |
| --- | --- | --- |
| [Sicuro](secure.md#secure), chiave generata da LibreFolio | Viaggia con i dati | I segreti vengono cifrati nuovamente con la chiave dell'installazione che lo riceve: non c'è nulla da fare |
| In chiaro; [sigillato](../backup_sealed.md#sealed); sicuro con una chiave proveniente dall'ambiente (`LIBREFOLIO_INSTANCE_KEY`, `LIBREFOLIO_INSTANCE_KEY_FILE`) o non utilizzabile | Resta fuori | I segreti restano salvati ma illeggibili; LibreFolio non usa mai un valore errato |

L'installazione che riceve un backup mantiene sempre la propria chiave: un ripristino legge solo quella che l'archivio porta con sé. Un segreto illeggibile appare sotto il relativo plugin in **Impostazioni › Plugin**: *Salvato, ma la chiave di questa istanza non riesce a leggerlo. Se un amministratore può rimettere la vecchia chiave, va fatto prima; altrimenti inseriscilo di nuovo.*

!!! example "Un trasferimento con un backup in chiaro"

    Il tuo vecchio server ha salvato le chiavi API di due provider di dati. Ripristini un backup in chiaro su un nuovo server: il rapporto di ripristino dice *2 chiavi salvate di fornitori di dati non sono leggibili con la chiave di questa istanza*. Rimetti la vecchia chiave come descritto di seguito e torneranno a funzionare entrambe; inseriscile di nuovo solo se la vecchia chiave è andata persa.

---

## 🔑 Rimetti la vecchia chiave {: #old-key-back }

Fallo **prima** che qualcuno inserisca di nuovo un segreto: un segreto inserito con la nuova chiave diventa illeggibile una volta che la vecchia chiave è tornata.

1. Arresta LibreFolio.
2. **Sul server, in `secrets/` della directory dei dati**: metti la tua copia di `secrets/instance.key` al posto di quella generata. Oppure, **in `.env`**, imposta di nuovo il vecchio valore della variabile («La chiave dell'istanza» in [Variabili d'ambiente](../configuration/index.md)).
3. Avvia di nuovo LibreFolio.

---

## 🔁 Mantieni la chiave di questa installazione {: #keep-own-key }

Quando l'installazione mantiene la propria chiave, o ha già segreti cifrati con essa, fornisci invece la vecchia chiave al ripristino: **dalla riga di comando**, ripristina con `--instance-key-file` e la tua copia della vecchia chiave. La verifica cifra nuovamente quei segreti con la chiave di questa installazione ([La chiave dell'istanza di un'altra installazione](../cli_backup/instance_key.md#backup-restore-instance-key)).

??? info "🧾 Segreti dell'intera istanza"

    Per un segreto salvato nelle impostazioni dell'intera istanza, a ogni avvio viene registrato l'errore *Stored plugin secrets that the instance key cannot read: …*, con il relativo conteggio, finché non vengono inseriti di nuovo o non torna la vecchia chiave. Nessun plugin fornito con LibreFolio ne conserva uno oggi.
