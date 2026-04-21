FROM python:3.10-slim

# Set up a new user named "user" with user ID 1000 (Required by Hugging Face)
RUN useradd -m -u 1000 user

# Switch to the "user" user
USER user
ENV PATH="/home/user/.local/bin:$PATH"

WORKDIR /app

# Copy the entire project with proper ownership
COPY --chown=user . /app

# Install dependencies
RUN pip install --no-cache-dir -r backend/requirements.txt

# Hugging Face MUST listen on port 7860
EXPOSE 7860

ENV FLASK_APP=backend/app.py
ENV FLASK_ENV=production

# Run the gunicorn server pointing to our flask app on port 7860
CMD ["gunicorn", "--chdir", "backend", "app:app", "-b", "0.0.0.0:7860"]
