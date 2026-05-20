from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('bot.urls')), # ВОТ ЗДЕСЬ ДОЛЖНА БЫТЬ ТОЧКА
]
