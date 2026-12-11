import rss from '@astrojs/rss';

// English feed for the quote-assistant article. Consumed by the portfolio
// (kanmegne.com/en/blog) for its English locale; links back to the English post.
// The French feed lives at /rss.xml.
export function GET(context) {
  return rss({
    title: 'Andre Kanmegne — Engineering notes',
    description:
      'Engineering notes: AI, software engineering, security and platform, explained simply.',
    site: context.site,
    items: [
      {
        title: 'My agent scored higher once I made the test harder',
        description:
          'An AI agent that assembles an insurance quote file without ever inventing a fact. The lesson: an evaluation that always shows 100% is broken. Making the test harder dropped honesty to 75% and revealed a real bug, fixed in the code (not the prompt).',
        pubDate: new Date('2026-12-11'),
        link: '/quote-assistant/en/',
        categories: ['ai', 'evaluation', 'insurance', 'python', 'langgraph'],
        content: `
          <p>I built an AI agent that assembles the file behind an insurance quote (address, company,
          currency, sanctions) by calling my MCP server's tools. It worked, and my evaluation showed
          100 percent. That is exactly what should have worried me: a test that never fails tests
          nothing.</p>
          <p>Making the evaluation harder (varied cases, repetitions, metrics that measure the real
          risk) dropped the honesty score to 75 percent and revealed a bug: on a request with no
          company, the agent still attached a company to the file. The fix was not to prompt better
          but to remove the lookup tools when no company is provided, and to set temperature to zero.
          Re-measured: 100 percent, this time on a test that can fail.</p>
          <p>Why it does not invent: code assembles and decides, the model chooses and explains; the
          final data comes from a deterministic tool and keeps its source. Security: a tool's text is
          treated as data, never as a command (prompt injection). It is all public and open source:
          an explicit LangGraph loop, a deterministic core testable without the framework, a token
          budget cap, and an evaluation that runs on every change.</p>
        `,
      },
    ],
  });
}
