def obtener_resumen_reservas(sesion, id_establecimiento):

    return sesion.get(
        f"/establecimientos/{id_establecimiento}/reservas/admin/resumen"
    )