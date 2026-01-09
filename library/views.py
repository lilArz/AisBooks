from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.filters import SearchFilter
from django_filters.rest_framework import DjangoFilterBackend
import requests

from django.shortcuts import get_object_or_404
from django.contrib.auth.models import User
from .models import Book, Genre, UserBookRelation, UserProfile
from .serializers import (
    BookSerializer,
    GenreSerializer,
    UserBookRelationSerializer,
    UserProfileSerializer,
)


def get_user_profile(user):
    """Безопасное получение профиля пользователя"""
    if not user.is_authenticated:
        return None
    profile, created = UserProfile.objects.get_or_create(user=user)
    return profile


class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.all()
    serializer_class = BookSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_fields = ['genres', 'language']
    search_fields = ['title', 'author', 'description']

    @action(detail=False, methods=['get'])
    def search_external(self, request):
        """Поиск книг через Google Books API и сохранение в базу"""
        query = request.query_params.get('q', '')
        if not query:
            return Response(
                {'error': 'Сураныч, издөө суроосу(n) киргизиңиз'},
                status=status.HTTP_400_BAD_REQUEST
            )

        google_api_url = (
            f'https://www.googleapis.com/books/v1/volumes'
            f'?q={query}&maxResults=20&langRestrict=ky'
        )
        response = requests.get(google_api_url)

        if response.status_code != 200:
            return Response(
                {'error': 'Google Books API катасы'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        data = response.json()
        saved_books = []
        existing_books = []

        for item in data.get('items', []):
            volume_info = item.get('volumeInfo', {})
            external_api_id = item.get('id')

            if not external_api_id:
                continue

            # Проверяем дубликаты
            existing_book = Book.objects.filter(
                external_api_id=external_api_id
            ).first()

            if existing_book:
                existing_books.append(existing_book.id)
                continue

            book = Book.objects.create(
                title=volume_info.get('title', 'Аталыш жок'),
                author=', '.join(volume_info.get('authors', ['Автор жок'])),
                description=volume_info.get('description', ''),
                cover_image=volume_info.get('imageLinks', {}).get('thumbnail', ''),
                external_api_id=external_api_id,
                published_date=volume_info.get('publishedDate', ''),
                page_count=volume_info.get('pageCount') or 0,
                language='ky'
            )

            # Жанры
            categories = volume_info.get('categories', [])
            for category_name in categories[:3]:
                if category_name:
                    genre, _ = Genre.objects.get_or_create(
                        name=category_name[:100],
                        defaults={'slug': category_name.lower().replace(' ', '-')}
                    )
                    book.genres.add(genre)

            saved_books.append(book.id)

        result = {
            'query': query,
            'saved_new_books': saved_books,
            'existing_books': existing_books,
            'total_found': len(data.get('items', []))
        }

        if saved_books or existing_books:
            books = Book.objects.filter(
                id__in=saved_books + existing_books
            )
            serializer = self.get_serializer(books, many=True)
            result['books'] = serializer.data

        return Response(result)

    @action(detail=True, methods=['post', 'delete'])
    def favorite(self, request, pk=None):
        """Добавить / удалить книгу из избранного"""
        if not request.user.is_authenticated:
            return Response(
                {'error': 'Сураныч, кириңиз'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        book = self.get_object()
        user_profile = get_user_profile(request.user)

        if not user_profile:
            return Response(
                {'error': 'Профиль табылган жок'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if request.method == 'POST':
            relation, created = UserBookRelation.objects.get_or_create(
                user_profile=user_profile,
                book=book,
                defaults={'is_favorite': True}
            )
            if not created:
                relation.is_favorite = True
                relation.save()

            return Response({'status': 'Китеп тандалмага кошулду'})

        # DELETE
        relation = UserBookRelation.objects.filter(
            user_profile=user_profile,
            book=book
        ).first()

        if relation:
            relation.is_favorite = False
            relation.save()
            return Response({'status': 'Китеп тандалмадан алынды'})

        return Response(
            {'error': 'Байланыш табылган жок'},
            status=status.HTTP_404_NOT_FOUND
        )

    @action(detail=True, methods=['post'])
    def review(self, request, pk=None):
        """Оставить отзыв и рейтинг"""
        if not request.user.is_authenticated:
            return Response(
                {'error': 'Сураныч, кириңиз'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        book = self.get_object()
        user_profile = get_user_profile(request.user)

        if not user_profile:
            return Response(
                {'error': 'Профиль табылган жок'},
                status=status.HTTP_400_BAD_REQUEST
            )

        rating = request.data.get('rating')
        review_text = request.data.get('review', '')

        relation, _ = UserBookRelation.objects.get_or_create(
            user_profile=user_profile,
            book=book
        )

        if rating:
            relation.rating = rating
        if review_text:
            relation.review = review_text

        relation.save()
        serializer = UserBookRelationSerializer(relation)
        return Response(serializer.data)


class GenreViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Genre.objects.all()
    serializer_class = GenreSerializer


class UserBookRelationViewSet(viewsets.ModelViewSet):
    serializer_class = UserBookRelationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user_profile = get_user_profile(self.request.user)
        if not user_profile:
            return UserBookRelation.objects.none()
        return UserBookRelation.objects.filter(user_profile=user_profile)

    def perform_create(self, serializer):
        user_profile = get_user_profile(self.request.user)
        if user_profile:
            serializer.save(user_profile=user_profile)


class UserProfileViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user_profile = get_user_profile(self.request.user)
        if user_profile:
            return UserProfile.objects.filter(id=user_profile.id)
        return UserProfile.objects.none()

    @action(detail=False, methods=['get'])
    def my_favorites(self, request):
        """Получить мои избранные книги"""
        user_profile = get_user_profile(request.user)
        if not user_profile:
            return Response(
                {'error': 'Профиль табылган жок'},
                status=status.HTTP_400_BAD_REQUEST
            )

        favorite_relations = UserBookRelation.objects.filter(
            user_profile=user_profile,
            is_favorite=True
        )
        serializer = UserBookRelationSerializer(
            favorite_relations,
            many=True
        )
        return Response(serializer.data)
    
from .models import Cart, CartItem, Order, OrderItem
from .serializers import CartSerializer, CartItemSerializer, ReviewSerializer

# ... после существующих ViewSets ...

class CartViewSet(viewsets.ModelViewSet):
    """Корзина пользователя"""
    serializer_class = CartSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Cart.objects.filter(user=self.request.user)

    @action(detail=False, methods=['post'])
    def add_item(self, request):
        """Добавить книгу в корзину"""
        book_id = request.data.get('book_id')
        quantity = int(request.data.get('quantity', 1))

        if not book_id:
            return Response(
                {'error': 'Китеп ID табылган жок'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            book = Book.objects.get(id=book_id)
        except Book.DoesNotExist:
            return Response(
                {'error': 'Китеп табылган жок'},
                status=status.HTTP_404_NOT_FOUND
            )

        cart, _ = Cart.objects.get_or_create(user=request.user)
        cart_item, created = CartItem.objects.get_or_create(
            cart=cart,
            book=book,
            defaults={'quantity': quantity}
        )

        if not created:
            cart_item.quantity += quantity
            cart_item.save()

        serializer = CartItemSerializer(cart_item)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'])
    def checkout(self, request):
        """Оформить заказ из корзины"""
        cart = Cart.objects.filter(user=request.user).first()
        
        if not cart or cart.items.count() == 0:
            return Response(
                {'error': 'Корзина бош'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Создаем заказ
        order = Order.objects.create(
            user=request.user,
            order_number=f"ORD-{int(time.time())}",
            total_amount=cart.total_price(),
            status='pending'
        )

        # Переносим товары в заказ
        for cart_item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                book=cart_item.book,
                price=cart_item.book.price,
                quantity=cart_item.quantity
            )

        # Очищаем корзину
        cart.items.all().delete()

        return Response({
            'message': 'Заказ түзүлдү',
            'order_number': order.order_number,
            'total_amount': order.total_amount
        })


class ReviewViewSet(viewsets.ModelViewSet):
    """Отзывы на книги"""
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        # Возвращаем только отзывы с текстом
        return UserBookRelation.objects.filter(
            review__isnull=False
        ).exclude(review='').order_by('-created_at')

    def perform_create(self, serializer):
        # Автоматически привязываем к профилю пользователя
        user_profile, _ = UserProfile.objects.get_or_create(user=self.request.user)
        serializer.save(user_profile=user_profile)