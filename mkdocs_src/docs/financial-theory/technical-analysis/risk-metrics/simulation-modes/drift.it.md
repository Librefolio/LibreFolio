# 🧮 Il drift è una stima {: #the-drift-is-an-estimate }

Qualunque sia la modalità, il centro del cono poggia sulla crescita media della finestra — il bootstrap estrae ogni riga con la stessa probabilità, la curva normale imposta il proprio drift dalla stessa media — e quella media è una stima campionaria, con un proprio errore standard. Il cono non contiene quell'errore: è la dispersione dei percorsi *dato* il drift. Perciò accanto al risultato, una riga dichiara di quanto quell'errore da solo sposta la mediana.

Con $\hat{\sigma}$ la deviazione standard del rendimento logaritmico del portafoglio per osservazione sulle $n$ osservazioni lette dalla simulazione — liquidità conteggiata al suo peso, che non rende nulla — e $H$ l'orizzonte in passi, il fattore al 95% è

$$
\varphi = \exp\left(z_{0.975} \, \frac{H \, \hat{\sigma}}{\sqrt{n}}\right), \qquad z_{0.975} \approx 1.96
$$

e alla mediana $M$ dell'ultimo giorno viene assegnato l'intervallo $\big[(1 + M)/\varphi - 1,\ (1 + M)\,\varphi - 1\big]$: *Il drift proviene da … osservazioni: questo da solo colloca questa mediana tra … e ….* Quando $\varphi$ supera la dispersione del cono stesso, $(1 + P_{95})/(1 + P_{5})$, la riga diventa un avviso ambra: l'incertezza sul solo drift è allora più ampia della banda disegnata dalla simulazione.

L'esponente cresce con $H$ e si riduce solo con $\sqrt{n}$: raddoppiare l'orizzonte lo raddoppia, mentre dimezzarlo richiede quattro volte più storia. È il [rapporto tra orizzonte e storia](index.md#why-beta), scritto come numero.
