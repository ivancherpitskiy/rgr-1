from model import DatabaseModel
from view import ConsoleView
from controller import Controller

if __name__ == "__main__":
    # Ініціалізація компонентів MVC
    model = DatabaseModel()
    view = ConsoleView()
    controller = Controller(model, view)
    
    # Запуск головного циклу програми
    controller.run()