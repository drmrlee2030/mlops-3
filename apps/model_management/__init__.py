#apps/model_management/__init__.py
from flask import Blueprint
model_management = Blueprint('model_management', __name__, template_folder='templates')

from . import views  # views.py import해서 라우팅 등록