"""Ejercita la pantalla Personal mediante FastAPI y la base aislada de pruebas."""
import json
import sys
from time import monotonic

from kivy.clock import Clock
from kivymd.uix.button import MDButton, MDButtonText

from main import TurtlyAdminApp
from services import sesion as almacenamiento_sesion
from services.sesion import Sesion


def esperar(condicion, mensaje):
    limite = monotonic() + 12
    while not condicion() and monotonic() < limite:
        Clock.tick()
    assert condicion(), mensaje


def textos(raiz):
    return [widget.text for widget in raiz.walk(restrict=True) if hasattr(widget, "text")]


def pulsar(raiz, texto):
    boton = next(
        w for w in raiz.walk(restrict=True)
        if isinstance(w, MDButton) and any(isinstance(h, MDButtonText) and h.text == texto for h in w.children)
    )
    assert not boton.disabled, f"{texto} está deshabilitado"
    boton.dispatch("on_release")


def ejecutar(datos):
    # Usa el inicio de sesión real sin persistir credenciales de prueba en el llavero.
    almacenamiento_sesion.guardar_token = lambda _: None
    almacenamiento_sesion.eliminar_token = lambda: None
    app = TurtlyAdminApp()
    app.root = app.build()
    pantalla = app.root.get_screen("personal")
    gestion = app.root.get_screen("gestion")
    usuarios = datos["usuarios"]
    id_est = datos["id_est"]
    ruta = f"/establecimientos/{id_est}/personal"
    problemas = []

    def conectar(rol):
        sesion = Sesion()
        sesion.api.base_url = datos["url"]
        assert sesion.iniciar(usuarios[rol], "TurtlyTest2026!") == [], f"Inicio de {rol}"
        return sesion

    def abrir_personal():
        pulsar(gestion, "Personal")
        assert app.root.current == "personal"
        esperar(lambda: not pantalla.cargando, "listado de personal")

    def entrar(rol, establecimiento=id_est):
        app.root.current = "carga"
        app.sesion = conectar(rol)
        membresias = app.sesion.get("/auth/mis-establecimientos")
        assert membresias.status_code == 200
        seleccion = next(m for m in membresias.json() if m["establecimiento"]["id_establecimiento"] == establecimiento)
        app.root.get_screen("mis_establecimientos").seleccionar_establecimiento(seleccion)
        app.root.current = "gestion"
        abrir_personal()

    def esperar_operacion():
        esperar(lambda: not pantalla.operacion and not pantalla.cargando, "operación de personal")

    def miembro(rol):
        return next(t for t in pantalla.lista.children if usuarios[rol] in textos(t))

    def incorporar(correo, mensaje):
        pantalla.correo.text = correo
        pulsar(pantalla.formulario, "Incorporar")
        esperar_operacion()
        assert mensaje in textos(pantalla.avisos), (mensaje, textos(pantalla.avisos))

    def cambiar(rol, accion, confirmar, mensaje):
        pulsar(miembro(rol), accion)
        pulsar(pantalla.dialogo_accion, confirmar)
        esperar_operacion()
        assert mensaje in textos(pantalla.avisos)

    control = conectar("propietario")
    entrar("propietario")
    assert len(pantalla.lista.children) == 4
    assert "Desactivar membresía" not in textos(miembro("propietario"))
    assert "Cambiar rol" not in textos(miembro("cuenta_inactiva"))
    assert "Reactivar membresía" not in textos(miembro("cuenta_inactiva"))
    assert "Cuenta desactivada" in textos(miembro("cuenta_inactiva"))

    pulsar(pantalla, "Incorporar personal")
    incorporar("correo-inválido", "Ingresa un correo electrónico válido.")
    incorporar("ausente@example.com", "El usuario no está registrado o está inactivo.")
    incorporar(usuarios["cuenta_inactiva"], "El usuario no está registrado o está inactivo.")
    assert control.post(ruta, datos={"correo": usuarios["duplicado"], "rol": "trabajador"}).status_code == 201
    incorporar(usuarios["duplicado"], "El usuario ya pertenece al establecimiento.")
    if usuarios["duplicado"] not in textos(pantalla.lista):
        problemas.append("La lista no se actualizó al detectar una incorporación simultánea.")
    pulsar(pantalla.formulario, "Trabajador")
    opcion = next(item for item in pantalla.menu_roles.items if item["text"] == "Administrador")
    opcion["on_release"]()
    incorporar(usuarios["nuevo_admin"], "Miembro incorporado.")
    assert "Administrador" in textos(miembro("nuevo_admin"))

    entrar("administrador")
    pulsar(pantalla, "Incorporar personal")
    assert pantalla.selector_rol.disabled and pantalla.rol_nuevo == "trabajador"
    incorporar(usuarios["nuevo_trabajador"], "Miembro incorporado.")
    assert "Trabajador" in textos(miembro("nuevo_trabajador"))
    assert app.sesion.post(ruta, datos={"correo": usuarios["ajeno"], "rol": "administrador"}).status_code == 403
    assert "Cambiar rol" not in textos(pantalla.lista)
    assert "Desactivar membresía" not in textos(miembro("nuevo_admin"))

    entrar("trabajador")
    assert not {"Incorporar personal", "Cambiar rol", "Desactivar membresía", "Reactivar membresía"}.intersection(
        textos(pantalla),
    )
    for sesion in (app.sesion, conectar("cliente"), conectar("ajeno")):
        assert sesion.patch(f"{ruta}/{datos['admin_id']}/rol", datos={"rol": "trabajador"}).status_code == 403
    assert conectar("ajeno").get(ruta).status_code == 403
    assert control.api.get(ruta).status_code == 401

    entrar("propietario")
    cambiar("nuevo_trabajador", "Cambiar rol", "Cambiar rol", "Rol actualizado.")
    assert "Administrador" in textos(miembro("nuevo_trabajador"))
    cambiar("nuevo_trabajador", "Cambiar rol", "Cambiar rol", "Rol actualizado.")
    assert "Trabajador" in textos(miembro("nuevo_trabajador"))
    sesion_admin = conectar("administrador")
    cambiar("administrador", "Desactivar membresía", "Desactivar", "Membresía desactivada.")
    assert sesion_admin.get(ruta).status_code == 403
    cambiar("administrador", "Reactivar membresía", "Reactivar", "Membresía reactivada.")
    assert sesion_admin.get(ruta).status_code == 200

    entrar("propietario", datos["otro"])
    assert len(pantalla.lista.children) == 1 and usuarios["nuevo_admin"] not in textos(pantalla.lista)
    entrar("administrador")
    sesion_trabajador = conectar("trabajador")
    cambiar("trabajador", "Desactivar membresía", "Desactivar", "Membresía desactivada.")
    assert sesion_trabajador.get(ruta).status_code == 403
    cambiar("trabajador", "Reactivar membresía", "Reactivar", "Membresía reactivada.")
    assert sesion_trabajador.get(ruta).status_code == 200

    pulsar(pantalla, "Incorporar personal")
    pantalla.correo.text = usuarios["ajeno"]
    assert control.patch(f"{ruta}/{datos['admin_id']}/rol", datos={"rol": "trabajador"}).status_code == 200
    pantalla.cargar()
    esperar(lambda: not pantalla.cargando, "actualización tras reducir permisos")
    if pantalla.formulario.parent is not None:
        problemas.append("El formulario quedó abierto cuando se retiró el permiso para incorporar.")
    pantalla.volver()
    if "Configuración" in textos(gestion):
        problemas.append("Gestión conservó el menú de administrador después de actualizar el rol.")
    abrir_personal()
    assert control.patch(f"{ruta}/{datos['admin_id']}/desactivar").status_code == 200
    pantalla.cargar()
    esperar(lambda: not pantalla.cargando, "recarga con membresía revocada")
    assert "No tienes acceso al personal del establecimiento." in textos(pantalla.lista)
    pantalla.volver()
    if app.root.current != "mis_establecimientos" or app.establecimiento_actual is not None:
        problemas.append("La navegación conservó el establecimiento tras revocar el acceso.")
    print("Personal por HTTP: incorporación, cambio de rol, estado, sesiones vigentes y aislamiento verificados.")
    assert not problemas, "\n".join(problemas)


if __name__ == "__main__":
    ejecutar(json.load(sys.stdin))
