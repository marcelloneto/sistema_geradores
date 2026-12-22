from django import forms
from .models import (
    Conjunto,
    DocumentoItem,
    EXTENSOES_EDITAVEIS_PERMITIDAS,
    Item,
    OrdemServico,
    Subconjunto,
    TIPO_DOCUMENTO_CHOICES,
    obter_choices_usuarios,
)


def _configurar_campo_usuario(
    form: forms.ModelForm,
    campo_nome: str,
    obrigatorio: bool = True,
    rotulo_vazio: str = "Selecione...",
) -> None:
    if campo_nome not in form.fields:
        return
    valor_atual = None
    if getattr(form, "instance", None) and getattr(form.instance, "pk", None):
        valor_atual = getattr(form.instance, campo_nome, None)
    field_original = form.fields[campo_nome]
    form.fields[campo_nome] = forms.ChoiceField(
        label=field_original.label,
        required=obrigatorio,
        choices=obter_choices_usuarios(
            incluir_vazio=True,
            valor_atual=valor_atual,
            rotulo_vazio=rotulo_vazio,
        ),
        initial=form.initial.get(campo_nome) or valor_atual or "",
    )


class OrdemServicoForm(forms.ModelForm):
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
            'modelo_codigo',
            'descricao',
            'criado_por',
            'documentos_iniciais',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'ordem_cadastros' in self.fields:
            self.fields['ordem_cadastros'].required = True
            qs_os = (
                self.fields['ordem_cadastros']
                .queryset.select_related('cliente', 'maquina', 'maquina__usina')
                .prefetch_related('usinas', 'maquinas__usina')
                .order_by('-data_registro', 'numero')
            )
            if not (self.instance and self.instance.pk):
                qs_os = qs_os.filter(documentos_organizador__isnull=True)
            self.fields['ordem_cadastros'].queryset = qs_os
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
        if 'modelo_codigo' in self.fields:
            if self.instance and self.instance.pk:
                if self.instance.possui_itens:
                    self.fields['modelo_codigo'].disabled = True
                    self.fields['modelo_codigo'].help_text = (
                        "Bloqueado: esta OS já possui itens cadastrados. "
                        "O modelo de estruturação só pode ser alterado enquanto não houver nenhum item criado."
                    )
                else:
                    self.fields['modelo_codigo'].help_text = (
                        "Pode ser alterado enquanto esta OS ainda não possuir nenhum item cadastrado."
                    )
            else:
                self.fields['modelo_codigo'].help_text = (
                    "Define o padrão de codificação de toda a OS. Após criar o primeiro item, não poderá mais ser alterado."
                )
        if 'descricao' in self.fields:
            self.fields['descricao'].label = 'Título nos Documentos / Complemento (opcional)'
            self.fields['descricao'].help_text = (
                'Se preenchido, substitui o Nome da OS nos títulos dos documentos '
                '(sem alterar o nome da pasta). Deixe vazio para usar o Nome da OS oficial.'
            )
            self.fields['descricao'].widget.attrs.setdefault(
                'placeholder', 'Opcional (padrão: usa o Nome da OS oficial)'
            )
        _configurar_campo_usuario(self, 'criado_por', obrigatorio=False, rotulo_vazio="Selecione o responsável...")

    def clean_ordem_cadastros(self):
        ordem_cad = self.cleaned_data.get('ordem_cadastros')
        if ordem_cad:
            duplicada = OrdemServico.objects.filter(ordem_cadastros=ordem_cad)
            if self.instance and self.instance.pk:
                duplicada = duplicada.exclude(pk=self.instance.pk)
            if duplicada.exists():
                raise forms.ValidationError(
                    "Esta Ordem de Serviço oficial já possui uma organização cadastrada no Organizador."
                )
        return ordem_cad


class ConjuntoForm(forms.ModelForm):
    class Meta:
        model = Conjunto
        fields = ['os', 'acronimo_vv', 'titulo_1', 'criado_por']

    def __init__(self, *args, **kwargs):
        os_pai = kwargs.pop('os_pai', None)
        super().__init__(*args, **kwargs)
        os_alvo = os_pai or (self.instance.os if getattr(self.instance, 'os_id', None) else None)
        if os_pai:
            self.fields['os'].queryset = OrdemServico.objects.filter(pk=os_pai.pk)
            self.fields['os'].empty_label = None
            self.fields['os'].initial = os_pai
        if os_alvo:
            if os_alvo.eh_modelo_2:
                self.fields['acronimo_vv'].label = 'Nº do Componente (VVV)'
                self.fields['acronimo_vv'].widget.attrs['placeholder'] = 'Ex.: 001 (Geral) ou 002, 003...'
                self.fields['titulo_1'].label = 'Nome do Componente (Opcional para 001 / Geral)'
                self.fields['titulo_1'].widget.attrs['placeholder'] = 'Ex.: Estator Completo (ou deixe vazio para 001 - Geral)'
            else:
                self.fields['acronimo_vv'].label = 'Nº do Conjunto (VV)'
                self.fields['acronimo_vv'].widget.attrs['placeholder'] = 'Ex.: 01 (Geral) ou 02'
                self.fields['titulo_1'].label = 'Título 1 (Nome do Conjunto)'
                self.fields['titulo_1'].widget.attrs['placeholder'] = 'Ex.: Estrutura do Carretel (ou Geral do Projeto)'

            if not (self.instance and self.instance.pk) and not self.is_bound:
                proximo = os_alvo.proximo_codigo_conjunto()
                self.initial.setdefault('acronimo_vv', proximo)
                self.fields['acronimo_vv'].initial = self.initial['acronimo_vv']
        else:
            self.fields['acronimo_vv'].widget.attrs.setdefault('placeholder', 'Ex.: 01 ou 02 (Modelo 1) | 001 (Modelo 2)')
            self.fields['titulo_1'].widget.attrs.setdefault('placeholder', 'Nome do Conjunto ou Componente')
        _configurar_campo_usuario(self, 'criado_por', obrigatorio=True)


def rotulo_conjunto(conjunto):
    return f"{conjunto.acronimo_vv} - {conjunto.titulo_1 or 'Geral'}"


def queryset_subconjuntos_os(os_pai):
    if os_pai is None:
        return Subconjunto.objects.none()
    qs = Subconjunto.objects.filter(conjunto__os=os_pai).select_related("conjunto__os")
    if os_pai.eh_modelo_2:
        return qs.filter(acronimo_uu="000").order_by("conjunto__acronimo_vv")
    return qs.exclude(acronimo_uu="000").order_by("conjunto__acronimo_vv", "acronimo_uu")


def garantir_subconjuntos_internos(os_pai):
    if os_pai is None or not os_pai.eh_modelo_2:
        return
    existentes = queryset_subconjuntos_os(os_pai).values("conjunto_id")
    for componente in os_pai.conjuntos.exclude(pk__in=existentes):
        Subconjunto.objects.get_or_create(
            conjunto=componente, acronimo_uu="000", defaults={"criado_por": componente.criado_por},
        )


class SubconjuntoForm(forms.ModelForm):
    class Meta:
        model = Subconjunto
        fields = ['conjunto', 'acronimo_uu', 'titulo_2', 'criado_por']

    def __init__(self, *args, os_pai=None, conjunto_pai=None, **kwargs):
        super().__init__(*args, **kwargs)
        ref = conjunto_pai or (self.instance.conjunto if self.instance.conjunto_id else None)
        os_alvo = os_pai or (ref.os if ref else None)
        campo = self.fields['conjunto']
        campo.queryset = Conjunto.objects.filter(os=os_alvo).order_by('acronimo_vv') if os_alvo else Conjunto.objects.none()
        campo.label_from_instance = rotulo_conjunto
        if conjunto_pai:
            self.initial.setdefault('conjunto', conjunto_pai.pk)
            if not self.instance.pk and not self.is_bound:
                self.initial.setdefault('acronimo_uu', conjunto_pai.proximo_codigo_subconjunto())
        self.fields['acronimo_uu'].widget.attrs.setdefault('placeholder', 'Ex.: 01, 02...')
        _configurar_campo_usuario(self, 'criado_por', obrigatorio=True)


class ItemForm(forms.ModelForm):
    class Meta:
        model = Item
        fields = ['subconjunto', 'acronimo_tt', 'titulo_3', 'criado_por']

    def __init__(self, *args, os_pai=None, subconjunto_pai=None, **kwargs):
        super().__init__(*args, **kwargs)
        ref = subconjunto_pai or (self.instance.subconjunto if self.instance.subconjunto_id else None)
        os_alvo = os_pai or (ref.conjunto.os if ref else None)
        garantir_subconjuntos_internos(os_alvo)
        campo = self.fields['subconjunto']
        campo.queryset = queryset_subconjuntos_os(os_alvo)
        if os_alvo and os_alvo.eh_modelo_2:
            campo.label = 'Componente'
            campo.label_from_instance = lambda sub: rotulo_conjunto(sub.conjunto)
            self.fields['acronimo_tt'].label = 'Nº do Item (TTT)'
            self.fields['acronimo_tt'].widget.attrs['placeholder'] = 'Ex.: 001, 002...'
            self.fields['titulo_3'].label = 'Nome do Item'
            self.fields['titulo_3'].widget.attrs['placeholder'] = 'Ex.: Enrolamento do Estator / Montagem'
        else:
            campo.label_from_instance = lambda sub: f"{sub.conjunto.acronimo_vv} / {sub.acronimo_uu} - {sub.titulo_2 or 'Geral'}"
            self.fields['acronimo_tt'].widget.attrs.setdefault('placeholder', 'Ex.: 01, 02...')

        if subconjunto_pai:
            self.initial.setdefault('subconjunto', subconjunto_pai.pk)
            if not self.instance.pk and not self.is_bound:
                self.initial.setdefault('acronimo_tt', subconjunto_pai.proximo_codigo_item())
        _configurar_campo_usuario(self, 'criado_por', obrigatorio=True)


class DocumentoItemForm(forms.ModelForm):
    class Meta:
        model = DocumentoItem
        fields = [
            'item',
            'tipo_documento',
            'disciplina',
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

    def __init__(self, *args, os_pai=None, **kwargs):
        super().__init__(*args, **kwargs)
        item_obj = self.instance.item if self.instance.item_id else self.initial.get('item')
        if item_obj and not isinstance(item_obj, Item):
            try:
                item_obj = Item.objects.select_related('subconjunto__conjunto__os').filter(pk=item_obj).first()
            except (ValueError, TypeError):
                item_obj = None
        os_alvo = os_pai or (item_obj.subconjunto.conjunto.os if item_obj else None)
        self.fields['item'].queryset = (
            Item.objects.filter(subconjunto__conjunto__os=os_alvo)
            .select_related('subconjunto__conjunto')
            .order_by('subconjunto__conjunto__acronimo_vv', 'subconjunto__acronimo_uu', 'acronimo_tt')
            if os_alvo else Item.objects.none()
        )
        if os_alvo:
            def rotulo_item(item):
                sub = item.subconjunto
                prefixo = sub.conjunto.acronimo_vv if os_alvo.eh_modelo_2 else f"{sub.conjunto.acronimo_vv} / {sub.acronimo_uu}"
                return f"{prefixo} / {item.acronimo_tt} - {item.titulo_3 or 'Geral'}"

            self.fields['item'].label_from_instance = rotulo_item

        if os_alvo and os_alvo.eh_modelo_2:
            self.fields['esconder_titulo_2'].label = 'Ocultar nome do Componente'
            self.fields['esconder_titulo_3'].label = 'Ocultar nome do Item'
            self.fields['titulo_2_custom'].label = 'Componente customizado (Opcional)'
            self.fields['titulo_3_custom'].label = 'Item customizado (Opcional)'
        else:
            self.fields['esconder_titulo_2'].label = 'Ocultar Conjunto / Subconjunto no título'
            self.fields['esconder_titulo_3'].label = 'Ocultar Item no título'
            self.fields['titulo_2_custom'].label = 'Conjunto customizado (Opcional)'
            self.fields['titulo_3_custom'].label = 'Item customizado (Opcional)'

        _configurar_campo_usuario(self, 'responsavel', obrigatorio=False, rotulo_vazio="Sem responsável")
        _configurar_campo_usuario(self, 'criado_por', obrigatorio=True)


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
            'caminho_modelo_3d',
            'caminho_detalhamento_2d',
            'caminho_pdf',
            'caminho_adicional',
        ]
        widgets = {
            'caminho_modelo_3d': forms.TextInput(attrs={
                'class': 'form-control font-monospace',
                'placeholder': r'Ex.: K:\Engenharia\...\DT.2788.002.001.SLDPRT',
            }),
            'caminho_detalhamento_2d': forms.TextInput(attrs={
                'class': 'form-control font-monospace',
                'placeholder': r'Ex.: K:\Engenharia\...\DT.2788.002.001.SLDDRW',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            permitidas = EXTENSOES_EDITAVEIS_PERMITIDAS.get(self.instance.tipo_documento, [])
            if permitidas:
                self.fields['upload_editavel'].widget.attrs.update({
                    'accept': ','.join(permitidas)
                })

        self.fields['upload_pdf'].widget.attrs.update({'accept': '.pdf'})
        _configurar_campo_usuario(self, 'responsavel', obrigatorio=False, rotulo_vazio="Selecione o responsável...")

    @staticmethod
    def _limpar_caminho_cad(valor: str | None) -> str | None:
        if not valor:
            return None
        limpo = str(valor).strip()
        # Remove aspas externas inseridas pelo "Copiar como caminho" do Windows Explorer
        if len(limpo) >= 2 and limpo[0] == limpo[-1] and limpo[0] in ('"', "'"):
            limpo = limpo[1:-1].strip()
        return limpo or None

    def clean_caminho_modelo_3d(self):
        return self._limpar_caminho_cad(self.cleaned_data.get('caminho_modelo_3d'))

    def clean_caminho_detalhamento_2d(self):
        return self._limpar_caminho_cad(self.cleaned_data.get('caminho_detalhamento_2d'))
