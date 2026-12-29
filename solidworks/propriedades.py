"""Validação e montagem das propriedades por configuração do SolidWorks."""

from dataclasses import dataclass

from django import forms
from django.contrib.auth import get_user_model
from django.utils import timezone

from .geracao import nome_peca_seguro


class NomeArquivoForm(forms.Form):
    nome = forms.CharField(label="Nome do arquivo", max_length=170, required=False)

    def __init__(self, *args, sugestao, **kwargs):
        super().__init__(*args, **kwargs)
        self.sugestao = sugestao
        self.fields["nome"].widget.attrs.update({"placeholder": sugestao, "data-nome-arquivo": sugestao})

    def clean_nome(self):
        nome = self.cleaned_data["nome"]
        return nome_peca_seguro(nome) if nome else ""

    def validar_sugestao(self, nome):
        try:
            return nome_peca_seguro(nome)
        except forms.ValidationError as exc:
            self.add_error("nome", exc)
            return ""


@dataclass(frozen=True)
class ConfiguracaoCAD:
    nome: str
    desenho_id: int | None
    propriedades: dict


@dataclass(frozen=True)
class PecaCAD:
    nome: str
    configuracoes: tuple[ConfiguracaoCAD, ...]


def usuarios_responsaveis():
    return {
        usuario.pk: usuario.get_full_name().strip() or usuario.username
        for usuario in get_user_model().objects.filter(is_active=True)
        .exclude(perfil__ativo_responsavel=False).order_by("first_name", "last_name", "username")
    }


class PropriedadesConfiguracaoForm(forms.Form):
    preencher = forms.BooleanField(label="Preencher propriedades", required=False)
    desenho = forms.TypedChoiceField(label="Desenho técnico", coerce=int, empty_value=None, required=False)
    titulo_1 = forms.CharField(label="Título 01", max_length=200, required=False)
    titulo_2 = forms.CharField(label="Título 02", max_length=200, required=False)
    titulo_3 = forms.CharField(label="Título 03", max_length=200, required=False)
    quantidade = forms.IntegerField(label="Quantidade", min_value=0, max_value=2147483647, required=False)
    codigo_desenho = forms.CharField(label="Nº do Desenho", max_length=120, required=False)
    codigo_cliente = forms.CharField(label="Cód. do Cliente", max_length=120, required=False, initial="-")
    verificador = forms.TypedChoiceField(label="Verificador", coerce=int, empty_value=None, required=False)
    aprovador = forms.TypedChoiceField(label="Aprovador", coerce=int, empty_value=None, required=False)

    def __init__(self, *args, desenhos, usuarios, **kwargs):
        super().__init__(*args, **kwargs)
        self.desenhos = desenhos
        self.usuarios = usuarios
        self.fields["desenho"].choices = [("", "Sem desenho vinculado"), *(
            (pk, desenho["rotulo"]) for pk, desenho in desenhos.items()
        )]
        padrao = next((pk for pk, nome in usuarios.items() if nome.casefold() == "felipe ghirardelli"), None)
        for campo in ("verificador", "aprovador"):
            self.fields[campo].choices = [("", "Selecione"), *usuarios.items()]
            self.fields[campo].initial = padrao
        self.fields["desenho"].widget.attrs["data-desenho"] = ""
        for campo in ("titulo_1", "titulo_2", "titulo_3", "quantidade", "codigo_desenho", "codigo_cliente", "preencher"):
            self.fields[campo].widget.attrs["data-propriedade"] = campo

    def clean(self):
        dados = super().clean()
        if dados.get("preencher") or dados.get("desenho"):
            for campo in ("verificador", "aprovador"):
                if not dados.get(campo) and campo not in self.errors:
                    self.add_error(campo, "Selecione o responsável.")
        return dados

    def configuracao(self, nome):
        dados = self.cleaned_data
        desenho_id = dados["desenho"]
        if not dados["preencher"] and not desenho_id:
            return ConfiguracaoCAD(nome, None, {})

        desenho = self.desenhos.get(desenho_id, {})
        dia = timezone.localdate().isoformat()
        props = {
            "Título 01": self._titulo(dados, desenho, "titulo_1"),
            "Título 02": self._titulo(dados, desenho, "titulo_2"),
            "Título 03": self._titulo(dados, desenho, "titulo_3"),
            "Cód. do Cliente": dados["codigo_cliente"] or desenho.get("codigo_cliente", "-"),
            "Projetista": "Marcello Cesar",
            "Desenhista": "Marcello Cesar",
            "Verificador": self.usuarios[dados["verificador"]],
            "Aprovador": self.usuarios[dados["aprovador"]],
            "Data Projeto": dia,
            "Data de Desenho": dia,
            "Data de Verificação": dia,
            "Data de Aprovação": dia,
            "Data 01": dia,
            "Rev 01": "00",
            "Alteração 01": "Emissão Inicial",
            "Revisão Atual": "00",
        }
        codigo = desenho.get("codigo") or dados["codigo_desenho"]
        if codigo:
            props["N° do Desenho"] = codigo
        quantidade = dados["quantidade"]
        if quantidade is None:
            quantidade = desenho.get("quantidade", "")
        if quantidade != "":
            props["QUANTIDADE"] = str(quantidade)
        return ConfiguracaoCAD(nome, desenho_id, props)

    def _titulo(self, dados, desenho, campo):
        return dados[campo] if self.add_prefix(campo) in self.data else desenho.get(campo, "")

