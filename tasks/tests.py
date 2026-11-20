from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User
from .models import Task
from django.utils import timezone

class TaskTests(TestCase):
    def setUp(self):
        # Создаем двух пользователей
        self.user1 = User.objects.create_user(username='user1', password='password123')
        self.user2 = User.objects.create_user(username='user2', password='password123')
        
        # Создаем задачу для первого пользователя
        self.task1 = Task.objects.create(
            owner=self.user1,
            title='Задача пользователя 1',
            priority='high',
            due_date=timezone.now() + timezone.timedelta(days=1)
        )
        
        # Данные для создания новой задачи
        self.valid_data = {
            'title': 'Новая задача',
            'description': 'Описание',
            'priority': 'normal',
            'due_date': '', # пустое поле
            'completed': False
        }

    # 1. Необходимость авторизации
    def test_requires_login(self):
        response = self.client.get(reverse('task_list'))
        self.assertEqual(response.status_code, 302) # Редирект на вход
        self.assertIn('/users/login/', response.url)

    # 2. Фильтрация списка по владельцу
    def test_task_list_filtering(self):
        # Входим первым пользователем
        self.client.login(username='user1', password='password123')
        response = self.client.get(reverse('task_list'))
        self.assertContains(response, 'Задача пользователя 1')
        
        # Входим вторым пользователем
        self.client.login(username='user2', password='password123')
        response = self.client.get(reverse('task_list'))
        self.assertNotContains(response, 'Задача пользователя 1')

    # 3. Автоматическое назначение владельца при создании
    def test_auto_assign_owner_on_create(self):
        self.client.login(username='user1', password='password123')
        response = self.client.post(reverse('task_create'), self.valid_data)
        self.assertEqual(response.status_code, 302) # Редирект после успеха
        
        # Проверяем, что задача создалась и owner == user1
        new_task = Task.objects.get(title='Новая задача')
        self.assertEqual(new_task.owner, self.user1)

    # 4. Запрет изменения чужой задачи (404)
    def test_cannot_edit_others_task(self):
        self.client.login(username='user2', password='password123')
        # Пытаемся открыть редактирование чужой задачи
        response = self.client.get(reverse('task_edit', args=[self.task1.id]))
        self.assertEqual(response.status_code, 404)
        
        # Пытаемся изменить чужую задачу POST-запросом
        response = self.client.post(reverse('task_edit', args=[self.task1.id]), self.valid_data)
        self.assertEqual(response.status_code, 404)

    # 5. Запрет удаления чужой задачи (404)
    def test_cannot_delete_others_task(self):
        self.client.login(username='user2', password='password123')
        response = self.client.post(reverse('task_delete', args=[self.task1.id]))
        self.assertEqual(response.status_code, 404)
        # Убеждаемся, что задача не удалилась
        self.assertTrue(Task.objects.filter(id=self.task1.id).exists())

    # 6. Ответ 404 для отсутствующего ID
    def test_nonexistent_task_returns_404(self):
        self.client.login(username='user1', password='password123')
        response = self.client.get(reverse('task_edit', args=[99999]))
        self.assertEqual(response.status_code, 404)

    # 7. Переключение состояния задачи
    def test_toggle_task_status(self):
        self.client.login(username='user1', password='password123')
        # Изначально completed = False
        self.assertFalse(self.task1.completed)
        
        # Делаем POST-запрос на toggle
        response = self.client.post(reverse('task_toggle', args=[self.task1.id]))
        self.assertEqual(response.status_code, 302)
        
        # Обновляем данные из БД и проверяем
        self.task1.refresh_from_db()
        self.assertTrue(self.task1.completed)

    # 8. Невозможность удаления через GET
    def test_cannot_delete_via_get(self):
        self.client.login(username='user1', password='password123')
        response = self.client.get(reverse('task_delete', args=[self.task1.id]))
        # Должна открыться страница подтверждения (200 OK), а не удаление
        self.assertEqual(response.status_code, 200)
        # Задача все еще существует
        self.assertTrue(Task.objects.filter(id=self.task1.id).exists())