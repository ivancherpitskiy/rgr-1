from model_orm import DatabaseModelORM as DatabaseModel
from view import ConsoleView
from controller import Controller

if __name__ == "__main__":
    model = DatabaseModel()
    view = ConsoleView()
    controller = Controller(model, view)
    controller.run()