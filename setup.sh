#!/bin/bash
# setup.sh — one-time setup + launch

echo "Setting up Conversational AI Interaction Evaluator..."

# Copy env if not exists
if [ ! -f backend/.env ]; then
  cp .env.example backend/.env
  echo "Created backend/.env — add your Groq API key to it."
fi

# Install Python deps
echo "Installing Python dependencies..."
cd backend
pip install -r requirements.txt --quiet

echo ""
echo "Setup complete. Starting server..."
echo "Open http://localhost:5000 in your browser."
echo ""
python app.py
