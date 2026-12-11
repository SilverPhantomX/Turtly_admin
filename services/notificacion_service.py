from requests.exceptions import HTTPError


def verificar_respuesta(respuesta):
    if respuesta is None:
        raise HTTPError("No hay una sesión activa.")
    respuesta.raise_for_status()
    return respuesta


def consultar_resumen(sesion):
    return verificar_respuesta(sesion.get("/notificaciones/resumen")).json()


def obtener_notificaciones(sesion, limite, antes_de=None):
    params = {"limite": limite}
    if antes_de is not None:
        params["antes_de"] = antes_de
    return verificar_respuesta(sesion.get("/notificaciones", params=params)).json()


def marcar_leidas(sesion, id_notificacion=None):
    ruta = "leer-todas" if id_notificacion is None else f"{id_notificacion}/leer"
    verificar_respuesta(sesion.patch(f"/notificaciones/{ruta}"))
