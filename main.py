import tkinter as tk
from tkinter import ttk, messagebox
import requests
import json
import os
from datetime import datetime

class GitHubUserFinder:
    def __init__(self, root):
        self.root = root
        self.root.title("GitHub User Finder")
        self.root.geometry("800x600")
        self.root.resizable(True, True)
        
        # Загрузка избранных пользователей
        self.favorites_file = "favorites.json"
        self.favorites = self.load_favorites()
        
        # Создание GUI
        self.create_widgets()
        
    def create_widgets(self):
        # Верхняя панель поиска
        search_frame = ttk.Frame(self.root, padding="10")
        search_frame.pack(fill=tk.X)
        
        ttk.Label(search_frame, text="Поиск пользователя GitHub:").pack(side=tk.LEFT, padx=5)
        
        self.search_entry = ttk.Entry(search_frame, width=40)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_entry.bind('<Return>', lambda e: self.search_user())
        
        self.search_btn = ttk.Button(search_frame, text="Найти", command=self.search_user)
        self.search_btn.pack(side=tk.LEFT, padx=5)
        
        # Панель фильтров
        filter_frame = ttk.Frame(self.root, padding="10")
        filter_frame.pack(fill=tk.X)
        
        ttk.Label(filter_frame, text="Сортировка:").pack(side=tk.LEFT, padx=5)
        self.sort_var = tk.StringVar(value="relevance")
        sort_combo = ttk.Combobox(filter_frame, textvariable=self.sort_var, 
                                  values=["relevance", "followers", "repositories", "joined"], width=15)
        sort_combo.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(filter_frame, text="Показать избранных", command=self.show_favorites).pack(side=tk.LEFT, padx=5)
        
        # Основное содержимое с Notebook (вкладки)
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Вкладка результатов поиска
        self.results_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.results_frame, text="Результаты поиска")
        
        # Вкладка избранного
        self.favorites_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.favorites_frame, text="Избранное")
        
        # Создание таблиц для обеих вкладок
        self.create_results_table()
        self.create_favorites_table()
        
        # Статусная строка
        self.status_var = tk.StringVar()
        self.status_var.set("Готов к работе")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
    def create_results_table(self):
        # Таблица результатов поиска
        columns = ("username", "name", "followers", "repos", "location")
        self.results_tree = ttk.Treeview(self.results_frame, columns=columns, show="headings", height=20)
        
        self.results_tree.heading("username", text="Логин")
        self.results_tree.heading("name", text="Имя")
        self.results_tree.heading("followers", text="Подписчики")
        self.results_tree.heading("repos", text="Репозитории")
        self.results_tree.heading("location", text="Локация")
        
        self.results_tree.column("username", width=150)
        self.results_tree.column("name", width=200)
        self.results_tree.column("followers", width=100)
        self.results_tree.column("repos", width=100)
        self.results_tree.column("location", width=150)
        
        # Скроллбар
        scrollbar = ttk.Scrollbar(self.results_frame, orient=tk.VERTICAL, command=self.results_tree.yview)
        self.results_tree.configure(yscrollcommand=scrollbar.set)
        
        self.results_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Контекстное меню
        self.results_menu = tk.Menu(self.results_tree, tearoff=0)
        self.results_menu.add_command(label="Добавить в избранное", command=self.add_to_favorites_from_results)
        self.results_menu.add_command(label="Открыть профиль в браузере", command=self.open_profile)
        self.results_tree.bind("<Button-3>", self.show_results_context_menu)
        
    def create_favorites_table(self):
        # Таблица избранных пользователей
        columns = ("username", "name", "followers", "repos", "added_date")
        self.favorites_tree = ttk.Treeview(self.favorites_frame, columns=columns, show="headings", height=20)
        
        self.favorites_tree.heading("username", text="Логин")
        self.favorites_tree.heading("name", text="Имя")
        self.favorites_tree.heading("followers", text="Подписчики")
        self.favorites_tree.heading("repos", text="Репозитории")
        self.favorites_tree.heading("added_date", text="Дата добавления")
        
        self.favorites_tree.column("username", width=150)
        self.favorites_tree.column("name", width=200)
        self.favorites_tree.column("followers", width=100)
        self.favorites_tree.column("repos", width=100)
        self.favorites_tree.column("added_date", width=150)
        
        # Скроллбар
        scrollbar = ttk.Scrollbar(self.favorites_frame, orient=tk.VERTICAL, command=self.favorites_tree.yview)
        self.favorites_tree.configure(yscrollcommand=scrollbar.set)
        
        self.favorites_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Контекстное меню
        self.favorites_menu = tk.Menu(self.favorites_tree, tearoff=0)
        self.favorites_menu.add_command(label="Удалить из избранного", command=self.remove_from_favorites)
        self.favorites_menu.add_command(label="Открыть профиль в браузере", command=self.open_profile)
        self.favorites_tree.bind("<Button-3>", self.show_favorites_context_menu)
        
        # Обновление отображения избранного
        self.update_favorites_display()
        
    def search_user(self):
        """Поиск пользователей на GitHub"""
        query = self.search_entry.get().strip()
        
        # Проверка корректности ввода
        if not query:
            messagebox.showwarning("Ошибка", "Поле поиска не может быть пустым!")
            self.status_var.set("Ошибка: поле поиска пустое")
            return
        
        self.status_var.set(f"Поиск пользователей по запросу: {query}...")
        
        try:
            # API запрос к GitHub
            url = f"https://api.github.com/search/users?q={query}&per_page=30"
            headers = {
                'Accept': 'application/vnd.github.v3+json'
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                users = data.get('items', [])
                
                if not users:
                    messagebox.showinfo("Результаты", "Пользователи не найдены")
                    self.status_var.set("Пользователи не найдены")
                    return
                
                # Очистка таблицы
                for item in self.results_tree.get_children():
                    self.results_tree.delete(item)
                
                # Получение дополнительной информации о каждом пользователе
                for user in users:
                    self.get_user_details(user['login'])
                
                self.status_var.set(f"Найдено пользователей: {len(users)}")
                
            else:
                messagebox.showerror("Ошибка", f"Ошибка API: {response.status_code}")
                self.status_var.set("Ошибка при поиске")
                
        except requests.RequestException as e:
            messagebox.showerror("Ошибка", f"Ошибка соединения: {str(e)}")
            self.status_var.set("Ошибка соединения с GitHub API")
            
    def get_user_details(self, username):
        """Получение детальной информации о пользователе"""
        try:
            url = f"https://api.github.com/users/{username}"
            headers = {'Accept': 'application/vnd.github.v3+json'}
            
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                user_data = response.json()
                
                # Сортировка результатов
                sort_by = self.sort_var.get()
                # Здесь можно добавить логику сортировки
                
                self.results_tree.insert("", tk.END, values=(
                    user_data.get('login', 'N/A'),
                    user_data.get('name', 'N/A'),
                    user_data.get('followers', 0),
                    user_data.get('public_repos', 0),
                    user_data.get('location', 'N/A')
                ), tags=(user_data.get('login', ''),))
                
        except requests.RequestException:
            pass
            
    def add_to_favorites_from_results(self):
        """Добавление выбранного пользователя в избранное"""
        selected = self.results_tree.selection()
        if not selected:
            messagebox.showwarning("Ошибка", "Выберите пользователя для добавления в избранное")
            return
            
        item = self.results_tree.item(selected[0])
        username = item['values'][0]
        
        # Проверка, не добавлен ли уже пользователь
        if username in self.favorites:
            messagebox.showinfo("Информация", f"Пользователь {username} уже в избранном")
            return
            
        # Получение полной информации о пользователе
        try:
            url = f"https://api.github.com/users/{username}"
            headers = {'Accept': 'application/vnd.github.v3+json'}
            
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                user_data = response.json()
                
                self.favorites[username] = {
                    'username': username,
                    'name': user_data.get('name', 'N/A'),
                    'followers': user_data.get('followers', 0),
                    'repos': user_data.get('public_repos', 0),
                    'location': user_data.get('location', 'N/A'),
                    'added_date': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    'avatar_url': user_data.get('avatar_url', ''),
                    'html_url': user_data.get('html_url', '')
                }
                
                self.save_favorites()
                self.update_favorites_display()
                self.status_var.set(f"Пользователь {username} добавлен в избранное")
                messagebox.showinfo("Успех", f"Пользователь {username} добавлен в избранное")
                
        except requests.RequestException as e:
            messagebox.showerror("Ошибка", f"Не удалось получить данные: {str(e)}")
            
    def remove_from_favorites(self):
        """Удаление пользователя из избранного"""
        selected = self.favorites_tree.selection()
        if not selected:
            messagebox.showwarning("Ошибка", "Выберите пользователя для удаления из избранного")
            return
            
        item = self.favorites_tree.item(selected[0])
        username = item['values'][0]
        
        if messagebox.askyesno("Подтверждение", f"Удалить пользователя {username} из избранного?"):
            if username in self.favorites:
                del self.favorites[username]
                self.save_favorites()
                self.update_favorites_display()
                self.status_var.set(f"Пользователь {username} удален из избранного")
                
    def show_favorites(self):
        """Переключение на вкладку избранного"""
        self.notebook.select(self.favorites_frame)
        self.update_favorites_display()
        
    def update_favorites_display(self):
        """Обновление отображения избранных пользователей"""
        # Очистка таблицы
        for item in self.favorites_tree.get_children():
            self.favorites_tree.delete(item)
            
        # Добавление пользователей из избранного
        for username, data in self.favorites.items():
            self.favorites_tree.insert("", tk.END, values=(
                data.get('username', 'N/A'),
                data.get('name', 'N/A'),
                data.get('followers', 0),
                data.get('repos', 0),
                data.get('added_date', 'N/A')
            ), tags=(username,))
            
    def open_profile(self):
        """Открытие профиля пользователя в браузере"""
        # Определяем, из какой таблицы вызвано меню
        focused_widget = self.root.focus_get()
        
        if focused_widget == self.results_tree:
            selected = self.results_tree.selection()
            if selected:
                item = self.results_tree.item(selected[0])
                username = item['values'][0]
                import webbrowser
                webbrowser.open(f"https://github.com/{username}")
                
        elif focused_widget == self.favorites_tree:
            selected = self.favorites_tree.selection()
            if selected:
                item = self.favorites_tree.item(selected[0])
                username = item['values'][0]
                if username in self.favorites:
                    import webbrowser
                    webbrowser.open(self.favorites[username].get('html_url', f"https://github.com/{username}"))
                    
    def show_results_context_menu(self, event):
        """Показ контекстного меню для результатов поиска"""
        self.results_menu.post(event.x_root, event.y_root)
        
    def show_favorites_context_menu(self, event):
        """Показ контекстного меню для избранного"""
        self.favorites_menu.post(event.x_root, event.y_root)
        
    def load_favorites(self):
        """Загрузка избранных пользователей из JSON файла"""
        if os.path.exists(self.favorites_file):
            try:
                with open(self.favorites_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {}
        return {}
        
    def save_favorites(self):
        """Сохранение избранных пользователей в JSON файл"""
        try:
            with open(self.favorites_file, 'w', encoding='utf-8') as f:
                json.dump(self.favorites, f, ensure_ascii=False, indent=2)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить избранное: {str(e)}")

def main():
    root = tk.Tk()
    app = GitHubUserFinder(root)
    root.mainloop()

if __name__ == "__main__":
    main()