import json
import os
import tkinter as tk
from tkinter import ttk, messagebox
import random
import string
import base64
import uuid
from datetime import datetime
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
""
# Файлы
DATA_FILE = "vault.dat"
SALT_FILE = "security.key"
MASTER_HASH_FILE = "access.ctrl"

# Константы
LEN_MASTER = 8

class CipherGuardPro:
    def __init__(self, root, is_temporary_instance=False):
        self.root = root
        self.root.title("CipherGuard Pro - Secure Password Manager")
        self.root.geometry("900x600")
        self.root.configure(bg="#34495e")
        
        self.setup_styles()
        
        self.crypto_core = None
        self.password_vault = []
        self.current_category = "Все"
        
        if not is_temporary_instance:
            if not os.path.exists(MASTER_HASH_FILE):
                self.show_initial_setup()
            else:
                self.show_auth_gateway()

    def setup_styles(self):
        """Настройка уникальных стилей приложения"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Цветовая схема
        style.configure("TFrame", background="#34495e")
        style.configure("TLabel", background="#34495e", foreground="#ecf0f1", font=("Arial", 10))
        style.configure("TButton", background="#3498db", foreground="white", font=("Arial", 10))
        style.configure("TEntry", fieldbackground="#34495e", foreground="white")
        
        # Стиль для вкладок
        style.configure("TNotebook", background="#34495e")
        style.configure("TNotebook.Tab", 
                            background="#34495e",
                            foreground="#ecf0f1",
                            padding=[20, 5],
                            font=("Arial", 10, "bold"))
        
        # Стиль для активной вкладки
        style.map("TNotebook.Tab",
                    background=[("selected", "#3498db")],
                    foreground=[("selected", "white")])
        
        # Дополнительные стили
        style.configure("Header.TLabel", background="#34495e", foreground="#3498db", font=("Arial", 16, "bold"))
        style.configure("Secondary.TButton", background="#e74c3c")
        style.configure("Success.TButton", background="#27ae60")

    class CryptoCore:
        """Класс криптографического модуля"""
        def __init__(self, master_key):
            self.master_key = master_key
            self.cipher_suite = Fernet(self.generate_encryption_key())
        
        def generate_encryption_key(self):
            """Генерация ключа на основе мастер-пароля"""
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=b'static_salt_enhanced',
                iterations=250000,
            )
            return base64.urlsafe_b64encode(kdf.derive(self.master_key.encode()))
        
        def encrypt_data(self, data):
            """Шифрование данных"""
            json_data = json.dumps(data, ensure_ascii=False).encode('utf-8')
            return self.cipher_suite.encrypt(json_data)
        
        def decrypt_data(self, encrypted_data):
            """Расшифровка данных"""
            try:
                decrypted = self.cipher_suite.decrypt(encrypted_data)
                return json.loads(decrypted.decode('utf-8'))
            except Exception as e:
                raise Exception("Ошибка дешифровки: неверный ключ или повреждённые данные")

    def create_master_credentials(self, password):
        """Создание базы данных с мастер-паролем"""
        # Генерация соли
        enhanced_salt = os.urandom(24) + b'unique_app_salt'

        with open(SALT_FILE, 'wb') as f:
            f.write(enhanced_salt)
        
        # Создание хеша
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA512(),
            length=64,
            salt=enhanced_salt,
            iterations=300000,
        )

        master_hash = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        
        with open(MASTER_HASH_FILE, 'wb') as f:
            f.write(master_hash)
        
        # Инициализация крипто-модуля
        self.crypto_core = self.CryptoCore(password)
        self.save_vault_data([])

    def verify_access(self, password):
        """Проверка доступа с верификацией"""
        try:
            with open(MASTER_HASH_FILE, 'rb') as f:
                stored_hash = f.read()
            with open(SALT_FILE, 'rb') as f:
                salt = f.read()
            
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA512(),
                length=64,
                salt=salt,
                iterations=300000,
            )
            current_hash = base64.urlsafe_b64encode(kdf.derive(password.encode()))
            
            # Безопасное сравнение хешей
            return self.safe_compare(current_hash, stored_hash)
        except FileNotFoundError:
            return False

    def safe_compare(self, a, b):
        """Безопасное сравнение байтовых строк"""
        if len(a) != len(b):
            return False
        result = 0
        for x, y in zip(a, b):
            result |= x ^ y
        return result == 0

    def load_vault_data(self):
        """Загрузка базы данных"""
        if not os.path.exists(DATA_FILE):
            return []
        
        try:
            with open(DATA_FILE, 'rb') as f:
                encrypted = f.read()
            return self.crypto_core.decrypt_data(encrypted)
        except Exception as e:
            messagebox.showerror("Ошибка безопасности", str(e))
            return []

    def save_vault_data(self, data):
        """Сохранение базы данных"""
        try:
            encrypted = self.crypto_core.encrypt_data(data)
            with open(DATA_FILE, 'wb') as f:
                f.write(encrypted)
        except Exception as e:
            messagebox.showerror("Ошибка сохранения", str(e))

    def generate_strong_password(self, length=16):
        """Генерация улучшенного пароля"""
        character_sets = [
            string.ascii_uppercase,
            string.ascii_lowercase,
            string.digits,
            '!@#$%^&*()_+-=[]{}|;:,.<>?'
        ]
        
        # Гарантируем наличие хотя бы одного символа из каждого набора
        password = [random.choice(chars) for chars in character_sets]
        
        # Заполняем оставшуюся длину
        all_chars = ''.join(character_sets)
        password += [random.choice(all_chars) for _ in range(length - len(password))]
        
        # Перемешиваем
        random.shuffle(password)
        return ''.join(password)

    def assess_password_strength(self, password):
        """Оценка надёжности пароля"""
        strength = 0
        if len(password) >= 12: strength += 1
        if any(c.isupper() for c in password): strength += 1
        if any(c.islower() for c in password): strength += 1
        if any(c.isdigit() for c in password): strength += 1
        if any(c in '!@#$%^&*()_+-=[]{}|;:,.<>?' for c in password): strength += 1
        
        strength_labels = ["Очень слабый", "Слабый", "Средний", "Хороший", "Отличный", "Идеальный"]
        return strength_labels[min(strength, 5)]

    # --- ИНТЕРФЕЙС ПОЛЬЗОВАТЕЛЯ ---
    def show_initial_setup(self):
        """Окно первоначальной настройки"""
        setup_window = tk.Toplevel(self.root)
        setup_window.title("Начальная настройка CipherGuard Pro")
        setup_window.geometry("500x300")
        setup_window.configure(bg="#34495e")
        setup_window.grab_set()
        
        title = ttk.Label(setup_window, text="Добро пожаловать в CipherGuard Pro!", 
                         font=('Arial', 14, 'bold'))
        title.pack(pady=20)
        
        frame = ttk.Frame(setup_window)
        frame.pack(pady=20, padx=40, fill='x')
        
        ttk.Label(frame, text="Создайте мастер-пароль:").pack(anchor='w')
        entry_master = ttk.Entry(frame, show='●', width=30)
        entry_master.pack(pady=5, fill='x')
        
        ttk.Label(frame, text="Подтвердите мастер-пароль:").pack(anchor='w', pady=(10,0))
        entry_confirm = ttk.Entry(frame, show='●', width=30)
        entry_confirm.pack(pady=5, fill='x')
        
        def complete_setup():
            master = entry_master.get()
            confirm = entry_confirm.get()
            
            if not master or len(master) < LEN_MASTER:
                messagebox.showwarning("Ошибка", f"Пароль должен содержать не менее {LEN_MASTER} символов!")
                return
            if master != confirm:
                messagebox.showwarning("Ошибка", "Пароли не совпадают!")
                return
                
            self.create_master_credentials(master)
            messagebox.showinfo("Успех", "Хранилище успешно создано!\nЗапомните ваш мастер-пароль.")
            setup_window.destroy()
            self.show_main_interface()
            
        ttk.Button(setup_window, text="Создать хранилище", 
                  command=complete_setup).pack(pady=20)

    def show_auth_gateway(self):
        """Окно аутентификации"""
        auth_window = tk.Toplevel(self.root)
        auth_window.title("Аутентификация - CipherGuard Pro")
        auth_window.geometry("400x200")
        auth_window.configure(bg="#34495e")
        auth_window.grab_set()
        
        ttk.Label(auth_window, text="Введите мастер-пароль:", 
                 font=('Arial', 12)).pack(pady=30)
        
        entry_password = ttk.Entry(auth_window, show='●', width=30)
        entry_password.pack(pady=10)
        entry_password.focus()
        
        def attempt_login():
            password = entry_password.get()
            if self.verify_access(password):
                self.crypto_core = self.CryptoCore(password)
                self.password_vault = self.load_vault_data()
                auth_window.destroy()
                self.show_main_interface()
            else:
                messagebox.showerror("Ошибка", "Неверный мастер-пароль!")
                entry_password.delete(0, tk.END)
                
        entry_password.bind('<Return>', lambda e: attempt_login())
        ttk.Button(auth_window, text="Войти", command=attempt_login).pack(pady=10)

    def show_main_interface(self):
        """Главный интерфейс приложения"""
        for widget in self.root.winfo_children():
            widget.destroy()
            
        # Создаем панель вкладок
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Вкладка с паролями
        passwords_frame = ttk.Frame(notebook)
        notebook.add(passwords_frame, text="🗝️ Управление паролями")
        
        # Панель управления
        control_frame = ttk.Frame(passwords_frame)
        control_frame.pack(fill='x', pady=(0,10))
        
        ttk.Button(control_frame, text="➕ Добавить", 
                  command=self.add_password_entry).pack(side='left', padx=(0,10))
        
        # Выбор категории
        ttk.Label(control_frame, text="Категория:").pack(side='left', padx=(20,5))
        self.category_var = tk.StringVar(value="Все")
        categories = ["Все", "Соцсети", "Электронная почта", "Банки", "Работа", "Другое"]
        category_combo = ttk.Combobox(control_frame, textvariable=self.category_var, 
                                     values=categories, state="readonly", width=15)
        category_combo.pack(side='left')
        category_combo.bind('<<ComboboxSelected>>', lambda e: self.filter_by_category())
        
        # Поиск
        ttk.Label(control_frame, text="Поиск:").pack(side='left', padx=(20,5))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(control_frame, textvariable=self.search_var, width=20)
        search_entry.pack(side='left')
        search_entry.bind('<KeyRelease>', lambda e: self.filter_entries())
        
        # Таблица паролей
        columns = ('service', 'username', 'category', 'strength')
        self.tree = ttk.Treeview(passwords_frame, columns=columns, show='headings', height=15)
        
        self.tree.heading('service', text='Сервис')
        self.tree.heading('username', text='Логин')
        self.tree.heading('category', text='Категория')
        self.tree.heading('strength', text='Надёжность')
        
        self.tree.column('service', width=200)
        self.tree.column('username', width=150)
        self.tree.column('category', width=100)
        self.tree.column('strength', width=100)
        
        scrollbar = ttk.Scrollbar(passwords_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        self.tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Контекстное меню
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="📋 Копировать логин", command=self.copy_credential)
        self.context_menu.add_command(label="🔑 Копировать пароль", command=self.copy_credential)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="👁️ Показать детали", command=self.show_entry_details)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="✏️ Редактировать", command=self.modify_entry)
        self.context_menu.add_command(label="🗑️ Удалить", command=self.remove_entry)
        
        self.tree.bind('<Button-3>', self.show_context_menu)
        self.tree.bind('<Double-Button-1>', lambda e: self.show_entry_details())
        
        # Вкладка генератора паролей
        generator_frame = ttk.Frame(notebook)
        notebook.add(generator_frame, text="🎲 Генератор паролей")
        self.setup_password_generator(generator_frame)
        
        self.refresh_password_list()

    def setup_password_generator(self, parent):
        """Настройка вкладки генератора паролей"""
        ttk.Label(parent, text="Генератор надёжных паролей", 
                 font=('Arial', 14, 'bold')).pack(pady=20)
        
        frame = ttk.Frame(parent)
        frame.pack(pady=20, padx=50, fill='x')
        
        ttk.Label(frame, text="Длина пароля:").grid(row=0, column=0, sticky='w', pady=5)
        self.length_var = tk.IntVar(value=16)
        length_spin = ttk.Spinbox(frame, from_=8, to=32, textvariable=self.length_var, width=5)
        length_spin.grid(row=0, column=1, sticky='w', pady=5, padx=(10,0))
        
        self.gen_result_var = tk.StringVar()
        result_entry = ttk.Entry(frame, textvariable=self.gen_result_var, 
                                state='readonly', font=('Courier', 12))
        result_entry.grid(row=1, column=0, columnspan=2, sticky='ew', pady=10)
        
        strength_label = ttk.Label(frame, text="Надёжность: -")
        strength_label.grid(row=2, column=0, columnspan=2, sticky='w')
        
        def generate_and_show():
            length = self.length_var.get()
            password = self.generate_strong_password(length)
            self.gen_result_var.set(password)
            strength = self.assess_password_strength(password)
            strength_label.config(text=f"Надёжность: {strength}")
            
        def copy_generated():
            self.root.clipboard_clear()
            self.root.clipboard_append(self.gen_result_var.get())
            messagebox.showinfo("Успех", "Пароль скопирован в буфер обмена!")
            
        ttk.Button(frame, text="Сгенерировать", 
                  command=generate_and_show).grid(row=3, column=0, pady=10, sticky='w')
        ttk.Button(frame, text="Копировать", 
                  command=copy_generated).grid(row=3, column=1, pady=10, sticky='w')

    # --- ФУНКЦИИ ---
    def refresh_password_list(self):
        """Обновление списка паролей"""
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        for item in self.password_vault:
            if self.current_category == "Все" or item['category'] == self.current_category:
                if self.search_var.get().lower() in item['service'].lower():
                    self.tree.insert('', 'end', values=(
                        item['service'],
                        item['username'],
                        item['category'],
                        self.assess_password_strength(item['password'])
                    ), iid=item['id'])

    def filter_by_category(self):
        """Фильтрация по категории"""
        self.current_category = self.category_var.get()
        self.refresh_password_list()

    def filter_entries(self):
        """Фильтрация по поисковому запросу"""
        self.refresh_password_list()

    def show_context_menu(self, event):
        """Показать контекстное меню"""
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)

    def get_selected_entry(self):
        """Получить выбранную запись"""
        selection = self.tree.selection()
        if not selection:
            return None
        item_id = selection[0]
        return next((item for item in self.password_vault if item['id'] == item_id), None)

    def add_password_entry(self):
        """Добавление новой записи"""
        dialog = PasswordDialog(self.root, "Добавить новую запись")
        if dialog.result:
            new_entry = {
                'id': str(uuid.uuid4()),
                'service': dialog.result['service'],
                'username': dialog.result['username'],
                'password': dialog.result['password'],
                'category': dialog.result['category'],
                'created': datetime.now().isoformat(),
                'modified': datetime.now().isoformat()
            }
            self.password_vault.append(new_entry)
            self.save_vault_data(self.password_vault)
            self.refresh_password_list()
            messagebox.showinfo("Успех", "Запись успешно добавлена!")

    def copy_credential(self):
        """Копирование учётных данных"""
        entry = self.get_selected_entry()
        if entry:
            self.root.clipboard_clear()
            self.root.clipboard_append(entry['password'])
            messagebox.showinfo("Успех", "Пароль скопирован в буфер обмена!")

    def show_entry_details(self):
        """Показать детали записи"""
        entry = self.get_selected_entry()
        if entry:
            details = f"""Сервис: {entry['service']}
Логин: {entry['username']}
Пароль: {entry['password']}
Категория: {entry['category']}
Надёжность: {self.assess_password_strength(entry['password'])}
Создано: {entry['created'][:10]}
Изменено: {entry['modified'][:10]}"""
            messagebox.showinfo("Детали записи", details)

    def modify_entry(self):
        """Редактирование записи"""
        entry = self.get_selected_entry()
        if entry:
            dialog = PasswordDialog(self.root, "Редактировать запись", entry)
            if dialog.result:
                entry.update({
                    'service': dialog.result['service'],
                    'username': dialog.result['username'],
                    'password': dialog.result['password'],
                    'category': dialog.result['category'],
                    'modified': datetime.now().isoformat()
                })
                self.save_vault_data(self.password_vault)
                self.refresh_password_list()
                messagebox.showinfo("Успех", "Запись успешно обновлена!")

    def remove_entry(self):
        """Удаление записи"""
        entry = self.get_selected_entry()
        if entry and messagebox.askyesno("Подтверждение", 
                                       f"Удалить запись для {entry['service']}?"):
            self.password_vault = [item for item in self.password_vault if item['id'] != entry['id']]
            self.save_vault_data(self.password_vault)
            self.refresh_password_list()
            messagebox.showinfo("Успех", "Запись удалена!")

class PasswordDialog:
    """Диалог для добавления/редактирования записей"""
    def __init__(self, parent, title, existing_data=None):
        self.parent = parent
        self.result = None
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("500x400")
        self.dialog.grab_set()
        
        self.setup_dialog(existing_data)
        self.dialog.wait_window()
        
    def setup_dialog(self, existing_data):
        """Настройка диалога"""
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill='both', expand=True)
        
        ttk.Label(main_frame, text="Сервис:").grid(row=0, column=0, sticky='w', pady=5)
        self.service_var = tk.StringVar(value=existing_data['service'] if existing_data else '')
        ttk.Entry(main_frame, textvariable=self.service_var, width=30).grid(row=0, column=1, sticky='ew', pady=5)
        
        ttk.Label(main_frame, text="Логин:").grid(row=1, column=0, sticky='w', pady=5)
        self.username_var = tk.StringVar(value=existing_data['username'] if existing_data else '')
        ttk.Entry(main_frame, textvariable=self.username_var, width=30).grid(row=1, column=1, sticky='ew', pady=5)
        
        ttk.Label(main_frame, text="Пароль:").grid(row=2, column=0, sticky='w', pady=5)
        password_frame = ttk.Frame(main_frame)
        password_frame.grid(row=2, column=1, sticky='ew', pady=5)
        
        self.password_var = tk.StringVar(value=existing_data['password'] if existing_data else '')
        password_entry = ttk.Entry(password_frame, textvariable=self.password_var, show='●', width=20)
        password_entry.pack(side='left', fill='x', expand=True)
        
        def toggle_visibility():
            if password_entry.cget('show') == '●':
                password_entry.config(show='')
            else:
                password_entry.config(show='●')
                
        ttk.Button(password_frame, text="👁", width=3, 
                  command=toggle_visibility).pack(side='right', padx=(5,0))
        
        ttk.Label(main_frame, text="Категория:").grid(row=3, column=0, sticky='w', pady=5)
        self.category_var = tk.StringVar(value=existing_data['category'] if existing_data else 'Другое')
        categories = ["Соцсети", "Электронная почта", "Банки", "Работа", "Другое"]
        ttk.Combobox(main_frame, textvariable=self.category_var, 
                    values=categories, state="readonly").grid(row=3, column=1, sticky='w', pady=5)
        
        def generate_password():
            manager = CipherGuardPro(self.parent, True)
            password = manager.generate_strong_password(16)
            self.password_var.set(password)
            
        ttk.Button(main_frame, text="🎲 Сгенерировать пароль", 
                  command=generate_password).grid(row=4, column=1, sticky='w', pady=10)
        
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=5, column=0, columnspan=2, pady=20)
        
        def on_confirm():
            if not all([self.service_var.get(), self.username_var.get(), self.password_var.get()]):
                messagebox.showwarning("Ошибка", "Все поля должны быть заполнены!")
                return
            self.result = {
                'service': self.service_var.get(),
                'username': self.username_var.get(),
                'password': self.password_var.get(),
                'category': self.category_var.get()
            }
            self.dialog.destroy()
            
        def on_cancel():
            self.dialog.destroy()
            
        ttk.Button(button_frame, text="Подтвердить", command=on_confirm).pack(side='right', padx=5)
        ttk.Button(button_frame, text="Отмена", command=on_cancel).pack(side='right')
        
        main_frame.columnconfigure(1, weight=1)

if __name__ == "__main__":
    root = tk.Tk()
    app = CipherGuardPro(root)
    root.mainloop()