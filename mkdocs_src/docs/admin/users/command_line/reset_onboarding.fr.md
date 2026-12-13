# 🧭 Redémarrer les guides d’un utilisateur {: #reset-onboarding }

```bash
# Tous les guides, la configuration d’accueil incluse
pipenv run ./dev.py user reset-onboarding <username>

# Un seul guide
pipenv run ./dev.py user reset-onboarding <username> --flow intro_tour
```

La prochaine fois que l’utilisateur ouvre LibreFolio, la configuration d’accueil et les guides recommencent, comme lors de sa première visite ; les données et les préférences de l’utilisateur sont conservées. `--flow` redémarre un seul guide : `pipenv run ./dev.py user reset-onboarding --help` liste les noms (`welcome`, `intro_tour`, `import_guide`…).
