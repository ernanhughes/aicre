# Five-minute demonstration

1. Launch (`docker compose up --build` or `./start-demo.sh`) and open
   http://127.0.0.1:8000/app/.
2. Press **Start Demonstration** — you are signed in as Editor with
   temporary identities. Use the role selector to switch identity.
3. Open **Assessments**. Three curated cases are preloaded:
   - *Demo: Employer recruitment* (draft — run it yourself),
   - *Demo: Missing evidence abstention* (awaiting evidence),
   - *Demo: Approved recruitment example* (approved HIGH_RISK).
4. Open the approved example: dossier → result → **Decision trace**
   (versioned rules, resolved citations) → **Audit history**.
5. As Analyst, verify or reject a fact proposal (switch role above).
   As Reviewer, approve or reject the classification.
6. Open **Evaluation Lab** (28/28 regression, 21/24 development matches,
   blocked R02), **Cost Explorer** ($0.00551 calculated token value, not an
   invoice), **External Projects** (prepared only, no verdicts),
   **Engineering** and **Security & Audit**.

The [guided tour](assessment-workflow.md) in the app walks the same path.
