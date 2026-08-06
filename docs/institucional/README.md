# AtestoAero - documentacao institucional

Esta pasta reune materiais executivos para apresentacao do AtestoAero a entidades setoriais, operadores, investidores, reguladores e parceiros.

Ela complementa a documentacao tecnica do projeto. A linguagem aqui e voltada a decisores, nao a desenvolvedores.

## Documentos

- `visao-executiva.md`: resumo institucional do problema, solucao, mercado e status do MVP.
- `proposta-sindag.md`: proposta de parceria piloto com o SINDAG.
- `roteiro-demonstracao.md`: roteiro de apresentacao do SaaS em reuniao.
- `seguranca-auditoria-regulatoria.md`: explicacao executiva da cadeia de custodia, hashes, auditoria e assinatura.
- `perguntas-frequentes.md`: respostas curtas para perguntas provaveis de SINDAG, MAPA, ANAC, operadores e investidores.
- `checklist-reuniao.md`: itens para preparar antes de uma reuniao institucional.
- `pitch-3-minutos-start-bsb.md`: fala de 3 minutos para banca, entrevista ou etapa complementar do Start BSB.
- `../editais/start-bsb-2026-candidatura-atesto-aero.md`: proposta base para o Start BSB 2026/2027.
- `../editais/start-bsb-2026-respostas-formulario.md`: respostas curtas para formulario de edital.

## Posicionamento

O AtestoAero e um Cartorio Digital da Deriva para aplicacoes agricolas com drones. O produto organiza evidencias operacionais, meteorologicas, documentais, geograficas e criptograficas para gerar um Atestado Digital de Conformidade de Deriva verificavel por QR Code.

O objetivo inicial nao e substituir a fiscalizacao publica, mas oferecer uma camada privada, auditavel e padronizada de rastreabilidade para operadores, produtores, entidades setoriais e orgaos reguladores.

## Status honesto do MVP

Ja esta funcional:

- upload e processamento de logs CSV/TXT/KML;
- parser canonico de telemetria;
- mapa e evidencia geografica;
- campos da Portaria MAPA 298/2021;
- motor de conformidade por regras de bula;
- PDF de atestado com QR Code;
- portal publico de verificacao;
- Dossie Regulatorio do Voo;
- documentos do operador;
- quadro de evidencias ICA 100-40/2026 para acesso ao espaco aereo;
- auditoria encadeada por hash;
- backup PostgreSQL e MinIO;
- adaptador BRy/ICP-Brasil preparado.

Em homologacao:

- assinatura PAdES/ICP-Brasil real via BRy KMS;
- base oficial de bulas a partir do AGROFIT/MAPA;
- URL publica estavel em ambiente Azure/VPS.

## Uso recomendado

Para reuniao com SINDAG ou orgaos:

1. Ler `visao-executiva.md`.
2. Adaptar `proposta-sindag.md`.
3. Ensaiar `roteiro-demonstracao.md`.
4. Levar `seguranca-auditoria-regulatoria.md` como material de apoio.
5. Usar `perguntas-frequentes.md` para responder objeções.
6. Para Start BSB, usar os documentos em `docs/editais`.
7. Ensaiar `pitch-3-minutos-start-bsb.md` antes de qualquer banca ou entrevista.
