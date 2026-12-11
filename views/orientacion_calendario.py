from kivy.logger import Logger
from kivy.utils import platform


def crear_control_orientacion():
    if platform != "android":
        return lambda _: None

    try:
        from android.runnable import run_on_ui_thread
        from jnius import JavaException, autoclass
    except ImportError:
        Logger.warning("Calendario: no se pudo cargar el puente Android de orientación")
        return lambda _: None

    try:
        actividad_python = autoclass("org.kivy.android.PythonActivity")
        orientacion_usuario = autoclass("android.content.pm.ActivityInfo").SCREEN_ORIENTATION_FULL_USER
    except (JavaException, RuntimeError):
        Logger.warning("Calendario: no se pudo inicializar el control de orientación")
        return lambda _: None

    anterior = None

    @run_on_ui_thread
    def cambiar(activo):
        nonlocal anterior
        actividad = actividad_python.mActivity
        if actividad is None:
            return
        try:
            if activo and anterior is None:
                orientacion = actividad.getRequestedOrientation()
                actividad.setRequestedOrientation(orientacion_usuario)
                anterior = orientacion
            elif not activo and anterior is not None:
                actividad.setRequestedOrientation(anterior)
                anterior = None
        except JavaException:
            Logger.warning("Calendario: Android no pudo cambiar la orientación")

    return cambiar
