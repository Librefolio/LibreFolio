# 📐 PPO — Oscilador de Porcentaje de Precio

PPO es el primo del MACD, con cambios que importan mucho en la práctica: expresa el impulso como un **porcentaje** del precio en lugar de unidades de precio brutas, lo que lo hace directamente comparable entre activos de cualquier nivel de precio.

---

## 💡 Significado Financiero

Una lectura MACD de €2 significa algo muy diferente para una acción de €10 que para una de €500. PPO elimina esa ambigüedad: un PPO del 2% es 2% independientemente del precio del instrumento, por lo que evaluar una cartera completa para "qué activos tienen el impulso más fuerte ahora mismo" se vuelve significativo con PPO de una manera que no lo es con MACD bruto.

---

## 🔢 Fórmulas Matemáticas

1. **Línea PPO** — la diferencia entre una media móvil **simple** rápida y una lenta (el plugin no pasa un modo de media móvil, así que se aplica el valor por defecto de la biblioteca, la SMA; MACD usa EMA), dividida por la media lenta y reescalada a un porcentaje:

    $$
    PPO_t = 100 \cdot \frac{SMA_{rápida}(C_t) - SMA_{lenta}(C_t)}{SMA_{lenta}(C_t)}
    $$

2. **Línea de Señal** — un suavizado **exponencial** (EMA) de la propia línea PPO:

    $$
    Señal_t = EMA_{señal}(PPO_t)
    $$

3. **Histograma** — el impulso del impulso:

    $$
    Histograma_t = PPO_t - Señal_t
    $$

---

## ⚙️ Parámetros

El período rápido debe ser menor que el período lento; de lo contrario el plugin rechaza la solicitud.

| Parámetro | Clave | Valor por Defecto | Descripción |
|---|---|---|---|
| Período Rápido | `fastPeriod` | 12 | Ventana de la media móvil a corto plazo (sesiones). Rango 2–200; debe ser menor que el período lento. |
| Período Lento | `slowPeriod` | 26 | Ventana de la media móvil a largo plazo (sesiones), también el denominador normalizador del PPO. Rango 2–500. |
| Período de Señal | `signalPeriod` | 9 | Suavizado EMA aplicado a la línea PPO (sesiones). Rango 2–100. |

---

## 🎛️ Equivalente de Procesamiento de Señales — Filtro Paso Banda Normalizado por Ganancia

La salida de paso banda de MACD (ver [MACD](macd.md)) tiene una amplitud que escala con el nivel absoluto de la entrada. PPO divide una salida de paso banda comparable (media móvil rápida menos lenta) por una estimación de paso bajo del propio nivel de la señal ($SMA_{lenta}$) — esto es exactamente **Control Automático de Ganancia (AGC)**, una técnica estándar en procesamiento de señales para mantener la amplitud de salida de un filtro comparable independientemente del nivel DC de la entrada.

```mermaid
flowchart LR
    C["💹 Cierre"] --> EF["📉 SMA rápida"]
    C --> ES["📉 SMA lenta"]
    EF --> DIFF["➖ SMA rápida − SMA lenta"]
    ES --> DIFF
    DIFF --> AGC["🎚️ ÷ SMA lenta ×100 (AGC)"]
    AGC --> PPO["📐 Línea PPO"]
    PPO --> SIG["🔁 EMA(signalPeriod)"]
    PPO --> HIST["📊 Histograma = PPO − Señal"]
    SIG --> HIST
```

!!! info "Mismos cruces, escala diferente"

    Cada regla de cruce que se aplica a MACD (la línea cruza la señal, el histograma cambia
    de signo) se aplica idénticamente a PPO — solo cambian las unidades, de precio a porcentaje.
    Usa PPO en lugar de MACD siempre que compares el impulso *entre* diferentes
    instrumentos; use MACD cuando trabaje con un solo instrumento en sus unidades nativas.

:material-link: [Oscilador de Porcentaje de Precio en StockCharts](https://school.stockcharts.com/doku.php?id=technical_indicators:price_oscillators_ppo){ target="_blank" }
