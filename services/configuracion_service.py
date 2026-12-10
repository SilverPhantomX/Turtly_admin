def obtener_configuracion(
    sesion,
    id_establecimiento
):

    return sesion.get(
        f"/establecimientos/{id_establecimiento}/configuracion"
    )


def actualizar_configuracion(
    sesion,
    id_establecimiento,
    datos
):

    return sesion.patch(
        f"/establecimientos/{id_establecimiento}/configuracion",
        datos=datos
    )