# Referral Engine

This project is a referral system built with a **Python (FastAPI)** backend and a **React** frontend. It utilizes **PostgreSQL** for the database and **Redis** for caching/queueing.

## Project Structure

- `/backend`: The FastAPI backend application.
- `/frontend`: The React frontend application.
- `referral-engine-spec.md`: Detailed specifications and architecture for the system.

## Getting Started

### Backend Setup

1. Navigate to the backend directory: `cd backend`
2. Create and activate a virtual environment: `python -m venv venv` and `venv\Scripts\activate` (Windows)
3. Install dependencies from `requirements.txt`
4. Set up your `.env` file according to the instructions in the backend directory.
5. Run the FastAPI server: `uvicorn app.main:app --reload`

### Frontend Setup

1. Navigate to the frontend directory: `cd frontend`
2. Install dependencies: `npm install`
3. Run the development server: `npm run dev`

## Git Workflow
Make sure to check `.gitignore` files at the root, frontend, and backend levels. 
All IDE specific configs, log files, node_modules, and virtual environments should avoid being committed.
