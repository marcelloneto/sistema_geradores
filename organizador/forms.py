from django import forms
from .models import (
    Conjunto,
    DocumentoItem,
    EXTENSOES_EDITAVEIS_PERMITIDAS,
    Item,
    MODELO_CODIGO_CHOICES,
    OrdemServico,
    Subconjunto,
    TIPO_DOCUMENTO_CHOICES,
)


class OrdemServicoForm(forms.ModelForm):
    modelo_estrutura_inicial = forms.ChoiceField(
        choices=MODELO_CODIGO_CHOICES,
        initial=Conjunto.MODELO_1,
        required=False,
        label="Modelo de Codificação para os Documentos Iniciais",
    )
    documentos_iniciais = forms.MultipleChoiceField(
        choices=TIPO_DOCUMENTO_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Selecionar Documentos Iniciais para a OS",
    )

    class Meta:
        model = OrdemServico
        fields = [
            'ordem_cadastros',
            'usina',
            'descricao',
            'criado_por',
            'modelo_estrutura_inicial',
            'documentos_iniciais',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'ordem_cadastros' in self.fields:
            self.fields['ordem_cadastros'].required = True
            self.fields['ordem_cadastros'].queryset = (
                self.fields['ordem_cadastros']
                .queryset.select_related('cliente', 'maquina', 'maquina__usina')
                .prefetch_related('usinas', 'maquinas__usina')
                .order_by('-data_registro', 'numero')
            )
            def _rotulo_os(obj):
                cliente = obj.cliente.nome if obj.cliente else 'Sem cliente'
                nome_os = f" - {obj.nome}" if obj.nome else ""
                return f"{obj.numero}{nome_os} ({cliente})"

            self.fields['ordem_cadastros'].label_from_instance = _rotulo_os
            self.fields['ordem_cadastros'].empty_label = "Selecione uma Ordem de Serviço..."
        if 'usina' in self.fields:
            from cadastros.models import OrdemServico as OSCadastros, Usinas
            usinas_qs = self.fields['usina'].queryset.order_by('nome')
            os_cad_id = None
            if self.data.get('ordem_cadastros'):
                os_cad_id = self.data.get('ordem_cadastros')
            elif self.instance and self.instance.ordem_cadastros_id:
                os_cad_id = self.instance.ordem_cadastros_id

            if os_cad_id:
                os_cad = OSCadastros.objects.filter(pk=os_cad_id).prefetch_related('usinas', 'maquinas__usina').first()
                if os_cad:
                    ids_escopo = [u.id for u in os_cad.usinas_escopo]
                    if ids_escopo:
                        usinas_qs = Usinas.objects.filter(id__in=ids_escopo).order_by('nome')
                    else:
                        usinas_qs = Usinas.objects.none()

            self.fields['usina'].queryset = usinas_qs
            self.fields['usina'].empty_label = "Automática (conforme escopo da OS)"
        if 'descricao' in self.fields:
            self.fields['descricao'].widget.attrs.setdefault(
                'placeholder', 'Opcional (padrão: usa o Nome da OS oficial)'
            )


class ConjuntoForm(forms.ModelForm):
    class Meta:
        model = Conjunto
        fields = ['os', 'modelo_codigo', 'acronimo_vv', 'titulo_1', 'disciplina', 'criado_por']

    def __init__(self, *args, **kwargs):
        os_pai = kwargs.pop('os_pai', None)
        super().__init__(*args, **kwargs)
        if os_pai:
            self.fields['os'].queryset = OrdemServico.objects.filter(pk=os_pai.pk)
            self.fields['os'].initial = os_pai
        self.fields['acronimo_vv'].widget.attrs.setdefault('placeholder', 'Ex.: 01 ou 02 (Modelo 1) | 001 (Modelo 2)')
        self.fields['titulo_1'].widget.attrs.setdefault('placeholder', 'Nome do Conjunto ou Componente')


class SubconjuntoForm(forms.ModelForm):
    class Meta:
        model = Subconjunto
        fields = ['conjunto', 'acronimo_uu', 'titulo_2', 'criado_por']

    def __init__(self, *args, **kwargs):
        conjunto_pai = kwargs.pop('conjunto_pai', None)
        super().__init__(*args, **kwargs)
        if conjunto_pai:
            self.fields['conjunto'].queryset = Conjunto.objects.filter(pk=conjunto_pai.pk)
            self.fields['conjunto'].initial = conjunto_pai


class ItemForm(forms.ModelForm):
    class Meta:
        model = Item
        fields = ['subconjunto', 'acronimo_tt', 'titulo_3', 'criado_por']

    def __init__(self, *args, **kwargs):
        subconjunto_pai = kwargs.pop('subconjunto_pai', None)
        super().__init__(*args, **kwargs)
        if subconjunto_pai:
            self.fields['subconjunto'].queryset = Subconjunto.objects.filter(pk=subconjunto_pai.pk)
            self.fields['subconjunto'].initial = subconjunto_pai
            if subconjunto_pai.conjunto.eh_modelo_2:
                self.fields['subconjunto'].label = 'Componente'
                self.fields['acronimo_tt'].label = 'Nº do Item (TTT)'
                self.fields['acronimo_tt'].widget.attrs['placeholder'] = 'Ex.: 001, 002...'
                self.fields['titulo_3'].label = 'Nome do Item'
                self.fields['titulo_3'].widget.attrs['placeholder'] = 'Ex.: Enrolamento do Estator / Montagem'
        elif self.instance and self.instance.pk and self.instance.subconjunto.conjunto.eh_modelo_2:
            self.fields['subconjunto'].label = 'Componente'
            self.fields['acronimo_tt'].label = 'Nº do Item (TTT)'
            self.fields['titulo_3'].label = 'Nome do Item'


class DocumentoItemForm(forms.ModelForm):
    class Meta:
        model = DocumentoItem
        fields = [
            'item',
            'tipo_documento',
            'responsavel',
            'data_emissao_inicial',
            'data_emissao_final',
            'esconder_titulo_2',
            'esconder_titulo_3',
            'titulo_2_custom',
            'titulo_3_custom',
            'criado_por',
        ]
        widgets = {
            'data_emissao_inicial': forms.DateInput(attrs={'type': 'date'}),
            'data_emissao_final': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        item_obj = None
        if self.instance and self.instance.pk:
            item_obj = self.instance.item
        elif self.initial.get('item'):
            item_obj = self.initial.get('item')

        if item_obj and item_obj.subconjunto.conjunto.eh_modelo_2:
            self.fields['esconder_titulo_2'].label = 'Ocultar nome do Componente'
            self.fields['esconder_titulo_3'].label = 'Ocultar nome do Item'
            self.fields['titulo_2_custom'].label = 'Componente customizado (Opcional)'
            self.fields['titulo_3_custom'].label = 'Item customizado (Opcional)'
        else:
            self.fields['esconder_titulo_2'].label = 'Ocultar Conjunto / Subconjunto no título'
            self.fields['esconder_titulo_3'].label = 'Ocultar Item no título'
            self.fields['titulo_2_custom'].label = 'Conjunto customizado (Opcional)'
            self.fields['titulo_3_custom'].label = 'Item customizado (Opcional)'


class DocumentoArquivosForm(forms.ModelForm):
    upload_editavel = forms.FileField(required=False, label="Enviar arquivo editável")
    upload_pdf = forms.FileField(required=False, label="Enviar arquivo PDF")
    upload_adicional = forms.FileField(required=False, label="Enviar arquivo adicional")

    class Meta:
        model = DocumentoItem
        fields = [
            'status',
            'responsavel',
            'revisao',
            'caminho_editavel',
            'caminho_pdf',
            'caminho_adicional',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            permitidas = EXTENSOES_EDITAVEIS_PERMITIDAS.get(self.instance.tipo_documento, [])
            if permitidas:
                self.fields['upload_editavel'].widget.attrs.update({
                    'accept': ','.join(permitidas)
                })

        self.fields['upload_pdf'].widget.attrs.update({'accept': '.pdf'})
