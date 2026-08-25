# Resumo executivo - Projeto AtestoAero

## Empresa

**TECHDDM INOVA SIMPLES (I.S.)**

## Produto

**AtestoAero - Plataforma SaaS de compliance e rastreabilidade agricola**

## Website oficial

https://atestoaero.tech

## Contato

**Erivaldo Xavier Duarte - Fundador/CEO**

---

## 1. Cenario e problema de mercado

O uso de drones para pulverizacao agricola esta crescendo no Brasil, impulsionado por eficiencia operacional, reducao de custos, maior precisao no campo e ampliacao da agricultura digital. No entanto, essa evolucao tambem aumenta a necessidade de rastreabilidade, controle documental e comprovacao tecnica das operacoes.

Operadores de drones agricolas executam aplicacoes em campo com alto nivel tecnico, mas ainda enfrentam dificuldade para comprovar, de forma organizada e auditavel, que a operacao respeitou parametros como data e horario, coordenadas geograficas, cultura tratada, area aplicada, produto comercial, dose, altura de voo, condicoes meteorologicas, documentos do operador, identificacao da aeronave e evidencias de conformidade com bula e normas aplicaveis.

Hoje, essas informacoes costumam ficar dispersas em logs de voo, planilhas, prints, relatorios manuais, documentos avulsos, mensagens e arquivos exportados de diferentes sistemas. Em caso de fiscalizacao, exigencia de cooperativa, contestacao por deriva, acionamento de seguradora ou questionamento do produtor rural, o operador precisa reunir provas rapidamente, muitas vezes sem padrao tecnico ou cadeia de custodia clara.

Essa fragilidade gera risco comercial, regulatorio, ambiental e reputacional. O mercado precisa de uma forma simples, acessivel e verificavel de transformar a operacao realizada no campo em evidencia tecnica organizada.

---

## 2. A solucao - AtestoAero

O AtestoAero foi desenvolvido para atuar como um **cartorio digital da pulverizacao agricola com drones**.

O produto nao tem como foco substituir ferramentas de mapa, planejamento de voo ou gestao de frota. Seu diferencial esta na camada de **prova, conformidade e rastreabilidade regulatoria** da operacao agricola.

Na pratica, o operador importa arquivos estruturados da operacao, como logs e dados exportados por sistemas agricolas e plataformas de telemetria. O sistema processa essas informacoes, reconstroi a trilha geografica, organiza dados tecnicos do voo e cruza evidencias operacionais com regras cadastradas, documentos, informacoes meteorologicas e parametros de conformidade.

O principal entregavel e o **Dossie Regulatorio do Voo**, um documento digital que consolida:

- dados do operador;
- identificacao da aeronave;
- cultura e area tratada;
- produto comercial e dose;
- altura de voo;
- dados meteorologicos;
- mapa e trilha da operacao;
- documentos vinculados;
- matriz regulatoria;
- hashes SHA-256 para integridade;
- trilha de auditoria;
- QR code para validacao publica.

O AtestoAero esta preparado para integracao com assinatura digital ICP-Brasil/PAdES, em fase de homologacao com certificadora parceira. Essa etapa fortalece a validade documental e a cadeia de custodia dos relatorios gerados.

---

## 3. Modelo de negocio e maturidade tecnica

O AtestoAero esta em fase de **MVP funcional publicado e validacao comercial**.

A plataforma ja esta online em ambiente demonstrativo, com arquitetura enxuta baseada em Django, PostgreSQL, MinIO/S3, Caddy e Docker, hospedada em VPS. Essa escolha reduz complexidade operacional, evita custos elevados de infraestrutura nesta fase e permite evolucao gradual conforme houver tracao comercial.

O modelo de monetizacao previsto e SaaS B2B, voltado inicialmente para operadores autonomos e pequenas empresas de drones agricolas.

Hipotese inicial de precificacao:

- assinatura mensal entre **R$ 150 e R$ 250**;
- franquia inicial de dossies mensais;
- cobranca adicional por volume excedente;
- possibilidade futura de planos por operador, por drone, por area atendida ou por integracao corporativa.

A estrutura tecnica atual tem potencial de alta margem operacional, pois utiliza infraestrutura simples e escalavel para a fase inicial. Entretanto, as premissas de preco, margem, canais e volume de uso ainda precisam ser validadas com potenciais clientes reais.

---

## 4. Objetivo da consultoria de Administracao - UniCEUB

A engenharia do produto e a arquitetura tecnica do MVP ja estao consolidadas. O desafio atual da TECHDDM Inova e validar o posicionamento comercial, o modelo de precificacao e a estrategia de entrada no mercado.

Espera-se que a consultoria academica do UniCEUB contribua principalmente em dois pilares:

### 4.1. Mapeamento de mercado e precificacao

Realizar analise de mercado para identificar concorrentes diretos, concorrentes indiretos e solucoes substitutas. O objetivo e entender como operadores de drones, produtores rurais, cooperativas, revendas, seguradoras e empresas de pulverizacao percebem valor em rastreabilidade, compliance e prova digital.

Tambem se espera validar a elasticidade de preco e os formatos de cobranca mais adequados: mensalidade, pagamento por dossie, pacote por volume, plano por drone ou modelo hibrido.

### 4.2. Estruturacao do funil de vendas - Go-To-Market

Desenhar uma estrategia pratica de prospeccao comercial para os primeiros clientes, com foco em canais de baixo custo e alta proximidade com o mercado:

- WhatsApp;
- Instagram;
- e-mail;
- indicacao regional;
- parcerias com operadores;
- contato com entidades e revendas agricolas.

O objetivo e estruturar um funil de vendas capaz de conduzir potenciais clientes para testes gratuitos de 30 dias, demonstracoes guiadas e pilotos fundadores com dados reais.

---

## 5. Resultado esperado

Ao final da consultoria, espera-se obter:

- mapa de segmentos prioritarios;
- perfil ideal do primeiro cliente;
- matriz de concorrentes e substitutos;
- proposta de precificacao validavel;
- roteiro de prospeccao ativa;
- argumentos comerciais por tipo de cliente;
- plano de piloto fundador;
- recomendacoes para tracao inicial do AtestoAero.

O objetivo final e transformar um MVP tecnologicamente pronto em uma solucao comercialmente validada, com proposta de valor clara, preco defensavel e estrategia realista de entrada no mercado agro brasileiro.
