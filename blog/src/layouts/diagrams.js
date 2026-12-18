import { readFileSync } from 'node:fs'

export const views = [
  'system',
  'hexagon',
  'workflow',
  'sequence',
  'evaluation',
  'security',
]
const icons = Object.fromEntries(
  ['litellm', 'langfuse'].map((id) => [
    id,
    readFileSync(
      new URL('../../../docs/assets/' + id + '.png', import.meta.url),
    ).toString('base64'),
  ]),
)
export function diagram(name, lang) {
  const t = (fr, en) => (lang === 'en' ? en : fr)
  const colors = ['#174ccd', '#6841b8', '#057564', '#405675']
  const fills = ['#edf3ff', '#f4efff', '#e3f7f3', '#ffffff']
  const out = []
  function text(x, y, label, size = 16, color = 3, weight = 600) {
    out.push(
      `<text x="${x}" y="${y}" font-size="${size}" font-weight="${weight}" fill="${colors[color]}">${label}</text>`,
    )
  }
  function box(x, y, w, title, sub = '', color = 0, icon = '') {
    out.push(
      `<rect x="${x - w / 2}" y="${y - 32}" width="${w}" height="64" rx="12" fill="${fills[color]}" stroke="${colors[color]}" stroke-width="1.5"/>`,
    )
    if (icon)
      out.push(
        `<image x="${x - w / 2 + 9}" y="${y - 15}" width="30" height="30" href="data:image/png;base64,${icons[icon]}"/>`,
      )
    const cx = x + (icon ? 14 : 0)
    text(cx, y + (sub ? -3 : 6), title, 18, color, 700)
    if (sub) text(cx, y + 18, sub, 14, 3, 400)
  }
  function line(d, dash = false, arrow = true) {
    out.push(
      `<path d="${d}" stroke="#587199" stroke-width="2" fill="none" ${dash ? 'stroke-dasharray="6 5"' : ''} ${arrow ? 'marker-end="url(#end)"' : ''}/>`,
    )
  }
  function zone(y, h, color, label) {
    out.push(
      `<rect x="22" y="${y}" width="676" height="${h}" rx="16" stroke="${colors[color]}" stroke-dasharray="6 4" fill="${fills[color]}"/>`,
    )
    text(360, y + 26, label, 15, color)
  }
  let height = 450
  switch (name) {
    case 'system':
      box(360, 54, 300, 'Streamlit', t('Souscripteur', 'Underwriter'))
      line('M320 86V148')
      line('M400 148V86')
      text(240, 122, 'QuoteRequest', 15)
      text(481, 122, 'QuoteContext', 15)
      box(360, 180, 300, 'Quote Assistant', 'Python · LangGraph')
      line('M260 212V246H128V283')
      line('M360 212V283')
      line('M460 212V246H592V283', true)
      box(
        128,
        315,
        208,
        'LiteLLM',
        t('Accès au modèle', 'Model gateway'),
        1,
        'litellm',
      )
      box(360, 315, 206, t('Serveur MCP', 'MCP server'), 'stdio', 2)
      box(
        592,
        315,
        208,
        'Langfuse',
        t('Traces en option', 'Optional traces'),
        3,
        'langfuse',
      )
      line('M360 347V382')
      text(
        360,
        405,
        'BAN  ·  SIRENE  ·  GLEIF  ·  Frankfurter  ·  GDELT',
        17,
        2,
      )
      break
    case 'hexagon':
      height = 496
      zone(
        14,
        122,
        1,
        t(
          'ADAPTATEURS  /  Exécution réelle ou simulée',
          'ADAPTERS  /  Live or simulated',
        ),
      )
      zone(
        174,
        151,
        0,
        t(
          'APPLICATION  /  Interfaces Python',
          'APPLICATION  /  Python interfaces',
        ),
      )
      zone(
        363,
        116,
        2,
        t(
          'DOMAINE  /  Règles indépendantes du réseau',
          'DOMAIN  /  Network-independent rules',
        ),
      )
      ;[
        ['LiteLLM', 'ScriptedLlm', 'LlmPort'],
        ['MCP', 'FakeToolPort', 'ToolPort'],
        ['Langfuse', 'NullTrace', 'TracePort'],
        ['SystemClock', 'FixedClock', 'ClockPort'],
      ].forEach(([live, fake, port], i) => {
        const x = 117 + i * 162
        box(x, 87, 150, live, fake, 3)
        line(`M${x} 119V174`, true)
        text(x, 244, port, 18, 0)
      })
      text(
        360,
        293,
        'AssembleQuoteContext  ·  observe()  ·  run_screening()',
        17,
      )
      line('M360 325V362')
      text(
        360,
        432,
        'QuoteRequest   →   QuoteContextBuilder   →   QuoteContext',
        19,
        2,
      )
      text(360, 460, 'Citation   ·   Alert   ·   unresolved[]', 16)
      break
    case 'workflow':
      height = 460
      zone(17, 259, 0, t('GRAPHE  /  Deux nœuds', 'GRAPH  /  Two nodes'))
      box(
        168,
        132,
        232,
        '01   plan',
        t('Choix et budget', 'Choice and budget'),
        3,
      )
      box(
        552,
        132,
        232,
        '02   call_tool',
        t('Appel et observation', 'Call and observe'),
        3,
      )
      line('M284 132H435')
      text(360, 118, t('Action', 'Action'), 15)
      line('M552 164V210H168V165')
      text(360, 234, t('Dossier mis à jour', 'Updated context'))
      line('M76 164V338')
      text(219, 303, t('Fin ou plafond atteint', 'Done or budget exceeded'), 15)
      box(
        168,
        370,
        232,
        '03   screening',
        t('Contrôles métier', 'Business checks'),
        2,
      )
      line('M284 370H435')
      box(
        552,
        370,
        232,
        '04   build',
        t('Dossier et synthèse', 'File and summary'),
        2,
      )
      text(
        360,
        438,
        t('Après la sortie du graphe', 'After exiting the graph'),
        15,
        2,
      )
      break
    case 'sequence':
      height = 500
      ;['Streamlit', 'LangGraph', 'LiteLLM', 'MCP'].forEach((label, i) => {
        let x = 84 + 184 * i
        box(x, 52, 146, label, '', i % 3)
        line(`M${x} 84V473`, true, false)
      })
      ;[
        [0, 1, 'QuoteRequest'],
        [1, 2, t('Outils disponibles', 'Available tools')],
        [2, 1, t('Action + arguments', 'Action + arguments')],
        [1, 3, 'geocode_address'],
        [3, 1, t('Lieu + source', 'Location + source')],
        [1, 2, t('Dossier actualisé', 'Updated file')],
        [2, 1, t('Fin de la boucle', 'End loop')],
        [1, 3, t('Contrôles métier', 'Screening')],
        [3, 1, t('Résultats et alertes', 'Results and alerts')],
        [1, 0, 'QuoteContext'],
      ].forEach(([a, b, label], i) => {
        const y = 122 + i * 38
        line(`M${84 + 184 * a} ${y}H${84 + 184 * b}`, b < a)
        if (Math.abs(a - b) > 1)
          out.push(
            `<rect x="352" y="${y - 22}" width="16" height="19" fill="#f8faff"/>`,
          )
        text(84 + (a + b) * 92, y - 7, label, 15)
      })
      break
    case 'evaluation':
      zone(20, 405, 0, 'scenarios.yaml')
      ;[185, 535].forEach((x, i) => {
        text(
          x,
          80,
          i ? t('En ligne', 'Online') : t('Hors ligne', 'Offline'),
          18,
          i,
        )
        const rows = i
          ? [
              ['LangGraph', 'LiteLLM + MCP'],
              ['QuoteContext', 'Python + Recorder'],
              ['RESULTS.md', t('Mesures en direct', 'Live metrics')],
            ]
          : [
              ['AssembleQuoteContext', 'ScriptedLlm + FakeToolPort'],
              ['QuoteContext', 'Python + ScenarioScore'],
              ['pytest', t('Seuils de réussite en CI', 'CI pass thresholds')],
            ]
        rows.forEach(([a, b], k) => {
          box(x, 135 + 114 * k, 292, a, b, i)
          if (k < 2) line(`M${x} ${167 + 114 * k}v49`)
        })
      })
      break
    case 'security':
      box(
        360,
        57,
        330,
        t('Résultat d’un outil', 'Tool response'),
        t('Entrée externe', 'External input'),
        1,
      )
      line('M360 89V111H185V139')
      line('M360 111H535V139')
      box(
        185,
        171,
        290,
        t('Champ structuré', 'Structured field'),
        'observe()',
        0,
      )
      box(
        535,
        171,
        290,
        t('Signal de contrôle', 'Screening signal'),
        'run_screening()',
        1,
      )
      line('M185 203V263')
      line('M535 203V263')
      box(
        185,
        295,
        290,
        t('Source ou champ en attente', 'Citation or unresolved'),
        'QuoteContextBuilder',
        2,
      )
      box(
        535,
        295,
        290,
        t('Texte dans une alerte', 'Text in an alert'),
        'Alert',
        1,
      )
      line('M185 327V348H360V370')
      line('M535 327V348H360', false, false)
      box(
        360,
        402,
        360,
        t('Relecture humaine', 'Human review'),
        t('Acquittement des alertes', 'Acknowledge alerts'),
        2,
      )
      break
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" width="720" height="${height}" viewBox="0 0 720 ${height}" font-family="Arial,sans-serif" text-anchor="middle"><defs><marker id="end" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0 0L6 3L0 6Z" fill="#587199"/></marker></defs><rect width="720" height="${height}" fill="#f8faff"/>${out.join('')}</svg>`
}
