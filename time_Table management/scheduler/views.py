from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .solver import TimeTableSolver

class GenerateTimeTableView(APIView):
    def post(self, request):
        data = request.data
        
        # New Schema Validation
        # We expect 'batches', 'faculty', 'time_config' broadly.
        required_keys = ['batches', 'faculty', 'courses', 'time_config']
        missing = [k for k in required_keys if k not in data]
        
        if missing:
             return Response(
                {"error": f"Missing required fields: {', '.join(missing)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

        solver = TimeTableSolver(data)
        result = solver.solve()

        if result is not None:
            return Response({"status": "success", "schedule": result}, status=status.HTTP_200_OK)
        else:
            return Response(
                {"status": "failure", "message": "No feasible schedule found with given constraints."},
                status=status.HTTP_422_UNPROCESSABLE_ENTITY
            )
