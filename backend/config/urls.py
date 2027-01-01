from django.conf import settings
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('api/', include('core.urls')),
]

# The admin site can read everyone's data, so it exists only in development.
if settings.DEBUG:
    urlpatterns.append(path('admin/', admin.site.urls))
