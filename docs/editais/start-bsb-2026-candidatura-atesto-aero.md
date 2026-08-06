# Start BSB 2026/2027 - Candidatura Atesto Aero

Documento de base para inscricao do Atesto Aero no Programa FAPDF Start BSB - 3o Ciclo 2026/2027.

## Dados gerais

- Nome comercial do projeto: Atesto Aero
- Nome tecnico/repo: AtestoAero
- Razao social do proponente: TECHDDM INOVA SIMPLES (I.S.)
- CNPJ do proponente: 55.960.509/0001-78
- Tipo de estabelecimento: Matriz
- Data de abertura: 16/07/2024
- Porte: ME
- Natureza juridica: 234-8 - Empresa Simples de Inovacao
- Situacao cadastral: Ativa desde 16/07/2024
- Atividade economica principal: 62.04-0-00 - Consultoria em tecnologia da informacao
- Atividades economicas secundarias:
  - 63.11-9-00 - Tratamento de dados, provedores de servicos de aplicacao e servicos de hospedagem na internet
  - 62.02-3-00 - Desenvolvimento e licenciamento de programas de computador customizaveis
  - 62.09-1-00 - Suporte tecnico, manutencao e outros servicos em tecnologia da informacao
  - 62.01-5-02 - Web design
  - 62.03-1-00 - Desenvolvimento e licenciamento de programas de computador nao-customizaveis
  - 63.19-4-00 - Portais, provedores de conteudo e outros servicos de informacao na internet
  - 62.01-5-01 - Desenvolvimento de programas de computador sob encomenda
- Sede do proponente: SRES Quadra 2, Casa 8, Cruzeiro Velho, Brasilia-DF
- CEP: 70648-002
- E-mail cadastral na Receita Federal: DIISCAMPOS@HOTMAIL.COM
- Telefone cadastral na Receita Federal: (61) 9533-4784 / (61) 9808-1361
- Representante legal: Erivaldo Xavier Duarte
- Coordenador do projeto: Erivaldo Xavier Duarte
- E-mail de contato do projeto: xxavier17@gmail.com
- Telefone/WhatsApp do projeto: (61) 99808-1361
- Categoria recomendada: Eixo II - Incubacao e Pre-aceleracao
- Valor de fomento pretendido: ate R$ 110.000,00
- Localizacao estrategica: Brasilia-DF / RIDE, com piloto inicial no eixo DF, Cristalina-GO e entorno agricola
- Setores: Agritech, RegTech, GovTech, Legaltech, IA aplicada, rastreabilidade agroambiental
- Dominio pretendido: atestoaero.com.br
- Demo pretendida: demo.atestoaero.com.br
- Repositorio: https://github.com/erivaldoxavier/atestoaero

## Resumo executivo

O Atesto Aero e um SaaS de certificacao digital e rastreabilidade regulatoria para aplicacao aerea agricola com drones. A plataforma transforma logs de voo, telemetria, condicoes meteorologicas, dados de bula, documentos do operador e evidencias geograficas em um Dossie Regulatorio do Voo, verificavel por QR code e preparado para assinatura digital PAdES/ICP-Brasil.

O produto atua como uma camada de confianca para o mercado de drones agricolas, permitindo comprovar quando, onde, como e em quais condicoes uma pulverizacao ocorreu. A solucao fortalece a cadeia de custodia, reduz inseguranca operacional e cria evidencias auditaveis para operadores, produtores, cooperativas, seguradoras, entidades setoriais e orgaos publicos.

O MVP ja esta funcional em ambiente local, com upload de telemetria, dashboard, motor de conformidade, dossie em tela e PDF, portal publico, hashes SHA-256, auditoria, documentos do operador, IA preditiva explicavel de risco de deriva, evidencias ICA 100-40 e integracao Bry/PAdES validada em ambiente de homologacao.

## Problema

A pulverizacao agricola com drones cresce rapidamente no Brasil, mas a rastreabilidade tecnica e regulatoria ainda e fragmentada. Operadores, produtores e contratantes frequentemente mantem logs, documentos, mapas, bulas e comprovantes em sistemas separados, planilhas, arquivos exportados ou mensagens informais.

Essa fragmentacao cria riscos importantes:

- dificuldade para provar onde e quando a aplicacao ocorreu;
- ausencia de padrao para evidencias de telemetria, clima, dose e produto;
- baixa organizacao dos documentos do operador e da aeronave;
- pouca transparencia para produtores, seguradoras e fiscalizadores;
- dificuldade para demonstrar aderencia a bula e a requisitos de rastreabilidade;
- inseguranca juridica em caso de deriva, questionamento ambiental ou disputa comercial.

O mercado ja possui drones, pilotos e dados. O que falta e uma camada confiavel, simples e auditavel para transformar esses dados em prova tecnica verificavel.

## Oportunidade

O Atesto Aero nasce em um momento favoravel: expansao acelerada dos drones agricolas, maior exigencia por conformidade ambiental, busca por profissionalizacao dos operadores e interesse institucional em rastreabilidade.

A oportunidade inicial esta em operadores de drones agricolas e empresas de aplicacao que precisam diferenciar seu servico, reduzir risco e entregar um documento mais profissional ao produtor. Em seguida, a solucao pode atender cooperativas, grupos agricolas, seguradoras, revendas, entidades setoriais e orgaos publicos.

O primeiro mercado-alvo e o eixo DF, Cristalina-GO e entorno, com foco em soja e drones DJI Agras T40/T50. A escolha combina proximidade com Brasilia, presenca de agricultura tecnificada, uso crescente de drones e acesso a atores institucionais como MAPA, ANAC, Ibama, Agrodefesa-GO e SINDAG.

## Solucao

O Atesto Aero organiza as evidencias de cada operacao em um fluxo unico:

1. O operador envia o arquivo de telemetria exportado do drone ou plataforma agricola.
2. O sistema extrai trilha geografica, horarios, coordenadas e dados operacionais.
3. O motor de regras cruza o voo com limites cadastrados de bula e dados meteorologicos.
4. O sistema congela documentos do operador e da aeronave como evidencia daquele voo.
5. A plataforma gera o Dossie Regulatorio do Voo com mapa, regras, clima, documentos, IA, hashes e auditoria.
6. O atestado e disponibilizado em PDF com QR code e portal publico de verificacao.
7. Os hashes e eventos de auditoria preservam a cadeia de custodia.
8. A assinatura digital PAdES/ICP-Brasil e aplicada por provedor especializado, como Bry, no fluxo de producao.

## Produto principal

O produto principal e o Dossie Regulatorio do Voo.

Ele reune em uma unica tela e PDF:

- identificacao do voo;
- operador;
- drone e registro da aeronave;
- cultura tratada;
- area;
- tipo de aplicacao;
- produto comercial;
- dose;
- altura de voo;
- tipo de ponta/bico;
- dados meteorologicos;
- mapa e trilha do voo;
- inicio e fim da operacao;
- bounds geograficos;
- documentos do operador;
- regras de bula;
- semaforo de conformidade;
- IA preditiva de risco de deriva;
- conformidade aeronautica ICA 100-40;
- hashes SHA-256;
- assinatura digital;
- QR code;
- portal publico;
- cadeia de auditoria.

## Inovacao

A inovacao do Atesto Aero nao esta apenas em processar telemetria. O diferencial e transformar uma operacao agricola com drone em evidencia digital auditavel, combinando tecnologia, regulacao e cadeia de custodia.

Principais pontos de inovacao:

- Dossie Regulatorio do Voo como produto central, orientado a auditoria e verificacao publica.
- Integracao entre telemetria, geografia, clima, bula, documentos e assinatura digital.
- Hashes SHA-256 para preservar integridade dos dados e do PDF.
- Portal publico via QR code para validacao por terceiros sem login.
- IA preditiva explicavel para estimar risco operacional e regulatorio de deriva.
- Arquitetura preparada para assinatura PAdES/ICP-Brasil.
- Evidencias aderentes a rastreabilidade MAPA 298/2021.
- Quadro de evidencias ICA 100-40 para regularidade aeronautica.
- Estrutura de baixo custo, baseada em Django, PostgreSQL, MinIO, Docker e VPS unica.

## Estagio atual do MVP

O MVP esta em estagio funcional avancado/pre-demo institucional.

Funcionalidades ja implementadas:

- autenticacao de usuarios;
- dashboard de voos;
- upload persistente de logs;
- parser para formatos exportaveis DJI/SmartFarm, como CSV, TXT e KML;
- armazenamento de arquivo original;
- extracao de evidencias geograficas;
- mapa Leaflet;
- banco PostgreSQL;
- MinIO/S3 local para logs e PDFs;
- worker Django-Q;
- motor de regras de conformidade;
- cadastro de bulas;
- documentos do operador;
- congelamento documental por voo;
- atestado em PDF;
- Dossie Regulatorio do Voo em tela;
- Dossie Regulatorio do Voo em PDF;
- portal publico de verificacao;
- QR code;
- pacote JSON regulatorio;
- hashes SHA-256;
- cadeia de auditoria;
- backup PostgreSQL e MinIO;
- teste automatizado de restore;
- IA preditiva explicavel de risco de deriva;
- conformidade ICA 100-40;
- adaptador Bry/PAdES;
- assinatura Bry/PAdES validada em homologacao.

Comando interno de prontidao para demo:

```bash
docker compose exec app python manage.py demo_readiness_atestoaero
```

## Modelo de negocio

O modelo recomendado e hibrido:

- assinatura mensal por operador;
- pacote de atestados incluidos;
- cobranca por atestado adicional;
- assinatura PAdES/ICP-Brasil cobrada por uso ou embutida com margem;
- planos institucionais para cooperativas, grupos agricolas, seguradoras e entidades setoriais.

Proposta inicial:

- Plano Starter: R$ 199/mes, com volume limitado de atestados.
- Plano Pro: R$ 399/mes, com maior volume de atestados e recursos avancados.
- Atestado adicional: R$ 9,90 a R$ 19,90.
- Institucional: sob proposta.

Piloto fundador:

- 60 dias;
- ate 30 dossies;
- ate 5 assinaturas digitais reais, se houver custo operacional;
- suporte direto;
- relatorio final do piloto;
- desconto para conversao em cliente pagante.

## Mercado-alvo

Clientes iniciais:

- operadores de drones agricolas;
- empresas de pulverizacao aerea com drones;
- produtores rurais e grupos agricolas;
- cooperativas;
- consultorias agronomicas;
- revendas de drones e defensivos;
- seguradoras;
- financiadores;
- entidades setoriais;
- orgaos reguladores e fiscalizadores.

Mercado inicial recomendado:

- Cristalina-GO;
- Distrito Federal;
- RIDE;
- entorno agricola de GO/MG/BA;
- culturas: soja, milho, cafe, algodao e pastagem.

## Estrategia de entrada no mercado

1. Publicar demo estavel em DigitalOcean ou VPS equivalente com dominio demo.atestoaero.com.br.
2. Rodar pilotos fundadores com 3 a 5 operadores regionais.
3. Apresentar o Dossie Regulatorio do Voo ao SINDAG e cooperativas.
4. Validar campos obrigatorios com operadores e especialistas.
5. Consolidar 2 casos reais anonimizados.
6. Evoluir assinatura Bry de homologacao para producao.
7. Expandir base de bulas oficiais com fonte, data e hash.
8. Criar proposta institucional para seguradoras e grupos agricolas.

## Plano de uso dos R$ 110 mil

Objetivo do fomento: transformar o MVP funcional em piloto institucional validado, com demo publica estavel, uso por operadores reais e base tecnica pronta para escalabilidade comercial.

### Distribuicao proposta

| Categoria | Valor estimado | Objetivo |
|---|---:|---|
| Desenvolvimento de produto e engenharia | R$ 35.000 | Melhorar parser, fluxos de upload, dossie, portal publico, testes automatizados e hardening do SaaS |
| Infraestrutura cloud e seguranca | R$ 12.000 | AWS Lightsail, storage externo, backups, monitoramento, dominio, SSL, logs e ambiente de demo/piloto |
| Assinatura digital e homologacao | R$ 10.000 | Consumo Bry/PAdES, testes ICP-Brasil, adequacao de payloads, validacao de assinatura e carimbo de tempo |
| Dados oficiais e compliance | R$ 12.000 | Cadastro/revisao de 20 a 50 bulas, fontes AGROFIT/MAPA, matriz MAPA 298/2021, ICA 100-40 e documentacao regulatoria |
| IA preditiva e estatistica | R$ 14.000 | Evoluir modelo explicavel de risco de deriva, calibracao com dados reais, metricas e relatorios estatisticos |
| Pilotos de campo e validacao com operadores | R$ 12.000 | Viagens, reunioes, suporte tecnico, coleta de feedback e validacao em Cristalina-GO/DF/RIDE |
| Design, UX e material institucional | R$ 8.000 | Polimento visual, apresentacao, PDFs, proposta comercial e materiais para parceiros |
| Juridico, LGPD e propriedade intelectual | R$ 5.000 | Termos de uso, politica de privacidade, contratos de piloto, avaliacao de marca e INPI |
| Reserva tecnica | R$ 2.000 | Contingencias operacionais |
| Total | R$ 110.000 | Execucao do piloto e preparacao para mercado |

## Cronograma de execucao

### Mes 1

- Subir demo publica em AWS Lightsail.
- Configurar demo.atestoaero.com.br.
- Rodar QA completo.
- Preparar material institucional.
- Fechar 3 parceiros piloto.

### Mes 2

- Executar pilotos com operadores.
- Coletar logs reais.
- Ajustar parser e campos obrigatorios.
- Testar assinatura Bry em fluxo produtivo ou pre-produtivo.
- Expandir cadastro de bulas.

### Mes 3

- Consolidar relatorios dos pilotos.
- Calibrar IA preditiva.
- Criar casos anonimizados.
- Ajustar pricing.
- Apresentar resultados a SINDAG/cooperativas.

### Mes 4 a 6

- Converter pilotos em clientes pagos.
- Preparar plano comercial regional.
- Fortalecer seguranca, backup e observabilidade.
- Abrir conversas com seguradoras e grupos agricolas.
- Estruturar roadmap para integracao com fontes oficiais e APIs.

## Impacto no DF/RIDE

O Atesto Aero tem aderencia direta ao Distrito Federal e a RIDE por combinar agricultura tecnificada, drones, regulacao, inovacao e proximidade com orgaos publicos.

Impactos esperados:

- fortalecer o ecossistema de AgTech e GovTech do DF;
- criar uma referencia local em rastreabilidade de aplicacao agricola com drones;
- apoiar operadores da RIDE na profissionalizacao dos servicos;
- reduzir assimetria de informacao entre produtor, operador e fiscalizacao;
- gerar empregos qualificados em software, dados, IA, compliance e suporte tecnico;
- aproximar startups do DF de agendas regulatoria, ambiental e agroindustrial;
- criar base para parcerias com cooperativas, entidades setoriais e orgaos publicos;
- posicionar Brasilia como polo de tecnologia regulatoria aplicada ao agronegocio.

## Impacto para o agro brasileiro

O Atesto Aero pode contribuir para elevar o padrao de confianca das operacoes com drones agricolas no Brasil.

Beneficios esperados:

- maior rastreabilidade das pulverizacoes;
- melhor organizacao de evidencias para fiscalizacao;
- reducao de conflitos por falta de prova tecnica;
- incentivo ao cumprimento de bulas e boas praticas;
- maior profissionalizacao dos operadores;
- relatorios mais claros para produtores e contratantes;
- base de dados para analise estatistica de risco de deriva;
- suporte futuro a seguros, credito, certificacoes e programas ESG.

## Por que o Start BSB e estrategico para o Atesto Aero

O Start BSB pode acelerar a transformacao do MVP em produto validado no mercado. O programa oferece fomento, metodologia, conexoes e credibilidade institucional em uma fase decisiva: a validacao com operadores reais e a primeira demonstracao publica estavel.

O Atesto Aero esta no ponto adequado para o Eixo II porque ja possui MVP funcional, mas ainda precisa estruturar pilotos, validar modelo de negocio, gerar tracao inicial e profissionalizar a operacao comercial.

## Frase de impacto

O Atesto Aero cria a camada de confianca digital da aplicacao aerea agricola com drones, convertendo telemetria, clima, bula e documentos em um dossie verificavel, auditavel e preparado para assinatura digital.

## Pitch de 30 segundos

O Atesto Aero e um SaaS de rastreabilidade regulatoria para pulverizacao agricola com drones. O sistema transforma logs de voo, mapa, clima, bula e documentos do operador em um Dossie Regulatorio do Voo, com QR code, portal publico, hashes, auditoria, IA preditiva de risco de deriva e assinatura PAdES. Nosso objetivo e criar um padrao brasileiro de prova tecnica para aplicacoes aereas agricolas, reduzindo inseguranca para operador, produtor, seguradora e fiscalizacao.

## Pendencias antes do envio

- Confirmar se o formulario exigira nome fantasia; no comprovante CNPJ o titulo do estabelecimento aparece mascarado.
- Confirmar se o edital exigira comprovante de sede/domicilio e documentos do representante legal.
- Subir demo publica ou anexar evidencias do MVP local.
- Manter padronizacao de marca: Atesto Aero em materiais comerciais e AtestoAero no nome tecnico do repositorio/sistema.
- Preparar PDF institucional de 3 a 5 paginas.
- Separar prints do dashboard, dossie, portal publico, PDF e QR code.
- Anexar link do repositorio, se adequado.
- Preparar plano de execucao com metas mensais.
- Revisar o formulario da 1a etapa antes de 03/08/2026.

## Fontes do edital e programa

- Site oficial Start BSB: https://www.start.bsb.br/
- FAQ Start BSB: https://www.start.bsb.br/general-5
- Edital FAPDF Start BSB no 11/2026, conforme link disponibilizado no site oficial.
