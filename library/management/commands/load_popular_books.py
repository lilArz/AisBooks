from django.core.management.base import BaseCommand
import requests
import time
from library.models import Book, Genre


class Command(BaseCommand):
    help = 'Загружает мировые бестселлеры из Google Books API'

    def handle(self, *args, **options):
        # Список мировых бестселлеров и популярных книг
        popular_queries = [
            'Harry Potter',
            'The Lord of the Rings',
            'The Hobbit',
            '1984',
            'To Kill a Mockingbird',
            'Pride and Prejudice',
            'The Great Gatsby',
            'The Catcher in the Rye',
            'The Da Vinci Code',
            'The Alchemist',
            'The Little Prince',
            'The Chronicles of Narnia',
            'The Hunger Games',
            'Game of Thrones',
            'The Shining',
            'It',
            'The Silent Patient',
            'Where the Crawdads Sing',
            'Atomic Habits',
            'The Subtle Art of Not Giving a F*ck',
            'Thinking Fast and Slow',
            'Sapiens',
            'Educated',
            'Becoming',
            'The Power of Now',
            'The 7 Habits of Highly Effective People',
            'Rich Dad Poor Dad',
            'The Psychology of Money',
            'Deep Work',
            'The Four Agreements',
            'Dune',
            'Foundation',
            'Ender\'s Game',
            'The Martian',
            'Project Hail Mary',
            'Ready Player One',
            'The Girl on the Train',
            'Gone Girl',
            'The Nightingale',
            'All the Light We Cannot See'
        ]

        added_count = 0
        duplicate_count = 0

        for query in popular_queries:
            self.stdout.write(f'🔍 Ищем: "{query}"...')
            
            # Запрос к Google Books API
            url = f'https://www.googleapis.com/books/v1/volumes?q={query}&maxResults=3&langRestrict=en'
            
            try:
                response = requests.get(url, timeout=10)
                if response.status_code != 200:
                    self.stdout.write(f'   ⚠️ Ошибка API для "{query}"')
                    continue
                    
                data = response.json()
                
                for item in data.get('items', []):
                    volume_info = item.get('volumeInfo', {})
                    external_id = item.get('id')
                    
                    if not external_id:
                        continue
                    
                    # Проверяем, есть ли уже в базе
                    if Book.objects.filter(external_api_id=external_id).exists():
                        duplicate_count += 1
                        continue
                    
                    # Извлекаем данные
                    title = volume_info.get('title', '')
                    authors = volume_info.get('authors', [])
                    
                    # Пропускаем если нет названия или автора
                    if not title or not authors:
                        continue
                    
                    # Цена от 4.99 до 24.99
                    import random
                    price = round(random.uniform(4.99, 24.99), 2)
                    
                    # Создаем книгу
                    try:
                        book = Book.objects.create(
                            title=title[:200],
                            author=', '.join(authors)[:150],
                            description=volume_info.get('description', '')[:1000],
                            cover_image=volume_info.get('imageLinks', {}).get('thumbnail', ''),
                            external_api_id=external_id,
                            published_date=volume_info.get('publishedDate', ''),
                            page_count=volume_info.get('pageCount') or 0,
                            language='en',
                            price=price
                        )
                        
                        # Добавляем жанры
                        categories = volume_info.get('categories', [])
                        if categories:
                            for category in categories[:2]:
                                if category:
                                    genre, _ = Genre.objects.get_or_create(
                                        name=category[:100],
                                        defaults={'slug': category.lower().replace(' ', '-').replace('/', '-')}
                                    )
                                    book.genres.add(genre)
                        else:
                            # Дефолтные жанры по названию запроса
                            if 'Harry' in query or 'Lord' in query:
                                genre, _ = Genre.objects.get_or_create(name='Fantasy', defaults={'slug': 'fantasy'})
                                book.genres.add(genre)
                            elif 'Habits' in query or 'Psychology' in query:
                                genre, _ = Genre.objects.get_or_create(name='Self-help', defaults={'slug': 'self-help'})
                                book.genres.add(genre)
                        
                        added_count += 1
                        self.stdout.write(f'   ✅ {title[:40]}... - ${price}')
                        
                    except Exception as e:
                        self.stdout.write(f'   ❌ Ошибка создания: {e}')
                        continue
                
                # Пауза чтобы не спамить API
                time.sleep(0.5)
                
            except Exception as e:
                self.stdout.write(f'   ❌ Ошибка для "{query}": {e}')
                continue

        self.stdout.write('\n' + '='*50)
        self.stdout.write(self.style.SUCCESS(f'✅ Готово!'))
        self.stdout.write(f'📚 Добавлено новых книг: {added_count}')
        self.stdout.write(f'📖 Пропущено дубликатов: {duplicate_count}')
        self.stdout.write(f'📊 Всего книг в базе: {Book.objects.count()}')
        self.stdout.write('\nЗапустите сервер: python manage.py runserver')