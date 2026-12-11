import rss from '@astrojs/rss';

// Single-post feed for the quote-assistant article. Consumed by the
// portfolio (kanmegne.com/en/blog), which aggregates this feed alongside others
// and renders each <item> as a card linking back to the full post here.
export function GET(context) {
  return rss({
    title: 'Andre Kanmegne — Engineering notes',
    description:
      "Notes d'ingénierie : IA, génie logiciel, sécurité et plateforme, expliquées simplement.",
    site: context.site,
    items: [
      {
        title: "Mon agent a eu une meilleure note quand j'ai rendu le test plus dur",
        description:
          "Un agent IA qui prépare un dossier de devis d'assurance sans jamais inventer de fait. La leçon : une évaluation qui affiche toujours 100 % est cassée. En durcissant le test, l'honnêteté est tombée à 75 % et a révélé un vrai bug, corrigé dans le code (pas dans le prompt).",
        pubDate: new Date('2026-12-11'),
        link: '/quote-assistant/',
        categories: ['ai', 'evaluation', 'insurance', 'python', 'langgraph'],
        content: `
          <p>J'ai construit un agent IA qui assemble le dossier d'un devis d'assurance (adresse,
          entreprise, change, sanctions) en appelant les outils de mon serveur MCP. Il marchait, et
          mon evaluation affichait 100 pour cent. C'est justement ca qui aurait du m'inquieter : un
          test qui ne tombe jamais ne teste rien.</p>
          <p>En rendant l'evaluation plus dure (cas varies, repetitions, metriques qui mesurent le
          risque reel), le score d'honnetete est tombe a 75 pour cent et a revele un bug : sur une
          demande sans entreprise, l'agent rattachait quand meme une entreprise au dossier. Le
          correctif n'a pas ete de mieux prompter mais de retirer les outils d'identification quand
          aucune entreprise n'est fournie, et de fixer la temperature a zero. Re-mesure : 100 pour
          cent, cette fois sur un test qui peut echouer.</p>
          <p>Pourquoi il n'invente pas : le code assemble et decide, le modele choisit et explique ;
          la donnee finale vient d'un outil deterministe et garde sa source. La securite : un texte
          d'outil est traite comme de la donnee, jamais comme un ordre (injection de prompt). Le tout
          est public et open source : boucle LangGraph explicite, coeur deterministe testable sans le
          framework, plafond de budget en tokens, et une evaluation qui tourne a chaque modification.</p>
        `,
      },
    ],
  });
}
