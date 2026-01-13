from django.urls import path
from .views import GenerateTimeTableView

urlpatterns = [
    path('generate-timetable/', GenerateTimeTableView.as_view(), name='generate-timetable'),
]
