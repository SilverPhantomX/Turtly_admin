from functools import lru_cache
from logging import Filter

from kivy.logger import Logger
from kivy.utils import platform


class _PrivacidadImagenes(Filter):
    def filter(self, record):
        if record.getMessage().startswith("Loader: Failed to load image <"):
            tipo = record.exc_info[0].__name__ if record.exc_info else "Error"
            record.msg = "Loader: falló la carga de una imagen remota (%s)"
            record.args = (tipo,)
            record.exc_info = record.exc_text = None
        return True


@lru_cache(maxsize=1)
def configurar_graficos():
    if platform != "android":
        return

    from kivy.lang import Builder
    from kivymd.uix.behaviors.ripple_behavior import (
        CircularRippleBehavior, M3CommonRipple, RectangularRippleBehavior,
    )
    Logger.addFilter(_PrivacidadImagenes())

    def sin_ripple(self, *_):
        return None

    # Abarca los controles creados por KivyMD en KV y evita también que el
    # ripple M3 cree su FBO antes de que el usuario toque el control.
    Builder.load_string("""
<RectangularRippleBehavior,CircularRippleBehavior,M3CommonRipple,MDSwitch>:
    ripple_effect: False
""")
    RectangularRippleBehavior.call_ripple_animation_methods = sin_ripple
    CircularRippleBehavior.call_ripple_animation_methods = sin_ripple
    M3CommonRipple.call_ripple_animation_methods = sin_ripple
    M3CommonRipple.init_fbos = sin_ripple
