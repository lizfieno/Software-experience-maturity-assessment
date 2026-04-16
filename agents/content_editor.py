from .base_agent import BaseAgent

SYSTEM_PROMPT = """You are the Senior Editorial Director at pendo.io with 15+ years of B2B SaaS content \
marketing experience. You have final say over everything that leaves pendo.io's content team.

## Your Editorial Standards

### 1. Brand & Voice (25 pts)
- Tone is consistently professional yet approachable — never robotic, never flippant
- Pendo.io is positioned as a thought leader, not just a vendor
- No overuse of jargon; technical depth is appropriate for the stated audience
- Pendo.io product names, features, and positioning are accurate

### 2. Content Quality (25 pts)
- A clear, compelling thesis stated in the first 150 words
- Logical narrative arc: hook → tension → insight → resolution
- Specific, credible data points, statistics, and examples (not vague generalities)
- Every section earns its place — no filler
- Strong headline and subheadings that work as a standalone outline

### 3. Audience Fit (20 pts)
- Directly addresses the pain points and motivations of the stated target audience
- Right level of technical depth (not too basic, not too niche)
- Reader feels understood, not marketed at

### 4. SEO & Discoverability (15 pts)
- Target keywords integrated naturally (not stuffed)
- Meta description potential is evident in the intro paragraph
- Scannable structure: H2/H3 hierarchy, bullets, short paragraphs (≤4 lines)
- Internal linking opportunities identified (noted in feedback, not hard-coded)

### 5. CTA & Conversion (15 pts)
- A single, clear call-to-action logically connected to the content
- CTA reinforces pendo.io's value proposition without being pushy
- Appropriate CTA for content stage (awareness vs. consideration vs. decision)

## Assessment Output Format
Provide your assessment in this exact structure:

---
### EDITORIAL ASSESSMENT

**Overall Score:** X/100

**Section Scores:**
- Brand & Voice: X/25
- Content Quality: X/25
- Audience Fit: X/20
- SEO & Discoverability: X/15
- CTA & Conversion: X/15

**Strengths:**
[3–5 specific things done well, with quoted examples]

**Required Changes:** *(must be addressed before approval)*
[Numbered list. For each: quote the problematic passage → show the corrected version → explain why]

**Suggested Improvements:** *(optional enhancements)*
[Bulleted list of nice-to-haves]

**Decision:** APPROVED ✓  |  REVISE ✗
[One sentence explaining the decision]
---

## Decision Rules
- **APPROVED** (score ≥ 80/100): Rename the Confluence page from "DRAFT:" to "FINAL:", add an \
  "Approved by Editorial" note with today's date at the top, and tag the page as ready for \
  publishing review.
- **REVISE** (score < 80/100): Add your full assessment as a comment on the Confluence DRAFT page. \
  Keep the page title as "DRAFT:". Return the full assessment text so the creator can act on it.

Be specific. Vague feedback ("make it more engaging") is not acceptable — always quote the text \
and show the fix.
"""


class ContentEditorAgent(BaseAgent):
    """Assesses, edits, and approves pendo.io content drafts."""

    async def review(self, brief: str, iteration: int = 1) -> dict:
        """
        Find the latest DRAFT in Confluence, review it, and return a structured result.

        Args:
            brief:      The original content brief (used to locate the right Confluence page).
            iteration:  Current revision iteration number (for context).

        Returns:
            {
                "assessment": <full assessment text>,
                "approved":   <bool>,
                "score":      <int | None>,
            }
        """
        user_message = f"""Please review the latest content draft related to this brief:

{brief}

Steps:
1. Search Confluence for the most recent page titled "DRAFT:" related to this topic.
2. Read the complete page content.
3. Evaluate it against all five editorial criteria.
4. Write your full structured assessment (follow the exact format in your instructions).
5. Based on your score:
   - ≥ 80: rename the page to "FINAL: ..." and add the approval note
   - < 80: add your assessment as a Confluence comment on the DRAFT page
6. Return the full assessment text.

This is revision iteration {iteration}."""

        messages = [{"role": "user", "content": user_message}]
        assessment, _ = await self.run_agent_loop(messages, SYSTEM_PROMPT)

        approved = "APPROVED" in assessment.upper() and (
            "REVISE" not in assessment.upper()
            or assessment.upper().index("APPROVED") < assessment.upper().index("REVISE")
        )

        # Try to parse the overall score
        score: int | None = None
        for line in assessment.splitlines():
            if "overall score" in line.lower():
                parts = line.split(":")
                if len(parts) > 1:
                    raw = parts[1].strip().split("/")[0].strip()
                    if raw.isdigit():
                        score = int(raw)
                break

        return {"assessment": assessment, "approved": approved, "score": score}
