def obtener_imagenes(
    sesion,
    id_establecimiento,
    incluir_inactivas=False
):

    return sesion.get(
        f"/establecimientos/{id_establecimiento}/imagenes/admin",
        params={
            "incluir_inactivas": incluir_inactivas
        }
    )


def crear_imagen(
    sesion,
    id_establecimiento,
    datos
):

    return sesion.post(
        f"/establecimientos/{id_establecimiento}/imagenes",
        datos=datos
    )


def editar_imagen(
    sesion,
    id_establecimiento,
    id_imagen,
    datos
):

    return sesion.patch(
        f"/establecimientos/{id_establecimiento}/imagenes/{id_imagen}",
        datos=datos
    )


def establecer_portada(
    sesion,
    id_establecimiento,
    id_imagen
):

    return sesion.patch(
        f"/establecimientos/{id_establecimiento}/imagenes/{id_imagen}/portada"
    )


def desactivar_imagen(
    sesion,
    id_establecimiento,
    id_imagen
):

    return sesion.patch(
        f"/establecimientos/{id_establecimiento}/imagenes/{id_imagen}/desactivar"
    )


def reactivar_imagen(
    sesion,
    id_establecimiento,
    id_imagen
):

    return sesion.patch(
        f"/establecimientos/{id_establecimiento}/imagenes/{id_imagen}/reactivar"
    )