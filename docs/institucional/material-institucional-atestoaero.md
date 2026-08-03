# AtestoAero - Material Institucional

## Cartorio Digital da Deriva para aplicacoes agricolas com drones

O AtestoAero e um SaaS brasileiro de rastreabilidade e conformidade para pulverizacao agricola com drones. O produto transforma logs de voo, dados meteorologicos, informacoes do produto aplicado, documentos do operador e evidencias geograficas em um Atestado Digital de Conformidade de Deriva, verificavel por QR Code e preparado para assinatura PAdES/ICP-Brasil.

O foco inicial do MVP e a pulverizacao de soja com drones DJI Agras T40/T50, com estrategia de validacao em Cristalina-GO/DF e dialogo institucional com operadores, SINDAG, MAPA, ANAC e demais entidades do ecossistema agroaereo.

## O problema

A aplicacao agricola com drones cresce rapidamente, mas a rastreabilidade operacional ainda e fragmentada. Operadores, produtores e contratantes frequentemente lidam com logs dispersos, documentos separados, dados meteorologicos sem padronizacao, mapas pouco auditaveis e dificuldade para demonstrar conformidade em caso de contestacao.

Esse problema nao e apenas tecnico. Ele afeta seguranca juridica, reputacao, contratacao, fiscalizacao, seguro e capacidade de provar boas praticas.

## A solucao

O AtestoAero organiza a cadeia de evidencias da operacao em um fluxo unico:

- upload do log de telemetria;
- extracao de coordenadas, periodo, velocidade e parametros operacionais;
- mapa com trilha, ponto inicial/final e bounding box;
- cruzamento com regras de bula e limites meteorologicos;
- congelamento dos documentos do operador no momento da operacao;
- geracao de PDF do atestado com QR Code;
- portal publico de verificacao sem login;
- hashes SHA-256 do arquivo original, dados canonicos, PDF e eventos;
- trilha de auditoria encadeada por hash.

## Status do MVP

O MVP local ja demonstra o fluxo completo de cartorio digital: login, dashboard, upload, processamento, documentos, Dossie Regulatorio do Voo, portal publico, PDF, QR Code, backup, restore e auditoria.

Funcionalidades validadas em QA:

- login e areas autenticadas;
- dashboard operacional;
- upload e processamento de CSV/TXT/KML;
- parser canonico de telemetria;
- mapa e evidencia geografica;
- campos de rastreabilidade aderentes a Portaria MAPA 298/2021;
- motor de conformidade com semaforo;
- documentos do operador e alertas de vencimento;
- PDF do atestado;
- portal publico de verificacao;
- Dossie Regulatorio do Voo por atestado;
- relatorio regulatorio em JSON;
- backup PostgreSQL e MinIO;
- restore automatizado em ambiente separado;
- snapshot imutavel do payload canonico do atestado.

## Diferencial competitivo

O AtestoAero nao e apenas um dashboard de telemetria. Ele e uma camada de confianca documental.

O diferencial esta na combinacao de:

- prova operacional;
- prova geografica;
- prova documental;
- prova criptografica;
- verificacao publica;
- cadeia de custodia;
- arquitetura preparada para assinatura ICP-Brasil;
- baixo custo de implantacao;
- linguagem adequada para dialogo regulatorio.

## Rastreabilidade MAPA 298/2021

O sistema esta sendo estruturado para registrar os principais campos operacionais exigidos em rastreabilidade de aplicacoes, incluindo:

- data e hora de inicio e fim;
- coordenadas geograficas;
- cultura tratada;
- area;
- tipo de aplicacao;
- produto comercial;
- dose;
- altura de voo;
- dados meteorologicos;
- identificacao da aeronave;
- tipo de ponta/bico;
- fonte da regra tecnica/bula.

## Cadeia de custodia e auditoria

Cada atestado passa a guardar o payload canonico usado no calculo do hash. Isso significa que, mesmo se cadastros forem enriquecidos posteriormente, o documento emitido continua verificavel exatamente como nasceu.

O modelo atual registra:

- hash do arquivo original;
- hash dos dados canonicos;
- hash do PDF;
- hash de anexos documentais;
- hash de eventos de auditoria;
- encadeamento entre eventos.

Esse desenho fortalece o posicionamento de cartorio digital e prepara o sistema para auditorias, fiscalizacoes, seguradoras e pilotos regulatorios.

## Assinatura ICP-Brasil

A arquitetura esta preparada para assinatura PAdES/ICP-Brasil via provedor externo, com adaptador para BRy/Soluti ou equivalente.

Status honesto:

- autenticacao OAuth BRy preparada;
- KMS BRy em homologacao;
- fluxo de assinatura real aguardando conclusao do certificado/endpoint;
- em demo local, o sistema usa assinatura stub explicitamente marcada como demonstracao.

Frase recomendada para apresentacao:

> A assinatura ICP-Brasil esta em homologacao tecnica. O MVP ja possui arquitetura, campos de hash, trilha de auditoria e adaptador preparados para assinatura PAdES real.

## Proposta de piloto com o SINDAG

Propomos um piloto tecnico-institucional para avaliar o AtestoAero como ferramenta de apoio a rastreabilidade, conformidade e auditoria de aplicacoes agricolas com drones.

Escopo inicial recomendado:

- 2 a 5 operadores voluntarios;
- drones DJI Agras T40/T50 ou equivalentes;
- cultura da soja;
- regiao Cristalina-GO/DF ou area indicada;
- 20 defensivos prioritarios cadastrados a partir de fontes oficiais;
- emissao de atestados digitais de demonstracao;
- validacao de campos, linguagem, evidencias e aderencia operacional.

Entregas do piloto:

- ambiente SaaS de demonstracao;
- dashboard e upload de logs;
- Dossie Regulatorio do Voo por atestado;
- portal publico por QR Code;
- pacote regulatorio JSON;
- trilha de auditoria por hash;
- relatorio final de aprendizados.

## Beneficios esperados

Para operadores:

- diferenciacao comercial;
- prova objetiva da operacao;
- reducao de risco em contestacoes;
- organizacao documental;
- demonstracao de boas praticas.

Para produtores:

- transparencia;
- consulta por QR Code;
- registro consolidado de aplicacoes.

Para entidades setoriais:

- padronizacao progressiva;
- melhoria da imagem institucional;
- apoio a dialogo regulatorio baseado em dados.

Para reguladores:

- modelo auditavel de evidencias digitais;
- reducao de assimetria de informacao;
- insumos para discutir padroes futuros.

## Demonstração sugerida

Uma reuniao institucional de 30 a 45 minutos deve seguir esta sequencia:

1. problema de rastreabilidade;
2. tese do Cartorio Digital da Deriva;
3. dashboard do operador;
4. detalhe do voo e mapa;
5. campos da operacao;
6. documentos do operador;
7. PDF e QR Code;
8. portal publico;
9. Dossie Regulatorio do Voo;
10. hashes, auditoria e backup;
11. proposta de piloto.

## Pendencias honestas antes do piloto publico

- concluir assinatura ICP-Brasil real;
- subir URL publica estavel;
- cadastrar defensivos prioritarios com fonte oficial e revisao manual;
- testar logs reais de operadores;
- validar linguagem juridica e regulatoria;
- definir governanca de acesso para entidades parceiras.

## Pedido institucional

O AtestoAero nao solicita chancela regulatoria imediata, exclusividade ou investimento obrigatorio nesta fase.

O pedido inicial e simples:

- avaliacao tecnica do MVP;
- indicacao de operadores para piloto;
- revisao dos campos essenciais;
- apoio na construcao de um padrao setorial de evidencias;
- abertura de dialogo com entidades e orgaos relevantes.

## Mensagem final

O AtestoAero transforma logs tecnicos dispersos em um dossie digital auditavel, verificavel e preparado para assinatura ICP-Brasil.

Nossa proposta e iniciar pequeno, com operadores reais e evidencias reais, para construir um padrao brasileiro de rastreabilidade digital para aplicacoes agricolas com drones.

