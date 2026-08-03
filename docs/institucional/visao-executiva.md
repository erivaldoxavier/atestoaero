# Visao executiva do AtestoAero

## Resumo

O AtestoAero e um SaaS de rastreabilidade e conformidade para pulverizacao agricola com drones, inicialmente focado em DJI Agras T40/T50, soja e operacoes na regiao Cristalina-GO/DF.

O produto gera um Atestado Digital de Conformidade de Deriva com QR Code, PDF, mapa, hashes, documentos do operador, dados meteorologicos, telemetria e trilha de auditoria.

## Problema

A aplicacao agricola com drones cresce rapidamente, mas a rastreabilidade operacional ainda e fragmentada.

Hoje, muitos operadores possuem:

- logs em formatos diferentes;
- documentos separados;
- dados meteorologicos sem padronizacao;
- evidencias geograficas pouco auditaveis;
- dificuldade para demonstrar conformidade em uma fiscalizacao;
- baixa padronizacao entre operadores, produtores e contratantes.

O risco nao e apenas tecnico. E tambem juridico, comercial e reputacional.

## Solucao

O AtestoAero organiza as evidencias de cada operacao em um fluxo unico:

1. operador envia o log de voo;
2. sistema extrai telemetria e evidencia geografica;
3. motor de regras cruza dados do voo com limites cadastrados de bula;
4. documentos do operador sao congelados como evidencia do voo;
5. sistema gera atestado PDF com QR Code;
6. portal publico permite consulta por terceiros;
7. hashes e auditoria registram a cadeia de custodia.

## Diferencial

O AtestoAero nao e apenas um dashboard de telemetria. Ele e desenhado como uma camada de confianca.

Diferenciais principais:

- foco em prova documental e verificacao publica;
- trilha de auditoria encadeada por hash;
- preservacao do arquivo original;
- hash do PDF e dos dados canonicos;
- Dossie Regulatorio do Voo por atestado;
- campos aderentes a rastreabilidade operacional exigida pelo MAPA;
- quadro de evidencias ICA 100-40/2026 para regularidade aeronautica;
- preparacao para assinatura PAdES/ICP-Brasil;
- arquitetura simples e de baixo custo para implantacao inicial.

## Mercado inicial

O mercado inicial recomendado e:

- operadores de drones agricolas;
- empresas de aplicacao aeroagricola;
- produtores de soja em regioes de alta intensidade tecnologica;
- cooperativas e consultorias agronomicas;
- entidades setoriais;
- seguradoras e contratantes que exigem prova operacional.

A estrategia de entrada recomendada e piloto institucional com operadores reais, apoio setorial e apresentacao a orgaos reguladores.

## Status atual do MVP

O MVP ja demonstra:

- upload persistente de logs;
- processamento assincrono;
- dashboard de voos;
- semaforo de conformidade;
- mapa da operacao;
- PDF de atestado;
- QR Code;
- portal publico;
- Dossie Regulatorio do Voo;
- documentos do operador;
- backup e auditoria;
- estrutura para assinatura BRy/ICP-Brasil;
- estrutura para base de bulas MAPA/AGROFIT.

Pendencias para piloto publico:

- URL publica estavel;
- assinatura ICP-Brasil real concluida;
- cadastro inicial de 20 defensivos com fonte oficial;
- testes com logs reais de operadores;
- validacao de narrativa juridica e regulatoria.

## Proposta de valor

Para operadores:

- comprovar a qualidade e regularidade da aplicacao;
- reduzir risco em contestacoes;
- diferenciar o servico profissional.

Para produtores:

- receber prova objetiva da operacao;
- consultar o atestado por QR Code;
- organizar historico de aplicacoes.

Para entidades setoriais:

- criar padrao minimo de rastreabilidade;
- elevar maturidade do mercado;
- apoiar boas praticas.

Para reguladores:

- avaliar um modelo auditavel de evidencias digitais;
- discutir padronizacao futura;
- reduzir assimetria de informacao em fiscalizacoes.

## Mensagem curta

O AtestoAero transforma logs de pulverizacao com drones em um atestado digital auditavel, verificavel por QR Code e preparado para assinatura ICP-Brasil.

O Dossie Regulatorio do Voo e o produto principal: ele reune mapa, documentos, bula, clima, telemetria, hashes, assinatura, auditoria e evidencias ICA 100-40/2026 em uma tela e em PDF.

