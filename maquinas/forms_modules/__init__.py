from .bobinagem import MateriaisBobinagemRoebelForm
from .construtivos import DadosBobinaForm
from .ensaios import DadosEnsaiosForm
from .estator import DadosEstatorForm
from .geometricos import DadosGeometricosForm
from .maquina import DadosMaquinaForm, NovaMaquinaForm
from .perifericos import DadosPerifericosForm

__all__ = [
    "DadosMaquinaForm",
    "NovaMaquinaForm",
    "DadosEstatorForm",
    "DadosGeometricosForm",
    "DadosPerifericosForm",
    "DadosBobinaForm",
    "DadosEnsaiosForm",
    "MateriaisBobinagemRoebelForm",
]
