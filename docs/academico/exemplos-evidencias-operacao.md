# Exemplos de evidencias que hoje ficam separadas

Este material serve para explicar, em reunioes com professores, operadores, produtores e parceiros, por que o AtestoAero gera valor: ele consolida evidencias que hoje costumam ficar espalhadas em arquivos, aplicativos, mensagens, planilhas e relatorios manuais.

## 1. Log de voo

Exemplo de evidencia atual:

- arquivo TXT, CSV, KML ou exportacao da plataforma do drone;
- registro de latitude, longitude, altitude, velocidade, vazao, faixa, timestamp e pontos da rota;
- dados exportados do controle, aplicativo agricola ou sistema de telemetria.

Problema quando fica separado:

- o arquivo bruto nem sempre e facil de interpretar;
- pode ficar no computador do piloto, no celular, em pendrive ou em sistema externo;
- sem hash, fica dificil provar que o arquivo nao foi alterado depois.

Como entra no AtestoAero:

- o log original e armazenado;
- os dados estruturados sao extraidos;
- o sistema gera hash SHA-256;
- a trilha do voo entra no dossie e no mapa.

## 2. Mapa da operacao

Exemplo de evidencia atual:

- print do mapa;
- KML da area aplicada;
- poligono da lavoura;
- trilha do voo;
- ponto inicial e ponto final.

Problema quando fica separado:

- prints nao provam integridade;
- mapa e relatorio podem estar em arquivos diferentes;
- fica dificil demonstrar rapidamente onde a aplicacao ocorreu.

Como entra no AtestoAero:

- o dossie mostra a trilha geografica;
- calcula limites da operacao;
- exibe ponto inicial, ponto final e resumo geografico;
- conecta mapa, telemetria e atestado em uma unica evidencia.

## 3. Documento do operador

Exemplo de evidencia atual:

- documento de identificacao;
- habilitacao ou comprovacao tecnica aplicavel;
- comprovantes, seguro, documentos da empresa;
- registros manuais de validade.

Problema quando fica separado:

- documentos podem estar vencidos;
- validade precisa ser conferida manualmente;
- e comum o documento nao estar vinculado ao voo especifico.

Como entra no AtestoAero:

- documentos sao cadastrados;
- validade e status ficam visiveis;
- documentos relevantes podem ser associados ao voo;
- o dossie demonstra regularidade documental da operacao.

## 4. Bula e regras tecnicas do produto

Exemplo de evidencia atual:

- bula em PDF;
- consulta ao AGROFIT/MAPA;
- recomendacao tecnica do produto;
- limites de dose, cultura, metodo de aplicacao e condicoes climaticas.

Problema quando fica separado:

- a bula pode mudar de versao;
- o operador precisa conferir manualmente limites de vento, temperatura, umidade, dose e cultura;
- sem fonte e data de captura, a evidencia fica fraca.

Como entra no AtestoAero:

- a regra da bula e cadastrada com fonte, versao e data de captura;
- parametros como cultura, dose, vento, temperatura e umidade entram no motor de conformidade;
- o dossie mostra se a operacao respeitou os limites cadastrados.

## 5. Clima

Exemplo de evidencia atual:

- anotacao manual do piloto;
- print de aplicativo meteorologico;
- dados de estacao local;
- temperatura, umidade, vento e horario.

Problema quando fica separado:

- print pode nao ter coordenada ou horario preciso;
- nem sempre fica claro se o clima corresponde ao momento da aplicacao;
- dados meteorologicos soltos dificultam auditoria.

Como entra no AtestoAero:

- clima e vinculado ao voo;
- vento, temperatura e umidade sao comparados com os limites da bula;
- o dossie exibe o resumo meteorologico e status de conformidade.

## 6. Relatorio da operacao

Exemplo de evidencia atual:

- PDF manual;
- planilha preenchida depois do voo;
- relatorio de aplicativo;
- descricao do servico enviada ao produtor.

Problema quando fica separado:

- relatorio pode nao conter todos os campos exigidos;
- nao ha padrao entre operadores;
- pode faltar ligacao entre relatorio, log, mapa e documentos.

Como entra no AtestoAero:

- o sistema gera um Dossie Regulatorio do Voo padronizado;
- reune telemetria, mapa, clima, produto, documentos e matriz regulatoria;
- facilita apresentacao para produtor, parceiro, seguradora ou fiscalizacao.

## 7. Assinatura digital

Exemplo de evidencia atual:

- assinatura simples em PDF;
- arquivo enviado por e-mail;
- aceite informal por mensagem;
- assinatura manual digitalizada.

Problema quando fica separado:

- assinatura pode nao ter validade tecnica adequada;
- nao prova integridade do documento original;
- pode nao estar conectada ao hash e a cadeia de auditoria.

Como entra no AtestoAero:

- o sistema esta preparado para assinatura ICP-Brasil/PAdES;
- a assinatura fica associada ao PDF do atestado;
- o hash do documento assinado pode ser verificado no portal publico.

## 8. Auditoria

Exemplo de evidencia atual:

- anotacoes manuais;
- data de envio por e-mail;
- historico em aplicativo;
- logs dispersos em sistemas diferentes.

Problema quando fica separado:

- nao ha cadeia clara de eventos;
- fica dificil saber quem fez upload, quando processou, quando gerou PDF e quando alterou algum dado;
- auditoria manual depende de boa organizacao do operador.

Como entra no AtestoAero:

- eventos importantes sao registrados;
- hashes ajudam a preservar integridade;
- o dossie e o portal publico facilitam verificacao independente;
- a cadeia de custodia fica mais forte e apresentavel.

## Frase para apresentacao

Hoje, a prova da operacao fica espalhada. O log esta em um arquivo, o mapa em outro, o clima em um print, a bula em um PDF, os documentos em uma pasta e o relatorio em uma planilha. O AtestoAero pega essas pecas soltas e transforma tudo em um Dossie Regulatorio do Voo, com QR code, hashes e auditoria.
