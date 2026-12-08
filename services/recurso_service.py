def obtener_recursos(
    sesion,
    id_establecimiento,
    incluir_inactivos=False
):

    return sesion.get(
        f"/establecimientos/{id_establecimiento}/recursos",
        params={
            "incluir_inactivos": incluir_inactivos
        }
    )
    
def crear_recurso(sesion, id_establecimiento, datos):

    return sesion.post(
        f"/establecimientos/{id_establecimiento}/recursos",
        datos=datos
    )
    
def editar_recurso(
    sesion,
    id_establecimiento,
    id_recurso,
    datos
):

    return sesion.patch(
        f"/establecimientos/{id_establecimiento}/recursos/{id_recurso}",
        datos=datos
    )
    
def desactivar_recurso(
    sesion,
    id_establecimiento,
    id_recurso
):

    return sesion.patch(
        f"/establecimientos/{id_establecimiento}/recursos/{id_recurso}/desactivar"
    )


def reactivar_recurso(
    sesion,
    id_establecimiento,
    id_recurso
):

    return sesion.patch(
        f"/establecimientos/{id_establecimiento}/recursos/{id_recurso}/reactivar"
    )