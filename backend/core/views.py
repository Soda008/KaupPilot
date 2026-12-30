from rest_framework.decorators import api_view
from rest_framework.response import Response


@api_view(['GET'])
def health(request):
    """Simple check that the API is up (used by Render and the launcher)."""
    return Response({'status': 'ok', 'app': 'KaupPilot'})
