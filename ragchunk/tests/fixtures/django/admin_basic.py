"""Basic Django admin for testing."""

from django.contrib import admin
from .models import User, Post


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    """User admin."""
    list_display = ['username', 'email', 'created_at']
    search_fields = ['username', 'email']


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    """Post admin."""
    list_display = ['title', 'author', 'published']
    list_filter = ['published']


# Alternative registration style
admin.site.register(User, UserAdmin)

