from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from .views_frontend import (
    HomeView, 
    BookListView, 
    BookDetailView, 
    SearchView,
    GenreBooksView,  # Добавлено
    favorites_view,
    profile_view,
    register_view
)

# API роутер
router = DefaultRouter()
router.register(r'books', views.BookViewSet, basename='book')
router.register(r'genres', views.GenreViewSet, basename='genre')
router.register(r'book-relations', views.UserBookRelationViewSet, basename='book-relation')
router.register(r'profiles', views.UserProfileViewSet, basename='profile')

# URL patterns
urlpatterns = [
    # Frontend URLs
    path('', HomeView.as_view(), name='home'),
    path('books/', BookListView.as_view(), name='book_list'),
    path('books/<int:pk>/', BookDetailView.as_view(), name='book_detail'),
    path('search/', SearchView.as_view(), name='search'),
    path('genre/<slug:slug>/', GenreBooksView.as_view(), name='genre_books'),  # Добавлено
    path('favorites/', favorites_view, name='favorites'),
    path('profile/', profile_view, name='profile'),
    path('register/', register_view, name='register'),
    path('books/', BookListView.as_view(), name='book_list'),
    path('books/page/<int:page>/', BookListView.as_view(), name='book_list_paginated'),
    
    # API URLs
    path('api/', include(router.urls)),
    path('api/books/search/external/', views.BookViewSet.as_view({'get': 'search_external'}), name='search-external'),
]