import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "settings.local")
application = get_wsgi_application()

from whitenoise import WhiteNoise
application = WhiteNoise(application, root=r"D:\Projects\docflow-ai\backend\staticfiles", prefix="static/")
