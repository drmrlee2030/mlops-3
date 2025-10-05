#apps/data_management/__init__.py
from flask import Blueprint

data_management = Blueprint('data_management', __name__, template_folder='templates')

from . import views  # views.py import해서 라우팅 등록
