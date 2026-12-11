# 🧮 Il drift è una stima {: #the-drift-is-an-estimate }

Qualunque sia la modalità, il centro del cono poggia sulla crescita media della finestra: il bootstrap estrae ogni riga con la stessa probabilità, la curva normale imposta il proprio drift dalla stessa media. Quella media è una stima campionaria, con un proprio errore standard.

Il cono non contiene quell'errore: è la dispersione dei percorsi *dato* il drift. Perciò accanto al risultato, una riga dichiara di quanto quell'errore da solo sposta la mediana.

---

## 📐 Il fattore al 95% {: #the-95-factor }

Con $\hat{\sigma}$ la deviazione standard del rendimento logaritmico del portafoglio per osservazione sulle $n$ osservazioni lette dalla simulazione — liquidità conteggiata al suo peso, che non rende nulla — e $H$ l'orizzonte in passi, il fattore al 95% è

$$
\varphi = \exp\left(z_{0.975} \, \frac{H \, \hat{\sigma}}{\sqrt{n}}\right), \qquad z_{0.975} \approx 1.96
$$

Alla mediana $M$ dell'ultimo giorno viene assegnato l'intervallo $\big[(1 + M)/\varphi - 1,\ (1 + M)\,\varphi - 1\big]$: *Il drift proviene da … osservazioni: questo da solo colloca questa mediana tra … e ….*

Quando $\varphi$ supera la dispersione del cono stesso, $(1 + P_{95})/(1 + P_{5})$, la riga diventa un avviso ambra: l'incertezza sul solo drift è allora più ampia della banda disegnata dalla simulazione.

!!! example "Un anno di storia, un anno davanti"

    Un portafoglio si muove di $\hat{\sigma} = 1\%$ per osservazione; la simulazione legge $n = 252$ osservazioni e proietta $H = 252$ passi. L'esponente è $1.96 \times 252 \times 0.01 / \sqrt{252} \approx 0.311$, quindi $\varphi \approx 1.365$.

    Con una mediana di +8,0%, il solo drift la colloca tra $1.08 / 1.365 - 1 \approx -20.9\%$ e $1.08 \times 1.365 - 1 \approx +47.4\%$. Quattro anni di storia ($n = 1\,008$) dimezzano l'esponente: $\varphi \approx 1.168$.

L'esponente cresce con $H$ e si riduce solo con $\sqrt{n}$: raddoppiare l'orizzonte lo raddoppia, mentre dimezzarlo richiede quattro volte più storia. È il [rapporto tra orizzonte e storia](index.md#horizon-against-history), scritto come numero.
