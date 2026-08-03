# Microsoft for Startups - checklist AtestoAero

Este checklist organiza a aplicacao do AtestoAero ao Microsoft for Startups e prepara a narrativa comercial para buscar creditos Azure e apoio institucional.

## Objetivo da aplicacao

Obter creditos e suporte para hospedar a demonstracao publica e os primeiros pilotos do AtestoAero em infraestrutura Azure.

## Descricao curta

```text
AtestoAero e um SaaS de cartorio digital da deriva para pulverizacao aerea com drones agricolas. A plataforma gera um atestado digital auditavel, com trilha geografica, hashes, evidencias documentais, regras de conformidade e portal publico de verificacao por QR code.
```

## Problema

```text
Operacoes de pulverizacao com drones agricolas geram dados tecnicos, mas ainda carecem de um dossie padronizado, verificavel e preparado para auditoria regulatoria. Produtores, operadores, seguradoras e orgaos publicos precisam de evidencias objetivas sobre onde, quando e em quais condicoes a aplicacao ocorreu.
```

## Solucao

```text
O AtestoAero transforma logs de voo, dados meteorologicos, regras de bula e documentos do operador em um dossie digital verificavel. Cada atestado inclui PDF, QR code, portal publico, cadeia de hashes, mapa, status de conformidade e trilha de auditoria.
```

## Diferencial

- Foco em drones agricolas DJI Agras T40/T50.
- Rota de dados estruturados por DJI SmartFarm/AGMS em KML/CSV.
- Dossie Regulatorio do Voo para MAPA, ANAC, SINDAG, seguradoras e cooperativas.
- Arquitetura preparada para assinatura ICP-Brasil PAdES via Bry/Soluti.
- Cadeia de custodia com hash SHA-256, auditoria e armazenamento versionado.

## Mercado inicial

- Operadores de drones agricolas.
- Empresas aeroagricolas que estao incorporando drones.
- Produtores de soja no eixo GO/DF.
- Cooperativas e consultorias agronomicas.
- Seguradoras e areas de compliance agroambiental.

## Estagio atual

```text
MVP funcional em Django, com upload de telemetria KML/CSV/TXT, motor de regras, dashboard, Dossie Regulatorio do Voo, PDF com QR code, portal publico de verificacao, auditoria, documentos do operador, MinIO, PostgreSQL, Docker Compose, backup automatico e adaptador de assinatura ICP-Brasil preparado para homologacao.
```

## Uso previsto dos creditos Azure

- Hospedar `demo.atestoaero.com.br`.
- Rodar pilotos com operadores reais.
- Armazenar backups externos.
- Testar escalabilidade inicial.
- Preparar ambiente de homologacao com assinatura ICP-Brasil.
- Evoluir observabilidade, seguranca e compliance.

## Dados que provavelmente serao solicitados

- Nome da startup: AtestoAero.
- Site ou dominio: `atestoaero.com.br`.
- Repositorio: `https://github.com/erivaldoxavier/atestoaero`.
- Produto: SaaS B2B para compliance de pulverizacao com drones.
- Estagio: MVP/pre-piloto institucional.
- Localizacao: Brasilia-DF.
- Setor: AgTech, RegTech, GovTech, Climate/Environmental compliance.
- Nuvem pretendida: Azure.
- Proximos 90 dias: demo publica, piloto com operadores, homologacao de assinatura digital, apresentacao institucional ao SINDAG/MAPA/ANAC.

## Prova de tracao inicial

Antes de enviar, reunir:

- Link da demo publica.
- PDF de proposta institucional ao SINDAG.
- Capturas do Dossie Regulatorio do Voo.
- Exemplo de atestado com QR code.
- Roadmap de 90 dias.
- Lista de possiveis parceiros/pilotos.

## Pitch de uma frase

```text
AtestoAero cria a camada de confianca digital para pulverizacao agricola com drones, convertendo telemetria e documentos operacionais em atestados verificaveis, auditaveis e prontos para validacao institucional.
```

## Proximas acoes

1. Criar conta Microsoft for Startups.
2. Preencher cadastro usando os textos deste checklist.
3. Subir demo Azure em `demo.atestoaero.com.br`.
4. Gerar um dossie real de demonstracao.
5. Anexar proposta institucional ao SINDAG.
6. Solicitar creditos para piloto de 90 dias.

