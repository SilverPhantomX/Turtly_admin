def obtener_servicios(sesion, id_establecimiento, incluir_inactivos=False):
    return sesion.get(
        f'/establecimientos/{id_establecimiento}/servicios',
        params={'incluir_inactivos': incluir_inactivos}
    )


def crear_servicio(sesion, id_establecimiento, datos):
    return sesion.post(
        f'/establecimientos/{id_establecimiento}/servicios', datos=datos
    )


def editar_servicio(sesion, id_establecimiento, id_servicio, datos):
    return sesion.patch(
        f'/establecimientos/{id_establecimiento}/servicios/{id_servicio}', datos=datos
    )
    
def desactivar_servicio(
    sesion,
    id_establecimiento,
    id_servicio
):

    return sesion.patch(
        f"/establecimientos/{id_establecimiento}/servicios/{id_servicio}/desactivar"
    )


def reactivar_servicio(
    sesion,
    id_establecimiento,
    id_servicio
):

    return sesion.patch(
        f"/establecimientos/{id_establecimiento}/servicios/{id_servicio}/reactivar"
    )
