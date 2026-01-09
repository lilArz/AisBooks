from rest_framework import serializers
from .models import Book, Genre, UserBookRelation, UserProfile
from rest_framework import serializers
from .models import Book, Genre, UserBookRelation, UserProfile, Cart, CartItem, Order, OrderItem
from django.contrib.auth.models import User
from django.contrib.auth.models import User


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ['id', 'name', 'slug']


class BookSerializer(serializers.ModelSerializer):
    genres = GenreSerializer(many=True, read_only=True)
    is_favorite = serializers.SerializerMethodField()
    user_rating = serializers.SerializerMethodField()
    user_review = serializers.SerializerMethodField()

    class Meta:
        model = Book
        fields = [
            'id',
            'title',
            'author',
            'description',
            'cover_image',
            'external_api_id',
            'genres',
            'published_date',
            'page_count',
            'language',
            'is_favorite',
            'user_rating',
            'user_review'
        ]

    def get_is_favorite(self, obj):
        user = self.context.get('request').user
        if user.is_authenticated:
            relation = UserBookRelation.objects.filter(
                user_profile=user.profile,
                book=obj
            ).first()
            return relation.is_favorite if relation else False
        return False

    def get_user_rating(self, obj):
        user = self.context.get('request').user
        if user.is_authenticated:
            relation = UserBookRelation.objects.filter(
                user_profile=user.profile,
                book=obj
            ).first()
            return relation.rating if relation else None
        return None

    def get_user_review(self, obj):
        user = self.context.get('request').user
        if user.is_authenticated:
            relation = UserBookRelation.objects.filter(
                user_profile=user.profile,
                book=obj
            ).first()
            return relation.review if relation else None
        return None


class UserBookRelationSerializer(serializers.ModelSerializer):
    book_title = serializers.CharField(source='book.title', read_only=True)
    book_author = serializers.CharField(source='book.author', read_only=True)

    class Meta:
        model = UserBookRelation
        fields = [
            'id',
            'book',
            'book_title',
            'book_author',
            'is_favorite',
            'rating',
            'review',
            'created_at'
        ]
        read_only_fields = ['user_profile']


class UserProfileSerializer(serializers.ModelSerializer):
    favorite_books = BookSerializer(many=True, read_only=True)

    class Meta:
        model = UserProfile
        fields = ['id', 'user', 'preferred_language', 'favorite_books']


class UserSerializer(serializers.ModelSerializer):
    profile = UserProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'profile']


class CartItemSerializer(serializers.ModelSerializer):
    book_title = serializers.CharField(source='book.title', read_only=True)
    book_cover = serializers.CharField(source='book.cover_image', read_only=True)
    book_price = serializers.DecimalField(source='book.price', read_only=True, max_digits=10, decimal_places=2)

    class Meta:
        model = CartItem
        fields = ['id', 'book', 'book_title', 'book_cover', 'book_price', 'quantity', 'added_at']


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    total_items = serializers.IntegerField(source='total_items', read_only=True)
    total_price = serializers.DecimalField(source='total_price', read_only=True, max_digits=10, decimal_places=2)

    class Meta:
        model = Cart
        fields = ['id', 'items', 'total_items', 'total_price', 'created_at']


class ReviewSerializer(serializers.ModelSerializer):
    """Сериализатор для отзывов (расширенный)"""
    username = serializers.CharField(source='user_profile.user.username', read_only=True)
    book_title = serializers.CharField(source='book.title', read_only=True)
    user_avatar = serializers.SerializerMethodField()

    class Meta:
        model = UserBookRelation
        fields = ['id', 'book', 'book_title', 'username', 'user_avatar', 'rating', 'review', 'created_at']

    def get_user_avatar(self, obj):
        # Заглушка для аватара пользователя
        return f"https://ui-avatars.com/api/?name={obj.user_profile.user.username}&background=random"