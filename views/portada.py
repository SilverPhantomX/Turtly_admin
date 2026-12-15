from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from urllib.parse import urlsplit

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.loader import Loader
from kivy.metrics import dp
from kivy.uix.image import Image
from kivymd.uix.anchorlayout import MDAnchorLayout
from kivymd.uix.label import MDIcon

from services.logging_seguro import registrar_error_tarea
from views.estilos import AZUL_SUAVE, GRIS_ICONO


_consultas = ThreadPoolExecutor(max_workers=4, thread_name_prefix="portadas")


def url_portada(imagenes):
    if not isinstance(imagenes, list):
        return None
    for imagen in imagenes:
        if not isinstance(imagen, dict) or imagen.get("es_portada") is not True or imagen.get("activo") is not True:
            continue
        url = imagen.get("imagen_url")
        if isinstance(url, str):
            try:
                partes = urlsplit(url)
                if partes.scheme in ("http", "https") and partes.hostname:
                    return url
            except ValueError:
                continue
    return None


class Portada(MDAnchorLayout):
    def __init__(self, *, url=None, consultar=None, tamano_icono=48, **kwargs):
        super().__init__(md_bg_color=AZUL_SUAVE, radius=[dp(10)], **kwargs)
        self.marcador = MDIcon(
            icon="store-outline", theme_text_color="Custom", text_color=GRIS_ICONO,
            theme_font_size="Custom", font_size=dp(tamano_icono), halign="center",
        )
        self.add_widget(self.marcador)
        if url:
            self.mostrar(url)
        elif consultar:
            Clock.schedule_once(lambda _: self._solicitar(consultar), 0)

    def _solicitar(self, consultar):
        def leer():
            try:
                datos = consultar()
                return url_portada(datos) if isinstance(datos, list) else datos
            except Exception as error:
                registrar_error_tarea(error)
                return None

        def completar(resultado):
            Clock.schedule_once(lambda _: self.mostrar(resultado.result()) if self.get_root_window() else None, 0)

        _consultas.submit(leer).add_done_callback(completar)

    def mostrar(self, url):
        if not url:
            return
        if isinstance(url, bytes):
            try:
                textura = CoreImage(BytesIO(url), ext="jpg").texture
            except (ValueError, OSError, TypeError):
                return
            if textura:
                self.add_widget(Image(texture=textura, fit_mode="cover"))
                self.marcador.opacity = 0
            return
        portada = Loader.image(url)
        if portada.loaded:
            self._lista(portada)
        else:
            portada.bind(on_load=self._lista)

    def _lista(self, portada):
        if portada.image is not Loader.error_image and portada.texture is not None:
            self.add_widget(Image(texture=portada.texture, fit_mode="cover"))
            self.marcador.opacity = 0
