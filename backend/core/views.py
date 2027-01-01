from rest_framework import viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import Affirmation, Entry
from .serializers import AffirmationSerializer, EntrySerializer, GoalSerializer


@api_view(['GET'])
@permission_classes([AllowAny])
def health(request):
    """Simple check that the API is up (used by Render and the launcher)."""
    return Response({'status': 'ok', 'app': 'KaupPilot'})


class GoalViewSet(viewsets.ModelViewSet):
    serializer_class = GoalSerializer

    def get_queryset(self):
        return self.request.user.goals.prefetch_related('entries')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=['post'])
    def log(self, request, pk=None):
        """Save a day's value. Logging the same day again replaces it."""
        goal = self.get_object()
        serializer = EntrySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        Entry.objects.update_or_create(goal=goal, date=data.pop('date'), defaults=data)
        return Response(self.get_serializer(self.get_object()).data)


@api_view(['GET', 'PUT'])
def affirmation(request, date):
    """The signed-in person's affirmation for one day; text is '' when unset."""
    if request.method == 'PUT':
        serializer = AffirmationSerializer(data={'date': date, 'text': request.data.get('text')})
        serializer.is_valid(raise_exception=True)
        Affirmation.objects.update_or_create(
            user=request.user, date=date, defaults={'text': serializer.validated_data['text']}
        )
        return Response(serializer.data)
    found = request.user.affirmations.filter(date=date).first()
    return Response({'date': date, 'text': found.text if found else ''})
