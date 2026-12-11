from threading import Thread
from traceback import extract_tb
from kivy.clock import Clock
from kivy.logger import Logger


def ejecutar_tarea(tarea, al_completar, al_error):

    def ejecutar():
        try:
            resultado = tarea()

        except Exception as error:
            # No volcar valores locales, cabeceras ni texto de la excepción.
            traza = "\n".join(
                f"  {marco.filename}:{marco.lineno} en {marco.name}"
                for marco in extract_tb(error.__traceback__)
            )
            nombre = getattr(tarea, "__qualname__", type(tarea).__name__)
            Logger.error(f"Turtly: tarea {nombre} falló ({type(error).__name__})\n{traza}")
            Clock.schedule_once(
                lambda dt: al_error(
                    "Ocurrió un error inesperado."
                ), 0
            )
            return

        Clock.schedule_once(
            lambda dt: al_completar(resultado), 0
        )

    Thread(
        target=ejecutar,
        daemon=True
    ).start()
