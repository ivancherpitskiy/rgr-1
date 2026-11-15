class Controller:
    def __init__(self, model, view):
        self.model = model
        self.view = view

    def run(self):
        if not self.model.check_connection():
            self.view.show_error("Немає підключення до бази даних. Роботу завершено.")
            return

        while True:
            self.view.show_menu()
            choice = self.view.get_user_choice()

            if choice == '1':
                clients = self.model.get_clients()
                self.view.show_clients(clients)
            
            elif choice == '2':
                client_data = self.view.get_client_input()
                if client_data:
                    self.model.add_client(*client_data)
                    self.view.show_message("[OK] Клієнта додано (якщо не було помилок бази).")
            
            elif choice == '3':
                client_id = input("Введіть ID клієнта для видалення: ").strip()
                if client_id.isdigit():
                    self.model.delete_client(int(client_id))
                else:
                    self.view.show_error("ID має бути числом!")
            
            elif choice == '4':
                shipments = self.model.get_shipments()
                self.view.show_shipments(shipments)
            
            elif choice == '5':
                shipment_data = self.view.get_shipment_input()
                if shipment_data:
                    self.model.add_shipment(*shipment_data)
                    self.view.show_message("[OK] Запит на створення відправлення виконано.")
            
            elif choice == '6':
                try:
                    min_w = float(input("Мінімальна вага: "))
                    max_w = float(input("Максимальна вага: "))
                    addr = input("Частина адреси відправлення: ").strip()
                    res, ms = self.model.search_shipments(min_w, max_w, addr)
                    self.view.show_analytics_results("Результати пошуку посилок", [], res, ms)
                except ValueError:
                    self.view.show_error("Некоректно введена вага!")
            
            elif choice == '7':
                d_start = input("Початкова дата (YYYY-MM-DD HH:MM:SS): ").strip()
                d_end = input("Кінцева дата (YYYY-MM-DD HH:MM:SS): ").strip()
                res, ms = self.model.search_tracking_by_date(d_start, d_end)
                self.view.show_analytics_results("Історія трекінгу", [], res, ms)
            
            elif choice == '8':
                res, ms = self.model.get_courier_stats()
                self.view.show_analytics_results("Статистика кур'єрів", [], res, ms)
            
            elif choice == '9':
                confirm = input("Генерація 100 000 записів може зайняти певний час. Продовжити? (y/n): ")
                if confirm.lower() == 'y':
                    ms = self.model.generate_mass_data(100000)
                    self.view.show_message(f"Генерацію завершено за {ms:.2f} сек.")
            
            elif choice == '0':
                self.model.close()
                self.view.show_message("Роботу з Логістичною Панеллю завершено. Гарного дня!")
                break
            
            else:
                self.view.show_error("Невідома команда. Спробуйте ще раз.")