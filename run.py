"""
run.py — Entry point for the pendo.io Content Marketing Agent pipeline.

Usage:
    python run.py                          # runs the default blog-post brief
    python run.py blog                     # same as above
    python run.py thought-leadership       # executive byline brief
    python run.py case-study               # case study brief
    python run.py "Your custom brief here" # any free-text brief

Environment:
    Copy .env.example to .env and fill in your credentials before running.
"""

import asyncio
import os
import sys

from dotenv import load_dotenv

from agents.orchestrator import run_content_pipeline

load_dotenv()

REQUIRED_ENV_VARS = [
    "ANTHROPIC_API_KEY",
    "CONFLUENCE_URL",
    "CONFLUENCE_USERNAME",
    "CONFLUENCE_API_TOKEN",
]

# ---------------------------------------------------------------------------
# Built-in example briefs
# ---------------------------------------------------------------------------

BRIEFS: dict[str, str] = {
    "blog": """
Type:            Blog post (1,500–2,000 words)
Topic:           How product analytics reduces customer churn by up to 30 %
Target audience: Product managers at B2B SaaS companies (50–5,000 employees)
Target keywords: product analytics, reduce churn, user behavior analytics, product insights
Angle:           Data-driven playbook — specific tactics PMs can implement this quarter
CTA:             Start a free Pendo trial / Request a demo
    """,

    "thought-leadership": """
Type:            Thought leadership article / executive byline (800–1,200 words)
Topic:           Why product-led growth strategies must evolve in the AI era
Target audience: VPs of Product and Chief Product Officers at mid-market SaaS companies
Target keywords: product-led growth, PLG, AI product strategy, product intelligence
Angle:           Forward-looking POV: AI doesn't kill PLG — it supercharges it
CTA:             Download Pendo's State of Product Leadership report
    """,

    "case-study": """
Type:            Case study narrative (600–900 words)
Topic:           How a Fortune 500 enterprise used Pendo to increase feature adoption by 60 %
Target audience: Enterprise product teams, IT leaders, and C-suite evaluators
Target keywords: feature adoption, digital adoption platform, enterprise onboarding, DAP
Angle:           Before / after transformation story with quantified business outcomes
CTA:             See how Pendo can transform your product experience — talk to an expert
    """,
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _validate_env() -> None:
    missing = [v for v in REQUIRED_ENV_VARS if not os.environ.get(v)]
    if missing:
        print(
            f"Error: missing required environment variables: {', '.join(missing)}\n"
            "Copy .env.example to .env and fill in your credentials."
        )
        sys.exit(1)


def _resolve_brief(argv: list[str]) -> str:
    if not argv:
        print("No brief specified — using default 'blog' brief.\n")
        return BRIEFS["blog"]

    key = argv[0].lower()
    if key in BRIEFS:
        print(f"Using '{key}' example brief.\n")
        return BRIEFS[key]

    # Treat everything after the script name as a free-text brief
    brief = " ".join(argv)
    print("Using custom brief provided on the command line.\n")
    return brief


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

async def main() -> None:
    _validate_env()

    brief = _resolve_brief(sys.argv[1:])
    result = await run_content_pipeline(brief, max_iterations=3)

    print(f"\nPipeline complete.")
    print(f"  Status:     {result['status']}")
    print(f"  Iterations: {result['iterations']}")


if __name__ == "__main__":
    asyncio.run(main())
