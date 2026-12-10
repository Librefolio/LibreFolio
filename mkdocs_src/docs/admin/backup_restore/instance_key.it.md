# 🗝️ Segreti salvati e chiave dell'istanza {: #instance-key }

🗝️ **Segreti salvati e chiave dell'istanza.** Ciò che LibreFolio ha cifrato con la chiave dell'istanza, come la chiave API di un'origine dati salvata nell'app, può essere letto solo con quella chiave:

| Backup | La chiave dell'istanza | Ripristinato su un'installazione con un'altra chiave |
| --- | --- | --- |
| [Protetto](secure.md#secure), chiave generata da LibreFolio | Viaggia con i dati | I segreti vengono ricifrati con la chiave dell'installazione che lo riceve: nulla da fare |
| In chiaro; [sigillato](../backup_sealed.md#sealed); protetto con una chiave proveniente dall'ambiente (`LIBREFOLIO_INSTANCE_KEY`, `LIBREFOLIO_INSTANCE_KEY_FILE`) o non utilizzabile | Resta fuori | I segreti restano salvati ma illeggibili; LibreFolio non usa mai un valore errato. **Impostazioni › Plugin** indica sotto ciascuno *Salvato, ma la chiave di questa istanza non riesce a leggerlo. Se un amministratore può rimettere la vecchia chiave, va fatto prima; altrimenti inseriscilo di nuovo.* |

Se hai ancora la vecchia chiave, rimettila **prima** che qualcuno inserisca di nuovo un segreto: un segreto inserito con la nuova chiave diventerebbe illeggibile una volta ripristinata la vecchia. Inserisci di nuovo i segreti solo se la vecchia chiave è andata perduta.

1. Arresta LibreFolio.
2. **Sul server, in `secrets/` della directory dei dati**: metti la tua copia di `secrets/instance.key` al posto di quella generata. Oppure, **in `.env`**, imposta di nuovo il vecchio valore della variabile («La chiave dell'istanza» in [Variabili d'ambiente](../configuration/index.md)).
3. Avvia di nuovo LibreFolio.

Se l'installazione mantiene la propria chiave, o i suoi segreti sono già cifrati con la sua chiave, accetta la vecchia chiave al ripristino: **dalla riga di comando**, ripristina con `--instance-key-file` e la tua copia della vecchia chiave; la verifica ricifra quei segreti con la chiave di questa installazione ([La chiave dell'istanza di un'altra installazione](../cli_backup/instance_key.md#backup-restore-instance-key)).

Per le impostazioni dell'intera istanza, a ogni avvio viene registrato l'errore *Segreti dei plugin memorizzati che la chiave dell'istanza non può leggere: …*, con il loro numero, finché non vengono inseriti di nuovo o non torna la vecchia chiave. Nessun plugin fornito con LibreFolio ne conserva uno oggi.
