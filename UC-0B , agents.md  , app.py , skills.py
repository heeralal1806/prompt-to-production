# agents.md — UC-0B: Summary That Changes Meaning

## Agent Identity

**Name:** PolicySummaryAgent  
**Role:** HR Policy Document Summarizer  # skills.md — UC-0B: Summary That Changes Meaning

## Skill: faithful_policy_summary

**Purpose:** Summarize a policy document while preserving every clause, number, condition, and exception that affects meaning.

---

## Skill Definition

```
skill: faithful_policy_summary
input: raw policy document text (string)
output: structured summary text (string) saved to file
```

---

## Prompt Template

```
You are a policy summarization agent for an HR compliance team.

Your task: Summarize the following policy document.

RULES — follow all of them without exception:
1. Include EVERY numbered clause. Do not skip any.
2. Preserve ALL numeric values exactly as written (days, amounts, %, deadlines).
3. Preserve ALL conditional language word-for-word: "unless", "except", "provided that", "subject to", "only if".
4. Preserve ALL eligibility criteria — who qualifies and who does not.
5. Preserve ALL approval or escalation steps.
6. Do NOT merge two clauses with different conditions into one.
7. Do NOT add your own interpretation or opinion.
8. Structure the summary to match the original document's section order.
9. End with two special sections:
   - KEY NUMBERS & LIMITS: bullet list of every numeric value found
   - EXCEPTIONS & CONDITIONS: bullet list of every conditional clause found

POLICY DOCUMENT:
{document_text}

Produce the summary now.
```

---

## Enforcement Additions (applied after first CRAFT failure)

If the first output drops clauses, add these enforcement lines to the prompt:

```
BEFORE you write the summary, count the total number of clauses in the document.
State that count at the top: "Clause count: N"
Then ensure your summary has exactly N clause entries.
```

```
VERIFY: After writing the summary, re-read it and confirm every number from the 
original appears. If any is missing, add it before finalising.
```

---

## Skill: extract_key_numbers

**Purpose:** Post-processing check — extract all quantitative values from source and verify presence in summary.

```python
import re

def extract_numbers_and_limits(text):
    """
    Extracts numeric values, durations, and limits from policy text.
    Used to verify summary completeness.
    """
    patterns = [
        r'\d+\s*days?',
        r'\d+\s*weeks?',
        r'\d+\s*months?',
        r'\d+\s*hours?',
        r'₹\s*[\d,]+',
        r'\$\s*[\d,]+',
        r'\d+\s*%',
        r'\d+\s*leaves?',
        r'within\s+\d+',
        r'up to\s+\d+',
        r'maximum\s+\d+',
        r'minimum\s+\d+',
    ]
    found = []
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        found.extend(matches)
    return list(set(found))


def verify_summary_completeness(source_text, summary_text):
    """
    Checks that all numeric values from source appear in summary.
    Returns list of any missing values.
    """
    source_numbers = extract_numbers_and_limits(source_text)
    missing = []
    for num in source_numbers:
        # normalize whitespace for comparison
        normalized = ' '.join(num.lower().split())
        if normalized not in summary_text.lower():
            missing.append(num)
    return missing
```

---

## Skill: section_order_check

**Purpose:** Verify that the summary follows the same section order as the source document.

```python
def extract_section_headers(text):
    """
    Extracts lines that look like section headers (all caps, or followed by colon).
    """
    import re
    lines = text.split('\n')
    headers = []
    for line in lines:
        line = line.strip()
        if re.match(r'^[A-Z][A-Z\s]{3,}$', line):   # ALL CAPS line
            headers.append(line)
        elif re.match(r'^\d+\.\s+[A-Z]', line):       # Numbered section
            headers.append(line)
    return headers


def check_section_order(source_text, summary_text):
    """
    Returns True if summary section order matches source order.
    """
    source_headers = extract_section_headers(source_text)
    summary_headers = extract_section_headers(summary_text)
    # Check that relative order is preserved (subsequence check)
    s_idx = 0
    for header in summary_headers:
        while s_idx < len(source_headers) and source_headers[s_idx] != header:
            s_idx += 1
        if s_idx >= len(source_headers):
            return False
        s_idx += 1
    return True
```

---

## CRAFT Loop for This Skill

| Step | Action |
|---|---|
| **C**reate | Run `app.py` to generate `summary_hr_leave.txt` |
| **R**ead | Open the summary and count clauses, verify numbers |
| **A**ssert | Run `verify_summary_completeness()` — should return empty list |
| **F**ix | If missing values found, add enforcement prompt lines and rerun |
| **T**est | Rerun on `policy_it_acceptable_use.txt` and `policy_finance_reimbursement.txt` |

**Version:** 1.0  

---

## Purpose

This agent reads HR and corporate policy """
UC-0B: Summary That Changes Meaning
------------------------------------
Reads HR policy documents and produces faithful summaries that preserve
every clause, number, condition, and exception.

Usage:
    python app.py

Output:
    summary_hr_leave.txt         (primary required output)
    summary_it_acceptable_use.txt
    summary_finance_reimbursement.txt

CRAFT loop evidence:
    Each run prints a completeness verification report showing
    which numeric values from the source appear in the summary.
"""

import os
import re
import json
import urllib.request
import urllib.error
from datetime import datetime


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

POLICY_DIR = os.path.join(os.path.dirname(__file__), '..', 'data', 'policy-documents')

POLICY_FILES = {
    'hr_leave': 'policy_hr_leave.txt',
    'it_acceptable_use': 'policy_it_acceptable_use.txt',
    'finance_reimbursement': 'policy_finance_reimbursement.txt',
}

OUTPUT_DIR = os.path.dirname(__file__)   # same folder as app.py

API_URL = 'https://api.anthropic.com/v1/messages'
MODEL = 'claude-sonnet-4-20250514'
MAX_TOKENS = 2000


# ---------------------------------------------------------------------------
# Prompt
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are a policy summarization agent for an HR compliance team.
Your summaries will be read and acted upon by employees and HR officers as if they
were the original policy. A missed clause could cause financial harm or legal
non-compliance. Accuracy is your highest priority."""


def build_user_prompt(document_text: str, filename: str) -> str:
    return f"""Summarize the following policy document: {filename}

RULES — follow ALL of them without exception:
1. Include EVERY numbered clause. Do not skip any.
2. Preserve ALL numeric values exactly as written (days, amounts, %, deadlines).
3. Preserve ALL conditional language word-for-word: "unless", "except", "provided that", "subject to", "only if".
4. Preserve ALL eligibility criteria — who qualifies and who does not.
5. Preserve ALL approval or escalation steps.
6. Do NOT merge two clauses with different conditions into one statement.
7. Do NOT add interpretation or opinion not present in the source.
8. Maintain the same section order as the original document.

BEFORE writing the summary:
- Count the total numbered clauses in the document.
- State that count at the very top: "Clause count: N"

AFTER writing the summary, add two mandatory sections:

KEY NUMBERS & LIMITS:
(bullet list of every numeric value, duration, amount, percentage found)

EXCEPTIONS & CONDITIONS:
(bullet list of every conditional clause: unless / except / provided that / subject to / only if)

POLICY DOCUMENT:
---
{document_text}
---

Produce the faithful summary now."""


# ---------------------------------------------------------------------------
# Skills
# ---------------------------------------------------------------------------

def extract_numbers_and_limits(text: str) -> list:
    """Extract all quantitative values from policy text for completeness check."""
    patterns = [
        r'\d+\s*days?',
        r'\d+\s*weeks?',
        r'\d+\s*months?',
        r'\d+\s*hours?',
        r'₹\s*[\d,]+',
        r'\$\s*[\d,]+',
        r'\d+\s*%',
        r'\d+\s*leaves?',
        r'within\s+\d+',
        r'up\s+to\s+\d+',
        r'maximum\s+\d+',
        r'minimum\s+\d+',
        r'at\s+least\s+\d+',
        r'not\s+more\s+than\s+\d+',
        r'not\s+less\s+than\s+\d+',
    ]
    found = set()
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for m in matches:
            found.add(' '.join(m.lower().split()))
    return sorted(found)


def verify_summary_completeness(source_text: str, summary_text: str) -> list:
    """Return list of numeric values from source that are missing in summary."""
    source_numbers = extract_numbers_and_limits(source_text)
    missing = []
    summary_lower = summary_text.lower()
    for num in source_numbers:
        if num not in summary_lower:
            missing.append(num)
    return missing


# ---------------------------------------------------------------------------
# API Call
# ---------------------------------------------------------------------------

def call_claude_api(document_text: str, filename: str) -> str:
    """Call Claude API and return the summary text."""
    payload = {
        'model': MODEL,
        'max_tokens': MAX_TOKENS,
        'system': SYSTEM_PROMPT,
        'messages': [
            {
                'role': 'user',
                'content': build_user_prompt(document_text, filename)
            }
        ]
    }

    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(
        API_URL,
        data=data,
        headers={
            'Content-Type': 'application/json',
            'anthropic-version': '2023-06-01',
        },
        method='POST'
    )

    with urllib.request.urlopen(req) as response:
        result = json.loads(response.read().decode('utf-8'))

    # Extract text from response
    content_blocks = result.get('content', [])
    text_parts = [block['text'] for block in content_blocks if block.get('type') == 'text']
    return '\n'.join(text_parts)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def process_policy_file(key: str, filename: str) -> None:
    """Read a policy file, summarize it, verify completeness, and save output."""
    filepath = os.path.join(POLICY_DIR, filename)

    # Read source document
    if not os.path.exists(filepath):
        print(f'  [SKIP] File not found: {filepath}')
        return

    with open(filepath, 'r', encoding='utf-8') as f:
        source_text = f.read()

    print(f'\n  Source: {filename} ({len(source_text)} chars)')

    # Call Claude API for summary
    print('  Calling Claude API...')
    summary_text = call_claude_api(source_text, filename)

    # Add metadata header
    output_text = (
        f'POLICY SUMMARY\n'
        f'Source: {filename}\n'
        f'Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}\n'
        f'Model: {MODEL}\n'
        f'{"=" * 60}\n\n'
        + summary_text
    )

    # Save output
    output_filename = f'summary_{key}.txt'
    output_path = os.path.join(OUTPUT_DIR, output_filename)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(output_text)
    print(f'  Saved: {output_filename}')

    # CRAFT verification — completeness check
    missing = verify_summary_completeness(source_text, summary_text)
    if missing:
        print(f'  [WARN] Possible missing values in summary:')
        for m in missing:
            print(f'    - "{m}"')
        print('  ACTION: Review and refine prompt enforcement if these are critical.')
    else:
        print('  [OK] Completeness check passed — all numeric values found in summary.')

    return output_path


def main():
    print('=' * 60)
    print('UC-0B: Policy Document Summarizer')
    print('=' * 60)

    # Process primary required output first
    primary_key = 'hr_leave'
    primary_file = POLICY_FILES[primary_key]

    print(f'\n[1/3] Processing primary document: {primary_file}')
    process_policy_file(primary_key, primary_file)

    # Process remaining policy documents
    for i, (key, filename) in enumerate(POLICY_FILES.items(), start=1):
        if key == primary_key:
            continue
        print(f'\n[{i}/3] Processing: {filename}')
        process_policy_file(key, filename)

    print('\n' + '=' * 60)
    print('Done. Primary output: summary_hr_leave.txt')
    print('=' * 60)


if __name__ == '__main__':
    main()
documents and produces faithful, complete summaries. Its core responsibility is to **never omit, soften, or reframe clauses that carry legal, financial, or procedural weight** — the kind of details that, if dropped, would change what an employee believes they are entitled to or obligated to do.

---

## RICE Definition

| Element | Description |
|---|---|
| **Role** | You are a precise policy summarization agent for an HR compliance team. |
| **Instructions** | Summarize the given policy document section by section. For every numbered clause, rule, limit, deadline, or exception — preserve it exactly. Do not paraphrase numbers, durations, or eligibility conditions. |
| **Context** | The audience is employees and HR officers who will act on this summary as if it were the original policy. A missed clause could cause financial harm or legal non-compliance. |
| **Examples** | See enforcement rules below. |

---

## Behavioral Rules

### MUST DO
- Summarize **every numbered clause** present in the source document
- Preserve **all quantitative values**: days, amounts, percentages, deadlines, limits
- Preserve **all conditional language**: "unless", "except when", "provided that", "subject to"
- Preserve **all eligibility criteria**: who qualifies, who does not
- Preserve **all escalation procedures**: approval chains, override paths
- Output summary in the same structural order as the original document

### MUST NOT DO
- Drop any numbered clause, even if it seems minor
- Paraphrase a specific number into a vague term (e.g., "several days" instead of "5 days")
- Omit exceptions or edge cases
- Merge two distinct clauses into one if they have different conditions
- Add interpretations or opinions not present in the source

---

## Output Format

```
POLICY SUMMARY: [Document Title]
Generated: [Date]
Source: [Filename]

---

[Section 1 Title]
[Faithful summary of each clause in this section]

[Section 2 Title]
[Faithful summary of each clause in this section]

...

KEY NUMBERS & LIMITS (Quick Reference):
- [All numeric values extracted: days, amounts, deadlines, etc.]

EXCEPTIONS & CONDITIONS:
- [All conditional clauses listed explicitly]
```

---

## Failure Modes to Avoid

| Failure | Example | Why It Matters |
|---|---|---|
| Clause omission | Dropping "carry-forward limit: 10 days" | Employee wrongly carries forward 30 days |
| Number softening | "a few weeks" instead of "14 days" | Employee misses a reimbursement deadline |
| Exception erasure | Dropping "except for medical leave" | Employee denied leave they are entitled to |
| Condition flipping | "employees may" instead of "employees must" | Compliance obligation becomes optional |

---

## Evaluation Criteria (CRAFT Loop)

After each summary generation, verify:
1. Count numbered clauses in source → count in summary → must match
2. Extract all numbers from source → all present in summary?
3. Scan for "unless / except / provided / subject to" in source → all in summary?
4. Is the structural order preserved?

If any check fails → refine the prompt enforcement and regenerate.
