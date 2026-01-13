from django.urls import path
from .views import SyllabusUploadView, SyllabusStatusView

urlpatterns = [
    path('generate/', SyllabusUploadView.as_view(), name='syllabus-generate'),
    # path('status/<int:upload_id>/', SyllabusStatusView.as_view(), name='syllabus-status'),
]
