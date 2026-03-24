# UC-0A Completion TODO
Track progress to production-ready classifier + Git PR for Nasscom certificate.

## [✅] 1. Setup Project Structure ✅
- [✅] Create `requirements.txt`
- [✅] Create `./data/city-test-files/test_pune.csv` (15 samples)
- [✅] Create `./data/city-test-files/test_hyderabad.csv` (15 samples)

## [✅] 2. Enhance classifier.py ✅
- [✅] Update DATA_DIR to `./data`
- [✅] Add python-dotenv for ANTHROPIC_API_KEY
- [✅] Switch to anthropic client library (better than urllib)

## [✅] 3. Test Pipeline (partial) ✅
- [✅] `pip install -r requirements.txt`
- [ ] Set ANTHROPIC_API_KEY in .env (cp .env.example .env; edit key)
- [ ] `python3 classifier.py` → Verify results_*.csv + zero validation issues

## [ ] 4. Git + PR
- [ ] `git init`, add files, commit
- [ ] Create branch `blackboxai/uc-0a-completion`
- [ ] `git push -u origin blackboxai/uc-0a-completion`
- [ ] `gh pr create` → Ready for review/certificate

## [ ] 5. Demo
- Run classification on test data
- Show sample results CSV + validation report

