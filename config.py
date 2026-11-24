import os

class Config:
    # flash() needs a secret key; this default is for local/dev runs only.
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-affiliate-reels-secret'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
                              'sqlite:///' + os.path.join(os.path.abspath(os.path.dirname(__file__)), 'app.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')
