# Estado atual do Atesto Aero - 07/08/2026

## Status executivo

O Atesto Aero esta online, demonstravel e pronto para iniciar conversas de piloto fundador.

URL publica:

```text
https://atestoaero.tech
```

Portal de consulta publica:

```text
https://atestoaero.tech/consulta/
```

Voo demonstravel:

```text
d214102c-0339-410f-a0c1-197377f576a3
```

Portal publico do voo:

```text
https://atestoaero.tech/verify/d214102c-0339-410f-a0c1-197377f576a3/
```

## Infraestrutura

- VPS Hostinger KVM.
- Docker instalado.
- Caddy com HTTPS ativo.
- Django/Gunicorn rodando.
- PostgreSQL em container.
- MinIO em container.
- Worker Django-Q rodando.
- Backups locais de PostgreSQL e MinIO ativos.
- Dominio `atestoaero.tech` apontado para a VPS.

## QA realizado

Validado em producao:

- login;
- dashboard;
- upload;
- documentos;
- consulta publica;
- detalhe do voo;
- dossie regulatorio;
- PDF do dossie;
- portal publico sem login;
- QR code/URL publica;
- HTTPS;
- `manage.py check`;
- `healthcheck_atestoaero`;
- `smoke_test_atestoaero`.

## Pendencias tecnicas

- Ativar Bry/ICP-Brasil real em producao.
- Criar superusuario definitivo, se ainda nao tiver sido criado.
- Configurar backup externo fora da VPS.
- Trocar senha do usuario demo antes de apresentacoes amplas.
- Validar upload com logs reais de operador.
- Validar fluxo exportavel DJI SmartFarm/CSV/KML com cliente real.
- Decoder `.DAT` binario DJI permanece como etapa posterior.

## Pendencias comerciais/juridicas

- Revisar contrato de prestacao de servicos com advogado.
- Revisar Politica de Privacidade e Termos de Uso com advogado.
- Confirmar tributacao e CNAE/anexo com contador.
- Definir tabela de preco oficial.
- Criar proposta comercial em PDF quando o pricing for aprovado.
- Coletar carta de intencao ou aceite de piloto com operador.

## Documentos criados

Legal/governanca:

- `docs/legal/politica-de-privacidade.md`
- `docs/legal/termos-de-uso-piloto.md`
- `docs/legal/responsabilidade-tecnica.md`
- `docs/legal/lgpd-checklist-piloto.md`
- `docs/legal/contrato-prestacao-servicos-saas-piloto.md`

Comercial:

- `docs/comercial/link-demo.md`
- `docs/comercial/pitch-3-minutos.md`
- `docs/comercial/roteiro-reuniao-piloto.md`
- `docs/comercial/proposta-piloto-fundador.md`
- `docs/comercial/pricing-e-mercado.md`

PDF institucional gerado localmente:

```text
output/pdf/atestoaero-material-institucional.pdf
```

Observacao: `output/` e ignorado pelo Git; o PDF pode ser regenerado pelo script `scripts/generate_institutional_pdf.py`.

## Git

Ultimo commit enviado ao GitHub:

```text
94b14fa docs: add pilot legal and commercial materials
```

Commits locais ainda nao enviados ao GitHub:

```text
f5d5264 docs: add SaaS pilot service contract draft
```

Motivo: contrato sera revisado com advogado antes de push.

## Proximo passo recomendado

1. Revisar contrato com advogado.
2. Criar superusuario definitivo no admin.
3. Configurar backup externo.
4. Ativar Bry/ICP-Brasil em producao.
5. Fechar operador piloto fundador.
6. Processar 3 a 5 voos reais.
7. Transformar resultados em case para editais, SINDAG e parceiros.
