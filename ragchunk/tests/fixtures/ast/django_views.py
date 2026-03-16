from django.urls import path
from django.db import models
from django.http import JsonResponse

# Django view function
def user_list(request):
    return JsonResponse({'users': []})

# Django class-based view
class UserDetailView:
    def get(self, request, user_id):
        return JsonResponse({'user_id': user_id})

# URL patterns
urlpatterns = [
    path('api/users', user_list, name='user-list'),
    path('api/users/<int:user_id>', UserDetailView.as_view(), name='user-detail'),
]

# Django model
class User(models.Model):
    username = models.CharField(max_length=100)
    email = models.EmailField()

    class Meta:
        db_table = 'users'

