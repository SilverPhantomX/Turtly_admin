def obtener_asociaciones(
    sesion,
    id_establecimiento,
    incluir_inactivas=False
):

    return sesion.get(
        f"/establecimientos/{id_establecimiento}/asociaciones",
        params={
            "incluir_inactivas": incluir_inactivas
        }
    )


def crear_asociacion(
    sesion,
    id_establecimiento,
    id_recurso,
    id_servicio
):

    return sesion.post(
        f"/establecimientos/{id_establecimiento}/asociaciones",
        datos={
            "id_recurso": id_recurso,
            "id_servicio": id_servicio
        }
    )


def crear_asociaciones_masivas(
    sesion,
    id_establecimiento,
    ids_recursos,
    ids_servicios
):

    return sesion.post(
        f"/establecimientos/{id_establecimiento}/asociaciones/masivo",
        datos={
            "ids_recursos": ids_recursos,
            "ids_servicios": ids_servicios
        }
    )


def desactivar_asociacion(
    sesion,
    id_establecimiento,
    id_recurso,
    id_servicio
):

    return sesion.patch(
        f"/establecimientos/{id_establecimiento}/asociaciones/{id_recurso}/{id_servicio}/desactivar"
    )


def reactivar_asociacion(
    sesion,
    id_establecimiento,
    id_recurso,
    id_servicio
):

    return crear_asociacion(
        sesion,
        id_establecimiento,
        id_recurso,
        id_servicio
    )