# Isolação entre colunas de barras Roebel — plano de implementação

## Objetivo

Calcular automaticamente, em metros lineares, o material necessário para separar as duas colunas de condutores de barras Roebel simples e duplas. Exibir o resultado na Etapa 2 **Montagem de barras**, no resumo de Cálculos, no Excel, no Prontuário e na prévia técnica do Orçamento. O separador é opcional. Preserve a regra física, o cadastro, os seletores por finalidade, o desenho e o DXF existentes. Mantenha Multiespiras e Cavalete fora desse fluxo.

Hoje o campo de material já existe em Máquinas e Orçamento. O motor usa a espessura para dimensionar o feixe e desenhar o separador. A Etapa 2 e o resumo hoje exibem apenas uma referência de material sem quantitativo. O orçamento já oferece quantidade manual para fins de custo. A implementação acrescenta o quantitativo técnico em metros e conserva o fluxo comercial manual existente.

## Regra de corte

| Dado | Origem e regra |
| --- | --- |
| Material | Campo existente `isolacao_entre_colunas`. O motor Roebel já recebe o material em `self.iso_entre_colunas`. Leia `largura_mm` do cadastro da isolação. |
| Comprimento de cada tira | Comprimento total da barra em mm. Use `comprimento_total_cobre_mm = L + A + B + C + D`, que soma parte reta, as duas cabeceiras e as duas pontas. Essa é a interpretação adotada para “comprimento total”. O Armalon usa outra medida, `comprimento_isolado_mm = L + A + B`. |
| Largura nominal da tira | Altura da seção interna na parte reta, `altura_feixe_reta_mm`. É a altura usada para o separador no desenho existente. Ela já distingue Roebel simples e dupla e exclui as paredes externas da isolação principal. |
| Largura reservada para cortar | Uma única altura do feixe × `Decimal("1.05")`. A perda de 5% é transversal, aplicada antes de calcular o rendimento. |
| Tiras por barra | Uma tira inteira por barra, nas duas variantes. A Roebel dupla continua com uma única interface entre as duas colunas. |
| Número de barras | Quantidade efetiva de cada lado já resolvida no compilador, incluindo sobressalentes e lote simulado quando aplicáveis. Não conte condutores, transposições, canais ou pernas para multiplicar as tiras. |

Use `Decimal` para dimensões, percentuais e metragem. Use inteiros para contagens e operações explícitas de piso e teto. Mantenha a precisão nas divisões e formate a metragem somente na apresentação.

```text
largura_corte_mm       = altura_feixe_reta_mm × 1,05
tiras_por_comprimento  = piso(largura_rolo_mm ÷ largura_corte_mm)
tiras_necessarias     = quantidade_barras × 1
comprimentos_de_corte = teto(tiras_necessarias ÷ tiras_por_comprimento)
tiras_obtidas         = comprimentos_de_corte × tiras_por_comprimento
tiras_sobrantes        = tiras_obtidas − tiras_necessarias
metros_total          = comprimentos_de_corte × comprimento_tira_mm ÷ 1000
```

Um comprimento de corte é um trecho do rolo com a mesma extensão da tira e com toda a largura disponível. Conte o último trecho por inteiro, inclusive quando ele rende mais tiras que a demanda restante. Aplique os 5% apenas à largura reservada de cada tira. Não aplique os 5% ao comprimento, nem use folga de Armalon, par de tiras altura + largura, espiral, sobreposição, perda de 2 m por peça ou arredondamento de compra por rolo. O resultado principal termina em metros.

### Exemplo obrigatório

Com rolo de `1.000 mm` de largura, altura interna de `50 mm`, barra de `1.500 mm` e lote de `200 barras`:

1. `50 × 1,05 = 52,5 mm` de largura reservada. Usar `55 mm` acrescentaria 10% e produziria 18 tiras, divergindo do rendimento informado.
2. `piso(1.000 ÷ 52,5) = piso(19,047619…) = 19 tiras` por comprimento.
3. `teto(200 ÷ 19) = 11 comprimentos`. Os dez primeiros rendem 190 tiras. O último atende as 10 barras restantes.
4. `11 × 19 = 209 tiras` disponíveis e `9 tiras` sobram.
5. `11 × 1.500 ÷ 1.000 = 16,5 m`. Esse é o valor que aparece como **Metros necessários**, antes de eventual margem global de segurança. A sobra pode aparecer discretamente nas bases usadas ou na memória de cálculo.

### Lote, margem e consolidação

- Calcule fundo e topo com as respectivas medidas, materiais e quantidades. Use os totais já normalizados pelo `CompiladorCalculos`. A quantidade padrão vem da máquina ou do orçamento. Em Cálculos, a simulação do lote continua usando os controles e a sessão existentes. Um lado com demanda zero sai da conta.
- Para o consolidado, agrupe por identidade do material e medidas exatas de corte, incluindo largura do rolo, altura reservada e comprimento da tira. Some as demandas compatíveis **antes** do teto de comprimentos. Use `chave_material_fita` de `calculos/calculos/rolos_fita.py` para a identidade e preserve a finalidade do item. Faça o teto separadamente para cortes incompatíveis. Some os metros desses cortes quando pertencem ao mesmo material. Mantenha o detalhamento por corte e por lado. Materiais diferentes têm linhas próprias.
- Preserve o coeficiente de segurança já fornecido pelo compilador como resultado recomendado separado. Ele amplia o número de tiras a atender, uma vez por grupo de corte. Some `quantidade_barras_lado × fator_margem_lado` em valores decimais dentro do grupo, arredonde a demanda recomendada de tiras para cima e aplique o mesmo teto de comprimentos. Para o resultado isolado de um lado, aplique o mesmo procedimento usando apenas a demanda desse lado. Com fator `1,00`, o recomendado coincide com o necessário. Com fator `1,10` no exemplo, são `220 tiras` a atender, `12 comprimentos` e `18 m` recomendados. O coeficiente global e os 5% transversais são medidas independentes.
- Mantenha os indicadores de completude. Se um lado selecionado estiver inválido e outro válido, os metros disponíveis são um subtotal parcial com a pendência identificada por lado. Quando os dois lados ativos calcularem, dê preferência ao total consolidado no card, na lista de materiais e no Excel. Somar totais individuais já arredondados pode superestimar o consumo.

### Validações

1. Sem material selecionado, preserve o caráter opcional do item. Ele fica ausente do resultado, sem pendência obrigatória. Se houver material selecionado e dados insuficientes, mostre a causa do cálculo indisponível.
2. Exija largura do material, altura interna do feixe e comprimento total da barra positivos e finitos. Exija quantidade inteira não negativa e coeficiente de segurança válido. O lote explicitamente zerado consome zero. Com demanda positiva e largura que não comporta uma tira, informe essa limitação sem dividir por zero.
3. Use a geometria canônica calculada por `BarraRoebelOndulada`. Se o Orçamento estiver no modo sem fornecimento de cobre com altura real do feixe informada, use a altura manual `DadosGeometricosRoebel.feixe_altura_mm` diretamente e identifique a fonte na memória. A referência sintética de condutor desse modo pode acrescentar alturas na geometria Roebel e serve a outros cálculos. Exponha os campos de croqui e feixe existentes no escopo para permitir o cálculo do item sozinho. Ao usar condutor cadastrado, preserve as dependências atuais do motor para obter a seção, inclusive a largura de ranhura quando necessária. Nenhuma medida deve ser inferida da altura útil da ranhura ou do desenho SVG.
4. O comprimento cadastrado do rolo ou chapa (`comprimento_rolo_m`) é opcional para calcular metragem. Se estiver informado e for menor que uma tira, informe que o material não comporta o corte contínuo. Ausência de comprimento de rolo permite exibir metros sem inferir compra por rolos. A espessura continua servindo à geometria existente. A disponibilidade do quantitativo deve ficar independente dos cálculos de consumo de transposição e de Armalon.
5. Exponha `calculavel`, `motivo_indisponivel`, `pendencias` e `base_calculo` conforme o padrão atual. Use o rótulo **Isolação entre colunas** para as pendências e associe-o a `isolacao_entre_colunas` no filtro de escopo. Em lotes que não fornecem essa isolação, mantenha o item e suas pendências fora do resultado.

## Organização e manutenção

### Backend e contrato

1. Crie `calculos/calculos/isolacao_entre_colunas.py` com uma função pura para dimensionar o corte e outra para consolidar cortes por demanda e material. Use `calculos/calculos/armalon.py` como referência para leitura da largura e rendimento pelo piso. Use `calculos/calculos/isolacao_transposicao.py` como referência para o contrato de pendências e agrupamento antes do teto. Reaproveite helpers públicos aplicáveis dentro de Cálculos e mantenha o motor de Armalon com a sua própria regra. Evite importar helpers privados de outros motores ou de Máquinas e Orçamento.
2. Em `calculos/calculos/roebel_ondulada.py`, execute `_calcular_isolacao_entre_colunas` após `_calcular_geometria_barra()`. Deixe o método responsável por passar as medidas e registrar pendências. Guarde o resultado em `resultado_iso_entre_colunas`. Use `iso_entre_colunas` como identificador de resultado e memória e `isolacao_entre_colunas` como identificador de escopo e campo de material.
3. Em `calculos/calculos/compilador.py`, mantenha `_instanciar_lado` como ponto de passagem de dados e `_consolidar_fundo_topo` como orquestrador da consolidação. Publique os resultados em `calculos.consolidado.iso_entre_colunas` apenas no fluxo Roebel. Preserve o material de cada lado. Se houver material selecionado e lote positivo, mas faltar geometria para instanciar um lado, preserve o aviso do lado indisponível no consolidado para que a seleção continue visível. Inclua `materiais[]` com objeto ou identificador/nome do material, lados, status, metros totais e recomendados e `cortes[]`. Cada corte deve informar quantidade de barras, largura nominal e de corte, largura do rolo, comprimento da tira, tiras necessárias, rendimento, número de comprimentos, tiras obtidas, sobra e metros. Use `metros_total`, `metros_total_margem` e `unidade_principal = "m"`. Se a fonte for o orçamento em modo sem cobre, passe a altura manual disponível a partir de `_extrair_contexto_roebel` e `_instanciar_lado` para esta aplicação, sem mudar a geometria dos outros itens.
4. Em `calculos/calculos/memoria_calculo.py`, anexe a memória de cada lado e a consolidada com os helpers de apresentação já usados pelos outros materiais. Escreva cada operação em linguagem do usuário, com valores e unidades. Mostre de onde vem a altura, como o comprimento resulta de L + A + B + C + D, a largura acrescida de 5%, o piso do rendimento, o teto de comprimentos e a conversão para metros. Quando o consolidado agrupar topo e fundo, mostre a soma das demandas antes do teto. Mostre o fator de segurança somente onde ele participa do valor recomendado.
5. Em `calculos/views.py`, retire somente `isolacao_entre_colunas` da coleta `materiais_referencia` que alimentava o texto sem quantitativo. Reutilize a serialização `_para_json` dos resultados e as rotas existentes. Os mecanismos de escolha do lote em `calculos/services/calculos_service.py` permanecem a fonte da quantidade.

### Cálculos e Excel

6. Em `frontend/src/apps/calculos/FabricacaoEtapasView.tsx`, inclua `iso_entre_colunas` nos IDs de cálculo da Etapa 2 e retire a referência sem cálculo desse item. Em `MaterialCalculationCards.tsx`, registre a configuração para `resultado_iso_entre_colunas`, use o agrupamento existente por material e reaproveite `FormulaInfoTooltip`. Exiba **Metros necessários** e, quando aplicável, o recomendado. Exiba medidas e bases em bloco recolhível. Preserve os modos **Total**, **Fundo**, **Topo** e **Comparar** quando houver dois lados no card. O modo **Total** consome o consolidado do material gerado no backend. Posicione m como unidade em todos os modos e mostre as sobras apenas nas bases ou na memória. Tipe os dados usados em `types.ts`.
7. Em `frontend/src/apps/calculos/ResumoConsolidadoLista.tsx`, substitua a linha “Sem cálculo automático” por entradas de `consolidado.iso_entre_colunas.materiais`. Preserve identificação da Etapa 2, avisos e a memória. Separe aplicações diferentes caso o mesmo material também seja usado na transposição ou em outra etapa.
8. Em `calculos/services/lista_materiais_excel.py`, alimente a exportação com a mesma lista consolidada. Use quantidade numérica em metros, coluna de recomendação existente e a finalidade **Isolação entre colunas — Montagem de barras**. Quando fundo e topo usam o mesmo material para a mesma finalidade, use uma linha sem repetir os nomes dos lados. Materiais diferentes têm linhas próprias. Cada aplicação distinta fica em uma linha, mesmo se compartilhar o material. Conserve numeração sequencial e deixe vazias as colunas de perda em metros e rolos extras para esse item. A perda de 5% já está incorporada no rendimento. Não use o convertedor genérico `anexar_massa_isolacao` no resultado dessa etapa, inclusive se o material tem `metros_por_kg`.

### Prontuário e orçamento

9. Em `maquinas/prontuario/bobinagem.py`, acrescente as métricas e o aviso ao campo existente em `_extrair_metricas_lado`. Em vista por lado, consuma o resultado do lado. Em vista compartilhada, use o consolidado e preserve a lista por material. Em `maquinas/views_modules/materiais.py`, inclua as linhas de **Isolação entre colunas** na listagem de materiais, sempre em m. Reutilize os campos e o card da Etapa 2 definidos em `maquinas/prontuario/fabricacao.py`. O SVG e o DXF continuam consumindo a mesma geometria.
10. Em `orcamento/escopo.py`, conserve o item exclusivo de Roebel e atualize a descrição para indicar **quantitativo técnico automático em metros** e **custo manual no orçamento**. Inclua os requisitos existentes `croqui_base` e `feixe_ou_condutor` e disponibilize as medidas de ranhura que a geometria com condutor requer pelo requisito `ranhura`. Confirme o caminho em `frontend/src/apps/orcamento/editor/dados/GeometriaFields.tsx`. O fluxo sem fornecimento de cobre pode calcular esta aplicação com o croqui e a altura manual do feixe. Em `orcamento/editor_service.py`, adapte `_serializar_resumo_tecnico` para mostrar os metros, avisos e detalhes principais na Etapa 2. Reaproveite o card já exibido em `frontend/src/apps/orcamento/editor/components/EtapaResultados.tsx`. Mantenha o seletor de material e o campo de quantidade comercial em `MateriaisSetor.tsx`, distinguindo o valor informado manualmente da estimativa técnica. Preserve `orcamento/custos.py` e `itens_manuais` nesta entrega. A metragem técnica fica disponível mesmo quando a cotação usa outra unidade ou quando não houver preço.
11. Preserve as finalidades e filtros atuais de `materiais/services/finalidades_service.py`, compartilhados com Isolação da panqueca. Use os campos de material e geometria já cadastrados. A mudança dispensa modelo, migração, novos campos persistidos, parâmetros de usuário e alterações no banco.

## Testes de aceitação

| Caso | Verificação |
| --- | --- |
| Exemplo base | 200 barras, 1.500 mm, altura 50 mm, largura do rolo 1.000 mm e coeficiente 1,00. Obter 52,5 mm, 19 tiras por comprimento, 11 comprimentos, 209 tiras, sobra 9 e 16,5 m. |
| Lote e teto | 19 barras dão 1,5 m e 20 barras dão 3 m nesse mesmo corte. Lote ativo de apenas um lado conta exclusivamente esse lado. A alteração de lote simulado em Cálculos também se reflete no Excel da mesma sessão. |
| Consolidação | Fundo 10 + topo 9 com dimensões idênticas e mesmo material dão 1,5 m no consolidado, embora cada lado isolado precise de 1,5 m. Mude o comprimento ou a altura de um lado e verifique os tetos independentes. Mude o material e verifique duas linhas distintas. |
| Margem | Mesmo exemplo com fator 1,10 dá 16,5 m necessários e 18 m recomendados. Exercite lados com fatores distintos e some a demanda ponderada antes de arredondar o grupo. |
| Origem das medidas | Use A, B, C e D diferentes de zero para provar que o comprimento inclui ambas as pontas. Compare Roebel simples e dupla com uma tira por barra. Altere só a parede externa e confirme que a altura usada no corte permanece a mesma. |
| Cadastro e avisos | Cubra material opcional ausente, largura ausente ou insuficiente, altura ou comprimento inválido, rolo sem comprimento, rolo mais curto que uma tira, quantidade zero e subtotal parcial de um lado. Material com rendimento em m/kg continua em m na interface e no Excel. |
| Escopo, orçamento e regressão | Valide o item isolado no local apropriado da prévia, com altura manual em orçamento sem cobre, a preservação da quantidade financeira manual e a ausência completa em Multiespiras e Cavalete. Cubra a lista de materiais do Prontuário, a sequência e unidade no Excel, a memória combinada e o mesmo material aplicado em duas finalidades distintas. Verifique regressões em Armalon, transposição e visualização da seção. |

Use testes focados em `calculos/tests.py`, `maquinas/tests.py` e `orcamento/tests.py`. Inclua um teste direto do motor e testes pelos pontos de entrada do lote, Excel e prévia do Orçamento. Evite replicar as mesmas contas em várias suítes.

## Comandos de verificação

Execute em PowerShell a partir da pasta interna que contém `manage.py`. O Django deve usar SQLite na sessão de verificação. Aponte o caminho dos projetos para uma pasta temporária ao rodar testes.

```powershell
$env:USE_POSTGRES = '0'
$env:CAMINHO_BASE_PROJETOS = Join-Path ([IO.Path]::GetTempPath()) ('geradores-testes-entre-colunas-' + $PID)
& '..\.venv\Scripts\python.exe' manage.py check
& '..\.venv\Scripts\python.exe' manage.py makemigrations --check --dry-run
& '..\.venv\Scripts\python.exe' manage.py test calculos maquinas orcamento
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run build
git diff --check
```

Confira o código de saída de cada comando. Gere e publique os bundles que efetivamente mudarem, incluindo os chunks usados por eles. A versão de cache dos bundles já é obtida por `react_build_version`. Verifique manualmente um Roebel com o lote de referência, altere o lote sem salvar a máquina, abra o ícone da memória e baixe o Excel. Consulte também a prévia do mesmo item no Orçamento e as métricas do Prontuário.

Ao concluir o conjunto, atualize **uma única vez por app** `instrucoes/calculos.md`, `instrucoes/maquinas.md` e `instrucoes/orcamento.md`. Registre o módulo responsável, as medidas de origem, os arredondamentos, a margem, o consumo em metros e os pontos de entrada. Em `instrucoes/maquinas.md`, substitua a descrição antiga que dizia que o item não tinha consumo automático. Concentre o diff nos arquivos necessários e entregue um resumo breve com os resultados das verificações.
