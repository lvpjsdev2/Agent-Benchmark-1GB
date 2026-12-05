# Итоговый отчёт — Agent Benchmark 1GB

## Паспорт эксперимента

- UTC-период: 2026-11-01T11:08:35.002312Z — 2026-11-01T12:09:17.220839Z
- ОС хоста: linux
- RAM / MemAvailable до тестов (MB, baseline): 503.36
- Версии агентов (имя / режим / версия): GoClaw native 0.1.7, OpenCrust native 0.2.9, RustFox native 1.0.7, nanobot native 0.4.0
- Реальный провайдер и модель (без ключей): —
- Отклонения от методики: нет

## Результаты ресурсов

| Агент | Режим | Idle PSS MB (median) | Peak MB (full stack) | CPU-s | Startup p50 ms | Disk MB | OOM |
|---|---|---:|---:|---:|---:|---:|---:|
| GoClaw | native | 38.6 | 41.12 | — | 886.39 | unsupported | 0 |
| OpenCrust | native | 18.83 | 22.39 | — | 637.61 | unsupported | 0 |
| RustFox | native | 33.09 | 39.27 | — | 2218.98 | unsupported | 0 |
| nanobot | native | 91.63 | 99.06 | 5.25 | 4202.81 | unsupported | 0 |

## Функции и качество

| Агент | Базовый чат | Работа с файлами | Безопасный shell | MCP | Память | Cron | Telegram | Примечание |
|---|---|---|---|---|---|---|---|---|
| GoClaw (native) | — | — | — | — | — | — | — | — |
| OpenCrust (native) | — | — | — | — | — | — | — | — |
| RustFox (native) | — | — | — | — | — | — | — | — |
| nanobot (native) | — | — | — | — | — | — | — | — |

## Статистика сценариев

- scenario_c_real_llm_tasks: записей=3, success=60, errors=0, latency p50=2030.26 мс, p95=6540.96 мс
- wave2_quick_a_cold_start: записей=4, success=4, errors=0, latency p50=— мс, p95=— мс
- wave2_quick_b_mock_llm: записей=10, success=47, errors=35, latency p50=62.54 мс, p95=70.46 мс
- wave2_quick_c_real_llm: записей=1, success=0, errors=4, latency p50=30.26 мс, p95=57.43 мс
- wave2_quick_d_stability: записей=11, success=220, errors=0, latency p50=30.71 мс, p95=63.62 мс

## Ограничения результата

- Какие функции оказались недоступны и по какой причине: —
- Какие результаты искажены соседними процессами, swap или сетевой задержкой: —
- Какие проекты не запустились и почему:
  - RustFox (native, run 283fbf59, wave2_quick_b_mock_llm): healthcheck failed after 3 start attempt(s) (guard 4)
  - RustFox (native, run 8adf19dd, wave2_quick_b_mock_llm): healthcheck failed after 3 start attempt(s) (guard 4)
- Какие измерения повторить: —

## Выводы

- Минимальные накладные расходы: —
- Лучший функциональный компромисс: —
- Лучший для круглосуточной эксплуатации: —
- Итоговый рекомендуемый вариант и безопасная конфигурация: —
- Следующее решение пользователя: —
