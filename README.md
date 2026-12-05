# City Pollution Intelligence — Streamlit Capstone Project

A Python + Streamlit website that accepts a city name and displays air-quality information, including US AQI, European AQI, PM2.5, PM10, ozone, nitrogen dioxide, sulphur dioxide and carbon monoxide. It also charts hourly values and generates automated explanations.

## Features
- Search cities worldwide by name
- Resolve city names to coordinates
- Retrieve current and hourly air-quality data
- Display US AQI and European AQI
- Display common pollutant concentrations
- Plot the next 24 hours of selected metrics
- Rule-based automated pollution assistant with explainable thresholds
- Responsive Streamlit layout

## Data source
The project uses the free Open-Meteo Geocoding API and Air Quality API. No API key is required for this educational use. The API data is model-based and may not match a physical monitoring station exactly.

## Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this project folder.
3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Start the website:

   ```bash
   streamlit run app.py
   ```

## Deploy to Streamlit Community Cloud
1. Create a GitHub repository.
2. Upload `app.py`, `requirements.txt`, `README.md`, and `.gitignore` to the repository's **main** branch.
3. Open https://share.streamlit.io/ and sign in with GitHub.
4. Choose **Create app**, select your repository, branch `main`, and main file path `app.py`.
5. Deploy. Streamlit Cloud installs the packages from `requirements.txt`.

## About the automation
The current assistant is a transparent, rule-based automated analysis engine, not a generative AI chatbot. It interprets AQI and pollutant thresholds to produce short explanations. This keeps the project fully Python-based and avoids requiring a paid API key. If the project rubric specifically requires a generative AI model, an LLM API integration can be added as a separate optional feature.

## Important note
This is an educational project, not a certified pollution-monitoring or medical advice system. AQI systems vary by country. For official decisions, check your local pollution-control authority.
