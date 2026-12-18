class ConsoleView:
    def show_menu(self):
        print("\n" + "="*45)
        print("                 ADMIN PANEL             ")
        print("="*45)
        print("--- Керування даними ---")
        print(" 1. Список клієнтів")
        print(" 2. Додати нового клієнта")
        print(" 3. Видалити клієнта")
        print(" 4. Список відправлень (посилок)")
        print(" 5. Зареєструвати нову посилку")
        print("--- Аналітика та Пошук ---")
        print(" 6. Пошук посилок (за вагою та адресою)")
        print(" 7. Історія доставки (за періодом часу)")
        print(" 8. Статистика роботи кур'єрів")
        print("--- Системні ---")
        print(" 9. Згенерувати 100 000 тестових записів")
        print(" 0. Вихід")
        print("="*45)

    def get_user_choice(self):
        return input("Оберіть дію (0-9): ").strip()

    def show_message(self, message):
        print(f"\n{message}")

    def show_error(self, error):
        print(f"\n[ПОМИЛКА] {error}")

    def get_client_input(self):
        print("\n--- Додавання клієнта ---")
        name = input("ПІБ клієнта: ").strip()
        phone = input("Телефон: ").strip()
        email = input("Email: ").strip()
        return name, phone, email

    def get_shipment_input(self):
        print("\n--- Реєстрація посилки ---")
        try:
            weight = float(input("Вага (кг): "))
            origin = input("Адреса відправлення: ").strip()
            dest = input("Адреса доставки: ").strip()
            client_id = int(input("ID клієнта-відправника: "))
            return weight, origin, dest, client_id
        except ValueError:
            self.show_error("Некоректний формат числа!")
            return None

    def show_clients(self, clients):
        if not clients:
            print("\nСписок клієнтів порожній.")
            return
        print("\n{:<5} | {:<25} | {:<15} | {}".format("ID", "ПІБ", "Телефон", "Email"))
        print("-" * 70)
        for c in clients:
            print("{:<5} | {:<25} | {:<15} | {}".format(c[0], c[1], c[2], c[3]))

    def show_shipments(self, shipments):
        if not shipments:
            print("\nСписок відправлень порожній.")
            return
        print("\n{:<5} | {:<10} | {:<25} | {:<25} | {}".format("ID", "Вага (кг)", "Звідки", "Куди", "ID Клієнта"))
        print("-" * 90)
        for s in shipments:
            print("{:<5} | {:<10} | {:<25} | {:<25} | {}".format(s[0], s[1], s[2][:25], s[3][:25], s[4]))

    def show_analytics_results(self, title, headers, data, elapsed_ms):
        print(f"\n--- {title} ---")
        print(f"Час виконання запиту: {elapsed_ms:.2f} мс")
        print("-" * 60)
        if not data:
            print("Даних не знайдено.")
            return
        
        # Динамічний вивід таблиці залежно від кількості колонок
        for row in data:
            formatted_row = " | ".join(str(item) for item in row)
            print(formatted_row)