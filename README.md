# QuickNotes

A small, simple note-taking app. Sign up, log in, and jot things down.

## Features
- Account sign-up and login
- Create and view personal notes
- Search across your notes

## Running locally

```bash
pip install -r requirements.txt
python app.py
```

The app runs on `http://localhost:5000`.

## Deploying

This repo includes a `Procfile` and `render.yaml` for quick deployment on Render,
or it can run on any host that supports Python/Flask (gunicorn entrypoint: `app:app`).

## Demo accounts

| username | password |
|----------|----------|
| demo     | demo123  |
| admin    | admin123 |
