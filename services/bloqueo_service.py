def obtener_bloqueos(
    sesion,
    id_establecimiento,
    incluir_inactivos=False,
    incluir_pasados=False
):

    return sesion.get(
        f"/establecimientos/{id_establecimiento}/bloqueos",
        params={
            "incluir_inactivos": incluir_inactivos,
            "incluir_pasados": incluir_pasados
        }
    )


def obtener_bloqueo(
    sesion,
    id_establecimiento,
    id_bloqueo
):

    return sesion.get(
        f"/establecimientos/{id_establecimiento}/bloqueos/{id_bloqueo}"
    )


def crear_bloqueo(
    sesion,
    id_establecimiento,
    datos
):

    return sesion.post(
        f"/establecimientos/{id_establecimiento}/bloqueos",
        datos=datos
    )


def desactivar_bloqueo(
    sesion,
    id_establecimiento,
    id_bloqueo
):

    return sesion.patch(
        f"/establecimientos/{id_establecimiento}/bloqueos/{id_bloqueo}/desactivar"
    )


def reactivar_bloqueo(
    sesion,
    id_establecimiento,
    id_bloqueo
):

    return sesion.patch(
        f"/establecimientos/{id_establecimiento}/bloqueos/{id_bloqueo}/reactivar"
    )