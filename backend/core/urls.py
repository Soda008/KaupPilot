from datetime import date

from django.urls import include, path, register_converter
from rest_framework.routers import DefaultRouter

from . import auth, views


class DateConverter:
    regex = r'\d{4}-\d{2}-\d{2}'

    def to_python(self, value):
        return date.fromisoformat(value)  # ValueError means 404

    def to_url(self, value):
        return str(value)


register_converter(DateConverter, 'date')

router = DefaultRouter()
router.register('goals', views.GoalViewSet, basename='goal')

urlpatterns = [
    path('health/', views.health, name='health'),
    path('auth/signup/', auth.sign_up, name='signup'),
    path('auth/verify/', auth.verify_email, name='verify-email'),
    path('auth/login/', auth.login, name='login'),
    path('auth/forgot/', auth.forgot_password, name='forgot-password'),
    path('auth/reset/', auth.reset_password, name='reset-password'),
    path('auth/logout/', auth.logout, name='logout'),
    path('affirmations/<date:date>/', views.affirmation, name='affirmation'),
    path('', include(router.urls)),
]
