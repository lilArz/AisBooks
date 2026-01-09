from django.contrib import admin
from .models import Genre, Book, UserProfile, UserBookRelation, ReadingSession


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'published_date')
    list_filter = ('genres', 'language')
    search_fields = ('title', 'author', 'external_api_id')


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'preferred_language')


@admin.register(UserBookRelation)
class UserBookRelationAdmin(admin.ModelAdmin):
    list_display = ('user_profile', 'book', 'is_favorite', 'rating', 'created_at')
    list_filter = ('is_favorite', 'rating')


@admin.register(ReadingSession)
class ReadingSessionAdmin(admin.ModelAdmin):
    list_display = ('user', 'book', 'pages_read', 'start_time')