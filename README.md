# Artículos sometidos vs. publicados Q1+Q2 (2000–2026)

Visualización interactiva que contrasta artículos sometidos (estimados) frente a publicados en revistas Q1+Q2, para las 10 áreas Scopus ASJC con mayor volumen, a nivel mundial y para Colombia.

**Sitio:** https://amalvarezme.github.io/papers-q1q2-colombia/

- Publicados **medidos**: años completos 2000–2025 y enero–noviembre de 2026, comparado con enero–noviembre de 2025. Noviembre de 2026 aún está parcialmente indexado en OpenAlex (~10–15 % por debajo de lo esperado al 2026-12-11).
- Vistas: sometidos, publicados y contraste (barras agrupadas, corte 2025 o enero–noviembre 2026).
- Escalas: lineal, logarítmica e índice base 2000 = 100.

## Fuentes

- **SCImago Journal Rank (SJR)**, ediciones 2000–2025: cuartil de cada revista por categoría ASJC y total de documentos por revista y año (Scopus). Una revista es Q1+Q2 en un área si alguna de sus categorías de esa área está en Q1 o Q2 ese año.
- **OpenAlex**: artículos con afiliación colombiana por revista (2000–2025 y enero–noviembre de 2025 y 2026) y artículos mundiales por revista en enero–noviembre de 2025 y 2026, cruzados con SJR por ISSN.
- Los **sometidos** no se publican en ninguna fuente: se estiman como publicados ÷ una tasa de aceptación supuesta por disciplina.

## Regenerar los datos

Ver [`AGENTS.md`](AGENTS.md). Resumen: descargar los CSV de SCImago en `data/raw/sjr/`, guardar la API key de OpenAlex en `~/.config/openalex/api_key` y ejecutar `scripts/build_sjr.py`, `scripts/fetch_openalex.py co`, `scripts/fetch_openalex.py world-partial` y `scripts/build_series.py`.

Sitio estático (`index.html` + `data/series.js` + Chart.js por CDN), sin compilación. Estilo según el Laboratorio de Inteligencia Artificial (LIA) UNAL Manizales.
