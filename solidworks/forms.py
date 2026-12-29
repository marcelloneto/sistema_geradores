from collections import defaultdict
from decimal import Decimal

from django import forms

from .equacoes import entradas
from .modelos_cad import modelos_disponiveis


class MedidaDecimalField(forms.DecimalField):
    def to_python(self, value):
        if isinstance(value, str):
            value = value.strip().replace(",", ".")
        return super().to_python(value)

    def prepare_value(self, value):
        if isinstance(value, Decimal):
            return format(value, "f").replace(".", ",")
        return value


class ModeloCADForm(forms.Form):
    revisar = forms.BooleanField(label="Revisei as medidas e os valores de referência do TXT.")

    def __init__(self, *args, medidas, modelo, barras_iguais=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.opcoes = modelos_disponiveis(modelo, barras_iguais=barras_iguais)
        self.por_modelo = {item: tuple(entradas(item)) for item in self.opcoes}
        for item in self.opcoes:
            chave = f"gerar_{item.chave}"
            self.fields[chave] = forms.BooleanField(
                label=item.titulo, initial=item == modelo, required=False,
                widget=forms.CheckboxInput(attrs={"data-modelo": item.chave}),
            )
        selecionados = self.modelos_selecionados()
        ativos = {entrada.nome for item in selecionados for entrada in self.por_modelo[item]}
        unicas = {}
        for item in (*selecionados, *(m for m in self.opcoes if m not in selecionados)):
            for entrada in self.por_modelo[item]:
                unicas.setdefault(entrada.nome, entrada)
        self.entradas = tuple(unicas.values())
        for entrada in self.entradas:
            nome = entrada.nome
            origem = "Cadastro da máquina" if nome in medidas else "Referência do TXT"
            if nome in medidas and medidas[nome] is None:
                origem = "Informe a medida para este modelo"
            argumentos = {
                "label": entrada.rotulo, "initial": medidas.get(nome, entrada.referencia),
                "required": False, "disabled": self.is_bound and nome not in ativos,
                "min_value": entrada.minimo, "max_value": Decimal("99999999"), "help_text": origem,
            }
            if entrada.unidade:
                campo = MedidaDecimalField(
                    max_digits=14, decimal_places=6,
                    widget=forms.TextInput(attrs={"inputmode": "decimal"}), **argumentos,
                )
            else:
                argumentos["initial"] = int(argumentos["initial"])
                campo = forms.IntegerField(widget=forms.TextInput(attrs={"inputmode": "numeric"}), **argumentos)
            if nome not in medidas:
                campo.widget.attrs["data-referencia-editavel"] = ""
                if self.is_bound and self.add_prefix(nome) in self.data:
                    campo.widget.attrs["data-editado"] = "true"
            self.fields[nome] = campo

    def modelos_selecionados(self):
        return tuple(item for item in self.opcoes if self[f"gerar_{item.chave}"].value())

    @property
    def secoes_medidas(self):
        selecionados = set(self.modelos_selecionados())
        vistos = set()
        for item in self.opcoes:
            selecionado = item in selecionados
            grupos = defaultdict(list)
            for entrada in self.por_modelo[item]:
                campos = grupos[entrada.grupo]
                if selecionado and entrada.nome not in vistos:
                    campos.append((self[entrada.nome], entrada.unidade))
                    vistos.add(entrada.nome)
            yield item, selecionado, grupos.items()

    @property
    def medidas_nao_exibidas(self):
        exibidos = {campo.name for _, _, grupos in self.secoes_medidas for _, campos in grupos for campo, _ in campos}
        return [(self[entrada.nome], entrada.unidade) for entrada in self.entradas if entrada.nome not in exibidos]

    @property
    def medidas_selecionadas(self):
        return [campo for _, _, grupos in self.secoes_medidas for _, campos in grupos for campo, _ in campos]

    @property
    def mapa_medidas(self):
        return {
            item.chave: {entrada.nome: entrada.grupo for entrada in entradas_modelo}
            for item, entradas_modelo in self.por_modelo.items()
        }

    @property
    def detalhes_medidas(self):
        return {
            item.chave: {
                entrada.nome: {
                    "rotulo": f"{entrada.rotulo} ({entrada.unidade})" if entrada.unidade else entrada.rotulo,
                    "referencia": format(entrada.referencia, "f").replace(".", ","),
                }
                for entrada in entradas_modelo
            }
            for item, entradas_modelo in self.por_modelo.items()
        }

    def clean(self):
        dados = super().clean()
        selecionados = self.modelos_selecionados()
        if not selecionados:
            raise forms.ValidationError("Selecione pelo menos um modelo para gerar.")
        for nome in {entrada.nome for item in selecionados for entrada in self.por_modelo[item]}:
            if nome not in self.errors and dados.get(nome) is None:
                self.add_error(nome, "Informe esta medida para gerar o modelo selecionado.")
        return dados

    def valores_equacoes(self):
        return {
            entrada.nome: self.cleaned_data[entrada.nome]
            for item in self.modelos_selecionados() for entrada in self.por_modelo[item]
        }
