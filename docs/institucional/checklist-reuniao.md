# Checklist de reuniao institucional

## Antes da reuniao

- Confirmar data, horario e participantes.
- Definir objetivo da reuniao: apresentacao, parceria, piloto ou validacao tecnica.
- Separar uma versao curta do pitch.
- Confirmar home em `https://atestoaero.tech` e plataforma em `https://app.atestoaero.tech`.
- Confirmar que o QR Code abre no celular.
- Abrir previamente dashboard, dossie e portal publico.
- Ter um atestado de exemplo processado.
- Ter PDF e dossie baixados como contingencia.
- Rodar `docker compose exec app python manage.py healthcheck_atestoaero`.
- Rodar `docker compose exec app python manage.py demo_readiness_atestoaero --verification-id <uuid-do-atestado>`.
- Ter internet alternativa no celular.
- Levar notebook carregado.
- Levar material impresso resumido, se possivel.

## Materiais recomendados

- Visao executiva do AtestoAero.
- Proposta ao SINDAG, se a reuniao for com entidade setorial.
- Dossie Regulatorio do Voo de um atestado.
- PDF do atestado.
- Roteiro de demonstracao.
- Perguntas frequentes.
- Lista de pendencias honestas do MVP.

## Sequencia sugerida

1. Problema.
2. Solucao.
3. Demonstracao do dashboard.
4. Demonstracao do dossie.
5. Portal publico por QR Code.
6. Auditoria e hashes.
7. Status da assinatura ICP-Brasil.
8. Proposta de piloto.
9. Proximos passos.

## Frases importantes

> O AtestoAero nao substitui o regulador; ele organiza evidencias para facilitar verificacao, auditoria e boas praticas.

> O MVP ja demonstra o fluxo completo de rastreabilidade. A integracao BRy esta configurada, mas a assinatura PAdES real ainda precisa de validacao controlada com o certificado adequado.

> O objetivo do piloto e validar campos, fluxo, linguagem e aderencia operacional com operadores reais.

## O que evitar

- Nao afirmar homologacao regulatoria formal.
- Nao prometer integracao DJI SmartFarm sem contrato ou confirmacao.
- Nao dizer que o sistema elimina risco de deriva.
- Nao afirmar validade juridica plena enquanto a assinatura estiver em homologacao.
- Nao apresentar dados de exemplo como se fossem operacao real.

## QA de reuniao real

Executar na vespera e novamente 30 minutos antes da reuniao:

```bash
docker compose exec app python manage.py check
docker compose exec app python manage.py healthcheck_atestoaero
docker compose exec app python manage.py demo_readiness_atestoaero --verification-id <uuid-do-atestado>
```

Validar manualmente:

- abrir a URL publica em aba anonima;
- abrir o QR code no celular fora da rede local;
- baixar o PDF do atestado;
- baixar o PDF do Dossie Regulatorio do Voo;
- baixar o pacote JSON regulatorio;
- confirmar que o portal publico nao solicita login;
- confirmar que dashboard, documentos, upload e detalhe do voo abrem com login demo.

## Perguntas para encerrar

- Quais evidencias voces consideram indispensaveis?
- Quais campos deveriam entrar no atestado?
- Quais operadores poderiam participar de um piloto?
- Qual cultura/regiao faria mais sentido para o primeiro teste?
- Que entidade ou orgao deveria ser envolvido na proxima etapa?

## Proximo passo ideal

Sair da reuniao com pelo menos um destes compromissos:

- nova reuniao tecnica;
- indicacao de operador piloto;
- lista de campos obrigatorios;
- autorizacao para apresentar a outro stakeholder;
- revisao da proposta institucional.

