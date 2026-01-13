from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import SyllabusUpload
from .tasks import process_syllabus_upload

class SyllabusUploadView(APIView):
    def post(self, request):
        try:
            data = request.data
            if not data:
                return Response({"error": "No JSON data provided"}, status=status.HTTP_400_BAD_REQUEST)
            
            # Create upload record with JSON data
            upload = SyllabusUpload.objects.create(raw_content=data)
            
            # Execute Synchronously (Direct Call) to ensure immediate result
            # We bypass Celery .delay() to strictly wait for completion
            process_syllabus_upload(upload.id)
            
            # Refresh to get updated status/result
            upload.refresh_from_db()
            
            if upload.status == 'completed':
                 result_data = upload.result if isinstance(upload.result, dict) else {}
                 response_data = {
                    "status": "success",
                    "courseId": str(upload.id),
                    "generatedAt": upload.uploaded_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "totalWeeks": result_data.get("lessonPlan", [])[-1]["week"] if result_data.get("lessonPlan") else 0,
                    "totalSessions": len(result_data.get("lessonPlan", [])),
                    "lessonPlan": result_data.get("lessonPlan", []),
                    "summary": result_data.get("summary", {})
                }
                 return Response(response_data, status=status.HTTP_201_CREATED)

            elif upload.status == 'failed':
                 return Response({
                     "status": "failed", 
                     "error": upload.result
                 }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            # Fallback (should rarely happen if sync call works)
            return Response({
                "upload_id": upload.id, 
                "status": upload.status,
                "message": "Processing finished but status is not completed/failed."
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class SyllabusStatusView(APIView):
    def get(self, request, upload_id):
        try:
            upload = SyllabusUpload.objects.get(id=upload_id)
            
            if upload.status == 'completed':
                result_data = upload.result if isinstance(upload.result, dict) else {}
                
                response_data = {
                    "status": "success",
                    "courseId": str(upload.id),
                    "generatedAt": upload.uploaded_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "totalWeeks": result_data.get("lessonPlan", [])[-1]["week"] if result_data.get("lessonPlan") else 0,
                    "totalSessions": len(result_data.get("lessonPlan", [])),
                    "lessonPlan": result_data.get("lessonPlan", []),
                    "summary": result_data.get("summary", {})
                }
                return Response(response_data, status=status.HTTP_200_OK)

            elif upload.status == 'failed':
                 return Response({
                     "status": "failed",
                     "error": upload.result
                 }, status=status.HTTP_200_OK) # Or 400? Keeping 200 for logical status check.
            
            else:
                # Pending/Processing
                return Response({
                    "status": upload.status,
                    "courseId": str(upload.id),
                    "uploaded_at": upload.uploaded_at
                }, status=status.HTTP_200_OK)
            
        except SyllabusUpload.DoesNotExist:
            return Response({"error": "Upload not found"}, status=status.HTTP_404_NOT_FOUND)
