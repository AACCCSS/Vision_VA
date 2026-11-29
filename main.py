"""Menú de backend para seleccionar qué interfaz Tkinter arrancar."""

import importlib


INTERFACES = {
    "1": ("Cámara en vivo", "Interfaces.camera_interface"),
    "2": ("Evaluar fotos de galería", "Interfaces.photo_interface"),
    "3": ("Evaluar videos de galería", "Interfaces.video_interface"),
    "4": ("Aprendizaje manual sobre fotos", "Interfaces.learning_interface"),
}

# 

def select_interface():
    while True:
        print("\n=== V.A — Menú principal ===")
        for key, (label, _) in INTERFACES.items():
            print("{}. {}".format(key, label))
        print("0. Salir")
        choice = input("Selecciona una interfaz: ").strip()
        if choice == "0" or choice in INTERFACES:
            return choice
        print("Opción inválida; elige 0, 1, 2, 3 o 4.")


def main():
    while True:
        choice = select_interface()
        if choice == "0":
            return

        module_name = INTERFACES[choice][1]
        interface_module = importlib.import_module(module_name)
        interface_module.run()


if __name__ == "__main__":
    main()
