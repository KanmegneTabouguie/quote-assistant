export function getStaticPaths() {
  return ['system', 'evaluation', 'harness', 'security'].flatMap((name) =>
    ['fr', 'en'].map((lang) => ({ params: { diagram: name + '-' + lang } })),
  )
}
export function GET({ params }) {
  const [name, lang] = params.diagram.split('-')
  const t = (fr, en) => (lang === 'en' ? en : fr)
  const model = t('Choix du modèle', 'Model choice')
  const data = {
    system: [
      [t('Demande de devis', 'Quote request')],
      ['LangGraph · ' + t('boucle bornée', 'bounded loop')],
      ['LiteLLM · ' + model],
      ['MCP · ' + t('outils et sources', 'tools and sources')],
      ['QuoteContext · ' + t('champs et sources', 'fields and citations')],
    ],
    evaluation: [
      ['scenarios.yaml'],
      [t('Hors ligne', 'Offline'), t('En ligne', 'Online')],
      ['ScriptedLlm', 'LiteLLM'],
      ['FakeToolPort', 'MCP'],
      ['QuoteContext'],
      [t('Seuils en CI', 'CI thresholds'), 'RESULTS.md'],
    ],
    harness: [
      ['tests/test_eval.py × 10'],
      ['harness.run_offline()'],
      ['ScriptedLlm', 'FakeToolPort'],
      ['AssembleQuoteContext'],
      ['QuoteContext'],
      ['scorers.py', t('Appels comptés', 'Call count')],
      ['ScenarioScore → scorecard()'],
    ],
    security: [
      [t('Réponses des outils', 'Tool responses')],
      [
        t('Données vérifiées', 'Verified fields'),
        t('Texte externe', 'External text'),
      ],
      [
        t('Champ et source', 'Field and source'),
        t('Alerte isolée', 'Isolated alert'),
      ],
      [
        t('Dossier à examiner', 'File for review'),
        t('Contrôle humain', 'Human review'),
      ],
    ],
  }
  const rows = data[name]
  const centers = (row) => (row.length === 1 ? [320] : [165, 475])
  const h = rows.length * 86 + 26
  const parts = rows
    .map((row, i) =>
      centers(row)
        .map((x, k) => {
          const y = 26 + i * 86,
            w = row.length === 1 ? 408 : 274
          const last = i === rows.length - 1
          const wires = i
            ? centers(rows[i - 1])
                .filter((_, j) => rows[i - 1].length !== row.length || k === j)
                .map(
                  (px) =>
                    `<path d="M${px} ${y - 34} V${y - 19} H${x} V${y - 5}" fill="none" stroke="#6984bb" stroke-width="2" marker-end="url(#arrow)"/>`,
                )
                .join('')
            : ''
          return (
            wires +
            `<rect x="${x - w / 2}" y="${y}" width="${w}" height="52" rx="10" fill="${last ? '#194bc4' : k ? '#eeebff' : '#fff'}" stroke="${k ? '#a29edf' : '#90afe8'}"/><text x="${x}" y="${y + 33}" fill="${last ? 'white' : '#152b57'}">${row[k]}</text>`
          )
        })
        .join(''),
    )
    .join('')
  return new Response(
    `<svg xmlns="http://www.w3.org/2000/svg" width="640" height="${h}" viewBox="0 0 640 ${h}" font-family="Arial,sans-serif" font-weight="600" font-size="19" text-anchor="middle"><defs><marker id="arrow" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0 0L6 3L0 6Z" fill="#6984bb"/></marker></defs><rect width="640" height="${h}" fill="#f3f7ff"/>${parts}</svg>`,
    { headers: { 'Content-Type': 'image/svg+xml' } },
  )
}
