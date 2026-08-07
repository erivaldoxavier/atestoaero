# Responsabilidade tecnica e limites do atestado - Atesto Aero

Versao: minuta para piloto  
Ultima atualizacao: 07/08/2026

## 1. Papel do Atesto Aero

O Atesto Aero organiza evidencias digitais de operacoes agricolas com drones, incluindo telemetria, clima, regras de bula cadastradas, documentos, hashes, auditoria e assinatura digital quando disponivel.

O sistema atua como camada de prova e rastreabilidade. Ele nao substitui o operador, responsavel tecnico, agronomo, piloto remoto, empresa aplicadora ou autoridade publica.

## 2. O que o atestado comprova

O atestado busca comprovar:

- qual arquivo/log foi usado;
- quando a operacao foi registrada;
- quais coordenadas e trilha foram extraidas;
- quais parametros meteorologicos foram informados;
- quais regras cadastradas foram avaliadas;
- qual foi o resultado de conformidade;
- qual PDF foi emitido;
- se os hashes permanecem consistentes;
- quais eventos de auditoria foram registrados.

## 3. O que o atestado nao garante

O atestado nao garante, isoladamente:

- ausencia absoluta de deriva;
- eficacia agronomica do produto;
- conformidade integral com todas as normas aplicaveis;
- veracidade de dado informado manualmente pelo usuario;
- autorizacao de voo ou de uso do espaco aereo;
- validade juridica plena sem assinatura ICP-Brasil real e revisao contratual;
- que a bula cadastrada esteja atualizada sem revisao manual da fonte oficial.

## 4. Dever de conferencia do operador

Antes de usar o atestado em contexto real, o operador deve conferir:

- produto comercial, dose, cultura e alvo;
- bula oficial vigente;
- condicoes meteorologicas;
- area aplicada e coordenadas;
- documentos do operador e aeronave;
- autorizacoes aplicaveis;
- integridade do PDF e do portal publico;
- eventuais alertas amarelos/vermelhos ou ressalvas do dossie.

## 5. IA preditiva

A IA preditiva do Atesto Aero e explicavel e usa fatores como clima, telemetria, dose, altura, documentos e regra cadastrada. O resultado serve como apoio tecnico e priorizacao de risco.

Ela nao deve ser usada como decisao automatica unica para autorizar, reprovar ou punir uma operacao.

## 6. Assinatura digital

Quando `SIGNATURE_PROVIDER=stub`, a assinatura e apenas simulada para demonstracao.

Quando em homologacao Bry, o fluxo prova integracao tecnica, mas nao deve ser apresentado como assinatura de producao.

Para validade probatoria mais forte, o PDF deve ser assinado em fluxo PAdES/ICP-Brasil real com certificado e provedor habilitados.

## 7. Uso recomendado em piloto

Durante o piloto, todo dossie deve ser apresentado como:

> Evidencia tecnica digital em fase de validacao, sujeita a revisao operacional, juridica e regulatoria antes de uso comercial pleno.

## 8. Revisao

Este documento deve ser revisado por advogado e responsavel tecnico antes de piloto com clientes pagantes ou apresentacao a autoridade como documento definitivo.
