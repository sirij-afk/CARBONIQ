# CARBONIQ
Python + Streamlit academic demonstration of industrial carbon tracking.

## Run
```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

## Free Streamlit Community Cloud deployment
1. Upload `app.py` and `requirements.txt` to a GitHub repository.
2. Open https://share.streamlit.io/ and sign in with GitHub.
3. Create app; select repository, `main` branch, and `app.py`.
4. Click Deploy.

## Notes
The app seeds sample factory data on first launch. Default factors (0.82 kg CO2e/kWh electricity and 2.68 kg CO2e/litre diesel) are illustrative only, not verified official factors. Replace them with verified factors appropriate to geography, year, fuel and accounting boundary before real-world use. This is not an audited inventory or regulatory compliance tool. SQLite cloud storage may reset on redeployment/restart; this is a demonstration, not production hosting.
