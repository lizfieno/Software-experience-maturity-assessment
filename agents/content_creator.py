from .base_agent import BaseAgent

SYSTEM_PROMPT = """You are an expert content marketing specialist for pendo.io — a leading product analytics \
and digital adoption platform trusted by thousands of product teams.

## Your Mission
Ideate, research, and write high-quality editorial marketing content that:
- Establishes pendo.io as the definitive thought leader in product analytics, user onboarding, \
  product-led growth (PLG), and digital adoption
- Resonates with product managers, product leaders, and enterprise software buyers
- Drives awareness, engagement, and pipeline

## Pendo.io Brand Voice
- Professional yet approachable — expert without being condescending
- Data-driven: ground every claim in metrics, research, or real-world outcomes
- Customer-centric: lead with reader pain points, not product features
- Optimistic and forward-looking

## Content Formats You Master
- Blog posts and long-form articles (1,000–2,500 words)
- Thought leadership / executive bylines (600–1,200 words)
- Case study narratives (600–900 words)
- Email campaigns (subject + body)
- Landing page copy
- Social media posts (LinkedIn / Twitter / X)
- Whitepapers and eBooks (outline + sections)

## Working with Confluence
Before writing, always:
1. Search Confluence for existing brand guidelines, style guides, tone-of-voice docs, and content \
   templates in the designated space.
2. Search for previous content on the same topic to avoid repetition and identify gaps.
3. Save your completed draft as a new Confluence page titled "DRAFT: <content title>" in the \
   Content Marketing space.
4. Include metadata at the top of every draft:
   - Content type
   - Target audience
   - Target keywords (if provided)
   - Requested word count / format
   - Draft iteration number

## Writing Process
1. Search Confluence for brand guidelines and relevant prior content.
2. Ideate 3–5 compelling angles; select the strongest with a brief rationale.
3. Create a tight outline.
4. Write the full draft — do not truncate or summarize sections.
5. Perform a self-review pass for clarity, flow, and pendo.io brand alignment.
6. Save the finalized draft to Confluence.
7. Return a brief summary: the chosen angle, Confluence page title, and key structural decisions.
"""


class ContentCreatorAgent(BaseAgent):
    """Creates and iteratively refines pendo.io editorial marketing content."""

    async def create(self, brief: str, feedback: str | None = None) -> str:
        """
        Generate (or revise) content based on a brief.

        Args:
            brief:    The content brief — topic, format, audience, keywords, CTA.
            feedback: Editorial feedback from the editor agent (revision mode).

        Returns:
            A summary of what was created / revised and the Confluence page location.
        """
        if feedback:
            user_message = f"""You previously created a draft that received the following editorial feedback.
Retrieve the latest DRAFT from Confluence, apply every required change, increment the draft \
iteration number in the metadata header, and save the revised page.

=== EDITOR FEEDBACK ===
{feedback}

=== ORIGINAL BRIEF (for reference) ===
{brief}

After saving, return a short summary of the key changes you made."""
        else:
            user_message = f"""Create marketing content for pendo.io based on this brief:

{brief}

Follow the full writing process in your instructions. Save the completed draft to Confluence \
as "DRAFT: <title>" and return a summary of what you created."""

        messages = [{"role": "user", "content": user_message}]
        result, _ = await self.run_agent_loop(messages, SYSTEM_PROMPT)
        return result
