# 📐 Misure

Il pannello Misure mostra come si è mosso il tasso tra due punti del grafico: la variazione, la
variazione in % e il tasso annuo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-measures" alt="Pannello Misure FX" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🖱️ Effettuare una misurazione

### 📏 Passo 1: Attivare la modalità di misura

Clicca su 📏 (**Aggiungi misura**) in alto a destra del grafico. Il pannello **Misure** sotto il grafico
si apre e mostra **Attivo — clicca sul grafico**; sul grafico il puntatore diventa un mirino.

### 📍 Passo 2: Cliccare sul punto iniziale

Un suggerimento mostra la data e il tasso scelti; una linea tratteggiata segue il puntatore. Una misurazione
richiede due giorni diversi: passando di nuovo sul giorno di partenza, la linea scompare e il puntatore mostra il
segno *non consentito* (🚫); un secondo clic lì non fa nulla.

### 🏁 Passo 3: Cliccare sul punto finale

Clicca un punto in un altro giorno. La misurazione viene aggiunta e la modalità di misura si disattiva. Le due date
vengono messe in ordine automaticamente.

??? tip "➕ L'intero periodo in un clic — comodo sullo smartphone"

    **+ Aggiungi misura** sulla barra **Misure** (sul telefono solo **+**) misura il periodo selezionato
    dal suo primo tasso all'ultimo, senza cliccare sul grafico.

---

## 📊 Leggere una misurazione

Ogni misurazione è una scheda che mostra le sue date, la variazione in % e il numero di giorni di calendario; puoi
anche impostare colore e stile della sua linea. Espandila per modificare le date, anche qui due giorni diversi,
e per vedere **Inizio**, **Fine**, **Δ assoluto**, **Δ %** e **Δ%/anno** per la coppia FX e per ogni overlay
sullo stesso asse.

**Δ%/anno** è il tasso annuo (CAGR), dove $d$ è il numero di giorni di calendario tra le due date:

$$
\Delta\%_{yr} = \left(\frac{P_{end}}{P_{start}}\right)^{365/d} - 1
$$

Compare a partire da 30 giorni: un intervallo più breve mostra `—`, come ovunque in LibreFolio. Una linea che parte da 0
mostra `—` per **Δ %** e **Δ%/anno**, e lo stesso vale per **Δ%/anno** quando una linea overlay cambia segno tra
le due date.

Vedi [Rendimenti e tassi di crescita — Teoria finanziaria](../../../financial-theory/fundamentals/returns.md)
per i rendimenti logaritmici e la capitalizzazione composta.

---

## 🔁 Più misurazioni

Ogni nuova misurazione viene aggiunta accanto alle altre, con il proprio colore; 🗑️ ne rimuove una. Restano finché
non lasci la pagina.

---

## 💡 Suggerimenti

- 🔍 **Ingrandisci** prima di cliccare, per centrare i punti esatti.
- 📰 Confronta il movimento **prima e dopo un evento**, come un annuncio di una banca centrale.
- ⚠️ **Δ%/anno** attende 30 giorni perché la capitalizzazione composta gonfia i movimenti brevi: 1 % in 7 giorni
  risulterebbe pari a circa il 68 % annuo.
