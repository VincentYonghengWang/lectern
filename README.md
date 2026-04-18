# LectureForge

Slide-first lecture video generator for hackathon demos. The app supports a zero-key `MOCK_MODE` that still renders a real composited MP4 from the user's uploaded slides.

## Run locally

### Backend

```bash
cd /Users/yongheng8tb/Downloads/Beta_Fund_iHealth_Hackathon_20260418
source .venv/bin/activate
cp backend/.env.example backend/.env
uvicorn main:app --reload --app-dir backend
```

### Frontend

```bash
cd /Users/yongheng8tb/Downloads/Beta_Fund_iHealth_Hackathon_20260418/frontend
npm install
npm run dev
```
