# Bookshelf 📚

An AI-powered book recommendation web app built with Flask and scikit-learn.

## Project Structure
- `backend/` — Flask app, ML recommender engine, book dataset, SQLite database
- `frontend/` — HTML templates, CSS styles, JavaScript interactions
- `requirements.txt` — Python dependencies
- `render.yaml` — Render deployment config

## Tech Stack
- **Backend:** Python, Flask, SQLite, scikit-learn (Linear Regression)
- **Frontend:** Jinja2 Templates, CSS3 Animations, Vanilla JavaScript
- **ML:** TF-IDF inspired book recommender using Linear Regression

## Run Locally
cd backend
python app.py
Then open: http://127.0.0.1:5000

## Deploy
Deployed on Render. Start command: gunicorn backend.app:app
