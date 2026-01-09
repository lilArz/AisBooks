from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db.models.signals import post_save
from django.dispatch import receiver


class Genre(models.Model):
    """Жанр книг (Фантастика, Детектив, Роман)"""
    name = models.CharField(max_length=100, unique=True, verbose_name="Жанрдын аты")
    slug = models.SlugField(max_length=100, unique=True, blank=True)

    class Meta:
        verbose_name = "Жанр"
        verbose_name_plural = "Жанрлар"

    def __str__(self):
        return self.name


class Book(models.Model):
    """Книга (основная модель)"""
    title = models.CharField(max_length=500, verbose_name="Китептин аты")
    author = models.CharField(max_length=300, verbose_name="Автор")
    description = models.TextField(blank=True, null=True, verbose_name="Баяндоо")
    cover_image = models.URLField(max_length=500, blank=True, null=True, verbose_name="Мурунку беттин сүрөтү")
    external_api_id = models.CharField(max_length=100, unique=True, verbose_name="API ID")
    genres = models.ManyToManyField(Genre, related_name="books", verbose_name="Жанрлар")
    published_date = models.CharField(max_length=50, blank=True, null=True, verbose_name="Жарыкка чыккан жылы")
    page_count = models.IntegerField(blank=True, null=True, verbose_name="Беттердин саны")
    language = models.CharField(max_length=10, default='ky', verbose_name="Тили")
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Баасы")  # Добавь эту строку
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Түзүлгөн дата")
    


    class Meta:
        verbose_name = "Китеп"
        verbose_name_plural = "Китептер"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.author}"


class UserProfile(models.Model):
    """Расширенный профиль пользователя"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    favorite_books = models.ManyToManyField(
        Book,
        through='UserBookRelation',
        related_name="favorited_by",
        through_fields=('user_profile', 'book')
    )
    preferred_language = models.CharField(max_length=10, default='ky', verbose_name="Артыкчыл тил")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Колдонуучунун профили"
        verbose_name_plural = "Колдонуучунун профилдери"

    def __str__(self):
        return self.user.username


class UserBookRelation(models.Model):
    """Связь пользователя и книги (избранное, отзывы, рейтинг)"""
    user_profile = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name="book_relations"
    )
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="user_relations")
    is_favorite = models.BooleanField(default=False, verbose_name="Тандалма")
    rating = models.PositiveSmallIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name="Рейтинг"
    )
    review = models.TextField(blank=True, null=True, verbose_name="Сын-пикир")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Колдонуучунун китепке байланышы"
        verbose_name_plural = "Колдонуучунун китепке байланыштары"
        unique_together = ['user_profile', 'book']

    def __str__(self):
        return f"{self.user_profile.user.username} - {self.book.title}"


class ReadingSession(models.Model):
    """Статистика чтения (как в MyBook)"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reading_sessions")
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="reading_sessions")
    start_time = models.DateTimeField(auto_now_add=True, verbose_name="Баштоо убактысы")
    end_time = models.DateTimeField(blank=True, null=True, verbose_name="Бүтүрүү убактысы")
    pages_read = models.IntegerField(default=0, verbose_name="Окулган беттер")

    class Meta:
        verbose_name = "Окуу сеансы"
        verbose_name_plural = "Окуу сеанстары"

    def __str__(self):
        return f"{self.user.username} - {self.book.title} ({self.pages_read} бет)"


# ========== СИГНАЛЫ ==========
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Автоматически создаем профиль при создании пользователя"""
    if created:
        UserProfile.objects.get_or_create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """Сохраняем профиль при сохранении пользователя"""
    if hasattr(instance, 'profile'):
        instance.profile.save()


class Cart(models.Model):
    """Корзина пользователя"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="cart")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Корзина"
        verbose_name_plural = "Корзиналар"

    def __str__(self):
        return f"Корзина: {self.user.username}"

    def total_items(self):
        return self.items.count()

    def total_price(self):
        return sum(item.book.price for item in self.items.all() if item.book.price)


class CartItem(models.Model):
    """Товар в корзине"""
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Корзинадагы товар"
        verbose_name_plural = "Корзинадагы товарлар"
        unique_together = ['cart', 'book']

    def __str__(self):
        return f"{self.book.title} ({self.quantity})"


class Order(models.Model):
    """Заказ (покупка)"""
    STATUS_CHOICES = [
        ('pending', 'Күтүүдө'),
        ('paid', 'Төлөндү'),
        ('cancelled', 'Жокко чыгарылды'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="orders")
    order_number = models.CharField(max_length=20, unique=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Заказ"
        verbose_name_plural = "Заказдар"
        ordering = ['-created_at']

    def __str__(self):
        return f"Заказ #{self.order_number} - {self.user.username}"


class OrderItem(models.Model):
    """Товар в заказе"""
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        verbose_name = "Заказдагы товар"
        verbose_name_plural = "Заказдагы товарлар"

    def __str__(self):
        return f"{self.book.title} x{self.quantity}"
    
@receiver(post_save, sender=User)
def create_user_cart(sender, instance, created, **kwargs):
    """Автоматически создаем корзину при создании пользователя"""
    if created:
        Cart.objects.get_or_create(user=instance)

@receiver(post_save, sender=User)
def save_user_cart(sender, instance, **kwargs):
    """Сохраняем корзину при сохранении пользователя"""
    if hasattr(instance, 'cart'):
        instance.cart.save()