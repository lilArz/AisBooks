from django.core.management.base import BaseCommand
import requests
from library.models import Book, Genre

class Command(BaseCommand):
    help = 'Автоматически заполняет базу книгами из Google Books API'

    def handle(self, *args, **options):
        # Ключевые слова для поиска
        queries = [
            'кыргыз',
            'китеп',
            'адабият',
            'Манас',
            'Чыңгыз Айтматов',
            'фантастика',
            'детектив',
            'роман',
            'психология',
            'история'
        ]

        total_added = 0

        for query in queries:
            self.stdout.write(f'Ищем: {query}...')
            
            url = f'https://www.googleapis.com/books/v1/volumes?q={query}&maxResults=10&langRestrict=ky'
            response = requests.get(url)
            
            if response.status_code == 200:
                data = response.json()
                
                for item in data.get('items', []):
                    volume_info = item.get('volumeInfo', {})
                    external_id = item.get('id')
                    
                    # Проверяем, есть ли уже
                    if Book.objects.filter(external_api_id=external_id).exists():
                        continue
                    
                    # Создаем книгу
                    try:
                        book = Book.objects.create(
                            title=volume_info.get('title', 'Аталыш жок'),
                            author=', '.join(volume_info.get('authors', ['Автор жок'])),
                            description=volume_info.get('description', '')[:500],
                            cover_image=volume_info.get('imageLinks', {}).get('thumbnail', ''),
                            external_api_id=external_id,
                            published_date=volume_info.get('publishedDate', ''),
                            page_count=volume_info.get('pageCount') or 0,
                            language='ky'
                        )
                        
                        # Добавляем жанры
                        categories = volume_info.get('categories', [])
                        for cat in categories[:2]:
                            if cat:
                                genre, _ = Genre.objects.get_or_create(
                                    name=cat[:100],
                                    defaults={'slug': cat.lower().replace(' ', '-')}
                                )
                                book.genres.add(genre)
                        
                        total_added += 1
                        self.stdout.write(f'  ✓ {book.title}')
                        
                    except Exception as e:
                        self.stdout.write(f'  ✗ Ошибка: {e}')
                        continue

        self.stdout.write(self.style.SUCCESS(f'\n✅ Готово! Добавлено {total_added} книг.'))
        self.stdout.write('Теперь открой http://127.0.0.1:8000/')