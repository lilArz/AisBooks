from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.generic import ListView, DetailView, TemplateView
from django.db.models import Q
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib import messages
from django.db import models  # Добавь эту строку!
from django.db.models import Count, Avg  # Или добавь здесь

from .models import Book, Genre, UserBookRelation, UserProfile


def get_user_profile_safe(user):
    """Безопасное получение профиля"""
    if not user.is_authenticated:
        return None
    profile, _ = UserProfile.objects.get_or_create(user=user)
    return profile


def register_view(request):
    """Регистрация нового пользователя"""
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Катталуу ийгиликтүү бүттү!')
            return redirect('home')
    else:
        form = UserCreationForm()
    
    return render(request, 'registration/register.html', {'form': form})


class HomeView(TemplateView):
    """Главная страница с рекомендациями"""
    template_name = 'library/home.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Берем случайные популярные книги
        import random
        all_books = list(Book.objects.all())
        
        if len(all_books) >= 30:
            featured_books = random.sample(all_books, 30)
        else:
            featured_books = all_books
        
        context['featured_books'] = featured_books
        context['genres'] = Genre.objects.all()[:10]
        
        # Добавляем специальные подборки
        context['fantasy_books'] = Book.objects.filter(
            genres__name__icontains='fantasy'
        )[:6] or featured_books[:6]
        
        context['selfhelp_books'] = Book.objects.filter(
            genres__name__icontains='self-help'
        )[:6] or featured_books[6:12]
        
        return context


class BookListView(ListView):
    """Список всех книг"""
    model = Book
    template_name = 'library/book_list.html'
    paginate_by = 10
    context_object_name = 'books'
    
    def get_queryset(self):
        queryset = Book.objects.all().prefetch_related('genres')
        
        # Фильтр по жанру
        genre_slug = self.request.GET.get('genre')
        if genre_slug:
            genre = get_object_or_404(Genre, slug=genre_slug)
            queryset = queryset.filter(genres=genre)
        
        # Поиск
        search_query = self.request.GET.get('q')
        if search_query:
            queryset = queryset.filter(
                Q(title__icontains=search_query) |
                Q(author__icontains=search_query) |
                Q(description__icontains=search_query)
            )
        
        # Сортировка
        sort = self.request.GET.get('sort', 'newest')
        if sort == 'price-low':
            queryset = queryset.order_by('price')
        elif sort == 'price-high':
            queryset = queryset.order_by('-price')
        elif sort == 'title':
            queryset = queryset.order_by('title')
        elif sort == 'popular':
            # Сортируем по количеству избранного
            queryset = queryset.annotate(
                favorites_count=models.Count('user_relations__is_favorite', filter=models.Q(user_relations__is_favorite=True))
            ).order_by('-favorites_count', '-created_at')
        else:  # newest
            queryset = queryset.order_by('-created_at')
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Импортируем models внутри функции если нужно
        from django.db.models import Count, Avg
        
        # Жанры с количеством книг
        context['genres'] = Genre.objects.annotate(
            book_count=Count('books')
        ).order_by('-book_count')
        
        # Средняя цена книг
        context['avg_price'] = Book.objects.aggregate(
            avg_price=Avg('price')
        )['avg_price'] or 0
        
        # ID избранных книг пользователя
        if self.request.user.is_authenticated:
            user_profile = get_user_profile_safe(self.request.user)
            if user_profile:
                favorite_ids = UserBookRelation.objects.filter(
                    user_profile=user_profile,
                    is_favorite=True
                ).values_list('book_id', flat=True)
                context['favorite_ids'] = list(favorite_ids)
            else:
                context['favorite_ids'] = []
        else:
            context['favorite_ids'] = []
        
        # Передаем текущие параметры фильтрации
        context['current_genre'] = self.request.GET.get('genre', '')
        context['current_sort'] = self.request.GET.get('sort', 'newest')
        context['current_query'] = self.request.GET.get('q', '')
        
        return context

class BookDetailView(DetailView):
    """Детальная страница книги"""
    model = Book
    template_name = 'library/book_detail.html'
    context_object_name = 'book'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        book = self.object
        
        # Проверяем, в избранном ли у пользователя
        if self.request.user.is_authenticated:
            user_profile = get_user_profile_safe(self.request.user)
            if user_profile:
                relation = UserBookRelation.objects.filter(
                    user_profile=user_profile,
                    book=book
                ).first()
                context['is_favorite'] = relation.is_favorite if relation else False
                context['user_rating'] = relation.rating if relation else None
                context['user_review'] = relation.review if relation else None
            else:
                context['is_favorite'] = False
                context['user_rating'] = None
                context['user_review'] = None
        else:
            context['is_favorite'] = False
            context['user_rating'] = None
            context['user_review'] = None
        
        # Похожие книги
        context['similar_books'] = Book.objects.filter(
            genres__in=book.genres.all()
        ).exclude(id=book.id).distinct()[:4]
        
        # Отзывы других пользователей
        context['reviews'] = UserBookRelation.objects.filter(
            book=book,
            review__isnull=False
        ).exclude(review='').select_related('user_profile__user')[:10]
        
        return context


class SearchView(TemplateView):
    """Страница поиска"""
    template_name = 'library/search.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['query'] = self.request.GET.get('q', '')
        return context


@login_required
def favorites_view(request):
    """Страница избранного"""
    user_profile = get_user_profile_safe(request.user)
    favorite_relations = UserBookRelation.objects.filter(
        user_profile=user_profile,
        is_favorite=True
    ).select_related('book')
    
    return render(request, 'library/favorites.html', {
        'favorites': favorite_relations
    })


@login_required
def profile_view(request):
    """Личный кабинет"""
    user_profile = get_user_profile_safe(request.user)
    user_reviews = UserBookRelation.objects.filter(
        user_profile=user_profile,
        review__isnull=False
    ).exclude(review='').select_related('book')
    
    return render(request, 'library/profile.html', {
        'profile': user_profile,
        'reviews': user_reviews
    })

class GenreBooksView(ListView):
    """Книги по жанрам"""
    model = Book
    template_name = 'library/genre_books.html'
    paginate_by = 12
    
    def get_queryset(self):
        genre_slug = self.kwargs.get('slug')
        self.genre = get_object_or_404(Genre, slug=genre_slug)
        return Book.objects.filter(genres=self.genre)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['genre'] = self.genre
        context['popular_genres'] = Genre.objects.all()[:10]
        return context

@login_required
def profile_view(request):
    """Личный кабинет"""
    user_profile = get_user_profile_safe(request.user)
    
    # Отзывы пользователя
    user_reviews = UserBookRelation.objects.filter(
        user_profile=user_profile,
        review__isnull=False
    ).exclude(review='').select_related('book').order_by('-created_at')
    
    # Избранные книги
    favorites = UserBookRelation.objects.filter(
        user_profile=user_profile,
        is_favorite=True
    ).select_related('book')
    
    return render(request, 'library/profile.html', {
        'profile': user_profile,
        'reviews': user_reviews,
        'favorites': favorites,
        'reviews_count': user_reviews.count(),
        'favorites_count': favorites.count(),
    })