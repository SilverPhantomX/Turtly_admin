from services.api_client import APIClient


def obtener_establecimientos(nombre='', id_categoria=None, desplazamiento=0):
    params = {'limite': 20, 'desplazamiento': desplazamiento}
    if nombre.strip():
        params['nombre'] = nombre.strip()[:150]
    if id_categoria is not None:
        params['id_categoria'] = id_categoria
    respuesta = APIClient().get('/establecimientos', params=params)
    respuesta.raise_for_status()
    return respuesta.json()

def obtener_mis_establecimientos(sesion):

    respuesta = sesion.get("/auth/mis-establecimientos")

    return respuesta

def crear_establecimiento(sesion, datos):

    return sesion.post(
        "/establecimientos",
        datos=datos
    )
    
def obtener_establecimiento_admin(
    sesion,
    id_establecimiento
):

    return sesion.get(
        f"/establecimientos/{id_establecimiento}/admin"
    )