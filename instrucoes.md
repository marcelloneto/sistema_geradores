# Prompt de implementação — visualização de bobinas e correção das isolações

## Objetivo

Corrigir a finalidade e os quantitativos das isolações de Multiespiras e Barras Roebel e implementar uma visualização vetorial SVG da seção nos fluxos de Orçamento e Prontuário.

Reaproveite os dados, cálculos e APIs atuais sempre que forem compatíveis com as regras abaixo. A prévia deve representar apenas dimensões efetivamente fornecidas ou calculadas pelo backend. Não criar seleção de condutores diferentes por coluna/linha, editor de distribuição, DWG, cotas técnicas ou regras de preço sem definição explícita.

A alteração deve atender Multiespiras e Roebel, incluindo Roebel simples e dupla. Cálculos Rápidos ficam fora do escopo.

## 1. Preparação e segurança

Antes de editar:

1. Leia instrucoes/orcamento.md e instrucoes/maquinas.md.
2. Execute git status --short e preserve todas as alterações existentes.
3. Confirme no código atual os campos, modelos, rotas, payloads, filtros, quantidades, custos e testes citados neste plano.
4. Faça alterações aditivas quando possível. Não apague nem substitua valores de materiais já salvos.
5. Não rode migrate no banco de desenvolvimento. Os testes devem usar banco temporário.
6. Não altere arquivos fora do escopo enumerado neste plano, salvo dependência direta comprovada.

## 2. Regras funcionais definitivas

### 2.1 Multiespiras

Use estes campos existentes com finalidades distintas:

| Campo | Finalidade em Multiespiras | Aparece no desenho final? |
| --- | --- | --- |
| isolacao_panqueca | Isolação aplicada como etapa preliminar, envolvendo a bobina ao longo de todo o comprimento, com uma camada e sobreposição padrão de 50%. | Não. É consumo de processo, não uma separação entre colunas. |
| isolacao_condutores | Fita colocada ao longo das interfaces entre espiras. | Sim. |
| isolacao_principal | Isolação principal externa, conforme o cálculo existente. | Sim. |
| isolacao_antiaderente | Manta antiaderente/Armalon; item independente da isolação da panqueca. | Não representar como isolação entre espiras ou colunas. |
| isolação de fábrica do Condutor | Camada já incorporada às dimensões isoladas do cadastro do condutor. | Sim, quando o formato e as dimensões permitirem. |

Regras obrigatórias:

- Não adicionar um campo isolacao_entre_panquecas para Multiespiras.
- Não usar isolacao_panqueca como fallback de isolacao_condutores.
- Não desenhar isolacao_panqueca como faixa entre espiras ou entre colunas.
- Não adicionar isolação artificial entre colunas de Multiespiras. As colunas só têm a isolação de fábrica já incorporada ao condutor.
- Na interface de Multiespiras, apresentar isolacao_condutores com o rótulo “Isolação entre espiras”.
- Preservar isolacao_antiaderente como seleção e cálculo independentes; não mesclar seu FK, resultado ou custo com isolacao_panqueca.

#### Quantidade de isolacao_panqueca

O código já possui o helper de aplicação de fita que considera largura do material, sobreposição, camadas, perímetro, margem e rolos. Reutilize-o para criar um resultado próprio de isolacao_panqueca, sem reutilizar resultado_iso_espiras.

- Uma camada fixa.
- Sobreposição padrão de 50%.
- Persistir o percentual de sobreposição com o padrão 50% nos fluxos de Orçamento e Prontuário, seguindo o padrão já usado para os demais parâmetros de aplicação. Permitir alteração pelo usuário se o fluxo já permite editar parâmetros de cálculo.
- Calcular o passo efetivo da fita como largura × (1 − sobreposição/100).
- Aplicar a fita ao longo do comprimento completo considerado pelo cálculo da bobina e em torno do perímetro externo correspondente.
- Reutilizar as dimensões já calculadas pela classe de Multiespiras, sem duplicar fórmulas de geometria na camada React.
- Consolidar por bobina e pela quantidade de bobinas, aplicar a margem existente e calcular rolos quando o material tiver comprimento de rolo cadastrado.
- Validar largura positiva, sobreposição entre 0% inclusive e 100% exclusive e dimensões calculáveis.
- O consumo desta etapa não altera a seção final do desenho, pois é uma operação preliminar do processo.

#### Quantidade e visualização de isolacao_condutores

A seleção isolacao_condutores representa isolação entre espiras em Multiespiras:

- Quantidade por bobina: (número de espiras − 1) × comprimento médio da espira.
- Multiplicar pela quantidade de bobinas e aplicar a margem/rolos conforme o mecanismo atual.
- Exigir espessura válida quando o material for selecionado.
- Se houver somente uma espira ou nenhum material selecionado, não criar separador nem consumo positivo.
- Mostrar uma tira em cada interface entre espiras no SVG e usar a espessura cadastrada para o afastamento geométrico.
- Não aplicar sobreposição a essas tiras contínuas entre espiras.

A isolacao_principal continua usando seu cálculo existente e deve aparecer como envelope externo na prévia. Não altere sua fórmula, percentuais ou camadas neste escopo, salvo correção necessária para expor dimensões que o backend já calcula.

### 2.2 Manta antiaderente / Armalon

O campo isolacao_antiaderente é independente de isolacao_panqueca. Preserve seu FK, seleção, resultado_armalon e linha de custo atuais. Não o renomeie para isolacao_panqueca e não o use como substituto automático quando isolacao_panqueca estiver vazia.

No cálculo atual, Armalon já tem quantitativo próprio em torno do perímetro externo. Não presumir que sua regra comercial seja igual à de isolacao_panqueca. Não redesenhar a aplicação de Armalon como isolação elétrica na seção da bobina.

### 2.3 Barra Roebel

Roebel não tem espiras repetidas: tratar sua quantidade lógica de espiras como 1 na visualização e nos DTOs. Não multiplicar a seção pela quantidade de condutores como se fossem espiras.

Existem três funções de isolamento distintas:

| Seleção/finalidade | Aplicação |
| --- | --- |
| isolacao_condutores | Isolação da transposição. O material já participa da espessura geométrica do cálculo Roebel. Na interface Roebel, usar o rótulo “Isolação da transposição”. |
| novo campo isolacao_entre_colunas | Isolação entre conjuntos/colunas de condutores, quando selecionada. |
| isolacao_principal | Isolação principal externa, conforme o cálculo atual. |

Não exibir isolacao_panqueca como material de Roebel. Manter isolacao_antiaderente separada quando o fluxo atual oferecer esse item.

#### Comprimento e quantidade de transposições

Não existe hoje campo de número de transposições nos módulos de cálculo consultados. Criar e persistir os parâmetros necessários:

- comprimento_transposicao_mm: comprimento de fita utilizado em cada transposição, em milímetros; default 40.
- n_transposicao: quantidade de transposições; default calculado como número de condutores da barra × 2.
- Calcular o default por barra/lado: usar o número de condutores de fundo para a barra de fundo e o número de condutores de topo para a barra de topo. Se topo e fundo forem iguais e o projeto os mantém sincronizados, manter os parâmetros sincronizados também.
- Calcular o default na criação/bootstrap quando o valor não for informado. Se o usuário alterar manualmente n_transposicao, preservar o valor informado; não sobrescrever uma edição manual ao recalcular.
- Expor os parâmetros nos fluxos de Orçamento e Prontuário, com valores iniciais preenchidos e editáveis.
- Quantidade linear antes de margem: comprimento_transposicao_mm × n_transposicao / 1000, em metros, por barra.
- Consolidar para os lados/barras e quantidades efetivamente calculados pelo backend. Aplicar a margem e a conversão em rolos apenas pelos mecanismos comerciais existentes.
- Usar o material selecionado em isolacao_condutores. Não criar um segundo seletor duplicado para transposição.

#### Isolação entre colunas de Roebel

- Adicionar FK nullable isolacao_entre_colunas para Isolacao nos modelos de materiais de Orçamento e Bobinagem.
- Incluir o campo nos formulários, bootstrap, validação, payloads, salvamento, sincronização topo/fundo e reabertura dos registros.
- Filtrar as opções para materiais da finalidade apropriada, conforme os filtros de finalidade já existentes.
- Usar a espessura selecionada para representar a separação entre conjuntos/colunas no cálculo geométrico e no desenho, somente onde a geometria atual suportar essa separação.
- Não aplicar esse campo a Multiespiras.
- Não criar consumo ou custo automático para isolacao_entre_colunas sem regra de comprimento/quantidade confirmada. Mostrar a seleção e a geometria possível; manter custo manual/indisponível, sem inventar metros, rolos ou quantidade.

### 2.4 Barra Roebel simples e dupla

Representar simples/dupla como variante construtiva da Barra Roebel, preservando os tipos geométricos Ondulada/Imbricada existentes como nível subordinado quando aplicável.

Hierarquia de interface:

1. Família construtiva: Multiespiras ou Barra Roebel.
2. Se Barra Roebel, variante: Simples ou Dupla.
3. Preservar Ondulada/Imbricada como configuração geométrica subordinada nos fluxos em que já existe suporte.
4. Cavalete só pode aparecer para Multiespiras; ocultar e rejeitar essa opção para Roebel.

Implementação geométrica:

- Roebel simples conserva exatamente a altura da seção reta retornada pelo cálculo atual.
- Roebel dupla usa a altura reta simples atual acrescida de:
  2 × espessura do material de isolação da transposição + 1 × dimensão de altura do condutor já usada pelo cálculo geométrico atual.
- Aplicar esse acréscimo à altura interna do feixe reto antes de recalcular o envelope isolado externo, os perímetros e demais resultados dependentes da geometria.
- Não substituir a fórmula base de Roebel simples.
- Usar explicitamente a altura isolada do condutor já adotada pelo cálculo geométrico atual (altura_isolacao_mm), sem misturar altura nua e isolada em partes diferentes da mesma fórmula.
- A variante padrão para registros existentes e novos deve ser simples, para preservar o resultado atual. Só alterar para dupla quando selecionada.
- Se topo e fundo tiverem configurações diferentes, calcular e apresentar cada lado com sua própria variante.

## 3. Compatibilidade e dados existentes

- Preservar os campos e seleções já salvos de isolacao_panqueca, isolacao_condutores, isolacao_principal e isolacao_antiaderente.
- Não copiar automaticamente um FK para outro campo e não apagar seleções históricas.
- Corrigir a associação de cálculo: isolacao_panqueca passa a produzir o quantitativo da aplicação preliminar; isolacao_condutores passa a produzir o quantitativo/representação entre espiras em Multiespiras e a representar o material de transposição em Roebel.
- A alteração de cálculo para projetos existentes é intencional, pois corrige o uso atual de isolacao_panqueca como material alternativo entre espiras. Preserve os valores escolhidos e informe essa mudança na entrega.
- Criar migrações aditivas para novos FKs e parâmetros. Defaults que dependem de outro campo, como n_transposicao = n_condutores × 2, devem ser calculados no serviço/formulário de criação e bootstrap; não usar default fixo no banco que não possa consultar n_condutores.
- Garantir que registros existentes sem variante Roebel carreguem como simples e mantenham a geometria anterior.
- Garantir que campos novos vazios não invalidem cálculos antigos.

## 4. DTO e visualização SVG compartilhada

Crie DTO JSON sem instâncias ORM, montado a partir dos resultados que CompiladorCalculos já produz. O React não deve recalcular dimensões nem quantidades físicas.

Crie ou amplie um componente compartilhado, por exemplo frontend/src/components/BobinagemSecaoSvg.tsx, com variantes tipadas para Multiespiras e Roebel. Use SVG nativo, viewBox responsivo, proporção física, contorno visível e cores distintas para cobre e cada isolação que efetivamente aparece no desenho. Inclua resumo acessível fora do SVG.

### 4.1 Ampliação e exportação DXF autorizadas

- A seção SVG deve permitir abrir cada lado/seção em uma janela ampliada e baixar o DXF correspondente a essa mesma seção.
- Arredondar os cantos do cobre com raio físico de 0,25 mm. O contorno de isolação de fábrica segue o mesmo perfil, com raio externo igual a 0,25 mm mais a espessura radial representada. Para a isolação principal, o contorno externo segue o perfil arredondado com raio 0,25 mm mais a espessura da parede calculada.
- Gerar DXF R12 ASCII a partir do DTO da seção, sem recalcular engenharia no React. Coordenadas em milímetros. Emitir apenas contornos por entidades LINE e ARC, usando a camada 0 e cores DXF distintas para cobre e isolações.
- Conectar `frontend/src/components/bobinagemDxf.ts` a `BobinagemSecaoSvg.tsx`. Limitar a exportacao a 20.000 condutores por secao e informar quando a geometria nao comportar o raio fixo.
- O DXF não deve conter texto, cotas, chamadas, layers adicionais nem legenda. Exportar topo/fundo em arquivos separados quando houver duas seções.
- Se o cobre não tiver pelo menos 0,50 mm em cada dimensão, impedir a exportação e apresentar erro claro; não reduzir silenciosamente o raio.
- As faixas retangulares de isolação entre espiras, de transposição e entre colunas conservam geometrias retas, conforme o protótipo aprovado; os cantos arredondados aplicam-se aos condutores e aos contornos de isolamento que os envolvem.

### Multiespiras no desenho

Representar somente a bobina pronta:

- seção do condutor repetida pela quantidade de espiras calculada;
- linhas/colunas e dimensões que o backend efetivamente calculou;
- cobre e isolação de fábrica usando dimensões do cadastro do condutor;
- isolacao_condutores entre cada par adjacente de espiras;
- isolacao_principal no envelope externo;
- nenhuma faixa extra entre colunas;
- nenhuma isolacao_panqueca ou Armalon desenhada, pois são materiais/etapas de processo e não separadores desta seção final.

Serializar código/nome/forma do condutor, dimensões nuas e isoladas, condutores por espira, espiras, linhas/colunas, dimensões do feixe, espessuras utilizadas e validade geométrica, quando presentes.

### Roebel no desenho

- Apresentar a quantidade lógica de espiras como 1.
- Desenhar as colunas/conjuntos usando dimensões e quantidades calculadas pelo backend.
- Diferenciar variante simples e dupla, usando as dimensões retas resultantes da fórmula definida neste plano.
- Roebel simples: para N = n_condutores par, desenhar N/2 − 1 níveis centrais, com dois condutores por nível, mais um condutor na extremidade superior e um na inferior. Total: 2 × (N/2 − 1) + 2 = N.
- Roebel dupla: representar uma transposição adicional, movendo mais um par de condutores do corpo central para as extremidades. Desenhar N/2 − 2 níveis centrais, com dois condutores por nível, mais dois condutores empilhados na extremidade superior e dois na inferior. Total: 2 × (N/2 − 2) + 4 = N.
- A regra dupla precisa refletir o acréscimo definido para a altura reta: uma altura isolada de condutor e duas espessuras da isolação de transposição além da altura simples. Não acrescentar condutores ao total N; redistribuir o par central para as duas extremidades.
- Desenhar a isolação de transposição em duas interfaces: uma entre o corpo central e o conjunto superior e outra entre o corpo central e o conjunto inferior. Usar uma camada por interface na simples e duas na dupla; na dupla, representar também a camada entre os dois condutores empilhados em cada extremidade, conforme necessário para totalizar duas camadas naquela interface.
- Interpretar N/2 − 1 (simples) e N/2 − 2 (dupla) como quantidade de níveis centrais, cada nível com dois condutores. Não arredondar N/2 nem ocultar condutores para acomodar contagens inválidas.
- Exigir N par e N ≥ 2 para simples; para dupla exigir N par e N ≥ 4. Em contagens inválidas, retornar validação clara e não desenhar distribuição parcial.
- Manter o total N, a disposição, as camadas de isolação e a altura calculada coerentes entre si.
- Mostrar a isolação de transposição somente onde ela realmente integra a geometria.
- Mostrar isolacao_entre_colunas somente se selecionada e suportada pela geometria calculada.
- Usar dimensões nuas/isoladas do condutor e o envelope calculado.
- Apresentar fundo e topo separadamente quando diferirem; compartilhar uma seção quando os resultados forem iguais.
- Não inventar uma forma geométrica se o tipo de condutor ou os dados não forem suficientes.

Para geometria inválida, dados ausentes, forma não suportada ou contagem que não forme a distribuição calculada, mostrar aviso claro; nunca arredondar silenciosamente nem desenhar uma seção enganosa.

## 5. Integração no Orçamento

Na etapa de Resultados, mostrar a visualização junto ao resumo técnico e atualizar ao simular/recalcular. A simulação em memória não pode salvar dados automaticamente.

Avaliar e alterar apenas o necessário em:

- orcamento/models.py e migrações para isolacao_entre_colunas, sobreposição de panqueca, parâmetros de transposição e variante Roebel;
- orcamento/escopo.py para separar a finalidade dos itens sem remover contratos antigos usados em projetos salvos;
- orcamento/editor_service.py para bootstrap, defaults dinâmicos, validação, simulação, sincronização, persistência transacional e reabertura;
- orcamento/custos.py para usar resultados distintos de isolacao_panqueca e isolacao_condutores; preservar isolacao_antiaderente separado;
- calculos/calculos/compilador.py e calculos/calculos/bobina_multiespira.py para os cálculos de Multiespiras;
- o módulo Roebel existente em calculos/calculos/ para os parâmetros de transposição, isolação entre colunas e variante simples/dupla;
- frontend/src/apps/orcamento/editorTypes.ts, editor/dados/MateriaisSetor.tsx, editor/hooks/useOrcamentoEditor.ts e editor/components/EtapaResultados.tsx para tipagem, controles, rótulos e visualização.

Mantenha endpoints, rotas e contratos atuais. Acrescente os dados serializados sem remover chaves existentes, exceto se houver migração de contrato explicitamente compatível e coberta por testes.

## 6. Integração no Prontuário

Use a aba Bobinagem e a API de cálculo em memória existente. A prévia deve refletir os campos atuais e não salvar automaticamente.

Avaliar e alterar apenas o necessário em:

- cadastros/models.py e migrações para isolacao_entre_colunas, sobreposição de panqueca, parâmetros de transposição e variante Roebel;
- cadastros/services/bobinagem_sync.py para sincronizar os campos adicionados quando topo/fundo forem iguais;
- maquinas/forms_modules/bobinagem.py para filtrar materiais e expor parâmetros;
- maquinas/prontuario/serializacao.py para rótulos por família e campos preservados;
- maquinas/prontuario/bobinagem.py para defaults dinâmicos, cálculo e DTO da visualização;
- maquinas/prontuario/persistencia.py para salvar e reabrir todos os campos;
- calculos/calculos/compilador.py e módulos de cálculo de Multiespiras/Roebel para reutilizar as regras comuns;
- frontend/src/apps/maquinas/prontuario/types.ts, MaquinaProntuarioApp.tsx e components/BobinagemView.tsx para controles e desenho.

Apresentar uma seção para Multiespiras, uma seção compartilhada para Roebel quando topo/fundo forem iguais, ou duas seções com dados próprios quando forem diferentes. Cavalete deve ser exclusivo de Multiespiras.

## 7. Escopo negativo

Não implemente neste conjunto:

- seletor de vários condutores diferentes por coluna ou linha;
- editor manual de distribuição ou grade de condutores;
- isolação entre colunas em Multiespiras;
- DWG, cotas técnicas, chamadas, layers adicionais ou legenda; o DXF sem anotações descrito no item 4.1 é permitido.
- cálculo de preço/consumo para isolacao_entre_colunas sem regra de quantidade aprovada;
- alteração do cálculo independente de Armalon;
- alterações nos Cálculos Rápidos;
- refatorações ou mudanças de interface sem relação direta com as regras acima.

## 8. Testes e verificações

Acrescente testes focados para:

1. Isolacao_panqueca usa uma camada, sobreposição padrão de 50%, comprimento completo, perímetro e conversão para metros/rolos.
2. Sobreposição inválida ou material sem largura gera erro/indisponibilidade explícita.
3. Isolacao_condutores em Multiespiras calcula somente as interfaces entre espiras: zero com uma espira; (N − 1) × comprimento para N espiras.
4. Isolacao_panqueca não é fallback de isolacao_condutores.
5. Isolacao_antiaderente continua independente e mantém seu quantitativo/custo.
6. Multiespiras não ganha faixa ou custo de isolação entre colunas.
7. Roebel sem campos informados recebe comprimento_transposicao_mm = 40 e n_transposicao = 2 × número de condutores por barra.
8. Valores de transposição editados são preservados no recálculo; fundo e topo são independentes quando não sincronizados.
9. Quantitativo da transposição usa comprimento_mm × n_transposicao e se consolida por barra/quantidade sem duplicar o fator de condutores.
10. Roebel simples mantém a altura calculada anteriormente.
11. Roebel dupla acrescenta à altura reta simples os termos definidos e propaga o resultado ao envelope/perímetros.
12. Variante Roebel existente sem seleção continua como simples.
13. Isolacao_entre_colunas pode ser salva, reaberta e aparecer na geometria suportada, sem custo automático inventado.
14. FKs, parâmetros e variantes são validados, serializados, salvos e reabertos em Orçamento e Prontuário.
15. DTO JSON e SVG funcionam para Multiespiras, Roebel simples e dupla, fundo/topo iguais e diferentes; validar N total, distribuição simples N/2 − 1 níveis centrais + 1 condutor em cada extremidade, distribuição dupla N/2 − 2 níveis centrais + 2 condutores em cada extremidade, e as camadas de transposição correspondentes.
16. Geometria inválida, forma não suportada e dados ausentes são tratados sem desenho enganoso.
17. A prévia em memória não altera o banco.
18. Os testes atuais de Orçamento, Máquinas e Cálculos permanecem válidos.

Execute na raiz Django:

    python manage.py check
    python manage.py makemigrations --check --dry-run
    python manage.py test orcamento maquinas calculos --verbosity=2

Execute no frontend:

    npm run typecheck
    npm run build

Não rode migrate no banco de desenvolvimento. Use banco temporário nos testes. Inspecione o diff dos artefatos gerados pelo build e preserve a estratégia atual de versão dos assets; não fixe ?v=N se a versão já for gerada automaticamente.

## 9. Documentação e entrega

Ao concluir todo o conjunto, atualize uma única vez instrucoes/orcamento.md e uma única vez instrucoes/maquinas.md, reunindo os arquivos, campos, contratos, regras de cálculo e responsabilidades alterados. Não atualize a documentação a cada arquivo: faça uma revisão consolidada por app ao final.

Atualize este instrucoes.md somente se o código final divergir materialmente deste plano.

Na resposta final de implementação, liste arquivos e migrações com suas responsabilidades; explique os significados separados de isolacao_panqueca, isolacao_condutores, isolacao_principal e isolacao_antiaderente; documente os parâmetros e quantitativo da transposição; explique Roebel simples/dupla; informe que não houve custo automático de isolacao_entre_colunas sem regra definida; reporte apenas verificações realmente executadas.
