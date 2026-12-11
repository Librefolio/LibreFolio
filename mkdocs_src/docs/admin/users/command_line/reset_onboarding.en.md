# 🧭 Restart the Guides of a User {: #reset-onboarding }

```bash
# Every guide, the Welcome setup included
pipenv run ./dev.py user reset-onboarding <username>

# One guide only
pipenv run ./dev.py user reset-onboarding <username> --flow intro_tour
```

The next time the user opens LibreFolio, the Welcome setup and the guides start again, as on their first visit; the user's data and preferences stay. `--flow` restarts one guide only: `pipenv run ./dev.py user reset-onboarding --help` lists the names (`welcome`, `intro_tour`, `import_guide`…).
