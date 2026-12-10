ROLES_ADMIN_RESERVAS = {"propietario", "administrador", "trabajador"}


def puede_administrar_reservas(membresia, id_establecimiento):
    return (
        membresia is not None
        and membresia.get("activo") is True
        and membresia.get("rol") in ROLES_ADMIN_RESERVAS
        and membresia["establecimiento"]["id_establecimiento"] == id_establecimiento
    )


def obtener_reservas(
    sesion,
    id_establecimiento,
    filtros=None
):

    return sesion.get(
        f"/establecimientos/{id_establecimiento}/reservas/admin",
        params=filtros or {}
    )


def obtener_reserva(
    sesion,
    id_establecimiento,
    id_reserva
):

    return sesion.get(
        f"/establecimientos/{id_establecimiento}/reservas/admin/{id_reserva}"
    )


def obtener_resumen_reservas(
    sesion,
    id_establecimiento
):

    return sesion.get(
        f"/establecimientos/{id_establecimiento}/reservas/admin/resumen"
    )


def cambiar_estado_reserva(sesion, id_establecimiento, id_reserva, estado):
    return sesion.patch(
        f"/establecimientos/{id_establecimiento}/reservas/admin/{id_reserva}/estado",
        datos={"estado": estado},
    )


def cancelar_reserva(sesion, id_establecimiento, id_reserva, motivo=None):
    return sesion.patch(
        f"/establecimientos/{id_establecimiento}/reservas/admin/{id_reserva}/cancelar",
        datos={"motivo_cancelacion": motivo} if motivo else {},
    )


def verificar_codigo_acceso(sesion, id_establecimiento, codigo):
    return sesion.post(
        f"/establecimientos/{id_establecimiento}/reservas/admin/verificar-codigo",
        datos={"codigo_acceso": codigo},
    )
