# 🧭 Reiniciar las guías de un usuario {: #reset-onboarding }

```bash
# Every guide, the Welcome setup included
pipenv run ./dev.py user reset-onboarding <username>

# One guide only
pipenv run ./dev.py user reset-onboarding <username> --flow intro_tour
```

La próxima vez que el usuario abra LibreFolio, la configuración de bienvenida y las guías vuelven a empezar, como en su primera visita; los datos y las preferencias del usuario se mantienen. `--flow` reinicia una sola guía: `pipenv run ./dev.py user reset-onboarding --help` enumera los nombres (`welcome`, `intro_tour`, `import_guide`…).
