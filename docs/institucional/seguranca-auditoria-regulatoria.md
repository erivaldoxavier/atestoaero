# Seguranca, auditoria e cadeia regulatoria

## Objetivo

Este documento explica, em linguagem executiva, como o AtestoAero protege a cadeia de custodia das evidencias de uma operacao agricola com drone.

## Principio central

O AtestoAero parte de um principio simples:

> O atestado so tem valor se for possivel demonstrar de onde vieram os dados, quando foram processados, qual arquivo original foi usado e se o documento final foi alterado.

## Cadeia de custodia

Cada operacao passa por uma cadeia:

1. upload do arquivo original;
2. armazenamento persistente;
3. calculo de hash SHA-256 do arquivo original;
4. extracao de telemetria;
5. normalizacao para dados canonicos;
6. registro dos pontos de telemetria;
7. avaliacao de conformidade;
8. congelamento dos documentos do operador;
9. geracao do PDF;
10. assinatura digital;
11. hash do PDF final;
12. portal publico;
13. trilha de auditoria.

## Hashes

O sistema usa SHA-256 para registrar:

- arquivo original de telemetria;
- dados canonicos usados no atestado;
- PDF final;
- anexos documentais;
- eventos de auditoria.

Isso permite detectar alteracoes posteriores e comprovar que o atestado foi gerado a partir de um conjunto especifico de evidencias.

## Auditoria imutavel

Os eventos de auditoria sao encadeados por hash.

Cada evento guarda:

- data/hora;
- ator;
- acao;
- objeto afetado;
- dados do evento;
- hash anterior;
- hash do evento atual.

Se um evento antigo for alterado, a cadeia deixa de fechar.

## Portal publico

O portal publico permite verificar um atestado sem login.

Ele foi desenhado para:

- produtores;
- contratantes;
- fiscais;
- seguradoras;
- entidades setoriais;
- auditores.

O acesso ocorre por QR Code ou codigo de verificacao.

## Assinatura ICP-Brasil

A arquitetura esta preparada para assinatura PAdES/ICP-Brasil.

Status atual:

- autenticacao BRy OAuth validada;
- KMS acessivel;
- compartimento habilitado;
- payload configurado;
- aguardando vinculacao do certificado publico no KMS para concluir assinatura real.

Mensagem correta em apresentacao:

> A assinatura ICP-Brasil esta em homologacao tecnica com a BRy. O MVP ja possui adaptador preparado e fluxo de hash/auditoria implementado.

## Armazenamento

O MVP usa:

- PostgreSQL para dados estruturados;
- MinIO/S3 para logs e PDFs;
- backups automaticos;
- possibilidade de bucket externo com versionamento e Object Lock/WORM em fase futura.

## Risco e mitigacao

| Risco | Mitigacao |
| --- | --- |
| Alteracao do arquivo original | Hash SHA-256 e armazenamento persistente |
| PDF alterado apos emissao | Hash do PDF e assinatura digital |
| Documento vencido do operador | Evidencia documental congelada por voo |
| Contestacao de local da aplicacao | Mapa, trilha, pontos e bounding box |
| Contestacao de clima | Registro meteorologico informado no voo |
| Contestacao de bula/regra | Fonte da bula, URL, data, hash e revisao manual |
| Falha de rastreabilidade | Auditoria encadeada por hash |

## Limites do MVP

O MVP ainda depende de:

- fontes oficiais de bulas cadastradas manualmente;
- assinatura ICP-Brasil real finalizada;
- testes com logs reais em campo;
- ambiente publico estavel.

Esses limites estao mapeados e fazem parte do plano de evolucao.

## Conclusao

O AtestoAero foi desenhado para ser auditavel desde o inicio. A proposta nao e apenas emitir um PDF, mas criar uma cadeia verificavel de evidencias operacionais, documentais, geograficas e criptograficas.
