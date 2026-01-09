// MyBook-like interactions
document.addEventListener('DOMContentLoaded', function() {
    // Избранное
    document.querySelectorAll('.favorite-btn').forEach(btn => {
        btn.addEventListener('click', function(e) {
            e.preventDefault();
            const bookId = this.dataset.bookId;
            const icon = this.querySelector('i');
            
            if (this.classList.contains('active')) {
                // Удалить из избранного
                fetch(`/api/books/${bookId}/favorite/`, {
                    method: 'DELETE',
                    headers: {
                        'X-CSRFToken': getCookie('csrftoken'),
                        'Content-Type': 'application/json'
                    }
                })
                .then(response => response.json())
                .then(data => {
                    if (data.status) {
                        this.classList.remove('active');
                        icon.className = 'bi bi-heart';
                        showToast('Тандалмадан алынды');
                    }
                });
            } else {
                // Добавить в избранное
                fetch(`/api/books/${bookId}/favorite/`, {
                    method: 'POST',
                    headers: {
                        'X-CSRFToken': getCookie('csrftoken'),
                        'Content-Type': 'application/json'
                    }
                })
                .then(response => response.json())
                .then(data => {
                    if (data.status) {
                        this.classList.add('active');
                        icon.className = 'bi bi-heart-fill text-danger';
                        showToast('Тандалмага кошулду');
                    }
                });
            }
        });
    });
    
    // Показать больше подборок
    const loadMoreBtn = document.querySelector('.load-more-collections');
    if (loadMoreBtn) {
        loadMoreBtn.addEventListener('click', function() {
            this.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Жүктөлүүдө...';
            this.disabled = true;
            
            // Симуляция загрузки
            setTimeout(() => {
                this.innerHTML = 'Дагы жыйнактарды көрсөтүү';
                this.disabled = false;
                showToast('Жаңы жыйнактар кошулду');
            }, 1500);
        });
    }
    
    // Инициализация всплывающих подсказок
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
});

// Вспомогательные функции
function showToast(message) {
    // Создаем toast
    const toast = document.createElement('div');
    toast.className = 'toast align-items-center text-white bg-success border-0';
    toast.setAttribute('role', 'alert');
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">
                <i class="bi bi-check-circle me-2"></i>${message}
            </div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    
    const container = document.querySelector('.toast-container') || createToastContainer();
    container.appendChild(toast);
    
    const bsToast = new bootstrap.Toast(toast);
    bsToast.show();
    
    // Удаляем после скрытия
    toast.addEventListener('hidden.bs.toast', function () {
        toast.remove();
    });
}

function createToastContainer() {
    const container = document.createElement('div');
    container.className = 'toast-container position-fixed bottom-0 end-0 p-3';
    container.style.zIndex = '1060';
    document.body.appendChild(container);
    return container;
}

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}