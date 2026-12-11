# 🧭 Riavviare le guide di un utente {: #reset-onboarding }

```bash
# Ogni guida, compresa la configurazione iniziale
pipenv run ./dev.py user reset-onboarding <username>

# Una sola guida
pipenv run ./dev.py user reset-onboarding <username> --flow intro_tour
```

La prossima volta che l'utente apre LibreFolio, la configurazione iniziale e le guide ricominciano, come alla sua prima visita; i dati e le preferenze dell'utente restano. `--flow` riavvia una sola guida: `pipenv run ./dev.py user reset-onboarding --help` elenca i nomi (`welcome`, `intro_tour`, `import_guide`…).
