import os
import django
import requests

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from library.models import Book, Genre

WORLD_BESTSELLERS = [
    {
        'title': 'The Da Vinci Code',
        'author': 'Dan Brown',
        'query': 'The Da Vinci Code',
        'genre': 'Thriller'
    },
    {
        'title': 'Harry Potter and the Philosopher\'s Stone',
        'author': 'J.K. Rowling',
        'query': 'Harry Potter',
        'genre': 'Fantasy'
    },
    {
        'title': 'The Hobbit',
        'author': 'J.R.R. Tolkien',
        'query': 'The Hobbit',
        'genre': 'Fantasy'
    },
    {
        'title': '1984',
        'author': 'George Orwell',
        'query': '1984',
        'genre': 'Dystopian'
    },
    {
        'title': 'To Kill a Mockingbird',
        'author': 'Harper Lee',
        'query': 'To Kill a Mockingbird',
        'genre': 'Classic'
    },
    {
        'title': 'Pride and Prejudice',
        'author': 'Jane Austen',
        'query': 'Pride and Prejudice',
        'genre': 'Romance'
    },
    {
        'title': 'The Alchemist',
        'author': 'Paulo Coelho',
        'query': 'The Alchemist',
        'genre': 'Fiction'
    },
    {
        'title': 'The Little Prince',
        'author': 'Antoine de Saint-Exupéry',
        'query': 'The Little Prince',
        'genre': 'Children'
    },
    {
        'title': 'The Catcher in the Rye',
        'author': 'J.D. Salinger',
        'query': 'The Catcher in the Rye',
        'genre': 'Classic'
    },
    {
        'title': 'The Lord of the Rings',
        'author': 'J.R.R. Tolkien',
        'query': 'The Lord of the Rings',
        'genre': 'Fantasy'
    },
    {
        'title': 'Atomic Habits',
        'author': 'James Clear',
        'query': 'Atomic Habits',
        'genre': 'Self-help'
    },
    {
        'title': 'Thinking, Fast and Slow',
        'author': 'Daniel Kahneman',
        'query': 'Thinking Fast and Slow',
        'genre': 'Psychology'
    },
    {
        'title': 'Sapiens: A Brief History of Humankind',
        'author': 'Yuval Noah Harari',
        'query': 'Sapiens',
        'genre': 'History'
    },
    {
        'title': 'The Subtle Art of Not Giving a F*ck',
        'author': 'Mark Manson',
        'query': 'The Subtle Art of Not Giving a F*ck',
        'genre': 'Self-help'
    },
    {
        'title': 'The Power of Now',
        'author': 'Eckhart Tolle',
        'query': 'The Power of Now',
        'genre': 'Spirituality'
    }
]

def add_world_books():
    for book_data in WORLD_BESTSELLERS:
        # Ищем в Google Books
        url = f'https://www.googleapis.com/books/v1/volumes?q={book_data["query"]}&maxResults=1'
        response = requests.get(url)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('items'):
                item = data['items'][0]
                volume_info = item.get('volumeInfo', {})
                
                # Создаем или получаем книгу
                book, created = Book.objects.get_or_create(
                    external_api_id=item.get('id', f"world_{book_data['query'].replace(' ', '_')}"),
                    defaults={
                        'title': volume_info.get('title', book_data['title']),
                        'author': ', '.join(volume_info.get('authors', [book_data['author']])),
                        'description': volume_info.get('description', '')[:500],
                        'cover_image': volume_info.get('imageLinks', {}).get('thumbnail', ''),
                        'published_date': volume_info.get('publishedDate', ''),
                        'page_count': volume_info.get('pageCount') or 300,
                        'language': 'en',
                        'price': 9.99  # Стандартная цена
                    }
                )
                
                # Добавляем жанр
                genre, _ = Genre.objects.get_or_create(
                    name=book_data['genre'],
                    defaults={'slug': book_data['genre'].lower().replace(' ', '-')}
                )
                book.genres.add(genre)
                
                if created:
                    print(f'✅ {book.title}')
                else:
                    print(f'📖 Уже есть: {book.title}')

if __name__ == '__main__':
    print("Добавляем мировые бестселлеры...")
    add_world_books()
    print("Готово!")