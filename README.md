# RubricOrbit
Compare AI responses side by side and review model-generated scores for accuracy, relevance, clarity, completeness and instruction following. Scores can be wrong.

## Streamlit Community Cloud
Use app.py as the entry point and keep requirements.txt and both CSS files alongside it. Start with the fixed sample. Keep live deployments private for trusted testers. Add GROQ_API_KEY only through Streamlit Secrets to enable live requests. All live visitors share the configured quota. There is no per-user quota enforcement.

## Data
History is kept in Streamlit session state and can disappear on reload. Live requests send the question and up to eight previous turns per model to Groq. The judge receives the answer and context. Avoid sensitive data.

## Local development
Install dependencies with `python -m pip install -r requirements.txt`, run offline tests with `python -m unittest`, then start with `python -m streamlit run app.py`.
