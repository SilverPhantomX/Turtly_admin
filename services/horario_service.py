def obtener_horarios(
    sesion,
    id_establecimiento,
    id_recurso=None,
    incluir_inactivos=False
):

    params = {
        "incluir_inactivos": incluir_inactivos
    }

    if id_recurso is not None:
        params["id_recurso"] = id_recurso

    return sesion.get(
        f"/establecimientos/{id_establecimiento}/horarios",
        params=params
    )


def crear_horario(
    sesion,
    id_establecimiento,
    id_recurso,
    datos
):

    return sesion.post(
        f"/establecimientos/{id_establecimiento}/horarios/recurso/{id_recurso}",
        datos=datos
    )


def crear_horarios_masivos(
    sesion,
    id_establecimiento,
    datos
):

    return sesion.post(
        f"/establecimientos/{id_establecimiento}/horarios/masivo",
        datos=datos
    )


def editar_horario(
    sesion,
    id_establecimiento,
    id_horario,
    datos
):

    return sesion.patch(
        f"/establecimientos/{id_establecimiento}/horarios/{id_horario}",
        datos=datos
    )


def desactivar_horario(
    sesion,
    id_establecimiento,
    id_horario
):

    return sesion.patch(
        f"/establecimientos/{id_establecimiento}/horarios/{id_horario}/desactivar"
    )


def reactivar_horario(
    sesion,
    id_establecimiento,
    id_horario
):

    return sesion.patch(
        f"/establecimientos/{id_establecimiento}/horarios/{id_horario}/reactivar"
    )