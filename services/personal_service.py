ROLES_CONSULTA_PERSONAL = {"propietario", "administrador", "trabajador"}


def puede_consultar_personal(membresia):
    return (
        membresia is not None
        and membresia.get("activo") is True
        and membresia.get("rol") in ROLES_CONSULTA_PERSONAL
    )


def roles_para_incorporar(membresia):
    if not puede_consultar_personal(membresia):
        return ()
    return {
        "propietario": ("trabajador", "administrador"),
        "administrador": ("trabajador",),
    }.get(membresia["rol"], ())


def puede_cambiar_roles(membresia):
    return puede_consultar_personal(membresia) and membresia["rol"] == "propietario"


def obtener_personal(sesion, id_establecimiento, incluir_inactivos=False):
    return sesion.get(
        f"/establecimientos/{id_establecimiento}/personal",
        params={"incluir_inactivos": incluir_inactivos},
    )


def incorporar_personal(sesion, id_establecimiento, correo, rol):
    return sesion.post(
        f"/establecimientos/{id_establecimiento}/personal",
        datos={"correo": correo, "rol": rol},
    )


def cambiar_rol_personal(sesion, id_establecimiento, id_membresia, rol):
    return sesion.patch(
        f"/establecimientos/{id_establecimiento}/personal/{id_membresia}/rol",
        datos={"rol": rol},
    )


def cambiar_estado_membresia(sesion, id_establecimiento, id_membresia, activo):
    accion = "reactivar" if activo else "desactivar"
    return sesion.patch(f"/establecimientos/{id_establecimiento}/personal/{id_membresia}/{accion}")
